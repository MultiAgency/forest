"""Fault injection and study invariants. No provider, server or API key."""
import csv
import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

import provider
from research.ten import run


def opening():
    return dict(words="lesson", meaning="step one, then step two",
                witness=dict(words="lesson", place="Brook", line="Someone added a bench."),
                look=dict(ideas=["step one", "lesson", "step two"], phrases=["lesson"],
                          parts=["step one", "step two", "lesson"]))


class Study(unittest.TestCase):
    def test_only_evidence_differs(self):
        rows = []
        for arm in run.ARMS:
            row = opening()
            obs = run.observation(row, run.encounter(row, arm), 2, 0, "")
            self.assertEqual(set(obs["look"]["ideas"].values()), {"step one","step two","lesson"})
            obs.pop("encounter")
            rows.append(obs)
        self.assertEqual(rows[0], rows[1])
        self.assertEqual(rows[1], rows[2])

    def test_provider_diagnostics(self):
        for text, finish, reason in [(None,"stop","empty_content"), ("no","stop","missing_object"),
                                     ("{","length","truncated"), ("{bad}","stop","invalid_object")]:
            response = dict(choices=[dict(message=dict(content=text), finish_reason=finish)],
                            usage=dict(total_tokens=23))
            with self.assertRaisesRegex(provider.InvalidModelReply, reason) as problem:
                provider.model_reply(response)
            self.assertEqual(problem.exception.usage["total_tokens"], 23)
        self.assertEqual(provider.model_reply(dict(choices=[dict(message=dict(content='{"choose":1}'))]))[0],
                         {"choose":1})

    def test_faults_with_the_previous_frequencies_preserve_each_pending_decision(self):
        with (run.ROOT / "research/nine/events.csv").open() as f:
            failed = [r for r in csv.DictReader(f) if r["error"]]
        self.assertEqual(len(failed), 14)
        for r in failed:
            with self.subTest(tag=r["run"], turn=r["turn"]):
                row = opening()
                if r["error"] == "ValueError":
                    self.assertEqual(r["options"], "[]")
                    row["reply"] = dict(ask=True, reply="What does it mean?")
                obs = run.observation(row, {}, 1, 0, "")
                record, attempts = [], []
                def request(messages):
                    attempts.append(messages[1]["content"])
                    if len(attempts) == 1:
                        if r["error"] == "ConnectionResetError":
                            raise ConnectionResetError()
                        if r["error"] == "AttributeError":
                            return provider.model_reply(dict(choices=[dict(message=dict(content=""))]))
                        return {"choose":1}, {}
                    return ({"teach":[1]} if row.get("reply") else {"choose":1}), {}
                move, _ = run.decision(obs, request, record.append)
                self.assertEqual(attempts, [json.dumps(obs)] * 2)
                self.assertIn("error", record[0])
                self.assertEqual(move["move"], "teach" if row.get("reply") else "say")

    def test_explicit_review_only_and_no_synthetic_wait_on_failure(self):
        row = opening()
        row["reply"] = dict(confirm=True, definition="step one")
        obs = run.observation(row, {}, 0, 6, "")
        self.assertTrue(obs["lesson_only"])
        for choice in ({"move":"confirm"}, {"choose":1}, {"move":"say","text":"yes"}, {"move":"save","choose":1}):
            with self.assertRaises(ValueError):
                run.resolve(choice, obs)
        self.assertEqual(run.resolve(dict(move="save"), obs)["move"], "save")
        record = []
        with self.assertRaises(RuntimeError):
            run.decision(obs, lambda messages: (dict(choose=1), {}), record.append)
        self.assertEqual(len(record), 2)

    def test_cap_includes_recovery_requests(self):
        def exhaust(arm, block, request, log):
            for _ in range(25):
                request([])
        with TemporaryDirectory() as tmp, patch.dict("os.environ", NEAR_API_KEY="offline"), \
                patch.object(run, "run", side_effect=exhaust), patch.object(provider, "ask") as ask:
            path = Path(tmp)/"test"
            with self.assertRaises(RuntimeError):
                run.pilot(1, 24, path)
            self.assertEqual(ask.call_count, 24)
            self.assertTrue(all(c.kwargs == {"attempts":1} for c in ask.call_args_list))
