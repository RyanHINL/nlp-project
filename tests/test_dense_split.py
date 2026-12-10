"""Dense split checks without loading E5, encoding messages or invoking QA."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from retrieval import dense_retrieve as dense


class DenseSplitTests(unittest.TestCase):
    def test_default_and_explicit_splits(self):
        seen = {}
        for option, expected, count in (([], "development", 90), (["--split", "evaluation"], "evaluation", 337)):
            argv = ["dense_retrieve", "--model-dir", "unused", "--output", "unused.jsonl", *option]
            with patch.object(sys, "argv", argv), patch.object(dense, "run") as run:
                dense.main()
            args = run.call_args.args[0]
            self.assertEqual(args.split, expected)
            uids = dense.split_uids(args.manifest, args.split)
            self.assertEqual(uids, json.loads(args.manifest.read_bytes())[expected])
            self.assertEqual(len(uids), count)
            self.assertEqual(len(set(uids)), count)
            seen[expected] = set(uids)
        self.assertTrue(seen["development"].isdisjoint(seen["evaluation"]))

    def test_count_preserving_swap_is_rejected(self):
        manifest = json.loads((dense.ROOT / "configs/manifest.json").read_bytes())
        dev, held = manifest["development"], manifest["evaluation"]
        dev[0], held[0] = held[0], dev[0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            for split in ("development", "evaluation"):
                with self.subTest(split=split), self.assertRaisesRegex(ValueError, "frozen"):
                    dense.split_uids(path, split)
