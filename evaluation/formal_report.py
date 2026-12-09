"""Offline audit of one frozen evaluation condition or a UID-paired comparison."""

import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import string
import sys
import tempfile

from evaluation import contract as c, formal, local_model, runner
from evaluation.development_audit import text_after_final_marker
from vendor.GroupMemBench.task_synthesis.summarize_typed_eval import _scan


METHODS = ("official_bm25_retrieval", "channel_bm25", *formal.DENSE_METHODS)
# a421afd: restore the old wrapper identity only for the two published QA artifacts.
# Inference, prompt, scoring and input fingerprints are still checked independently.
ORIGINAL_FORMAL_SHA256 = "407c9b84c4d1c2ad0020a577cdfa55c6512e50fb29b6d88bb9d15716818ced88"
ORIGINAL_QA_SHA256 = {
    "official_bm25_retrieval": "9c9e965c84312098661294360354378a02e071d90108ae2e7ea8343ef37fa7b9",
    "channel_bm25": "be9cbeb4a52e3e0aa7b284be22ddde77b8930aa0518330ad8e41d069428dc4a4",
}
STAGES = ("qa", "judge")
MANIFEST_SHA = formal.MANIFEST_SHA256
OPEN = {"pending", "in_flight"}
ERRORS = (IndexError, KeyError, TypeError, ValueError, UnicodeError)
QA_FIELDS = set(c.RETRIEVAL_FIELDS) | {"scope", "qa", "agent_answer"}
JUDGE_FIELDS = QA_FIELDS | {
    "gold_answer",
    "judge",
    "judge_status",
    "judge_answer",
    "judge_parse_status",
    "judge_online_correct",
}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def manifest_uids(path):
    body = Path(path).read_bytes()
    require(hashlib.sha256(body).hexdigest() == MANIFEST_SHA, "expected the frozen manifest bytes")
    uids = c.parse_json(body)["evaluation"]
    require(len(set(uids)) == len(uids) == 337, "expected 337 unique evaluation UIDs")
    return uids


def scan(path, allowed, errors):
    """Bind each JSONL snapshot to its bytes. Quarantine every copy of repeated UIDs."""
    path = Path(path)
    name = path.name
    if not path.is_file():
        errors.append({"file": name, "issue": "missing_file"})
        return {}, None, set()
    data = path.read_bytes()
    rows, duplicates = {}, set()
    for number, line in enumerate(io.BytesIO(data), 1):
        try:
            record = c.parse_json(line.decode("utf-8"))
            uid = record.get("uid") if isinstance(record, dict) else None
            if not isinstance(uid, str) or uid not in allowed:
                errors.append({"file": name, "line": number, "issue": "foreign_or_missing_uid"})
            elif uid in rows or uid in duplicates:
                duplicates.add(uid)
                rows.pop(uid, None)
                errors.append({"file": name, "line": number, "uid": uid, "issue": "duplicate_uid"})
            else:
                rows[uid] = (number, record)
        except (UnicodeError, ValueError):
            errors.append({"file": name, "line": number, "issue": "corrupt_json"})
    missing = sorted(set(allowed) - rows.keys() - duplicates)
    if missing:
        errors.append({"file": name, "issue": "missing_uids", "uids": missing})
    return rows, hashlib.sha256(data).hexdigest(), duplicates


