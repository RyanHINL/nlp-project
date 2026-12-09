"""Offline, paired development audit of original BM25 and the fixed reply-aware supplement."""

import argparse
import json
from pathlib import Path
import re
import tempfile

from evaluation import channel_comparison as shared, contract as c, development_audit as audit
from evaluation import formal_report, report
from evaluation.channel_comparison import require


METHOD = "reply_aware_bm25"
RUN = Path("runs/reply-development-001")
OUTCOME = {(True, True): "both_correct", (True, False): "baseline_only",
           (False, True): "candidate_only", (False, False): "both_wrong"}


def evidence(before, after, conversation):
    """Check the direct-parent rule independently against the archived first three anchors."""
    base, new = ([h["msg_node"] for h in row["retrieved"]] for row in (before, after))
    uid = before["uid"]
    require(len(base) == len(set(base)) == len(new) == len(set(new)) == 10, f"{uid}: expected two top tens")
    parents = []
    for hit in before["retrieved"][:3]:
        header = hit["formatted_passage"].partition("\n")[0]
        match = re.search(r" / reply_to=([^ /\]]+)", header)
        if match and match[1] not in parents:
            parents.append(match[1])
    incoming = [p for p in parents if p not in base][:2]
    removable = [node for node in base[3:] if node not in parents]
    removed = removable[-len(incoming):] if incoming else []
    expected = base[:3] + incoming + [node for node in base[3:] if node not in removed]
    require(new == expected, f"{uid}: ranking differs from the fixed reply rule")
    for hit in after["retrieved"]:
        require(conversation.get(hit["msg_node"]) == hit["formatted_passage"],
                f"{uid}: evidence differs from the pinned domain conversation")
    hits = shared.rank_evidence(before, after)
    for hit in hits:
        hit["reply_rank"] = hit.pop("channel_rank")
    return hits, incoming, removed


def check_pilot(directory, summary, records):
    # Resolve every promoted response to the actual pilot file and require fresh calls elsewhere.
    selected = set(c.pilot_uids(c._development(c.MANIFEST)))
    sources = {uid: {k: r[k] for k in c.RETRIEVAL_FIELDS} for uid, r in records.items()}
    gold = {uid: r["gold_answer"] for uid, r in records.items()}
    hashes, qa, issues = {}, {}, []
    for stage in shared.STAGES:
        path = directory / f"pilot.{stage}.jsonl"
        entries, hashes[stage] = audit.scan(path, selected, issues)
        info = dict(summary["provenance"][stage])
        if stage == "judge":
            info["source_qa_sha256"] = hashes["qa"]
        pilot = audit.validate_rows(stage, "pilot", path, entries, sources, info, gold, qa, issues)
        require(not issues and pilot.keys() == selected, f"{path}: invalid fixed pilot {issues[:1]}")
        for uid, record in records.items():
            audit.compare_cache(uid, stage, record[stage], pilot, hashes[stage])
        require(all("reused_from_sha256" not in row[stage] for _, row in pilot.values()),
                f"{path}: pilot itself contains cached calls")
        if stage == "qa":
            qa = pilot
    return selected, hashes


def paired_case(before, after, conversation):
    uid = before["uid"]
    require(all(before[k] == after[k] for k in
                ("uid", "domain", "qtype", "split", "question", "asking_user_id", "gold_answer")),
            f"{uid}: question, asker or reference differs")
    hits, added, dropped = evidence(before, after, conversation)
    same = before["qa"]["request"] == after["qa"]["request"]
    require(same == (not added), f"{uid}: ranks and actual QA request disagree")
    left, right = (c.is_correct(r["judge_answer"]) for r in (before, after))
    pair = {k: before[k] for k in ("uid", "domain", "qtype", "split", "question", "asking_user_id", "gold_answer")}
    pair.update(qa_prompt="unchanged" if same else "changed", added=added, dropped=dropped, evidence=hits,
                baseline_correct=left, candidate_correct=right, outcome=OUTCOME[left, right])
    for name, r in (("bm25", before), (METHOD, after)):
        pair[name] = {k: r[k] for k in ("method", "agent_answer", "judge_answer", "judge_parse_status",
                                         "judge_online_correct")}
        for stage in shared.STAGES:
            pair[name][stage] = shared.stage_view(r, stage)
    return pair


def statistics(rows):
    return dict(formal_report.paired_stats(rows),
                gain_uids=[r["uid"] for r in rows if r["outcome"] == "candidate_only"],
                loss_uids=[r["uid"] for r in rows if r["outcome"] == "baseline_only"])


