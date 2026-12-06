"""Transport-only tests of the formal 337-UID path. All responses are synthetic."""

import copy
import json
import os
import sqlite3
import subprocess
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation import contract as c, formal, formal_report

METHOD = "official_bm25_retrieval"
CANDIDATE = "channel_bm25"
METHODS = (METHOD, CANDIDATE)
MANIFEST = c.parse_json(c.MANIFEST.read_bytes())
UIDS = MANIFEST["evaluation"]
EXPECTED_DOMAINS = {"Finance": 170, "Technology": 167}
EXPECTED_TYPES = {
    "multi_hop": 70,
    "knowledge_update": 53,
    "temporal": 65,
    "user_implicit": 34,
    "term_ambiguity": 70,
    "abstention": 45,
}
INDEX = {uid: i for i, uid in enumerate(UIDS)}
QA_SYSTEM = (c.VENDOR / "prompts/hipporag_agent_system.txt").read_text().strip()
JUDGE_SYSTEM = (c.VENDOR / "prompts/hipporag_judge_system.txt").read_text().strip()


def write_rows(path, rows):
    with path.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def fake_config(path):
    cfg = c.parse_json((c.ROOT / "evaluation/config.example.json").read_bytes())
    cfg.update(runtime_build="unittest-no-server", endpoint="http://127.0.0.1:1")
    for stage in ("qa", "judge"):
        cfg[stage].update(
            model=f"synthetic-{stage}",
            revision="mock-v1",
            tokenizer_revision="mock-v1",
            chat_template_sha256="0" * 64,
        )
    path.write_text(json.dumps(cfg), encoding="utf-8")


def synthetic_rows():
    rows = []
    for uid, i in INDEX.items():
        domain, typ, _ = uid.split("/")
        hits = [
            {
                "rank": rank,
                "msg_node": f"Node_{rank}",
                "channel": "fixture-channel",
                "speaker": "User_7",
                "score": 11 - rank,
                "formatted_passage": f"[member=User_7 / group=A / day=1 / reply=Prior]\nFixture {i} passage {rank}.",
            }
            for rank in range(1, 11)
        ]
        rows.append(
            dict(
                uid=uid,
                domain=domain,
                qtype=typ,
                split="evaluation",
                method=METHOD,
                question=f"Synthetic question number {i}?",
                asking_user_id=f"User_{i % 3 + 1}",
                retrieved=hits,
                retrieval_seconds=0.01,
                qa_status="not_run",
            )
        )
    return rows


def pinned_test_evidence(rows):
    return c.digest_json(
        {
            row["uid"]: [{k: v for k, v in hit.items() if k != "score"} for hit in row["retrieved"]]
            for row in rows
        }
    )


def qa_text(row):
    # Independently transcribed from the pinned upstream template; use every full passage.
    asker = f"Asking user: {row['asking_user_id']}\n\n" if row["asking_user_id"] else ""
    passages = "\n\n".join(f"[{n}] {hit['formatted_passage']}" for n, hit in enumerate(row["retrieved"], 1))
    return f"{asker}Question:\n{row['question']}\n\nRetrieved passages:\n{passages}\n\nAnswer the question using the retrieved passages."


def prediction(i):
    return "I cannot determine that from the evidence." if i % 4 == 0 else f"Mock answer {i}."


def verdict(i):
    return ("Correct.", "Incorrect", "Correct, indeed!", "Correct")[i % 4]


def judge_text(row, gold, answer):
    return f"Question:\n{row['question']}\n\nGold Answer:\n{gold}\n\nAgent Answer:\n{answer}\n"


