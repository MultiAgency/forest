"""Host-side checks without network access."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import nullcontext
from unittest.mock import Mock, patch

from research.twelve.analyze import validate_attempts, validate_outcomes, validate_reliability, validate_visits
from research.twelve.run import decide, messages, resolve, study


class Decisions(unittest.TestCase):
    def setUp(self):
        self.obs = dict(look={"ideas": {"1": "gather wood"}}, response={}, lesson_only=False)
        self.item = dict(id="0-A-1-transfer-1", obs=self.obs)

    def test_formats_follow_current_decision(self):
        def prompt():
            return messages(self.obs)[0]["content"]
        self.assertIn('"choose"', prompt())
        self.assertNotIn('"remember"', prompt())
        self.obs["look"] = {"parts": {"1": "gather wood"}}
        self.obs["response"] = {"ask": True}
        self.assertIn('"teach":[', prompt())
        self.assertNotIn('"choose"', prompt())
        self.obs.update(response={"confirm": True}, lesson_only=True)
        self.assertIn('"move":"save"', prompt())
        for invalid in ('"move":"confirm"', '"choose"', '"move":"say"', '"teach"'):
            self.assertNotIn(invalid, prompt())

    def test_name_limit_is_specific_to_invention(self):
        self.obs["look"]["sequence"] = "plant flowers, then gather wood"
        text = messages(self.obs)[0]["content"]
        self.assertIn("1–60 characters for names with invent and remember", text)
        self.assertIn("1–200 for other text", text)
        self.assertNotIn("1–60", messages(self.obs, legacy=True)[0]["content"])
        for key, move in (("remember", {}), ("text", {"move": "invent"})):
            move[key] = "a" * 60
            self.assertEqual(resolve(move, self.obs)["move"], "invent")
            move[key] += "a"
            with self.assertRaisesRegex(ValueError, "name"):
                resolve(move, self.obs)
        self.assertEqual(resolve({"move": "say", "text": "a" * 200}, self.obs)["move"], "say")

    def test_pilot_rejects_an_over_budget_batch_before_asking(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(63):
                (root / f"prior-{i}.call").touch()
            ask = Mock()
            with patch("research.twelve.run.worker", return_value=nullcontext(
                    ({"items": [self.item]}, Mock()))) as worker:
                with self.assertRaisesRegex(RuntimeError, "budget exhausted"):
                    study(root, 64, ask=ask)
            worker.assert_called_once_with("research/twelve/forest.py", "--reliability")
            ask.assert_not_called()

    def test_reservation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ask = Mock(side_effect=[TimeoutError(), ({"choose": 1}, {"total_tokens": 90})])
            for _ in range(2):
                self.assertEqual(decide(self.item, root, ask), dict(move="say", text="gather wood"))
            self.assertEqual(len(list(root.glob("*.call"))), 2)
            self.assertEqual(ask.call_count, 2)
            self.assertEqual(ask.call_args_list[0], ask.call_args_list[1])
            self.assertEqual(ask.call_args.kwargs, dict(attempts=1))

    def test_retry_repairs_only_the_format_and_replays_without_calls(self):
        from provider import InvalidModelReply
        for reason, bad in (("truncated", InvalidModelReply("truncated")),
                            ("phase", ({"move": "confirm"}, {})),
                            ("text", ({"move": "say", "text": ""}, {})),
                            ("selection", ({"choose": 88}, {})),
                            ("choice", ({"choose": 1, "move": "save"}, {}))):
            with self.subTest(reason=reason), TemporaryDirectory() as tmp:
                ask = Mock(side_effect=[bad, ({"choose": 1}, {})])
                for _ in range(2):
                    self.assertEqual(decide(self.item, Path(tmp), ask)["text"], "gather wood")
                self.assertEqual(ask.call_count, 2)
                first, second = [c.args[0] for c in ask.call_args_list]
                self.assertEqual(first[1], second[1])
                self.assertNotEqual(first[0], second[0])
                record = json.loads(next(Path(tmp).glob("*-1.json")).read_text())
                self.assertEqual(record["error"], reason)

    def test_incomplete(self):
        with TemporaryDirectory() as tmp:
            ask = Mock(return_value=({"choose": 3}, {}))
            for _ in range(2):
                self.assertIsNone(decide(self.item, Path(tmp), ask))
            self.assertEqual(ask.call_count, 2)

    def test_lesson_only(self):
        self.obs.update(lesson_only=True, response={"confirm": True})
        for op in ("confirm", "say", "wait", "leave"):
            with self.assertRaises(ValueError):
                resolve(dict(move=op, text="hello"), self.obs)
        self.assertEqual(resolve(dict(move="save"), self.obs), dict(move="save"))

    def test_free_form(self):
        text = "gather wood, then wear silver"
        self.assertEqual(resolve(dict(move="say", text=text), self.obs)["text"], text)


class Counterfactuals(unittest.TestCase):
    def test_both_protocols_check_the_recorded_outcome(self):
        for name, validate in (("events", validate_visits), ("reliability", validate_reliability)):
            data = json.loads(Path(__file__).with_name(name + ".json").read_text())
            validate(data)
            for field in ("success", "loss", "recovered"):
                with self.subTest(protocol=name, field=field):
                    visit = next(v for v in data["visits"] if v["loss"] and not v["missing"])
                    visit[field] = not visit[field]
                    with self.assertRaisesRegex(ValueError, "Outcome"):
                        validate(data)
                    visit[field] = not visit[field]

    def test_interrupted_visit_is_missing_even_with_a_live_fire(self):
        visit = dict(branch="0-A-1", stage="transfer", initial={"fire": "cold"},
                     events=[{"after": {"fire": "burning"}}], missing=True,
                     success=None, loss=False, recovered=False)
        validate_outcomes([visit])
        visit["success"] = True
        with self.assertRaisesRegex(ValueError, "Outcome"):
            validate_outcomes([visit])

    def test_both_ledgers_reject_missing_or_unearned_retries(self):
        for name, budget in (("events", 736), ("reliability", 64)):
            with self.subTest(protocol=name):
                data = json.loads(Path(__file__).with_name(name + ".json").read_text())
                attempts = data["attempts"]
                first = next(k for k, a in attempts.items() if k.endswith("-1") and "error" not in a)
                retry = first[:-1] + "2"
                attempts[retry] = {"tokens": 1}
                with self.assertRaisesRegex(ValueError, "Unexpected requests"):
                    validate_attempts(data, budget)
                del attempts[retry]
                attempts[first] = {"error": "interrupted"}
                with self.assertRaisesRegex(ValueError, "Missing or duplicate request"):
                    validate_attempts(data, budget)

    def test_costs_include_failed_attempts_without_imputing_missing_usage(self):
        from research.twelve.analyze import successor_costs

        visit = dict(stage="transfer", arm="A", branch="0-A-0", events=[], missing=True, success=None)
        attempts = {"0-A-0-transfer-1-1": dict(tokens=52, error="truncated"),
                    "0-A-0-transfer-1-2": dict(error="interrupted"),
                    "0-A-0-retention-1-1": dict(tokens=100)}
        costs = successor_costs(dict(visits=[visit], attempts=attempts))["transfer", "A"]
        self.assertEqual((costs["assigned"], costs["decisions"], costs["requests"]), (1, 1, 2))
        self.assertEqual((costs["completed"], costs["goals"], costs["tokens"], costs["unknown"]), (0, 0, 52, 1))

    def test_recorded_ledger_rejects_a_duplicate_condition(self):
        data = json.loads(Path(__file__).with_name("events.json").read_text())
        data["visits"][0] = data["visits"][1]
        with self.assertRaisesRegex(ValueError, "assignments"):
            validate_visits(data)

    def test_preserve_action_boundaries(self):
        from research.twelve.analyze import pair

        brush = {"tool": "clear", "thing": "brush"}
        pit = {"tool": "build", "thing": "fire pit"}
        for hazard in ("hay", "branches"):
            clear = {"tool": "clear", "thing": hazard}
            self.assertEqual(pair(hazard, [[brush, pit]]), (True, False))
            self.assertEqual(pair(hazard, [[brush, pit], [clear]]), (True, False))
            self.assertEqual(pair(hazard, [[brush, pit, clear]]), (True, True))
            self.assertEqual(pair(hazard, []), (False, False))
