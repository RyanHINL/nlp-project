"""Run one frozen QA or judge condition on the canonical 337 evaluation UIDs."""

import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

from evaluation import contract as c, local_model, runner


SCOPE = "evaluation"
MANIFEST_SHA256 = "8bbae5e00e98e6f8972e8ac6b1a1c23d03d9219ca72e0f62c459208e4daf1d72"
DATA_SOURCES_SHA256 = "c9a38a9e4fe3d5b49aeedbde4fbed75c86e1f571b19bfe4be7da1f9bbd2578c4"
CONFIG_SHA256 = "c6632cba8e71b76786dacef178befb45d878872e86440b508b36c21d3a0280a4"
RECEIPT_SHA256 = "5eeb175d768f5e3f25b43b96e54842b252114b5c1e3bacc40d77e3d74507b0d6"
DENSE_METHODS = ("dense_e5_small_v2_cuda_fp32", "dense_e5_small_v2_onnx")
DENSE_RECEIPT = Path(__file__).with_name("dense_formal_receipt.json")
DENSE_RECEIPT_SHA256 = "50e4ef41fb45c5e5ba7fb9656db911a74b8ee15a384aceeafa152f5c9b0e9f3b"
EVIDENCE_SHA256 = {
    "official_bm25_retrieval": "9597c38b21644b91b95f594ed902d6ff05d0ff0822125c302f15394eb9d13c94",
    "channel_bm25": "2bf56b5e33e64fffbd3a6102218b9e4e200406f8d0cc485fb63c75139bb85f22",
}
# Computed offline from the pinned question files using only the two identity fields.
IDENTITY_SHA256 = "df9cab3b75055df50b70440fc1150ee59eb6d64f16367f56149175f3128053a2"
ACTIVE = {"pending", "in_flight"}
SNAPSHOT_INTERVAL = 8
SERVICE_FAILURE_LIMIT = 3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def formal_uids():
    raw = c.MANIFEST.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, "formal manifest fingerprint differs")
    manifest = c.parse_json(raw)
    ordered = manifest[SCOPE]
    require(len(ordered) == len(set(ordered)) == 337 and not set(ordered).intersection(manifest["development"]),
            "invalid evaluation UID set")
    require(c.sha256_file(c.ROOT / "configs/data_sources.json") == DATA_SOURCES_SHA256,
            "source-data manifest fingerprint differs")
    return ordered


def dense_receipt(method):
    """Only the backend and ordered evidence frozen in the published receipt are eligible."""
    body = DENSE_RECEIPT.read_bytes()
    require(hashlib.sha256(body).hexdigest() == DENSE_RECEIPT_SHA256, "Dense receipt fingerprint differs")
    receipt = c.parse_json(body)
    require(method in DENSE_METHODS and receipt["method"] == method and receipt["split"] == SCOPE
            and receipt["manifest_sha256"] == MANIFEST_SHA256 and receipt["rows"] == 337
            and receipt["top_k"] == c.TOP_K, "Dense receipt method, split or budget differs")
    for name in ("input_sha256", "evidence_sha256"):
        digest = receipt[name]
        require(isinstance(digest, str) and len(digest) == 64 and set(digest) <= set("0123456789abcdef"),
                f"invalid Dense receipt {name}")
    return receipt