def successful_response(audit):
    """Validate the service receipt as well as the content checked by the runner."""
    if audit["status"] != "ok":
        return
    settings = audit["provenance"]["settings"]
    response = audit["response"]
    (choice,) = response["choices"]
    usage = audit["usage"]
    require(
        isinstance(response.get("id"), str)
        and bool(response["id"])
        and response["model"] == settings["model"]
        and choice["finish_reason"] == "stop",
        "successful response identity/model/finish reason differs",
    )
    require(
        usage == response["usage"]
        and isinstance(usage, dict)
        and all(type(usage.get(k)) is int for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
        and usage["prompt_tokens"] == audit["prompt_tokens"]
        and 0 < usage["prompt_tokens"] <= settings["context_tokens"] - settings["max_tokens"]
        and 0 <= usage["completion_tokens"] <= settings["max_tokens"]
        and usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"],
        "successful response usage or context budget differs",
    )
    require(
        type(audit["server_context_tokens"]) is int
        and audit["server_context_tokens"] >= settings["context_tokens"]
        and audit["error"] is None
        and type(audit["seconds"]) in (int, float)
        and math.isfinite(audit["seconds"])
        and audit["seconds"] >= 0,
        "invalid successful call metadata",
    )


def validate(row, stage, source, info, parent, gold):
    require(set(row) == (QA_FIELDS if stage == "qa" else JUDGE_FIELDS), "unexpected row fields")
    require(
        row["scope"] == "evaluation" and all(row[k] == v for k, v in source.items() if k != "qa_status"),
        "retrieval row or scope differs",
    )
    audit = row[stage]
    require(audit["provenance"] == info, "stage provenance differs from frozen source/config/prompt/code")
    require("reused_from_sha256" not in audit, "cache reuse forbidden in fresh formal run")
    if stage == "judge":
        require(parent is not None, "original QA row unavailable")
        require(
            row["gold_answer"] == gold
            and all(row[k] == parent[k] for k in ("qa", "agent_answer", "qa_status")),
            "pinned gold or original QA lineage differs",
        )
        require(
            (row["qa_status"] != "ok") == (row["judge_status"] == "skipped_qa"),
            "judge call eligibility differs from QA status",
        )
    runner.validate_result(row, stage)
    successful_response(audit)


def call_record(record, stage, line):
    a = record[stage]
    response = a["response"]
    choices = response.get("choices") if isinstance(response, dict) else None
    choice = (
        choices[0] if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict) else {}
    )
    status = a["status"]
    error = a.get("error") or ""
    require(isinstance(error, str), "invalid error text")
    rid = response.get("id") if isinstance(response, dict) else None
    finish = choice.get("finish_reason")
    require(rid is None or isinstance(rid, str), "invalid service response ID")
    require(finish is None or isinstance(finish, str), "invalid service finish reason")
    # Frozen client logs the endpoint of failures. A crash after writing the
    # intent does not establish whether a POST was transmitted.
    chat = "not_sent"
    if response is not None or error.startswith("/v1/chat/completions:"):
        chat = "attempted"
    elif status in {"in_flight", "interrupted"}:
        chat = "delivery_unknown"
    usage = a.get("usage")
    if not isinstance(usage, dict) or not all(
        type(usage.get(k)) is int and usage[k] >= 0 for k in ("prompt_tokens", "completion_tokens")
    ):
        usage = None
    return {
        "line": line,
        "status": status,
        "format_status": a["format_status"],
        "request_sha256": c.digest_json(a["request"]),
        "audit_sha256": a["audit_sha256"],
        "cache_key": a["cache_key"],
        "response_id": rid,
        "raw_response": response is not None,
        "finish_reason": finish,
        "nonempty_lines_after_final": text_after_final_marker(a["raw_output"]),
        "raw_missing": a["raw_output"] is None,
        "error": a.get("error"),
        "seconds": a.get("seconds"),
        "tokenizer_count": a.get("prompt_tokens"),
        "usage": usage,
        "chat_attempt": chat,
    }