def cost(rows):
    stages = {stage: audit.cost(rows, stage) for stage in shared.STAGES}
    return dict(stages, combined=audit.totals(stages), retrieval_seconds=sum(r["retrieval_seconds"] for r in rows))


def load_complete(path, directory, method, data_dir):
    try:
        return shared.load_run(path, directory, method, data_dir)
    except ValueError:
        # Expose unresolved UIDs on a failed completeness gate, without publishing partial paired scores.
        summary, _, _ = report.summarize(path, directory / "dev.judge.jsonl", "development", c.MANIFEST, data_dir)
        if summary["status"] == "incomplete":
            issues = {k: summary[k] for k in ("unresolved_uids", "integrity_errors", "qa_status_counts",
                                               "judge_status_counts")}
            raise ValueError(f"{method} incomplete: {json.dumps(issues)}") from None
        raise


def compare(args):
    bm, _, original, baseline_ids = load_complete(args.bm25_input, args.bm25_run, shared.BM25_METHOD, args.data_dir)
    reply, _, candidate, reply_ids = load_complete(args.reply_input, args.reply_run, METHOD, args.data_dir)
    require(bm["input_sha256"] == shared.BM_INPUT_SHA and original.keys() == candidate.keys(),
            "original BM25 input or development UIDs differ")
    require(not baseline_ids & reply_ids, "response IDs overlap across methods")
    for stage in shared.STAGES:
        require(bm["provenance"][stage]["settings"] == reply["provenance"][stage]["settings"],
                f"{stage} settings differ from the original Mac run")
    pilot, hashes = check_pilot(args.reply_run, reply, candidate)
    conversations = {d: report._conversation_passages(d, args.data_dir) for d in c.DOMAINS}
    rows = [paired_case(original[uid], candidate[uid], conversations[original[uid]["domain"]])
            for uid in c._development(c.MANIFEST)]
    grouped = formal_report.groups(rows, statistics)
    overall = grouped["overall"]
    require((overall["baseline_correct"], overall["candidate_correct"]) ==
            (bm["overall"]["correct"], reply["overall"]["correct"]), "paired margins differ from official totals")
    summary = dict(status="complete", split="development", baseline_method=shared.BM25_METHOD,
                   candidate_method=METHOD, **grouped,
                   by_actual_qa_request={s: statistics([r for r in rows if r["qa_prompt"] == s])
                                         for s in ("changed", "unchanged")},
                   gain_uids=overall["gain_uids"], loss_uids=overall["loss_uids"], pilot_sha256=hashes,
                   pilot_count=len(pilot), new_count=len(candidate) - len(pilot),
                   cost={"bm25": cost(original.values()), METHOD: cost(candidate.values()),
                         "reply_pilot": cost([r for u, r in candidate.items() if u in pilot]),
                         "reply_additional": cost([r for u, r in candidate.items() if u not in pilot])},
                   cost_scope="Reply total includes pilot once. Client time includes tokenization and completion.",
                   anomalies={}, provenance={})
    for name, result, records in (("bm25", bm, original), (METHOD, reply, candidate)):
        summary["provenance"][name] = dict(result["provenance"], judge_sha256=result["judge_sha256"])
        summary["anomalies"][name] = dict(online_vs_summary=result["online_vs_summary"],
                                          judge_parse_status=result["parse_status_counts"],
                                          **{s: audit.format_diagnostics(records.values(), s) for s in shared.STAGES})
    return rows, summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bm25-input", type=Path, default=Path("runs/bm25_development.jsonl"))
    p.add_argument("--bm25-run", type=Path, default=Path("runs/bm25-real-pilot-001"))
    p.add_argument("--reply-input", type=Path, default=RUN / "input/reply_bm25_development.jsonl")
    p.add_argument("--reply-run", type=Path, default=RUN)
    p.add_argument("--data-dir", type=Path, default=c.DATA)
    p.add_argument("--output-dir", type=Path, default=Path("results/reply-development-001/paired"))
    args = p.parse_args(argv)
    try:
        destination = args.output_dir
        require(not destination.exists(), f"{destination}: choose a new output directory")
        rows, summary = compare(args)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            shared.write_pair(Path(tmp), rows, summary)
            (Path(tmp)/"paired-summary.json").rename(Path(tmp)/"summary.json")
            Path(tmp).rename(destination)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        p.exit(2, f"incomplete development comparison: {exc}\n")
    print(json.dumps(summary["overall"]))


if __name__ == "__main__":
    main()
