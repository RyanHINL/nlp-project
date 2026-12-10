"""Exercise the frozen Dense receipt and archived-BM25 comparison with synthetic responses only."""

from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import patch

from evaluation import contract as c, formal, formal_report as report, local_model, runner
from evaluation.tests.test_formal_runner import (
    METHOD,
    FormalFixture,
    MockService,
    options,
    pinned_test_evidence,
    write_rows,
)


class FormalDenseTests(FormalFixture):
    @contextmanager
    def dense_input(self, method):
        source = self.tmp / "dense.jsonl"
        rows = [dict(row, method=method) for row in self.rows]
        write_rows(source, rows)
        receipt = self.tmp / "dense-receipt.json"
        receipt.write_text(
            json.dumps(
                {
                    "method": method,
                    "input_sha256": c.sha256_file(source),
                    "evidence_sha256": pinned_test_evidence(rows),
                    "manifest_sha256": formal.MANIFEST_SHA256,
                    "split": "evaluation",
                    "rows": 337,
                    "top_k": 10,
                }
            )
        )
        with (
            patch.object(formal, "DENSE_RECEIPT", receipt),
            patch.object(formal, "DENSE_RECEIPT_SHA256", c.sha256_file(receipt)),
        ):
            yield source, rows

    def test_receipt_controls_method_order_and_source(self):
        for method, other in (formal.DENSE_METHODS, reversed(formal.DENSE_METHODS)):
            with self.subTest(method=method), self.dense_input(method) as (source, rows):
                receipt = formal.dense_receipt(method)
                write_rows(source, [dict(r, retrieval_seconds=0.52) for r in rows])
                qa = formal.plan(options("qa", source, self.config, self.tmp / "unused.jsonl"))
                info = qa[0]["qa"]["provenance"]
                self.assertEqual(info["retrieval_sha256"], c.sha256_file(source))
                self.assertEqual(info["producer_input_sha256"], receipt["input_sha256"])
                self.assertNotEqual(info["retrieval_sha256"], info["producer_input_sha256"])
                self.assertEqual(info["producer_receipt_sha256"], formal.DENSE_RECEIPT_SHA256)
                write_rows(source, [dict(r, method=other) for r in rows])
                with self.assertRaisesRegex(ValueError, "Dense receipt method"):
                    formal.load_retrieval(source)
                changed = deepcopy(rows[0])
                changed["retrieved"][0]["formatted_passage"] += " changed text"
                write_rows(source, [changed, *rows[1:]])
                with self.assertRaisesRegex(ValueError, "ordered evidence"):
                    formal.load_retrieval(source)
                write_rows(source, rows)
                with formal.DENSE_RECEIPT.open("ab") as stream:
                    stream.write(b" ")
                with self.assertRaisesRegex(ValueError, "receipt fingerprint"):
                    formal.load_retrieval(source)
                self.assertEqual(len(formal.load_retrieval(self.source)), 337)

    def synthesize(self, method, source, rows):
        service = MockService(rows, self.refs, method)
        qa, judge = self.tmp / (method + ".qa"), self.tmp / (method + ".judge")
        for stage, output, parent in (("qa", qa, None), ("judge", judge, qa)):
            planned = formal.plan(options(stage, source, self.config, output, parent))
            for row in planned:
                local_model.call(row[stage], transport=service)
                runner.seal(row, stage)
            write_rows(output, planned)
        return qa, judge

    def test_historical_baseline_and_new_dense_are_independently_verified(self):
        dense = formal.DENSE_METHODS[0]
        digest = c.sha256_file

        def archived_digest(path):
            return report.ORIGINAL_FORMAL_SHA256 if Path(path) == Path(formal.__file__) else digest(path)

        with patch.object(c, "_source_rows", self.gold_sources), self.dense_input(dense) as (source, rows):
            with patch.object(c, "sha256_file", side_effect=archived_digest):
                old = self.synthesize(METHOD, self.source, self.rows)
            new = self.synthesize(dense, source, rows)
            with patch.dict(report.ORIGINAL_QA_SHA256, {METHOD: digest(old[0])}):
                for method, path, pair in ((METHOD, self.source, old), (dense, source, new)):
                    summary, ledger = report.condition_report(
                        path, *pair, self.config, method, data_dir=self.tmp
                    )
                    self.assertEqual(summary["status"], "complete")
                    report.write_output(self.tmp / method, "condition", summary, ledger)
                dirs = self.tmp / METHOD, self.tmp / dense
                paired, records = report.compare_reports(*dirs)
                self.assertEqual(paired["status"], "complete")
                self.assertEqual(len(records), 337)
                self.assertIn(dense, report.comparison_text(paired))
                self.assertEqual(
                    paired["conditions"]["baseline"]["retrieval_protocol"]["formal_code_sha256"],
                    report.ORIGINAL_FORMAL_SHA256,
                )
                self.assertEqual(
                    paired["conditions"]["candidate"]["retrieval_protocol"]["producer_receipt_sha256"],
                    formal.DENSE_RECEIPT_SHA256,
                )
                for directory, key in (
                    (dirs[0], "formal_code_sha256"),
                    (dirs[1], "producer_receipt_sha256"),
                    (dirs[1], "system_prompt_sha256"),
                ):
                    target = directory / "summary.json"
                    saved = target.read_bytes()
                    altered = c.parse_json(saved)
                    altered["provenance"]["qa"][key] = "0" * 64
                    target.write_text(json.dumps(altered))
                    with self.assertRaisesRegex(ValueError, "unverified qa"):
                        report.compare_reports(*dirs)
                    target.write_bytes(saved)
            with self.assertRaisesRegex(ValueError, "unverified qa"):
                report.compare_reports(*dirs)