class MockService:
    """An exact-message oracle, with no network and no dependency on the production prompt builder."""

    def __init__(self, rows, gold, name, effects=None):
        self.name = name
        self.effects = effects or {}
        self.calls = Counter()
        self.qa = {qa_text(row): row["uid"] for row in rows}
        self.judge = (
            {}
            if gold is None
            else {
                judge_text(row, gold[row["uid"]], prediction(INDEX[row["uid"]])): row["uid"] for row in rows
            }
        )
        if len(self.qa) != 337 or (gold is not None and len(self.judge) != 337):
            raise AssertionError("Fixture prompts do not uniquely identify each planned test call")

    def __call__(self, endpoint, route, payload, timeout):
        messages = payload["messages"]
        if len(messages) != 2 or [m["role"] for m in messages] != ["system", "user"]:
            raise AssertionError("A stage sent extra context")
        if any(set(message) != {"role", "content"} for message in messages):
            raise AssertionError("A stage sent metadata alongside message contents")
        system = messages[0]["content"]
        if system not in (QA_SYSTEM, JUDGE_SYSTEM):
            raise AssertionError("Unexpected system prompt")
        stage = "qa" if system == QA_SYSTEM else "judge"
        uid = (self.qa if stage == "qa" else self.judge).get(messages[1]["content"])
        if uid is None:
            raise AssertionError(
                f"{stage}: question, identity, complete ordered passages, reference or answer differs"
            )
        self.calls[stage, route, uid] += 1
        action = self.effects.get((stage, uid))
        count = 37
        if route == "/tokenize":
            if set(payload) != {"model", "messages", "add_generation_prompt"}:
                raise AssertionError("Unexpected tokenize fields")
            return {"count": 4095 if action == "overflow" else count, "max_model_len": 4096}
        if route != "/v1/chat/completions":
            raise AssertionError("Unexpected remote operation")
        if set(payload) != {
            "model",
            "messages",
            "n",
            "stream",
            "add_generation_prompt",
            "temperature",
            "top_p",
            "seed",
            "max_tokens",
        }:
            raise AssertionError("Unexpected completion request fields")
        if action == "hard_exit":
            os._exit(79)  # Only enabled by the dedicated test subprocess.
        if action == "interrupt":
            raise KeyboardInterrupt("Synthetic crash after durable claim")
        if action == "timeout":
            raise TimeoutError("Synthetic unacknowledged mock completion")
        i = INDEX[uid]
        text = f"Synthetic reasoning.\nFinal: {prediction(i) if stage == 'qa' else verdict(i)}"
        if stage == "qa" and i == 0:
            text += "\nThis synthetic trailing note must stay outside the agent answer."
        if action == "empty":
            text = ""
        elif action == "empty_final":
            text = "Synthetic explanation.\nFinal:"
        return {
            "id": f"mock-{self.name}-{stage}-{i}",
            "model": payload["model"],
            "object": "chat.completion",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "length" if action == "truncate" else "stop",
                }
            ],
            "usage": {"prompt_tokens": count, "completion_tokens": 4, "total_tokens": count + 4},
        }

    def count(self, stage, route="/v1/chat/completions"):
        return sum(n for (s, p, _), n in self.calls.items() if (s, p) == (stage, route))


def options(stage, source, config, output, qa=None, resume=False):
    argv = [
        stage,
        "--scope",
        "evaluation",
        "--input",
        str(source),
        "--config",
        str(config),
        "--output",
        str(output),
    ]
    if qa is not None:
        argv.extend(["--qa", str(qa)])
    if resume:
        argv.append("--resume")
    return formal.parser().parse_args(argv)


class FormalFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.addClassCleanup(cls.stack.close)
        cls.tmp = Path(cls.stack.enter_context(tempfile.TemporaryDirectory()))
        cls.stack.enter_context(
            patch(
                "http.client.HTTPConnection.request",
                side_effect=AssertionError("HTTP disabled in mock tests"),
            )
        )
        cls.rows = synthetic_rows()
        cls.refs = {r["uid"]: f"OFFLINE-ONLY synthetic reference {INDEX[r['uid']]}" for r in cls.rows}
        cls.source = cls.tmp / "mock-evaluation.jsonl"
        write_rows(cls.source, reversed(cls.rows))
        cls.config = cls.tmp / "mock-config.json"
        fake_config(cls.config)
        signatures = {m: pinned_test_evidence(cls.rows) for m in METHODS}
        cls.stack.enter_context(patch.object(formal, "EVIDENCE_SHA256", signatures))
        ids = {r["uid"]: [r["question"], r["asking_user_id"]] for r in cls.rows}
        cls.stack.enter_context(patch.object(formal, "IDENTITY_SHA256", c.digest_json(ids)))
        cls.stack.enter_context(patch.object(formal, "CONFIG_SHA256", c.sha256_file(cls.config)))

    @classmethod
    def gold_sources(cls, wanted, data_dir):
        return (
            (
                r["uid"],
                {
                    "id": r["uid"].split("/")[-1],
                    "question": r["question"],
                    "asking_user_id": r["asking_user_id"],
                    "answer": cls.refs[r["uid"]],
                },
            )
            for r in reversed(cls.rows)
            if r["uid"] in wanted
        )