def load_retrieval(path):
    """Gold-free projection. Timing and retrieval scores are outside the ordered evidence digest."""
    ordered = formal_uids()
    records = runner.index_rows(c.read_jsonl(path))
    require(set(ordered) == records.keys(), "expected every and only the 337 formal evaluation UIDs")
    methods = {row["method"] for row in records.values()}
    require(len(methods) == 1 and methods <= EVIDENCE_SHA256.keys() | set(DENSE_METHODS),
            "unexpected or mixed formal retrieval method")
    method, = methods
    expected = dense_receipt(method)["evidence_sha256"] if method in DENSE_METHODS else EVIDENCE_SHA256[method]
    evidence, identities = {}, {}
    for uid in ordered:
        row = records[uid]
        domain, qtype, _ = uid.split("/")
        require(set(row) == set(c.RETRIEVAL_FIELDS) and row["domain"] == domain and row["qtype"] == qtype
                and row["split"] == SCOPE and row["qa_status"] == "not_run", f"{uid}: invalid interface or scope")
        require(isinstance(row["question"], str) and bool(row["question"].strip())
                and isinstance(row["asking_user_id"], str) and bool(row["asking_user_id"].strip()),
                f"{uid}: invalid question or asker")
        require(type(row["retrieval_seconds"]) in (int, float) and row["retrieval_seconds"] >= 0,
                f"{uid}: invalid retrieval timing")
        identities[uid] = [row["question"], row["asking_user_id"]]
        hits = row["retrieved"]
        require(isinstance(hits, list) and len(hits) == c.TOP_K, f"{uid}: formal receipt requires top ten")
        evidence[uid] = []
        seen = set()
        for rank, hit in enumerate(hits, 1):
            require(isinstance(hit, dict) and set(hit) == set(c.PASSAGE_FIELDS)
                    and type(hit["rank"]) is int and hit["rank"] == rank and type(hit["score"]) in (int, float)
                    and all(isinstance(hit[k], str) and hit[k].strip()
                            for k in ("msg_node", "channel", "speaker", "formatted_passage"))
                    and hit["msg_node"] not in seen, f"{uid}: invalid or duplicate passage at rank {rank}")
            seen.add(hit["msg_node"])
            evidence[uid].append({k: hit[k] for k in c.PASSAGE_FIELDS if k != "score"})
    require(c.digest_json(identities) == IDENTITY_SHA256, "question/asker identity fingerprint differs")
    require(c.digest_json(evidence) == expected, "ordered evidence differs from producer receipt")
    return [records[uid] for uid in ordered]


def load_gold(rows, data_dir):
    """Judge-only join against the exact bytes from the pinned per-domain/per-type question files."""
    by_uid = runner.index_rows(rows)
    require(by_uid.keys() == set(formal_uids()), "gold join requires exactly the formal UIDs")
    result = {}
    for uid, source in c._source_rows(set(by_uid), data_dir):
        row = by_uid[uid]
        require(uid not in result and row["split"] == SCOPE and [row["domain"], row["qtype"]] == uid.split("/")[:2]
                and row["question"] == source["question"] and row["asking_user_id"] == source.get("asking_user_id"),
                f"{uid}: formal question identity mismatch")
        answer = source.get("answer")
        require(isinstance(answer, str) and answer.strip(), f"{uid}: missing reference answer")
        result[uid] = answer
    require(result.keys() == by_uid.keys(), "missing formal references")
    return result


def provenance(stage, settings, input_hash, qa_hash=None, *, method="official_bm25_retrieval"):
    info = runner.provenance(stage, settings, input_hash, c.MANIFEST, qa_hash)
    receipt_hash, catalog = RECEIPT_SHA256, EVIDENCE_SHA256
    if method in DENSE_METHODS:
        receipt = dense_receipt(method)
        receipt_hash = DENSE_RECEIPT_SHA256
        catalog = {method: receipt["evidence_sha256"]}
        info["producer_input_sha256"] = receipt["input_sha256"]
    return dict(info, formal_code_sha256=c.sha256_file(Path(__file__)),
                frozen_config_file_sha256=CONFIG_SHA256, producer_receipt_sha256=receipt_hash,
                evaluation_identity_sha256=IDENTITY_SHA256, evidence_catalog_sha256=c.digest_json(catalog))


def validate_qa(source, row, expected):
    require(set(row) == set(c.RETRIEVAL_FIELDS) | {"scope", "qa", "agent_answer"} and row["scope"] == SCOPE
            and all(row[k] == value for k, value in source.items() if k != "qa_status")
            and row["qa"]["provenance"] == expected, f"{source['uid']}: QA record differs from formal condition")
    runner.validate_result(row, "qa")
    require(row["qa_status"] not in ACTIVE | {"skipped_qa"}, f"{source['uid']}: QA is still open or invalid")


