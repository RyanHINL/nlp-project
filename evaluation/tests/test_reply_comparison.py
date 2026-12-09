"""Synthetic checks of the saved ranking and paired denominators. No model access."""

from copy import deepcopy
import unittest

from evaluation import reply_comparison as compare


def source(nodes, parents=None):
    hits = []
    for rank, node in enumerate(nodes, 1):
        parent = (parents or {}).get(node)
        link = f" / reply_to={parent}" if parent else ""
        text = f"[user=User_1{link} / msg_node={node}]\nText {node}"
        hits.append(dict(rank=rank, msg_node=node, channel="test", speaker="User_1", formatted_passage=text))
    return dict(uid="Finance/test/1", domain="Finance", retrieved=hits)


class ReplyComparisonTests(unittest.TestCase):
    def test_existing_parent_survives_two_insertions(self):
        links = {"1": "A", "2": "X", "3": "B"}
        before = source("123456789X", links)
        after = source("123AB4567X", links)
        corpus = {h["msg_node"]: h["formatted_passage"] for h in after["retrieved"]}
        evidence, added, dropped = compare.evidence(before, after, corpus)
        self.assertEqual((added, dropped), (["A", "B"], ["8", "9"]))
        ranks = {h["msg_node"]: (h["bm25_rank"], h["reply_rank"]) for h in evidence}
        self.assertEqual((ranks["A"], ranks["X"], ranks["9"]), ((None, 4), (10, 10), (9, None)))
        for order in ("123AB45678", "123BA4567X", "1234AB567X"):
            with self.subTest(order=order), self.assertRaisesRegex(ValueError, "fixed reply rule"):
                compare.evidence(before, source(order, links), corpus)
        changed = deepcopy(after)
        changed["retrieved"][3]["formatted_passage"] += " unrelated text"
        with self.assertRaisesRegex(ValueError, "pinned domain"):
            compare.evidence(before, changed, corpus)

    def test_unique_parent_limit_and_no_recursive_expansion(self):
        for links, final in (({"1":"A","2":"A","A":"B"}, "123A456789"),
                             ({"1":"A","2":"B","3":"C"}, "123AB45678"),
                             ({"1":"8","2":"6"}, "123456789X")):
            before, after = source("123456789X", links), source(final, links)
            corpus = {h["msg_node"]: h["formatted_passage"] for h in after["retrieved"]}
            _, added, _ = compare.evidence(before, after, corpus)
            self.assertEqual(added, [n for n in final if n in "AB"])

    def test_four_cells_and_control_drift(self):
        rows = [dict(uid=str(i), outcome=label, baseline_correct=b, candidate_correct=r)
                for i, ((b, r), label) in enumerate(compare.OUTCOME.items())]
        stats = compare.statistics(rows)
        self.assertEqual((stats["total"], stats["gain_uids"], stats["loss_uids"]), (4, ["2"], ["1"]))
        self.assertEqual(stats["delta_percentage_points"], 0)
        self.assertIsNone(compare.statistics([])["candidate_accuracy"])