def costs(rows, stage):
    audits = [r[stage] for r in rows if r[stage] is not None]
    attempted = [a for a in audits if a["status"] not in {"pending", "skipped_qa"}]
    usage = [a["usage"] for a in attempted if a["usage"] is not None]
    timed = [
        a["seconds"]
        for a in attempted
        if type(a["seconds"]) in (int, float) and math.isfinite(a["seconds"]) and a["seconds"] >= 0
    ]
    return {
        "planned": len(rows),
        "validated_records": len(audits),
        "unverified_records": len(rows) - len(audits),
        "stage_intents": len(attempted),
        "chat_posts_attempted": sum(a["chat_attempt"] == "attempted" for a in audits),
        "chat_delivery_unknown_after_interruption": sum(
            a["chat_attempt"] == "delivery_unknown" for a in audits
        ),
        "raw_responses": sum(a["raw_response"] for a in audits),
        "cache_hits": 0,
        "missing_usage_on_stage_intents": len(attempted) - len(usage),
        "missing_time_on_stage_intents": len(attempted) - len(timed),
        "recorded_prompt_tokens": sum(u["prompt_tokens"] for u in usage),
        "recorded_completion_tokens": sum(u["completion_tokens"] for u in usage),
        "recorded_client_seconds": sum(timed),
        "successful_calls": sum(a["status"] == "ok" for a in audits),
        "technical_failures": sum(
            a["status"] not in {"ok", "skipped_qa", "pending", "in_flight"} for a in audits
        ),
        "skipped_qa": sum(a["status"] == "skipped_qa" for a in audits),
        "format_status": dict(Counter(a["format_status"] for a in audits)),
        "finish_reason": dict(Counter(a["finish_reason"] for a in audits if a["finish_reason"] is not None)),
        "raw_missing": sum(a["raw_missing"] for a in audits),
        "nonempty_lines_after_final": sum(a["nonempty_lines_after_final"] for a in audits),
    }


def stats(rows, complete):
    n = len(rows)
    hits = sum(r["official_correct"] is True for r in rows)
    rate = hits / n if n else None
    return {
        "total": n,
        "correct": hits,
        "unscored": sum(r["official_correct"] is None for r in rows),
        "correct_over_planned": rate,
        "accuracy": rate if complete else None,
    }


def groups(rows, summarize):
    return {
        "overall": summarize(rows),
        "by_domain": {v: summarize([r for r in rows if r["domain"] == v]) for v in c.DOMAINS},
        "by_qtype": {v: summarize([r for r in rows if r["qtype"] == v]) for v in c.QTYPES},
    }


def cross_check(rows, method):
    """Re-scan one explicit upstream file per type, without dropping unresolved UIDs."""
    with tempfile.TemporaryDirectory() as tmp:
        for qtype in c.QTYPES:
            selected = [r for r in rows if r["qtype"] == qtype]
            with (Path(tmp) / f"{method}__{qtype}.jsonl").open("x", encoding="utf-8") as out:
                for r in selected:
                    value = r["judge_answer"] if r["official_correct"] is not None else ""
                    out.write(json.dumps({"judge_answer": value}) + "\n")
        result = _scan(tmp)
    for t in c.QTYPES:
        part = [r for r in rows if r["qtype"] == t]
        require(
            result[method, t]["correct"] == sum(r["official_correct"] is True for r in part)
            and result[method, t]["total"] == len(part),
            f"upstream counts differ for {t}",
        )
    return {t: result[method, t] for t in c.QTYPES}


def expected_provenance(method, stage, settings, input_sha, qa_sha):
    expected = formal.provenance(
        stage, settings, input_sha, qa_sha if stage == "judge" else None, method=method
    )
    if method in ORIGINAL_QA_SHA256 and qa_sha == ORIGINAL_QA_SHA256[method]:
        expected["formal_code_sha256"] = ORIGINAL_FORMAL_SHA256
    return expected


def verify_protocol(summary):
    hashes = summary["fingerprints"]
    require(hashes["config_sha256"] == formal.CONFIG_SHA256, "condition config fingerprint differs")
    for stage in STAGES:
        saved = summary["provenance"][stage]
        expected = expected_provenance(
            summary["method"], stage, saved["settings"], hashes["input_sha256"], hashes["qa_sha256"]
        )
        require(saved == expected, f"unverified {stage} condition provenance")


