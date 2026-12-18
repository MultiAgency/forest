"""Offline checks of the decision boundary and analysis. No provider or Docker."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from research.common import runner
from research.nine import run
from research.nine.analyze import encounters
from research.nine.design import SCHEDULE, TAGS


class Study(unittest.TestCase):
    def test_fresh_residents_and_return(self):
        self.assertEqual(len(SCHEDULE) * len(TAGS), 105)
        look = dict(ideas=["gather wood"], phrases=[], here=["brush"], fire=None)
        stream = [dict(look=look, history=[], seed=None)]
        for i, (actor, home, _) in enumerate(SCHEDULE):
            stream.append(dict(look=look, history=[], reply={"reply":str(i)},
                               event=dict(home=home, learned=False, expression=None, outcome=None)))

        def decide(messages, attempts):
            self.assertEqual(attempts, 1)
            obs = json.loads(messages[1]["content"])
            i = len(observations)
            observations.append(obs)
            return dict(choose=1, note=f"private {i}"), {}

        observations = []
        with TemporaryDirectory() as tmp, patch.object(run, "OUT", Path(tmp)), patch.object(
            runner.subprocess, "Popen") as popen, patch.object(run, "ask", side_effect=decide):
            worker = popen.return_value.__enter__.return_value
            worker.stdout = io.StringIO("".join(json.dumps(r) + "\n" for r in stream))
            worker.wait.return_value = 0
            run.run("C1")
            self.assertEqual(len(list(Path(tmp).glob("*.call"))), 21)
            self.assertNotIn("private", (Path(tmp) / "C1.jsonl").read_text())
        for i in (0, 6, 12):
            self.assertFalse({"note", "experience", "previous_clearing", "response"} & observations[i].keys())
            self.assertEqual(observations[i]["look"]["ideas"], {"1":"gather wood"})
        self.assertEqual(observations[17]["note"], "private 5")
        self.assertEqual(len(observations[17]["previous_clearing"]), 6)
        self.assertNotIn("response", observations[17])
        self.assertNotIn("private 16", json.dumps(observations[17]))
        with self.assertRaises(ValueError):
            run.decide({"move":"save"}, observations[17], 17)

    def test_suggesting_an_existing_name_does_not_count_as_a_variation(self):
        rows = [dict(options=json.dumps(["clear the brush", "build a bench", "bench-raising"]),
                     home="Brook", actor="1", learned="0", text="bench-raising", used="",
                     move="invent", parents="", outcome="")]
        event, = encounters("I2", rows)
        self.assertEqual((event["reproposed"], event["adapted"], event["invoked"]), (1, 0, 0))

    def test_invocation_is_distinct_from_adoption(self):
        opening = dict(options=json.dumps(["clear the brush", "build a bench", "bench-raising"]),
                       learned="0", text="bench-raising", used="founder", move="say", parents="")
        visits = list(encounters("I1", [
            dict(opening, home="Vale", actor="0", outcome="unchanged"),
            dict(opening, home="Brook", actor="1", outcome="changed"),
        ]))
        self.assertEqual([v["invoked"] for v in visits], [1, 1])
        self.assertEqual([v["changed"] for v in visits], [0, 1])
