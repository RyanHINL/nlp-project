"""Check the two formal retrieval files and emit a reproducibility receipt."""

import argparse
import json
from collections import Counter
from pathlib import Path

from evaluation.contract import PASSAGE_FIELDS, RETRIEVAL_FIELDS, digest_json, read_jsonl, sha256_file
from retrieval.channel_bm25 import TOP_K
from retrieval.data_tools import DOMAINS, ROOT, questions

IDENTITY_FIELDS = ("domain", "qtype", "question", "asking_user_id")
PASSAGE_TEXT_FIELDS = ("msg_node", "channel", "speaker", "formatted_passage")


def check_file(path, method, expected):
    ordered_evidence = {}
    for row in read_jsonl(path):
        uid = row["uid"]
        if uid in ordered_evidence or uid not in expected:
            raise ValueError(f"{path}: duplicate or unexpected UID {uid}")
        source = expected[uid]
        if (
            set(row) != set(RETRIEVAL_FIELDS)
            or row["method"] != method
            or row["split"] != "evaluation"
            or row["qa_status"] != "not_run"
            or any(row[key] != source[key] for key in IDENTITY_FIELDS)
            or type(row["retrieval_seconds"]) not in (int, float)
            or row["retrieval_seconds"] < 0
        ):
            raise ValueError(f"{path}: invalid retrieval row {uid}")
        hits = row["retrieved"]
        if not isinstance(hits, list) or len(hits) != TOP_K:
            raise ValueError(f"{path}: expected {TOP_K} passages for {uid}")
        seen = set()
        for rank, hit in enumerate(hits, 1):
            if (
                set(hit) != set(PASSAGE_FIELDS)
                or type(hit["rank"]) is not int
                or hit["rank"] != rank
                or type(hit["score"]) not in (int, float)
                or any(not isinstance(hit[key], str) or not hit[key].strip() for key in PASSAGE_TEXT_FIELDS)
                or hit["msg_node"] in seen
            ):
                raise ValueError(f"{path}: invalid passage for {uid} at rank {rank}")
            seen.add(hit["msg_node"])
        ordered_evidence[uid] = [
            {key: hit[key] for key in PASSAGE_FIELDS if key != "score"} for hit in hits
        ]

    if ordered_evidence.keys() != expected.keys():
        raise ValueError(f"{path}: missing evaluation UIDs")
    return {
        "method": method,
        "rows": len(ordered_evidence),
        "sha256": sha256_file(path),
        "ordered_evidence_sha256": digest_json(ordered_evidence),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bm25", type=Path, required=True)
    parser.add_argument("--channel", type=Path, required=True)
    args = parser.parse_args()
    manifest_path = ROOT / "configs/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    wanted = set(manifest["evaluation"])
    expected = {
        question["uid"]: {key: question.get(key) for key in IDENTITY_FIELDS}
        for domain in DOMAINS for question in questions(domain)
        if question["uid"] in wanted
    }
    if (
        len(wanted) != len(manifest["evaluation"])
        or wanted != expected.keys()
        or wanted.intersection(manifest["development"])
    ):
        raise ValueError("Evaluation manifest has duplicate, unknown or overlapping UIDs")
    receipt = {
        "split": "evaluation",
        "manifest_sha256": sha256_file(manifest_path),
        "data_sources_sha256": sha256_file(ROOT / "configs/data_sources.json"),
        "questions_per_domain": dict(sorted(Counter(source["domain"] for source in expected.values()).items())),
        "top_k": TOP_K,
        "inputs": [
            check_file(args.bm25, "official_bm25_retrieval", expected),
            check_file(args.channel, "channel_bm25", expected),
        ],
        "qa_status": "not_run",
    }
    print(json.dumps(receipt, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
