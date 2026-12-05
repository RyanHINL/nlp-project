"""Offline paired regression using synthetic questions, evidence and responses under all 337 manifest UIDs."""

from copy import deepcopy
from unittest.mock import patch

from evaluation import contract as c, formal, formal_report, local_model, runner
from evaluation.tests.test_formal_runner import (
    CANDIDATE,
    INDEX,
    METHOD,
    FormalFixture,
    MockService,
    options,
    pinned_test_evidence,
    write_rows,
)


class FormalComparisonTests(FormalFixture):
    def test_actual_requests_and_four_official_cells(self):
        # Only the first two candidate QA prompts change. Force opposite strict
        # verdicts for these two UIDs so all four paired cells are exercised.
        candidate = [dict(row, method=CANDIDATE) for row in self.rows]
        for i in (0, 1):
            candidate[i] = deepcopy(candidate[i])
            candidate[i]["retrieved"][0]["formatted_passage"] += " Additional synthetic evidence."
        receipt = {METHOD: pinned_test_evidence(self.rows), CANDIDATE: pinned_test_evidence(candidate)}
        folders = []
        with (
            patch.object(formal, "EVIDENCE_SHA256", receipt),
            patch.object(c, "_source_rows", self.gold_sources),
        ):
            for method, records in ((METHOD, self.rows), (CANDIDATE, candidate)):
                path = self.tmp / (method + ".jsonl")
                write_rows(path, reversed(records))
                service = MockService(records, self.refs, method)
                folder = self.tmp / method
                qa, judge = self.tmp / (method + ".qa"), self.tmp / (method + ".judge")
                for stage, output in (("qa", qa), ("judge", judge)):
                    parent = qa if stage == "judge" else None
                    rows = formal.plan(options(stage, path, self.config, output, parent))
                    for row in rows:
                        audit = row[stage]
                        local_model.call(audit, transport=service)
                        if stage == "judge" and method == CANDIDATE and INDEX[row["uid"]] in (0, 1):
                            text = "Final: " + ("Incorrect" if INDEX[row["uid"]] == 0 else "Correct")
                            audit["raw_output"] = text
                            audit["response"]["choices"][0]["message"]["content"] = text
                        runner.seal(row, stage)
                    write_rows(output, rows)
                summary, ledger = formal_report.condition_report(
                    path, qa, judge, self.config, method, c.MANIFEST, self.tmp
                )
                self.assertEqual(summary["status"], "complete")
                for stage in ("qa", "judge"):
                    cost = summary["cost"][stage]
                    self.assertEqual(cost["chat_posts_attempted"], 337)
                    self.assertEqual(cost["recorded_prompt_tokens"], 337 * 37)
                formal_report.write_output(folder, "condition", summary, ledger)
                folders.append(folder)
        paired, ledger = formal_report.compare_reports(*folders)
        self.assertEqual(paired["status"], "complete")
        self.assertEqual(len(ledger), 337)
        self.assertEqual(paired["overall"]["total"], 337)
        self.assertEqual(
            {
                k: paired["overall"][k]
                for k in ("both_correct", "baseline_only", "candidate_only", "both_wrong")
            },
            {"both_correct": 168, "baseline_only": 1, "candidate_only": 1, "both_wrong": 167},
        )
        partitions = paired["by_actual_qa_request"]
        self.assertEqual([partitions[k]["total"] for k in ("identical", "changed", "unknown")], [335, 2, 0])
        self.assertEqual(partitions["changed"]["baseline_only"], 1)
        self.assertEqual(partitions["changed"]["candidate_only"], 1)
        self.assertEqual(partitions["identical"]["delta_correct"], 0)
        with self.assertRaisesRegex(ValueError, "expected original BM25"):
            formal_report.compare_reports(*reversed(folders))
        with (folders[0] / "ledger.jsonl").open("ab") as f:
            f.write(b" ")
        with self.assertRaises(ValueError):
            formal_report.compare_reports(*folders)
