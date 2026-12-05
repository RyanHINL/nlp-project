"""Offline, UID-paired comparison of the released channel BM25 and original Mac BM25."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import tempfile

from evaluation import contract as c, report, runner
from vendor.GroupMemBench.task_synthesis.summarize_typed_eval import _scan


BM25_METHOD = "official_bm25_retrieval"
CHANNEL_METHOD = "channel_bm25"
RELEASE = "c0596100bfba43941049f9ff98770d07c9738873"
RECEIPT_SHA = "9aa9af60cdca232e88bc9e76fa3351be1d4613df38636476668f73fed73164c5"
BM_INPUT_SHA = "897c312cf623125d4ea2ca9ae4d0bc8b3f55734136c7c3c64711cd2cb11da444"
BM_JUDGE_SHA = "d7477ab914a7128cd6595e5692a1171fd2ba51d4402618d569792556f25e8bdb"
TEMPLATE_SHA = "cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f"
TOKENIZER_SHA = {
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
}
STAGES = ("qa", "judge")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ranks_change(before, after):
    if before == after:
        return "unchanged"
    return "reorder_only" if set(before) == set(after) else "membership_changed"


def rendered(tokenizer, messages):
    # Use the same add_generation_prompt setting as the frozen CPU preflight.
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False)
    return text.encode("utf-8"), ids


def rank_evidence(before, after):
    """Domain-qualified references for both real lists, in baseline order followed by new hits."""
    found = {}
    for condition, row in (("bm25", before), ("channel", after)):
        for hit in row["retrieved"]:
            key = hit["msg_node"]
            header, _, body = hit["formatted_passage"].partition("\n")
            evidence = dict(domain=row["domain"], msg_node=key, channel=hit["channel"], speaker=hit["speaker"],
                            excerpt=(body or header)[:200],
                            passage_sha256=hashlib.sha256(hit["formatted_passage"].encode()).hexdigest())
            if key not in found:
                found[key] = dict(evidence, bm25_rank=None, channel_rank=None)
            require(all(found[key][k] == v for k, v in evidence.items()), f"{row['uid']}: shared passage changed")
            found[key][condition + "_rank"] = hit["rank"]
    return list(found.values())


def input_rows(args, tokenizer):
    receipt_path = args.channel_input_dir / "receipt.json"
    require(c.sha256_file(receipt_path) == RECEIPT_SHA, "channel release receipt SHA256 mismatch")
    receipt = c.parse_json(receipt_path.read_text(encoding="utf-8"))
    channel_path = args.channel_input_dir / "channel_bm25_development.jsonl"
    trace_path = args.channel_input_dir / "channel_traces.jsonl"
    checks = [(args.bm25_input, BM_INPUT_SHA)]
    for path in (channel_path, trace_path):
        checks.append((path, receipt["files_sha256"]["artifacts/channel-development/" + path.name]))
    for name in ("manifest.json", "data_sources.json"):
        checks.append((c.ROOT / "configs" / name, receipt["files_sha256"]["configs/" + name]))
    for path, expected in checks:
        require(c.sha256_file(path) == expected, f"{path}: release fingerprint mismatch")

    baseline = runner.index_rows(c.load_retrieval(args.bm25_input))
    channel = runner.index_rows(c.load_retrieval(channel_path))
    trace = runner.index_rows(c.read_jsonl(trace_path))
    require(baseline.keys() == channel.keys() and trace.keys() <= baseline.keys(), "different development UIDs")
    rows = {}
    for uid, before in baseline.items():
        after = channel[uid]
        require(all(before[k] == after[k] for k in ("question", "asking_user_id", "split", "domain", "qtype")),
                f"{uid}: question identity differs")
        require(before["method"] == BM25_METHOD and after["method"] == CHANNEL_METHOD, f"{uid}: unexpected method")
        a, b = ([h["msg_node"] for h in row["retrieved"]] for row in (before, after))
        require(len(a) == len(set(a)) == len(b) == len(set(b)) == 10, f"{uid}: expected ten unique messages")
        kind = ranks_change(a, b)
        entry = trace.get(uid)
        if entry is not None:
            require(entry["source"] in ("explicit", "phase") and isinstance(entry["channel"], str)
                    and entry["channel"] and a == entry["baseline_top10"] and b == entry["reranked_top10"],
                    f"{uid}: published trace differs from these actual rankings")
        else:
            require(kind == "unchanged", f"{uid}: unattributed top-ten change")
        messages_a, messages_b = (c.qa_messages(row) for row in (before, after))
        text_a, ids_a = rendered(tokenizer, messages_a)
        text_b, ids_b = rendered(tokenizer, messages_b)
        same = kind == "unchanged"
        require((messages_a == messages_b) == (text_a == text_b) == (ids_a == ids_b) == same,
                f"{uid}: rankings and rendered QA context disagree")
        row = dict(uid=uid, domain=before["domain"], qtype=before["qtype"], question=before["question"],
                   asking_user_id=before["asking_user_id"], route_source=entry["source"] if entry else "untriggered",
                   channel=entry["channel"] if entry else None, change_kind=kind, identical_qa_input=same,
                   evidence=rank_evidence(before, after))
        for name, msg, raw, token_ids in (("bm25", messages_a, text_a, ids_a), ("channel", messages_b, text_b, ids_b)):
            row[name + "_input"] = dict(messages_sha256=c.digest_json(msg),
                                        rendered_utf8_sha256=hashlib.sha256(raw).hexdigest(),
                                        token_ids_sha256=c.digest_json(token_ids), prompt_tokens=len(token_ids))
        rows[uid] = row

    counts = Counter(r["route_source"] for r in rows.values())
    changes = Counter(r["change_kind"] for r in rows.values())
    triggered_abstentions = sum(r["route_source"] != "untriggered" and r["qtype"] == "abstention" for r in rows.values())
    require(counts == {"untriggered": 56, "phase": 30, "explicit": 4}
            and changes == {"unchanged": 79, "reorder_only": 2, "membership_changed": 9}
            and triggered_abstentions == 5, "observed strata differ from the release")
    inputs = dict(planned=len(rows), split="development", release=RELEASE, published_receipt_sha256=RECEIPT_SHA,
                  trace_sha256=c.sha256_file(trace_path), bm25_input_sha256=BM_INPUT_SHA,
                  channel_input_sha256=c.sha256_file(channel_path), manifest_sha256=c.sha256_file(c.MANIFEST),
                  data_sources_sha256=c.sha256_file(c.ROOT / "configs/data_sources.json"), chat_template_sha256=TEMPLATE_SHA,
                  tokenizer_files_sha256=TOKENIZER_SHA, route_source=dict(counts), change_kind=dict(changes), triggered_abstentions=triggered_abstentions,
                  identical_rendered_qa_inputs=sum(r["identical_qa_input"] for r in rows.values()))
    return rows, inputs, channel_path


def load_run(input_path, run_dir, method, data_dir):
    judge_path, qa_path = (run_dir / name for name in ("dev.judge.jsonl", "dev.qa.jsonl"))
    summary, cases, _ = report.summarize(input_path, judge_path, "development", c.MANIFEST, data_dir)
    require(summary["status"] == "complete" and summary["overall"]["total"] == 90
            and summary["method"] == method, f"{method}: incomplete or wrong condition")
    if method == BM25_METHOD:
        require(summary["judge_sha256"] == BM_JUDGE_SHA, "not the original Mac BM25 judge artifact")
    qa_rows, qa_hash = runner.read_stable(qa_path, lambda path: runner.index_rows(c.read_jsonl(path)))
    judges, judge_hash = runner.read_stable(judge_path, lambda path: runner.index_rows(c.read_jsonl(path)))
    require(judge_hash == summary["judge_sha256"] and qa_hash == summary["provenance"]["judge"]["source_qa_sha256"]
            and qa_rows.keys() == judges.keys(), f"{method}: source QA/judge artifact mismatch")
    for stage in STAGES:
        saved = summary["provenance"][stage]
        expected = runner.provenance(stage, saved["settings"], summary["input_sha256"], c.MANIFEST, qa_hash)
        require(expected == saved and saved["settings"]["chat_template_sha256"] == TEMPLATE_SHA,
                f"{method}: frozen {stage} code, template or inputs differ")
    ids = set()
    for uid, row in judges.items():
        qa = qa_rows[uid]
        require(all(row[key] == value for key, value in qa.items()), f"{method}/{uid}: parent QA record mismatch")
        for stage in STAGES:
            audit = row[stage]
            response = audit["response"]
            choice, = response["choices"]
            require(response["model"] == audit["provenance"]["settings"]["model"] and choice["finish_reason"] == "stop"
                    and audit["usage"] == response["usage"] and audit["prompt_tokens"] == audit["usage"]["prompt_tokens"],
                    f"{method}/{uid}: {stage} served model, termination or usage differs")
            response_id = response["id"]
            require(isinstance(response_id, str) and response_id and response_id not in ids,
                    f"{method}/{uid}: missing or reused response ID")
            ids.add(response_id)
    return summary, runner.index_rows(cases), judges, ids


def stage_view(row, stage):
    a = row[stage]
    choice, = a["response"]["choices"]
    return dict(status=row[stage + "_status"], request_sha256=c.digest_json(a["request"]),
                audit_sha256=a["audit_sha256"], cache_key=a["cache_key"], response_id=a["response"]["id"],
                content_sha256=hashlib.sha256(a["raw_output"].encode()).hexdigest(), finish_reason=choice["finish_reason"],
                prompt_tokens=a["usage"]["prompt_tokens"], completion_tokens=a["usage"]["completion_tokens"],
                pilot_reuse=a.get("reused_from_sha256"))


def attach_outcomes(rows, baseline, channel):
    for uid, row in rows.items():
        before, after = baseline[2][uid], channel[2][uid]
        require(before["gold_answer"] == after["gold_answer"], f"{uid}: references differ")
        row["gold_answer"] = before["gold_answer"]
        for key, record, case, input_key in (("bm25", before, baseline[1][uid], "bm25_input"),
                                              ("channel_bm25", after, channel[1][uid], "channel_input")):
            row[key] = dict(agent_answer=record["agent_answer"], judge_answer=record["judge_answer"],
                            case_sha256=case["case_sha256"], qa=stage_view(record, "qa"),
                            judge=stage_view(record, "judge"))
            require(row[key]["qa"]["prompt_tokens"] == row[input_key]["prompt_tokens"], f"{uid}: rendered length drift")
        row["bm25_correct"] = baseline[1][uid]["official_correct"]
        row["channel_correct"] = channel[1][uid]["official_correct"]
        same = {}
        for stage, final_key in (("qa", "agent_answer"), ("judge", "judge_answer")):
            a, b = before[stage], after[stage]
            same[stage + "_request"] = a["request"] == b["request"]
            same[stage + "_content"] = a["raw_output"] == b["raw_output"]
            same[stage + "_final"] = before[final_key] == after[final_key]
            same[stage + "_finish_reason"] = row["bm25"][stage]["finish_reason"] == row["channel_bm25"][stage]["finish_reason"]
        same["official_correct"] = row["bm25_correct"] == row["channel_correct"]
        require(same["qa_request"] == row["identical_qa_input"] and same["judge_request"] == same["qa_final"],
                f"{uid}: saved stage request disagrees with the respective model input")
        row["equal"] = same
        row["human_status"] = "pending"


def paired_stats(rows):
    counts = Counter((r["bm25_correct"], r["channel_correct"]) for r in rows)
    cells = {"both_correct": counts[True, True], "bm25_only": counts[True, False],
             "channel_only": counts[False, True], "both_wrong": counts[False, False]}
    n = len(rows)
    b = cells["both_correct"] + cells["bm25_only"]
    ch = cells["both_correct"] + cells["channel_only"]
    return dict(total=n, **cells, cell_rates={k: v/n for k, v in cells.items()},
                bm25_correct=b, channel_correct=ch, bm25_accuracy=b/n, channel_accuracy=ch/n,
                delta_percentage_points=100*(ch-b)/n,
                equality_counts={k: sum(r["equal"][k] for r in rows) for k in rows[0]["equal"]})


def grouped(rows):
    domains, types, strata = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        domains[r["domain"]].append(r)
        types[r["qtype"]].append(r)
        kind, route = r["change_kind"], r["route_source"]
        labels = [kind, route]
        if kind != "unchanged":
            labels.append("changed")
        if route != "untriggered":
            labels.extend(("triggered", "triggered_" + kind))
            if r["qtype"] == "abstention":
                labels.append("triggered_abstention")
        for label in labels:
            strata[label].append(r)
    groups = {"overall": paired_stats(rows)}
    for key, table in (("by_domain", domains), ("by_qtype", types), ("by_stratum", strata)):
        groups[key] = {name: paired_stats(part) for name, part in table.items()}
    return groups


def upstream_check(rows, groups):
    names = {"bm25": BM25_METHOD, "channel_bm25": CHANNEL_METHOD}
    with tempfile.TemporaryDirectory() as tmp:
        for condition, method in names.items():
            for qtype in c.QTYPES:
                with (Path(tmp) / f"{method}__{qtype}.jsonl").open("x", encoding="utf-8") as out:
                    for row in rows:
                        if row["qtype"] == qtype:
                            out.write(json.dumps({"judge_answer": row[condition]["judge_answer"]}) + "\n")
        official = _scan(tmp)
    for condition, method in names.items():
        key = "bm25_correct" if condition == "bm25" else "channel_correct"
        for qtype in c.QTYPES:
            cell = groups["by_qtype"][qtype]
            require(official[method, qtype] == dict(correct=cell[key], total=cell["total"], missing_judge=0),
                    f"upstream margin differs: {method}/{qtype}")
    return {"methods": list(names.values()), "qtypes_checked": list(c.QTYPES),
            "script_sha256": c.sha256_file(c.VENDOR / "task_synthesis/summarize_typed_eval.py")}


def write_pair(output, rows, summary):
    """Publish complete files without replacing pre-existing results."""
    names = ("paired.jsonl", "paired-summary.json")
    require(output.is_dir(), "create the official report directory first")
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        root = Path(tmp)
        with (root / names[0]).open("x", encoding="utf-8") as dst:
            for row in rows:
                dst.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        summary["paired_sha256"] = c.sha256_file(root / names[0])
        (root / names[1]).write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        # Re-running after interruption can complete an identical pair. Never replace previous output.
        for name in names:
            dest = output / name
            require(not dest.exists() or c.sha256_file(dest) == c.sha256_file(root / name),
                    f"{dest}: existing output differs")
        for name in names:
            try:
                os.link(root / name, output / name)
            except FileExistsError:
                require(c.sha256_file(output / name) == c.sha256_file(root / name),
                        f"{name}: concurrent output differs")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs-only", action="store_true", help="Verify/print strata on CPU before generation")
    p.add_argument("--bm25-input", type=Path, default=Path("runs/bm25_development.jsonl"))
    p.add_argument("--channel-input-dir", type=Path, default=Path("runs/channel-bm25-input-c059610"))
    p.add_argument("--bm25-run", type=Path, default=Path("runs/bm25-real-pilot-001"))
    p.add_argument("--channel-run", type=Path, default=Path("runs/channel-bm25-development-001"))
    p.add_argument("--tokenizer-dir", type=Path, default=Path("cache/qwen2.5-7b-a09a354"))
    p.add_argument("--data-dir", type=Path, default=c.DATA)
    p.add_argument("--output-dir", type=Path, default=Path("results/channel-bm25-development-001"))
    args = p.parse_args()
    for filename, digest in TOKENIZER_SHA.items():
        require(c.sha256_file(args.tokenizer_dir / filename) == digest, f"{filename}: frozen tokenizer differs")
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer_dir.resolve()), local_files_only=True, trust_remote_code=False)
    require(hashlib.sha256(tokenizer.get_chat_template().encode()).hexdigest() == TEMPLATE_SHA,
            "local tokenizer chat template differs from frozen deployment")
    rows, inputs, channel_path = input_rows(args, tokenizer)
    if args.inputs_only:
        print(json.dumps(inputs, indent=2))
        return
    bm = load_run(args.bm25_input, args.bm25_run, BM25_METHOD, args.data_dir)
    ch = load_run(channel_path, args.channel_run, CHANNEL_METHOD, args.data_dir)
    require(not bm[3] & ch[3], "cross-condition model response IDs were reused")
    for stage in STAGES:
        require(bm[0]["provenance"][stage]["settings"] == ch[0]["provenance"][stage]["settings"],
                f"stage settings differ: {stage}")
    attach_outcomes(rows, bm, ch)
    all_rows = list(rows.values())
    groups = grouped(all_rows)
    for condition, key in ((bm, "bm25_correct"), (ch, "channel_correct")):
        require(condition[0]["overall"]["correct"] == groups["overall"][key], "standalone score differs")
    controls = [r for r in all_rows if r["identical_qa_input"]]
    drift = {field: [r["uid"] for r in controls if not r["equal"][field]] for field in controls[0]["equal"]}
    summary = dict(
        inputs=inputs, groups=groups, upstream=upstream_check(all_rows, groups), provenance={},
        control_uids_with_score_drift=drift["official_correct"], control_drift_uids=drift,
        definitions={
            "paired_cells": "Counts and fractions use every paired UID in that group as denominator.",
            "by_stratum": "These subsets overlap. Explicit and phase are disjoint trigger sources. "
                          "Changed contains membership_changed plus reorder_only. Unchanged contains both "
                          "untriggered and triggered_unchanged controls.",
            "controls": "The original and channel QA messages, rendered UTF-8 and token IDs agree exactly. "
                        "Content compares full completion text; final compares official extractions. "
                        "A score difference in these controls is not evidence of a retrieval effect.",
        },
    )
    for label, result, directory in (("bm25", bm, args.bm25_run), ("channel_bm25", ch, args.channel_run)):
        stages = {}
        for stage in STAGES:
            audits = [r[stage] for r in result[2].values()]
            stages[stage] = dict(records=len(audits), status_counts=dict(Counter(a["status"] for a in audits)),
                                 reused_from_pilot=sum("reused_from_sha256" in a for a in audits),
                                 unique_response_ids=len({a["response"]["id"] for a in audits}))
        summary["provenance"][label] = dict(
            method=result[0]["method"], stages=result[0]["provenance"], requests=stages,
            qa_sha256=c.sha256_file(directory / "dev.qa.jsonl"), judge_sha256=result[0]["judge_sha256"],
            distinct_response_ids=len(result[3]),
        )
    write_pair(args.output_dir, all_rows, summary)
    print(json.dumps(groups["overall"]))


if __name__ == "__main__":
    main()
