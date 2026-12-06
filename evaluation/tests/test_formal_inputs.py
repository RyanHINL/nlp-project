"""Opt-in CPU gate for the two delivered inputs using in-process synthetic completions."""

import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation import contract as c, formal, formal_report
from evaluation.tests.test_formal_runner import (
    CANDIDATE,
    EXPECTED_DOMAINS,
    EXPECTED_TYPES,
    METHOD,
    MockService,
    UIDS,
    options,
    pinned_test_evidence,
)


def check_references(rows):
    """Verify SHA-256 before reading each source and join only evaluation references by full UID."""
    sources = json.loads((c.ROOT / "configs/data_sources.json").read_bytes())["files"]
    lookup = {r["uid"]: r for r in rows}
    references = {}
    for domain in EXPECTED_DOMAINS:
        for typ in EXPECTED_TYPES:
            name = f"questions/{domain}/{typ}.jsonl"
            data = (c.DATA / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != sources[name]:
                raise ValueError(f"{name}: question file checksum differs")
            for line in data.splitlines():
                row = json.loads(line)
                uid = f"{domain}/{typ}/{row['id']}"
                if uid not in lookup:
                    continue
                question = lookup[uid]
                if (
                    uid in references
                    or row["question"] != question["question"]
                    or row.get("asking_user_id") != question["asking_user_id"]
                ):
                    raise ValueError(f"{uid}: duplicate or question-identity mismatch")
                if not isinstance(row["answer"], str) or not row["answer"].strip():
                    raise ValueError(f"{uid}: empty reference")
                references[uid] = row["answer"]
    if set(references) != set(UIDS):
        raise ValueError("Reference coverage differs from the formal UID set")
    return references


@unittest.skipUnless(
    os.environ.get("QA_EVAL_FORMAL_REAL_INPUTS") == "1",
    "requires delivered inputs, pinned data and frozen configuration",
)
class PublishedInputsTest(unittest.TestCase):
    def test_real_inputs_with_synthetic_transport(self):
        root = Path(os.environ.get("QA_EVAL_FORMAL_INPUT_DIR", c.ROOT / "runs/formal-input-46b6d84"))
        config = Path(os.environ["QA_EVAL_FORMAL_CONFIG"])
        local = root / "receipt.json"
        upstream = root / "upstream-receipt.json"
        self.assertEqual(c.sha256_file(upstream), formal.RECEIPT_SHA256)
        self.assertEqual(c.sha256_file(config), formal.CONFIG_SHA256)
        receipts = [json.loads(p.read_bytes()) for p in [local, upstream]]
        for receipt in receipts:
            self.assertEqual(receipt["split"], "evaluation")
            self.assertEqual(receipt["manifest_sha256"], c.sha256_file(c.MANIFEST))
            self.assertEqual(
                receipt["data_sources_sha256"], c.sha256_file(c.ROOT / "configs/data_sources.json")
            )
            self.assertEqual(receipt["questions_per_domain"], EXPECTED_DOMAINS)
            self.assertEqual(receipt["top_k"], 10)
            self.assertEqual({r["method"] for r in receipt["inputs"]}, {METHOD, CANDIDATE})
        result = dict(
            validation="real_inputs_synthetic_transport",
            status="passed",
            scope="evaluation",
            network_requests=0,
            model_inference_calls=0,
            input_receipt_sha256=c.sha256_file(local),
            upstream_receipt_sha256=c.sha256_file(upstream),
            config_sha256=c.sha256_file(config),
            manifest_sha256=c.sha256_file(c.MANIFEST),
            runner_sha256=c.sha256_file(Path(formal.__file__)),
            report_code_sha256=c.sha256_file(Path(formal_report.__file__)),
            domain_counts=EXPECTED_DOMAINS,
            type_counts=EXPECTED_TYPES,
            methods={},
        )
        for method, filename in [
            (METHOD, "bm25_evaluation.jsonl"),
            (CANDIDATE, "channel/channel_bm25_evaluation.jsonl"),
        ]:
            source = root / filename
            with (
                self.subTest(method=method),
                tempfile.TemporaryDirectory() as tmp,
                patch(
                    "http.client.HTTPConnection.request",
                    side_effect=AssertionError("CPU gate forbids all network requests"),
                ),
            ):
                rows = formal.load_retrieval(source)
                self.assertEqual([r["uid"] for r in rows], UIDS)
                sha = c.sha256_file(source)
                evidence = pinned_test_evidence(rows)
                for index, receipt in enumerate(receipts):
                    (record,) = [r for r in receipt["inputs"] if r["method"] == method]
                    self.assertEqual(record["rows"], 337)
                    self.assertEqual(record["ordered_evidence_sha256"], evidence)
                    if index == 0:
                        self.assertEqual(record["sha256"], sha)
                qa = Path(tmp) / "mock.qa.jsonl"
                judge = Path(tmp) / "mock.judge.jsonl"
                qa_mock = MockService(rows, None, f"published-{method}-qa")
                with (
                    patch.object(
                        formal, "load_gold", side_effect=AssertionError("QA may not access references")
                    ),
                    patch.object(
                        c, "_source_rows", side_effect=AssertionError("QA may not read files containing gold")
                    ),
                ):
                    self.assertEqual(
                        formal.run(options("qa", source, config, qa), transport=qa_mock), {"ok": 337}
                    )
                refs = check_references(rows)
                judge_mock = MockService(rows, refs, f"published-{method}-judge")
                self.assertEqual(
                    formal.run(options("judge", source, config, judge, qa), transport=judge_mock), {"ok": 337}
                )
                report, ledger = formal_report.condition_report(source, qa, judge, config, method)
                self.assertEqual(report["status"], "complete", report["integrity_errors"][:1])
                self.assertEqual(report["overall"]["total"], 337)
                self.assertEqual([r["uid"] for r in ledger], UIDS)
                self.assertEqual({k: g["total"] for k, g in report["by_domain"].items()}, EXPECTED_DOMAINS)
                self.assertEqual({k: g["total"] for k, g in report["by_qtype"].items()}, EXPECTED_TYPES)
                for mock, stage in [(qa_mock, "qa"), (judge_mock, "judge")]:
                    self.assertEqual(mock.count(stage, "/tokenize"), 337)
                    self.assertEqual(mock.count(stage), 337)
                    self.assertTrue(all(n == 1 for n in mock.calls.values()))
                result["methods"][method] = dict(
                    input_sha256=sha,
                    ordered_evidence_sha256=evidence,
                    mock_qa_calls=337,
                    mock_judge_calls=337,
                    independently_joined_references=len(refs),
                    verified_qa_requests=337,
                    verified_judge_requests=337,
                    unique_ledger_uids=len(set(r["uid"] for r in ledger)),
                )
        if len(result["methods"]) == 2 and "QA_EVAL_FORMAL_RECEIPT" in os.environ:
            with Path(os.environ["QA_EVAL_FORMAL_RECEIPT"]).open("x", encoding="utf-8") as fp:
                json.dump(result, fp, indent=2, ensure_ascii=False)
                fp.write("\n")
