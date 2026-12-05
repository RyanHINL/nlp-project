import json
from pathlib import Path
import tempfile
import unittest

from evaluation import channel_comparison as compare


class ChannelComparisonTests(unittest.TestCase):
    def test_reorder_and_substitution_are_separate(self):
        self.assertEqual(compare.ranks_change(["a", "b"], ["a", "b"]), "unchanged")
        self.assertEqual(compare.ranks_change(["a", "b"], ["b", "a"]), "reorder_only")
        self.assertEqual(compare.ranks_change(["a", "b"], ["a", "c"]), "membership_changed")

    def test_control_drift_stays_in_its_own_denominator(self):
        def row(before, after, kind, route):
            return dict(domain="Finance", qtype="abstention", change_kind=kind, route_source=route,
                        bm25_correct=before, channel_correct=after, equal={"official_correct": before == after})

        rows = [row(True, False, "unchanged", "phase"), row(False, True, "reorder_only", "explicit"),
                row(False, False, "unchanged", "untriggered")]
        groups = compare.grouped(rows)
        self.assertEqual(groups["overall"]["delta_percentage_points"], 0)
        self.assertEqual(groups["by_stratum"]["unchanged"]["bm25_only"], 1)
        self.assertEqual(groups["by_stratum"]["changed"]["delta_percentage_points"], 100)
        self.assertEqual(groups["by_stratum"]["triggered_abstention"]["total"], 2)
        self.assertEqual(groups["by_stratum"]["untriggered"]["cell_rates"]["both_wrong"], 1)

    def test_same_node_with_altered_passage_is_rejected(self):
        def source(text):
            return dict(uid="Finance/type/a", domain="Finance", retrieved=[
                dict(rank=1, speaker="User_2", channel="A", msg_node="M1", formatted_passage="Header\n" + text)
            ])

        with self.assertRaisesRegex(ValueError, "shared passage changed"):
            compare.rank_evidence(source("first"), source("changed"))
        evidence, = compare.rank_evidence(source("first"), source("first"))
        self.assertEqual((evidence["bm25_rank"], evidence["channel_rank"], evidence["excerpt"]), (1, 1, "first"))

    def test_interrupted_publication_can_resume_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            rows = [{"uid": "A"}]
            compare.write_pair(path, rows, {"planned": 1})
            original = (path / "paired.jsonl").read_bytes()
            (path / "paired-summary.json").unlink()
            compare.write_pair(path, rows, {"planned": 1})
            self.assertEqual((path / "paired.jsonl").read_bytes(), original)
            self.assertEqual(json.loads((path / "paired-summary.json").read_bytes())["planned"], 1)
            with self.assertRaisesRegex(ValueError, "existing output differs"):
                compare.write_pair(path, [{"uid": "B"}], {"planned": 1})
            self.assertEqual((path / "paired.jsonl").read_bytes(), original)
