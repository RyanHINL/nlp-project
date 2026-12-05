"""Run the frozen channel-aware BM25 method on a fixed manifest split."""

import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

from retrieval.bm25_retrieve import Retriever
from retrieval.data_tools import DOMAINS, ROOT, messages, questions, retrieval_input

TOP_K = 10
CANDIDATE_K = 50
CHANNEL_BOOST = 10


def name_patterns(names):
    return {
        name: re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)", re.IGNORECASE)
        for name in names
    }


class ChannelHints:
    def __init__(self, corpus):
        phase_channels = defaultdict(set)
        for message in corpus:
            phase = message.get("phase_name")
            if phase:
                phase_channels[phase].add(message["_channel"])
        self.phase_channels = phase_channels
        self.channels = name_patterns(sorted({m["_channel"] for m in corpus}))
        self.phases = name_patterns(sorted(phase_channels))

    def match(self, question):
        channels = [name for name, pattern in self.channels.items() if pattern.search(question)]
        if channels:
            return (channels[0], "explicit") if len(channels) == 1 else (None, None)

        phases = [name for name, pattern in self.phases.items() if pattern.search(question)]
        if len(phases) == 1:
            channels_for_phase = self.phase_channels[phases[0]]
            if len(channels_for_phase) == 1:
                return next(iter(channels_for_phase)), "phase"
        return None, None


def rerank(candidates, channel):
    def adjusted_rank(hit):
        rank = hit["rank"]
        return rank - CHANNEL_BOOST * (hit["channel"] == channel), rank

    ordered = sorted(candidates, key=adjusted_rank)[:TOP_K]
    return [dict(hit, rank=rank) for rank, hit in enumerate(ordered, 1)]


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--split", choices=("development", "evaluation"), default="development")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "configs/manifest.json").read_text(encoding="utf-8"))
    wanted = set(manifest[args.split])
    rows = []
    traces = []
    for domain in DOMAINS:
        corpus = messages(domain)
        retriever = Retriever(corpus)
        hints = ChannelHints(corpus)
        for question in questions(domain):
            if question["uid"] not in wanted:
                continue
            query = retrieval_input(question)
            start = time.perf_counter()
            channel, source = hints.match(query["question"])
            candidates = retriever.retrieve(query, CANDIDATE_K if channel else TOP_K)
            hits = rerank(candidates, channel) if channel else candidates
            rows.append({
                "uid": query["uid"],
                "domain": domain,
                "qtype": question["qtype"],
                "split": args.split,
                "method": "channel_bm25",
                "question": query["question"],
                "asking_user_id": question.get("asking_user_id"),
                "retrieved": hits,
                "retrieval_seconds": time.perf_counter() - start,
                "qa_status": "not_run",
            })
            if channel and args.split == "development":
                traces.append({
                    "uid": query["uid"],
                    "channel": channel,
                    "source": source,
                    "baseline_top10": [hit["msg_node"] for hit in candidates[:TOP_K]],
                    "reranked_top10": [hit["msg_node"] for hit in hits],
                })

    if len(rows) != len(wanted) or {row["uid"] for row in rows} != wanted:
        raise ValueError(f"Retrieval output does not cover the {args.split} manifest")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    write_jsonl(args.output_dir / f"channel_bm25_{args.split}.jsonl", rows)
    if args.split == "development":
        write_jsonl(args.output_dir / "channel_traces.jsonl", traces)


if __name__ == "__main__":
    main()