def condition_report(
    input_path, qa_path, judge_path, config_path, method, manifest_path=c.MANIFEST, data_dir=c.DATA
):
    require(method in METHODS, "unexpected formal method")
    uids = manifest_uids(manifest_path)
    sources, input_sha = runner.read_stable(Path(input_path), formal.load_retrieval)
    sources = runner.index_rows(sources)
    require(
        set(sources) == set(uids) and all(r["method"] == method for r in sources.values()),
        "retrieval input differs from the fixed evaluation condition",
    )
    config, config_sha = runner.read_stable(Path(config_path), local_model.load_config)
    require(config_sha == formal.CONFIG_SHA256, "configuration bytes differ from the frozen deployment")
    gold = formal.load_gold(list(sources.values()), Path(data_dir))
    errors, ledger = [], []
    q, qa_hash, qdup = scan(qa_path, sources, errors)
    j, judge_hash, jdup = scan(judge_path, sources, errors)
    info = {
        s: expected_provenance(method, s, local_model.settings_for(config, s), input_sha, qa_hash)
        for s in STAGES
    }
    response_ids = defaultdict(list)
    for uid in uids:
        source = sources[uid]
        row = {
            key: source[key]
            for key in (
                "uid",
                "domain",
                "qtype",
                "split",
                "method",
                "question",
                "asking_user_id",
                "retrieval_seconds",
            )
        }
        row.update(
            scope="evaluation",
            gold_answer=gold[uid],
            retrieved_count=len(source["retrieved"]),
            gold_sha256=c.digest_json(gold[uid]),
            agent_answer=None,
            judge_answer=None,
            qa=None,
            judge=None,
            qa_request_sha256=None,
            official_correct=None,
            judge_online_correct=None,
            judge_parse_status=None,
            integrity_issues=[],
        )
        parent = None
        for stage, idx, duplicates, path in (("qa", q, qdup, qa_path), ("judge", j, jdup, judge_path)):
            entry = idx.get(uid)
            issue = None
            if entry is None:
                issue = "duplicate_uid" if uid in duplicates else "missing_uid"
            else:
                line, record = entry
                try:
                    validate(record, stage, source, info[stage], parent, gold[uid])
                    audit = call_record(record, stage, line)
                except ERRORS as exc:
                    issue = "invalid_record"
                    errors.append(
                        {
                            "file": Path(path).name,
                            "line": line,
                            "uid": uid,
                            "issue": issue,
                            "detail": str(exc),
                        }
                    )
            if issue:
                row[stage + "_status"] = issue
                row["integrity_issues"].append(stage + ":" + issue)
                continue
            row[stage] = audit
            row[stage + "_status"] = audit["status"]
            if audit["response_id"]:
                response_ids[audit["response_id"]].append((uid, stage))
            if audit["status"] != "ok":
                row["integrity_issues"].append(stage + ":" + audit["status"])
            if stage == "qa":
                row["agent_answer"] = record["agent_answer"]
                row["qa_request_sha256"] = audit["request_sha256"]
                parent = record
            else:
                for key in ("judge_answer", "judge_parse_status", "judge_online_correct"):
                    row[key] = record[key]
                if audit["status"] not in OPEN | {"interrupted"}:
                    verdict = c.is_correct(row["judge_answer"])
                    independent = "".join(
                        ch.lower() for ch in row["judge_answer"] if ch in string.ascii_letters
                    )
                    require(verdict is (independent == "correct"), "independent ASCII score disagrees")
                    row["official_correct"] = verdict
        ledger.append(row)
    by_uid = {r["uid"]: r for r in ledger}
    for rid, refs in response_ids.items():
        if len(refs) > 1:
            errors.append({"issue": "duplicate_response_id", "response_id": rid, "locations": refs})
            for uid, stage in refs:
                by_uid[uid]["integrity_issues"].append(stage + ":duplicate_response_id")
                by_uid[uid]["official_correct"] = None
    unresolved = [r["uid"] for r in ledger if r["integrity_issues"]]
    complete = not unresolved and not errors
    summary = {
        "scope": "evaluation",
        "split": "evaluation",
        "method": method,
        "status": "complete" if complete else "incomplete",
        "fingerprints": {
            "input_sha256": input_sha,
            "qa_sha256": qa_hash,
            "judge_sha256": judge_hash,
            "config_sha256": config_sha,
            "manifest_sha256": MANIFEST_SHA,
        },
        "artifacts": {
            s: Path(p).name
            for s, p in (
                ("retrieval", input_path),
                ("qa", qa_path),
                ("judge", judge_path),
                ("config", config_path),
                ("manifest", manifest_path),
            )
        },
        "provenance": info,
        "integrity_errors": errors,
        "unresolved_uids": unresolved,
        "cost": {s: costs(ledger, s) for s in STAGES},
        "parse_status_counts": dict(Counter(r["judge_parse_status"] or "unavailable" for r in ledger)),
        "online_vs_summary": [
            r["uid"]
            for r in ledger
            if r["official_correct"] is not None and r["judge_online_correct"] != r["official_correct"]
        ],
        "upstream_cross_check": cross_check(ledger, method),
        **groups(ledger, lambda rs: stats(rs, complete)),
    }
    summary["cost_scope"] = (
        "Validated fresh stage records only. Client seconds include tokenization and completion. "
        "A tokenizer-only failure or overflow consumes a stage intent but no chat POST. "
        "Crash/interruption can leave delivery unknown. Missing/quarantined records can hide "
        "calls; no time, tokens or cost is imputed for them."
    )
    summary["retrieval_client_seconds"] = sum(r["retrieval_seconds"] for r in ledger)
    for stage in STAGES:
        summary[stage + "_status_counts"] = dict(Counter(r[stage + "_status"] for r in ledger))
    return summary, ledger


