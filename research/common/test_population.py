"""Check the original 18-decision protocols without a provider or Docker."""
from contextlib import nullcontext, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from research.common import population


class Population(unittest.TestCase):
    def test_successors_inherit_public_words_but_no_private_note(self):
        for tag, numbered in (("A1", False), ("C1", True), ("T1", True)):
            with self.subTest(tag=tag), TemporaryDirectory() as tmp:
                out = Path(tmp)
                seen = []
                row = dict(look=dict(ideas=["gather wood", "dawn"], phrases=["dawn"]),
                           history=[], event={}, reply={})

                def choose(messages, *, attempts):
                    turn = len(seen)
                    seen.append(json.loads(messages[1]["content"]))
                    if turn == 1:
                        raise TimeoutError
                    return dict(move="wait", note=f"private {turn}"), {}

                with patch.object(population, "ask", side_effect=choose) as ask, patch.object(
                    population, "worker", return_value=nullcontext((row, lambda move: row))
                ), redirect_stdout(StringIO()):
                    population.run(tag, prompt="Offline", numbered=numbered, out=out)

                data = (out / f"{tag}.jsonl").read_text()
                records = [json.loads(line) for line in data.splitlines()]
                self.assertEqual(len(records), 18)
                self.assertEqual(ask.call_count, 18)
                self.assertTrue(all(c.kwargs == {"attempts": 1} for c in ask.call_args_list))
                self.assertEqual(len(list(out.glob("*.call"))), 18)
                self.assertIn("TimeoutError", records[1]["error"])
                self.assertEqual(records[1]["move"], "wait")
                self.assertNotIn("private", data)
                self.assertEqual(seen[1 if tag == "T1" else 3]["note"], "private 0")
                for turn in ((0, 6, 12) if tag == "T1" else (0, 1, 2, 6, 10, 14)):
                    self.assertNotIn("note", seen[turn])
                    self.assertEqual(seen[turn]["look"]["phrases"], ["dawn"])
                expected = {"1": "dawn"} if tag == "T1" else {"1": "gather wood", "2": "dawn"}
                self.assertEqual(seen[0]["look"]["ideas"], expected if numbered else row["look"]["ideas"])
