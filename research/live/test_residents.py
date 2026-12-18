"""Run from the repository root with python3 -B -m unittest research.live.test_residents."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import residents as live


class FieldStudy(unittest.TestCase):
    def test_polling_ends_when_the_forest_is_lost_or_replaced(self):
        for final in ({"over": "Ash"}, {"expired": True}):
            with patch.object(live, "api", side_effect=[{"issue": 1}, final]), patch.object(live.time, "sleep") as wait:
                self.assertEqual(live.move("mark", "say", text="gather wood"), final)
                wait.assert_not_called()

    def test_restart(self):
        with tempfile.TemporaryDirectory() as root, patch.object(live, "ROOT", Path(root)), patch.object(
            live, "SAVE", Path(root) / "local"
        ):
            roster = [live.new_resident() for _ in range(6)]
            self.assertTrue(all(not r["known"] for r in roster))
            live.observe(0, roster)
            sample = json.loads((live.ROOT / "observations.jsonl").read_text())
            self.assertEqual(sample["changes_by_title"], {})
            self.assertEqual(len(sample["resident_discovery"]), 6)
            roster[0].update(known=["Elsewhere"], next=600)
            live.save(roster)
            with patch.object(live, "new_resident", side_effect=AssertionError), patch.object(
                live.time, "time", return_value=300
            ), patch.object(live, "visit") as visit, patch.object(
                live.time, "sleep", side_effect=KeyboardInterrupt
            ):
                with self.assertRaises(KeyboardInterrupt):
                    live.run()
                self.assertEqual(
                    visit.call_args.args[0], json.loads((live.ROOT / "residents.json").read_text())[1]
                )
                self.assertEqual(json.loads((live.ROOT / "residents.json").read_text())[0], roster[0])

    def test_sign_requires_a_merged_receipt(self):
        for status in ("refused", "merged"):
            r = dict(live.new_resident(), mark="home", visits=2, known=["Brook"], posted=False)
            here = dict(here=[], ecology=dict(supplied_by="Brook"))
            with patch.object(live, "api", side_effect=[dict(mark="home"), here]), \
                 patch.object(live.RNG, "random", return_value=0), \
                 patch.object(live, "move", return_value=dict(receipt=dict(status=status))) as move:
                live.visit(r)
            move.assert_called_once_with("home", "command", text="leave a sign pointing to Brook")
            self.assertEqual(r["posted"], status == "merged")

    def test_guess_then_bring(self):
        r = dict(live.new_resident(), mark="home", guesses=["River"], posted=False)
        here = dict(here=[], ecology=dict(need="water", supplied_by=None))
        found = dict(neighbours=[dict(ecology=dict(offer="water"))])
        with patch.object(
            live, "api", side_effect=[dict(mark="home"), here, found, found]
        ), patch.object(live, "move") as move:
            live.visit(r)
        self.assertEqual((r["known"], r["attempts"], r["hits"]), (["River"], 1, 1))
        move.assert_called_once_with("home", "say", text="bring water from River")

    def test_no_free_text_or_stale_meaning(self):
        r = dict(
            live.new_resident(), mark="home", visits=2, posted=True, known=["Wood"], wishes=["bench"]
        )
        here = dict(here=["sign"], sign={"text": "build a fire pit"}, ecology=dict(supplied_by="Wood"))
        replies = [dict(mark="home"), here, dict(memory=dict(words="oakrest"))]
        with patch.object(live, "api", side_effect=replies), patch.object(
            live, "move", return_value=dict(reading="changed", reply="“oakrest” means build a fire pit.")
        ) as move, patch.object(live, "learn"):
            live.visit(r)
        move.assert_called_once_with("home", "preview", text="oakrest")

    def test_borrowing_uses_the_reviewed_actions_even_if_the_line_changes(self):
        build = {"tool": "build", "thing": "bench"}
        for steps, accepted in (([build], True), ([build, build], False),
                                ([{"tool": "clear", "thing": "bench"}], False)):
            with self.subTest(steps=steps):
                resident = dict(live.new_resident(), mark="here", visits=1, posted=True,
                                known=["Brook"], wishes=["bench"])
                replies = [dict(mark="here"), dict(here=[], ecology=dict(supplied_by="Brook")),
                           dict(memory=dict(words="oakrest"))]
                preview = dict(reading="reviewed", reply="A place to sit.", steps=steps)
                with patch.object(live, "api", side_effect=replies), patch.object(
                    live, "move", return_value=preview
                ) as move, patch.object(live, "learn"):
                    live.visit(resident)
                if accepted:
                    move.assert_called_with("here", "say", text="oakrest", reading="reviewed")
                else:
                    move.assert_called_once_with("here", "preview", text="oakrest")