def read_condition(directory, manifest):
    directory = Path(directory)
    summary = c.parse_json((directory / "summary.json").read_bytes())
    ledger, digest = runner.read_stable(directory / "ledger.jsonl", c.read_jsonl)
    require(
        summary["scope"] == summary["split"] == "evaluation"
        and summary["method"] in METHODS
        and summary["fingerprints"]["manifest_sha256"] == MANIFEST_SHA
        and summary["ledger_sha256"] == digest,
        "invalid condition summary or ledger digest",
    )
    require([r["uid"] for r in ledger] == manifest, "condition ledger differs from manifest order/set")
    require(
        all(
            r["method"] == summary["method"]
            and r["uid"].split("/")[:2] == [r["domain"], r["qtype"]]
            and r["scope"] == r["split"] == "evaluation"
            for r in ledger
        ),
        "invalid condition ledger rows",
    )
    expected_complete = not summary["integrity_errors"] and not any(r["integrity_issues"] for r in ledger)
    require(
        summary["status"] == ("complete" if expected_complete else "incomplete"),
        "condition status differs from ledger",
    )
    for row in ledger:
        if row["official_correct"] is not None:
            require(
                c.is_correct(row["judge_answer"]) is row["official_correct"],
                "saved strict score differs from judge answer",
            )
    expected = groups(ledger, lambda rs: stats(rs, expected_complete))
    require(all(summary[k] == v for k, v in expected.items()), "condition summary margins differ from ledger")
    return summary, ledger


def paired_stats(rows, complete=True):
    cells = Counter(r["outcome"] for r in rows)
    counts = {
        k: cells[k] for k in ("both_correct", "baseline_only", "candidate_only", "both_wrong", "unscored")
    }
    left = sum(r["baseline_correct"] is True for r in rows)
    right = sum(r["candidate_correct"] is True for r in rows)
    return {
        "total": len(rows),
        **counts,
        "baseline_correct": left,
        "candidate_correct": right,
        "baseline_accuracy": left / len(rows) if complete and rows else None,
        "candidate_accuracy": right / len(rows) if complete and rows else None,
        "delta_correct": right - left,
        "delta_percentage_points": 100 * (right - left) / len(rows)
        if complete and rows and not counts["unscored"]
        else None,
    }