def plan(args):
    require(args.scope == SCOPE and args.stage in ("qa", "judge"), "formal scope or stage differs")
    require(bool(args.qa) == (args.stage == "judge"), "--qa is required only for judge")
    sources, input_hash = runner.read_stable(args.input, load_retrieval)
    method = sources[0]["method"]
    config, config_hash = runner.read_stable(args.config, local_model.load_config)
    require(config_hash == CONFIG_SHA256, "use the original frozen model configuration")
    qa_hash = None
    qa_by_uid, gold = {}, {}
    if args.stage == "judge":
        qa_rows, qa_hash = runner.read_stable(args.qa, c.read_jsonl)
        qa_by_uid = runner.index_rows(qa_rows)
        require(qa_by_uid.keys() == {s["uid"] for s in sources}, "formal QA UID set differs")
        qa_info = provenance("qa", local_model.settings_for(config, "qa"), input_hash, method=method)
        for source in sources:
            validate_qa(source, qa_by_uid[source["uid"]], qa_info)
        gold = load_gold(sources, args.data_dir)
    stage = args.stage
    settings = local_model.settings_for(config, stage)
    info = provenance(stage, settings, input_hash, qa_hash, method=method)
    planned = []
    for source in sources:
        uid = source["uid"]
        row = dict(source, scope=SCOPE)
        if stage == "qa":
            messages = c.qa_messages(source)
        else:
            parent = qa_by_uid[uid]
            row.update(qa=parent["qa"], qa_status=parent["qa_status"], agent_answer=parent["agent_answer"],
                       gold_answer=gold[uid])
            messages = c.judge_messages(row["question"], row["gold_answer"], row["agent_answer"])
        request = local_model.chat_request(messages, settings)
        skipped = stage == "judge" and row["qa_status"] != "ok"
        row[stage] = dict(provenance=info, request=request, cache_key=runner.cache_key(row, stage, info, request),
                          status="skipped_qa" if skipped else "pending", raw_output=None, response=None,
                          prompt_tokens=None, usage=None, seconds=None,
                          error=f"QA status was {row['qa_status']}" if skipped else None)
        runner.seal(row, stage)
        planned.append(row)
    return planned


def encode(row):
    return json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def initialize(directory, rows):
    # Publish the complete initial UID ledger atomically before any request can leave the process.
    with tempfile.TemporaryDirectory(dir=directory.parent, prefix=".formal-init-") as tmp:
        staging = Path(tmp) / "state"
        staging.mkdir(mode=0o700)
        with closing(sqlite3.connect(staging / "rows.sqlite3")) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE records (uid TEXT PRIMARY KEY, state TEXT NOT NULL)")
            db.executemany("INSERT INTO records VALUES (?,?)", ((r["uid"], encode(r)) for r in rows))
        sync_directory(staging)
        staging.rename(directory)
    sync_directory(directory.parent)


def check_saved(planned, saved, stage):
    runner.validate_result(saved, stage)
    mutable = {stage, stage + "_status", *runner.parse_fields(stage, None)}
    require({k: v for k, v in saved.items() if k not in mutable} ==
            {k: v for k, v in planned.items() if k not in mutable}, f"{planned['uid']}: cached source differs")
    expected, audit = planned[stage], saved[stage]
    require(audit["provenance"] == expected["provenance"] and audit["cache_key"] == expected["cache_key"]
            and (expected["status"] == "skipped_qa") == (audit["status"] == "skipped_qa")
            and "reused_from_sha256" not in audit, f"{planned['uid']}: cached context differs")
    if audit["status"] == "pending":
        require(saved == planned, f"{planned['uid']}: changed pending row")


def save(db, row):
    with db:
        cursor = db.execute("UPDATE records SET state=? WHERE uid=?", (encode(row), row["uid"]))
        require(cursor.rowcount == 1, "formal state UID disappeared")