class FormalBoundaryTests(FormalFixture):
    def test_manifest_and_malformed_inputs(self):
        self.assertEqual(len(set(UIDS)), 337)
        self.assertTrue(set(UIDS).isdisjoint(MANIFEST["development"]))
        self.assertEqual(Counter(u.split("/")[0] for u in UIDS), EXPECTED_DOMAINS)
        self.assertEqual(Counter(u.split("/")[1] for u in UIDS), EXPECTED_TYPES)
        self.assertEqual([r["uid"] for r in formal.load_retrieval(self.source)], UIDS)
        path = self.tmp / "invalid-input.jsonl"
        for field, value in (
            ("uid", MANIFEST["development"][0]),
            ("split", "development"),
            ("method", "unspecified"),
            ("asking_user_id", "unrelated asker"),
            ("question", "different question"),
            ("answer", "leaked gold"),
            ("judge_answer", "Correct"),
            ("is_noise", True),
            ("is_decision_point", False),
        ):
            with self.subTest(field=field):
                rows = [dict(self.rows[0], **{field: value}), *self.rows[1:]]
                write_rows(path, rows)
                with self.assertRaises(ValueError):
                    formal.load_retrieval(path)
        for label, rows in (("missing", self.rows[:-1]), ("duplicate", [*self.rows, self.rows[0]])):
            with self.subTest(label=label):
                write_rows(path, rows)
                with self.assertRaises(ValueError):
                    formal.load_retrieval(path)
        for key, value in (
            ("rank", 3),
            ("is_noise", True),
            ("gold_answer", "forbidden"),
            ("formatted_passage", "different evidence"),
        ):
            with self.subTest(hit=key):
                altered = copy.deepcopy(self.rows[0])
                altered["retrieved"][0][key] = value
                write_rows(path, [altered, *self.rows[1:]])
                with self.assertRaises(ValueError):
                    formal.load_retrieval(path)
        path.write_bytes(self.source.read_bytes() + b'{"uid":\n')
        with self.assertRaises(ValueError):
            formal.load_retrieval(path)

    def test_reference_join_independent_of_order_and_identity_checks(self):
        with patch.object(c, "_source_rows", side_effect=self.gold_sources):
            self.assertEqual(formal.load_gold(self.rows, self.tmp), self.refs)
            for field in ("question", "asking_user_id"):
                altered = [dict(self.rows[0], **{field: "unrelated fixture value"}), *self.rows[1:]]
                with self.subTest(field=field), self.assertRaises(ValueError):
                    formal.load_gold(altered, self.tmp)
        pairs = list(self.gold_sources(set(UIDS), self.tmp))
        for label, bad in (
            ("missing", pairs[:-1]),
            ("duplicate", [*pairs, pairs[0]]),
            ("empty", [(pairs[0][0], dict(pairs[0][1], answer=" ")), *pairs[1:]]),
        ):
            with (
                self.subTest(label=label),
                patch.object(c, "_source_rows", return_value=iter(bad)),
                self.assertRaises(ValueError),
            ):
                formal.load_gold(self.rows, self.tmp)