def compare_reports(baseline_dir, candidate_dir, manifest_path=c.MANIFEST):
    uids = manifest_uids(manifest_path)
    a, left = read_condition(baseline_dir, uids)
    b, right = read_condition(candidate_dir, uids)
    require(a["method"] == METHODS[0] and b["method"] in METHODS[1:],
            "expected original BM25 baseline and channel BM25 or Dense candidate")
    dense = b["method"] in formal.DENSE_METHODS
    exempt = {"retrieval_sha256", "source_qa_sha256"}
    if dense:
        # Check each wrapper and retrieval receipt against its own pins before allowing differences.
        verify_protocol(a)
        verify_protocol(b)
        exempt.update({"formal_code_sha256", "producer_receipt_sha256", "evidence_catalog_sha256",
                       "producer_input_sha256"})
    for s in STAGES:
        pa = {k: v for k, v in a["provenance"][s].items() if k not in exempt}
        pb = {k: v for k, v in b["provenance"][s].items() if k not in exempt}
        require(pa == pb, f"conditions use different frozen {s} configuration")
    ids = [
        {r[s]["response_id"] for r in records for s in STAGES if r[s] and r[s]["response_id"]}
        for records in (left, right)
    ]
    shared_ids = sorted(ids[0] & ids[1])
    rows = []
    outcomes = {
        (True, True): "both_correct",
        (True, False): "baseline_only",
        (False, True): "candidate_only",
        (False, False): "both_wrong",
    }
    for baseline, candidate in zip(left, right):
        require(
            all(
                baseline[k] == candidate[k]
                for k in ("uid", "domain", "qtype", "question", "asking_user_id", "gold_answer")
            ),
            "question, identity or gold differs across conditions",
        )
        before, after = baseline["official_correct"], candidate["official_correct"]
        x, y = baseline["qa_request_sha256"], candidate["qa_request_sha256"]
        both_attempted = all(
            row["qa"] and row["qa"]["chat_attempt"] == "attempted" for row in (baseline, candidate)
        )
        partition = ("identical" if x == y else "changed") if both_attempted else "unknown"
        rows.append(
            {
                "uid": baseline["uid"],
                "domain": baseline["domain"],
                "qtype": baseline["qtype"],
                "split": "evaluation",
                "baseline_correct": before,
                "candidate_correct": after,
                "outcome": outcomes.get((before, after), "unscored"),
                "qa_prompt": partition,
                "baseline_qa_request_sha256": x,
                "candidate_qa_request_sha256": y,
                "baseline_agent_answer": baseline["agent_answer"],
                "candidate_agent_answer": candidate["agent_answer"],
                "baseline_judge_answer": baseline["judge_answer"],
                "candidate_judge_answer": candidate["judge_answer"],
                "baseline_issues": baseline["integrity_issues"],
                "candidate_issues": candidate["integrity_issues"],
            }
        )
    complete = a["status"] == b["status"] == "complete" and not shared_ids
    summary = {
        "scope": "evaluation",
        "status": "complete" if complete else "incomplete",
        "baseline_method": a["method"],
        "candidate_method": b["method"],
        "conditions": {
            s: {"status": v["status"], "fingerprints": v["fingerprints"], "ledger_sha256": v["ledger_sha256"]}
            for s, v in (("baseline", a), ("candidate", b))
        },
        **groups(rows, lambda part: paired_stats(part, complete)),
        "by_actual_qa_request": {
            p: paired_stats([r for r in rows if r["qa_prompt"] == p], complete)
            for p in ("changed", "identical", "unknown")
        },
        "shared_response_ids_across_conditions": shared_ids,
    }
    if dense:
        for key, condition in (("baseline", a), ("candidate", b)):
            qa = condition["provenance"]["qa"]
            summary["conditions"][key]["retrieval_protocol"] = {
                field: qa[field] for field in ("formal_code_sha256", "producer_receipt_sha256",
                                                "evidence_catalog_sha256", "producer_input_sha256")
                if field in qa
            }
    return summary, rows


