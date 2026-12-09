"""All queries and messages here are synthetic. No data downloads or models."""

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation import contract
from retrieval import reply_bm25 as reply
from retrieval.data_tools import UP, retrieval_input


def fixture(links, domain="Finance"):
    corpus = []
    for n in range(1, 31):
        content = "alpha ReaderA alpha ReaderA" if n <= 10 else "four unrelated filler words"
        if n == 11:
            content = "ReaderA mentioned this once"
        corpus.append(
            dict(
                msg_node=f"M{n}",
                author="Writer",
                _channel=domain,
                content=content,
                reply_to=links.get(n),
                is_noise=True,
                is_decision_point=True,
            )
        )
    retriever = reply.ReplyBM25(domain, corpus)
    row = dict(
        uid=f"{domain}/multi_hop/fixture",
        domain=domain,
        split="development",
        method="official_bm25_retrieval",
        question="alpha",
        asking_user_id="ReaderA",
        qtype="multi_hop",
        qa_status="not_run",
        retrieval_seconds=0,
    )
    row["retrieved"] = retriever.bm25.retrieve(retrieval_input(row))
    return retriever, row


class ReplyTests(unittest.TestCase):
    def test_protect_existing_parent_and_score_new_parents(self):
        retriever, row = fixture({1: "M12", 2: "M11", 3: "M10", 12: "M25"})
        saved = copy.deepcopy(row)
        result, trace = retriever.retrieve(row)
        self.assertEqual(row, saved)
        self.assertEqual(trace["entered"], ["M12", "M11"])
        self.assertEqual(trace["exited"], ["M8", "M9"])
        self.assertEqual(
            trace["reranked_top10"], ["M1", "M2", "M3", "M12", "M11", "M4", "M5", "M6", "M7", "M10"]
        )
        self.assertEqual(result["retrieved"][:3], row["retrieved"][:3])
        self.assertEqual([h["rank"] for h in result["retrieved"]], list(range(1, 11)))
        full = {h["msg_node"]: h for h in retriever.bm25.retrieve(retrieval_input(row), 30)}
        for i, hit in enumerate(result["retrieved"][3:5], 4):
            self.assertEqual(hit, dict(full[hit["msg_node"]], rank=i))
            self.assertEqual(set(hit), set(contract.PASSAGE_FIELDS))
        self.assertGreater(result["retrieved"][4]["score"], 0)
        self.assertEqual(trace["anchor_parents"][-1], {"anchor": "M3", "parent": "M10"})

    def test_cap_deduplication_and_one_hop(self):
        for links, added in [
            ({1: "M11", 2: "M12", 3: "M13"}, ["M11", "M12"]),
            ({1: "M11", 2: "M11", 4: "M15", 11: "M25"}, ["M11"]),
        ]:
            with self.subTest(links=links):
                r, row = fixture(links)
                _, trace = r.retrieve(row)
                self.assertEqual(trace["entered"], added)
                self.assertEqual(len(set(trace["reranked_top10"])), 10)

    def test_no_addition_and_stale_baseline(self):
        r, row = fixture({1: "M10", 3: "M4"})
        result, trace = r.retrieve(row)
        self.assertEqual(result["retrieved"], row["retrieved"])
        self.assertEqual(trace["baseline_top10"], trace["reranked_top10"])
        self.assertEqual((trace["entered"], trace["exited"]), ([], []))
        for change in (dict(split="evaluation"), dict(domain="Technology"), dict(method="channel_bm25")):
            with self.assertRaises(ValueError):
                r.retrieve(dict(row, **change))
        row["retrieved"][5]["formatted_passage"] = "different text"
        with self.assertRaisesRegex(ValueError, "replay"):
            r.retrieve(row)

    def test_two_domain_output_and_no_overwrite(self):
        a, finance = fixture({1: "M11"})
        b, tech = fixture({1: "M12"}, "Technology")
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "delivered"
            real_hash = contract.sha256_file
            sources = contract.parse_json((reply.ROOT / "configs/data_sources.json").read_bytes())["files"]

            def fixture_hash(path):
                if path.name.startswith("synthetic_domain_channels"):
                    return sources[path.relative_to(reply.DATA).as_posix()]
                return real_hash(path)

            with (
                patch.object(contract, "load_retrieval", return_value=[finance, tech]) as load,
                patch.object(contract, "sha256_file", side_effect=fixture_hash),
                patch.object(reply, "messages", side_effect=[a.corpus, b.corpus]),
            ):
                reply.run("fixture", target)
                load.assert_called_once_with("fixture", scope="development")
            rows = contract.read_jsonl(target / "reply_bm25_development.jsonl")
            traces = contract.read_jsonl(target / "trace.jsonl")
            self.assertEqual([r["method"] for r in rows], ["reply_aware_bm25"] * 2)
            self.assertEqual([r["entered"] for r in traces], [["M11"], ["M12"]])
            self.assertEqual(
                rows[1]["retrieved"][3]["formatted_passage"], UP["format_retrieved_message"](b.corpus[11])
            )
            with self.assertRaises(FileExistsError):
                reply.run("fixture", target)
