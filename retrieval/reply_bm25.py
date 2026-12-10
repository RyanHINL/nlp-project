"""Add up to two direct reply parents to the development BM25 top ten."""

import argparse
import tempfile
import time
from pathlib import Path

from evaluation import contract
from retrieval.bm25_retrieve import Retriever, tokenize
from retrieval.channel_bm25 import write_jsonl
from retrieval.data_tools import DATA, DOMAINS, ROOT, UP, messages, retrieval_input

METHOD = "reply_aware_bm25"
ANCHORS = 3
MAX_ADDITIONS = 2
MANIFEST_SHA256 = "8bbae5e00e98e6f8972e8ac6b1a1c23d03d9219ca72e0f62c459208e4daf1d72"
DATA_SOURCES_SHA256 = "c9a38a9e4fe3d5b49aeedbde4fbed75c86e1f571b19bfe4be7da1f9bbd2578c4"


class ReplyBM25:
    """One domain per index. Message IDs can repeat across domains."""

    def __init__(self, domain, corpus):
        self.domain = domain
        self.corpus = corpus
        self.positions = {m["msg_node"]: i for i, m in enumerate(corpus)}
        if len(self.positions) != len(corpus):
            raise ValueError(f"{domain}: duplicate message ID")
        self.bm25 = Retriever(corpus)

    def parent_hits(self, query, nodes):
        # Match Retriever.retrieve's asker-prefixed query, including repeated terms.
        tokens = tokenize(" ".join(filter(None, (query["asking_user_id"], query["question"]))))
        indices = [self.positions[node] for node in nodes]
        scores = self.bm25.index.get_batch_scores(tokens, indices)
        hits = []
        for index, score in zip(indices, scores, strict=True):
            message = self.corpus[index]
            hits.append(
                dict(
                    msg_node=message["msg_node"],
                    channel=message["_channel"],
                    speaker=message["author"],
                    score=float(score),
                    formatted_passage=UP["format_retrieved_message"](message),
                )
            )
        return hits

    def retrieve(self, row):
        uid = row["uid"]
        if (
            row["domain"] != self.domain
            or row["split"] != "development"
            or row["method"] != "official_bm25_retrieval"
        ):
            raise ValueError(f"{uid}: expected the matching domain's development BM25 baseline")

        start = time.perf_counter()
        query = retrieval_input(row)
        original = row["retrieved"]
        if len(original) != contract.TOP_K or self.bm25.retrieve(query, contract.TOP_K) != original:
            raise ValueError(f"{uid}: baseline top ten differ from official BM25 replay")
        before = [hit["msg_node"] for hit in original]
        links = []
        parents = []
        for anchor in before[:ANCHORS]:
            parent = self.corpus[self.positions[anchor]].get("reply_to") or None
            links.append({"anchor": anchor, "parent": parent})
            if parent is not None:
                if parent not in self.positions:
                    raise ValueError(f"{uid}: missing direct parent {parent} for {anchor}")
                if parent not in parents:
                    parents.append(parent)

        # Protect every existing parent, even if the first two anchors filled the insertion budget.
        entered = [node for node in parents if node not in before][:MAX_ADDITIONS]
        removable = [node for node in before[ANCHORS:] if node not in parents]
        exited = removable[-len(entered) :] if entered else []
        hits = original
        if entered:
            tail = [hit for hit in original[ANCHORS:] if hit["msg_node"] not in exited]
            ordered = original[:ANCHORS] + self.parent_hits(query, entered) + tail
            hits = [dict(hit, rank=i) for i, hit in enumerate(ordered, 1)]

        result = dict(row, method=METHOD, retrieved=hits, retrieval_seconds=time.perf_counter() - start)
        trace = dict(
            uid=uid,
            domain=self.domain,
            baseline_top10=before,
            reranked_top10=[hit["msg_node"] for hit in hits],
            anchor_parents=links,
            entered=entered,
            exited=exited,
        )
        return result, trace


def run(source, output_dir):
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(output_dir)
    sources = ROOT / "configs/data_sources.json"
    if (
        contract.sha256_file(contract.MANIFEST) != MANIFEST_SHA256
        or contract.sha256_file(sources) != DATA_SOURCES_SHA256
    ):
        raise ValueError("Expected the frozen split and source manifest")
    baseline = contract.load_retrieval(source, scope="development")
    hashes = contract.parse_json(sources.read_bytes())["files"]
    results, traces = [], []
    for domain in DOMAINS:
        filename = f"data/final/{domain}/synthetic_domain_channels_rolevariants_{domain}.json"
        if contract.sha256_file(DATA / filename) != hashes[filename]:
            raise ValueError(f"{domain}: conversation checksum mismatch")
        retriever = ReplyBM25(domain, messages(domain))
        for row in baseline:
            if row["domain"] == domain:
                result, trace = retriever.retrieve(row)
                results.append(result)
                traces.append(trace)

    # Publish the paired files together only after all source and replay checks have passed.
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir.parent) as tmp:
        ready = Path(tmp) / "ready"
        ready.mkdir()
        write_jsonl(ready / "reply_bm25_development.jsonl", results)
        write_jsonl(ready / "trace.jsonl", traces)
        if output_dir.exists() or output_dir.is_symlink():
            raise FileExistsError(output_dir)
        ready.rename(output_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="complete original BM25 development JSONL")
    parser.add_argument("--output-dir", type=Path, required=True, help="new directory")
    args = parser.parse_args()
    run(args.input, args.output_dir)


if __name__ == "__main__":
    main()