def comparison_text(summary):
    dense = summary["candidate_method"] in formal.DENSE_METHODS
    candidate = summary["candidate_method"] if dense else "channel BM25"
    label = "Dense" if dense else "Channel"
    lines = [
        "# Paired evaluation",
        "",
        f"Status **{summary['status']}**. Each question pairs original BM25 with {candidate} on its manifest UID.",
        "",
        f"| Group | Planned | Both correct | BM25 only | {label} only | Both wrong | Unscored |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    grouped = [("Overall", summary["overall"])]
    for key in ("by_domain", "by_qtype", "by_actual_qa_request"):
        grouped.extend(summary[key].items())
    for name, group in grouped:
        cells = [
            group[k]
            for k in ("total", "both_correct", "baseline_only", "candidate_only", "both_wrong", "unscored")
        ]
        lines.append(f"| {name} | " + " | ".join(map(str, cells)) + " |")
    lines.extend(
        [
            "",
            "Changed and identical compare the complete stored QA requests after validating both against "
            "their ordered passages and shared frozen settings. Unknown includes unverified or unsent requests.",
            "",
            "Each domain shares conversation histories across the development and evaluation questions. "
            "A terminal empty judge answer receives the official strict miss. Missing and quarantined rows "
            "stay in the planned denominator and appear under unscored. Consult both per-condition ledgers "
            "for technical status and recorded token usage.",
        ]
    )
    if dense:
        lines.extend(["", "The Dense supplement uses its own evidence receipt. The original and supplemental "
                      "runner fingerprints are checked separately and listed in comparison.json. Both stages "
                      "share the same model settings, prompts and inference code."])
    return "\n".join(lines) + "\n"


def write_output(output, name, summary, rows):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    filename = "ledger.jsonl" if name == "condition" else "paired.jsonl"
    with (out / filename).open("x", encoding="utf-8") as stream:
        for r in rows:
            stream.write(json.dumps(r, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    summary["ledger_sha256" if name == "condition" else "paired_sha256"] = c.sha256_file(out / filename)
    target = "summary.json" if name == "condition" else "comparison.json"
    if name == "compare":
        (out / "comparison.md").write_text(comparison_text(summary), encoding="utf-8")
    (out / target).write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("condition", help="validate and score one 337-UID run")
    one.add_argument("--method", choices=METHODS, required=True)
    for key in ("input", "qa", "judge", "config"):
        one.add_argument("--" + key, type=Path, required=True)
    one.add_argument("--data-dir", type=Path, default=c.DATA)
    pair = commands.add_parser("compare", help="compare original BM25 with channel BM25 or Dense")
    for key in ("baseline", "candidate"):
        pair.add_argument("--" + key, type=Path, required=True)
    for p in (one, pair):
        p.add_argument("--manifest", type=Path, default=c.MANIFEST)
        p.add_argument("--output-dir", type=Path, required=True, help="new, unused directory")
    args = parser.parse_args(argv)
    try:
        if args.command == "condition":
            summary, rows = condition_report(
                args.input, args.qa, args.judge, args.config, args.method, args.manifest, args.data_dir
            )
        else:
            summary, rows = compare_reports(args.baseline, args.candidate, args.manifest)
        write_output(args.output_dir, args.command, summary, rows)
    except (OSError, IndexError, KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"formal report failed: {exc}\n")
    print(f"{summary['status']} ({summary['overall']['total']} planned); {args.output_dir}")
    return 0 if summary["status"] == "complete" else 2


if __name__ == "__main__":
    sys.exit(main())