def recover(db, rows, output, stage):
    saved = dict(db.execute("SELECT uid,state FROM records"))
    require(saved.keys() == {r["uid"] for r in rows}, "formal state UID set differs")
    snapshot = runner.index_rows(c.read_jsonl(output)) if output.exists() else None
    require(snapshot is None or snapshot.keys() == saved.keys(), "formal snapshot UID set differs")
    for index, planned in enumerate(rows):
        uid = planned["uid"]
        row = c.parse_json(saved[uid])
        check_saved(planned, row, stage)
        if snapshot is not None:
            old = snapshot[uid]
            check_saved(planned, old, stage)
            status = old[stage + "_status"]
            if status not in ACTIVE:
                require(old == row, f"{uid}: terminal snapshot differs from authoritative state")
            if status == "in_flight":
                require(row[stage + "_status"] != "pending", f"{uid}: recorded claim disappeared")
        if row[stage + "_status"] == "in_flight":
            row[stage].update(status="interrupted", error="Interrupted while in flight; delivery/response unknown")
            runner.seal(row, stage)
            save(db, row)
        rows[index] = row


def run(args, transport=local_model.post):
    stage, output = args.stage, args.output
    data_paths = (args.input, args.config, c.MANIFEST, c.ROOT / "configs/data_sources.json", args.qa)
    require(all(p is None or p.resolve() != output.resolve() for p in data_paths), "refusing to replace a source")
    directory = output.with_name(output.name + ".state")
    with runner.writer(output):
        exists = directory.exists() or output.exists()
        require(exists == args.resume, "new output must be unused; resume requires the original state directory")
        rows = plan(args)
        if not args.resume:
            initialize(directory, rows)
        database = directory / "rows.sqlite3"
        require(database.is_file(), "missing authoritative formal state; cannot safely resume")
        with closing(sqlite3.connect(database)) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA fullfsync=ON")
            if args.resume:
                recover(db, rows, output, stage)
            runner.checkpoint(output, rows)
            completed = failures = 0
            try:
                for row in rows:
                    audit = row[stage]
                    if audit["status"] != "pending":
                        continue
                    audit["status"] = "in_flight"
                    runner.seal(row, stage)
                    save(db, row)
                    local_model.call(audit, transport)
                    runner.seal(row, stage)
                    save(db, row)
                    completed += 1
                    if completed % SNAPSHOT_INTERVAL == 0:
                        runner.checkpoint(output, rows)
                    failures = failures + 1 if audit["status"] in {"call_error", "timeout"} else 0
                    if failures >= SERVICE_FAILURE_LIMIT:
                        print("Three consecutive service errors; remaining requests are pending.", file=sys.stderr)
                        break
            except BaseException:
                # An interrupted transport may already have mutated its in-memory audit without sealing it.
                # Export only records durably committed before the exception.
                durable = dict(db.execute("SELECT uid,state FROM records"))
                runner.checkpoint(output, [c.parse_json(durable[r["uid"]]) for r in rows])
                raise
            runner.checkpoint(output, rows)
    return Counter(row[stage + "_status"] for row in rows)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("qa", "judge"))
    for name in ("input", "config", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--qa", type=Path, help="judge only: terminal QA artifact for the same formal condition")
    p.add_argument("--scope", choices=(SCOPE,), default=SCOPE)
    p.add_argument("--data-dir", type=Path, default=c.DATA, help="pinned data root for offline judge only")
    p.add_argument("--resume", action="store_true", help="recover the original state and send only pending requests")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        counts = run(args)
    except (OSError, ValueError, TypeError, KeyError, IndexError, sqlite3.Error) as exc:
        p.exit(2, f"{exc}\n")
    complete = set(counts) == {"ok"}
    print(json.dumps(dict(stage=args.stage, scope=SCOPE, counts=counts, status="complete" if complete else "incomplete")))
    return 0 if complete else 1


if __name__ == "__main__":
    sys.exit(main())