class FormalPipelineTests(FormalFixture):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.qa = cls.tmp / "complete.qa.jsonl"
        cls.judge = cls.tmp / "complete.judge.jsonl"
        cls.service = MockService(cls.rows, cls.refs, "all-complete")
        with (
            patch.object(formal, "load_gold", side_effect=AssertionError("QA opened references")),
            patch.object(
                c, "_source_rows", side_effect=AssertionError("QA opened question source with gold")
            ),
        ):
            formal.run(options("qa", cls.source, cls.config, cls.qa), transport=cls.service)
        cls.parent_sha = c.sha256_file(cls.qa)
        with patch.object(c, "_source_rows", side_effect=cls.gold_sources):
            formal.run(options("judge", cls.source, cls.config, cls.judge, cls.qa), transport=cls.service)

    def report(self, qa=None, judge=None):
        with patch.object(c, "_source_rows", side_effect=self.gold_sources):
            return formal_report.condition_report(
                self.source, qa or self.qa, judge or self.judge, self.config, METHOD, c.MANIFEST, self.tmp
            )

    def test_complete_stages_official_score_and_idempotent_resume(self):
        self.assertEqual(c.sha256_file(self.qa), self.parent_sha)
        self.assertTrue(all(n == 1 for n in self.service.calls.values()))
        self.assertEqual({s: self.service.count(s) for s in ("qa", "judge")}, {"qa": 337, "judge": 337})
        actual = c.read_jsonl(self.qa)
        self.assertEqual([r["uid"] for r in actual], UIDS)
        self.assertEqual(actual[0]["agent_answer"], prediction(0))
        self.assertIn("trailing note", actual[0]["qa"]["raw_output"])
        for r in actual:
            self.assertNotIn("gold_answer", r)
        report, ledger = self.report()
        self.assertEqual([r["uid"] for r in ledger], UIDS)
        self.assertEqual(report["status"], "complete")
        want = {u for u, i in INDEX.items() if i % 4 in (0, 3)}
        for group, items in (
            (None, UIDS),
            *((k, [u for u in UIDS if u.split("/")[0] == k]) for k in EXPECTED_DOMAINS),
            *((k, [u for u in UIDS if u.split("/")[1] == k]) for k in EXPECTED_TYPES),
        ):
            s = (
                report["overall"]
                if group is None
                else report["by_domain"][group]
                if group in EXPECTED_DOMAINS
                else report["by_qtype"][group]
            )
            self.assertEqual(s["total"], len(items))
            self.assertEqual(s["correct"], len(want.intersection(items)))
            self.assertEqual(s["accuracy"], len(want.intersection(items)) / len(items))
        example = next(r for r in c.read_jsonl(self.judge) if r["uid"] == UIDS[2])
        self.assertTrue(example["judge_online_correct"])
        self.assertFalse(c.is_correct(example["judge_answer"]))
        silent = MockService(self.rows, self.refs, "resume-complete")
        with patch.object(c, "_source_rows", side_effect=self.gold_sources):
            for stage, out, parent in (("qa", self.qa, None), ("judge", self.judge, self.qa)):
                formal.run(options(stage, self.source, self.config, out, parent, True), transport=silent)
        self.assertFalse(silent.calls)

    def test_corrupt_report_keeps_planned_denominator(self):
        path = self.tmp / "damaged.judge.jsonl"
        rows = c.read_jsonl(self.judge)
        write_rows(path, [*rows[1:], rows[1], dict(rows[2], uid=MANIFEST["development"][0])])
        with path.open("ab") as f:
            f.write(b'{"broken":\n')
        report, ledger = self.report(judge=path)
        self.assertEqual(report["status"], "incomplete")
        issues = {error["issue"] for error in report["integrity_errors"]}
        self.assertTrue({"duplicate_uid", "corrupt_json", "foreign_or_missing_uid"} <= issues)
        self.assertEqual(ledger[0]["judge_status"], "missing_uid")
        self.assertEqual(report["overall"]["total"], 337)
        self.assertIsNone(report["overall"]["accuracy"])
        self.assertEqual([r["uid"] for r in ledger], UIDS)
        for i in (0, 1):
            self.assertIsNone(ledger[i]["official_correct"])

    def test_foreign_condition_and_changed_source_never_reuse_complete_results(self):
        other = self.tmp / "other-method.jsonl"
        write_rows(other, [dict(r, method=CANDIDATE) for r in self.rows])
        retimed = self.tmp / "different-input-bytes.jsonl"
        write_rows(retimed, [dict(r, retrieval_seconds=0.5) for r in self.rows])
        silent = MockService(self.rows, self.refs, "wrong-source")
        with patch.object(c, "_source_rows", side_effect=self.gold_sources):
            for src in (other, retimed):
                for opts in (
                    options("qa", src, self.config, self.qa, resume=True),
                    options("judge", src, self.config, self.tmp / "invalid-parent.jsonl", self.qa),
                ):
                    with self.subTest(src=src.name, stage=opts.stage), self.assertRaises(ValueError):
                        formal.run(opts, transport=silent)
        self.assertFalse(silent.calls)
        self.assertEqual(c.sha256_file(self.qa), self.parent_sha)

    def test_interruption_failure_and_overflow_are_not_retried(self):
        effects = {
            ("qa", UIDS[i]): effect
            for i, effect in enumerate(
                ("overflow", "timeout", "empty", "empty_final", "truncate", "interrupt")
            )
        }
        qa = self.tmp / "faults.qa.jsonl"
        judge = self.tmp / "faults.judge.jsonl"
        service = MockService(self.rows, self.refs, "faults", effects)
        with self.assertRaises(KeyboardInterrupt):
            formal.run(options("qa", self.source, self.config, qa), transport=service)
        service.effects = {}
        counts = formal.run(options("qa", self.source, self.config, qa, resume=True), transport=service)
        expected = {
            "over_budget": 1,
            "timeout": 1,
            "empty_output": 1,
            "empty_final": 1,
            "truncated": 1,
            "interrupted": 1,
            "ok": 331,
        }
        self.assertEqual(dict(counts), expected)
        self.assertEqual(service.count("qa", "/tokenize"), 337)
        self.assertEqual(service.count("qa"), 336)
        self.assertTrue(all(n == 1 for n in service.calls.values()))
        self.assertEqual([r["uid"] for r in c.read_jsonl(qa)], UIDS)
        with patch.object(c, "_source_rows", side_effect=self.gold_sources):
            jcounts = formal.run(options("judge", self.source, self.config, judge, qa), transport=service)
        self.assertEqual(dict(jcounts), {"skipped_qa": 6, "ok": 331})
        self.assertEqual(service.count("judge"), 331)
        summary, ledger = self.report(qa=qa, judge=judge)
        self.assertEqual(summary["status"], "incomplete")
        self.assertEqual(summary["overall"]["total"], 337)
        self.assertIsNone(summary["overall"]["accuracy"])
        self.assertEqual(len(ledger), 337)
        cost = summary["cost"]
        self.assertEqual(cost["qa"]["stage_intents"], 337)
        self.assertEqual(cost["qa"]["chat_posts_attempted"], 335)
        self.assertEqual(cost["qa"]["chat_delivery_unknown_after_interruption"], 1)
        self.assertEqual(cost["judge"]["stage_intents"], 331)
        self.assertEqual(cost["judge"]["raw_responses"], 331)
        self.assertEqual(cost["judge"]["skipped_qa"], 6)

    def test_process_death_after_dispatch_with_stale_jsonl(self):
        output = self.tmp / "process-death.qa.jsonl"
        child = subprocess.run(
            [
                sys.executable,
                "-c",
                "from evaluation.tests.test_formal_runner import hard_exit_child; hard_exit_child()",
                str(self.source),
                str(self.config),
                str(output),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
            cwd=c.ROOT,
        )
        self.assertEqual(child.returncode, 79, child.stderr[-800:])
        # Initial exported snapshot predates both calls. The DB has the first result and an unknown second call.
        self.assertEqual([r["qa_status"] for r in c.read_jsonl(output)[:2]], ["pending", "pending"])
        with sqlite3.connect(str(output) + ".state/rows.sqlite3") as db:
            durable = {
                uid: json.loads(state)["qa_status"]
                for uid, state in db.execute("SELECT uid,state FROM records")
            }
        self.assertEqual([durable[uid] for uid in UIDS[:2]], ["ok", "in_flight"])
        failing = MockService(
            self.rows, None, "after-process-death", {("qa", uid): "timeout" for uid in UIDS[2:5]}
        )
        counts = formal.run(options("qa", self.source, self.config, output, resume=True), transport=failing)
        self.assertEqual(dict(counts), {"ok": 1, "interrupted": 1, "timeout": 3, "pending": 332})
        self.assertEqual({uid for _, _, uid in failing.calls}, set(UIDS[2:5]))
        self.assertTrue(all(n == 1 for n in failing.calls.values()))


def hard_exit_child():
    source, config, output = map(Path, sys.argv[1:])
    rows = synthetic_rows()
    identity = {r["uid"]: [r["question"], r["asking_user_id"]] for r in rows}
    service = MockService(rows, None, "hard-exit", {("qa", UIDS[1]): "hard_exit"})
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(formal, "EVIDENCE_SHA256", {m: pinned_test_evidence(rows) for m in METHODS})
        )
        stack.enter_context(patch.object(formal, "IDENTITY_SHA256", c.digest_json(identity)))
        stack.enter_context(patch.object(formal, "CONFIG_SHA256", c.sha256_file(config)))
        stack.enter_context(
            patch("http.client.HTTPConnection.request", side_effect=AssertionError("network disabled"))
        )
        formal.run(options("qa", source, config, output), transport=service)
    raise AssertionError("test service was expected to terminate this child process")
