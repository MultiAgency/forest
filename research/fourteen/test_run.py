"""No network or model key required."""
import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import provider
from research.fourteen.run import DIRECT
from research.twelve.run import decide, messages, resolve


class Reliability(unittest.TestCase):
    def test_improved_block(self):
        from research.fourteen.analyze import compare
        root = Path(__file__).parent
        result = compare(*(json.loads((root / name).read_text())
                           for name in ("revised.json", "improved.json")))["revised"]
        self.assertEqual((result["completed"], result["valid"], result["requests"]), (11, 61, 64))
        self.assertEqual((result["lesson_turns"], result["lessons"]), (2, 0))
        self.assertEqual((result["goals"], result["losses"]), (3, 2))
        self.assertEqual(result["consulted"] + result["direct"] + result["combined"], 0)

    def test_rejects_contradictory_clearing_records(self):
        from research.fourteen.analyze import summary
        data = json.loads(Path(__file__).with_name("improved.json").read_text())
        visit = next(v for v in data["visits"] if v["branch"] == "flowers-familiar" and v["stage"] == "language")
        final = next(e["after"] for e in reversed(visit["events"]) if "after" in e)
        for state, change in ((final, dict(lit=False)), (final, dict(fire=None)),
                              (final, dict(logs=0)), (visit["initial"], dict(lit=True))):
            with self.subTest(change=change), patch.dict(state, change), self.assertRaises(ValueError):
                summary(data)

    def test_naming_opportunity_is_distinct_from_naming(self):
        from research.fourteen.naming import classify
        obs = dict(look={"sequence": ["a", "b"]}, response={}, lesson_only=False)
        self.assertEqual(classify(obs, {"move": "wait"}), ["sequence_available"])
        self.assertIn("name_sequence", classify(obs, {"move": "invent", "sequence": True}))
        self.assertIn("name_recent", classify(obs, {"move": "say", "text": "Call that bloomwood."}))
        obs["response"]["ask"] = True
        self.assertEqual(classify(obs, {"move": "teach"}), ["asked_to_teach"])

    def test_revised_block(self):
        from research.fourteen.analyze import compare
        root = Path(__file__).parent
        revised = json.loads((root / "revised.json").read_text())
        result = compare(json.loads((root / "events.json").read_text()), revised)["revised"]
        self.assertEqual((result["completed"], result["valid"], result["requests"]), (12, 81, 82))
        self.assertEqual((result["consulted"], result["woven"]), (0, 1))
        self.assertEqual(result["failures"], {"text": 1})

    def test_descendant_effect_across_study_sites(self):
        from actions import resolve as apply_steps
        from language import describe
        from world import unsettled
        root = Path(__file__).parent
        data = json.loads((root / "revised.json").read_text())
        lesson, = [e["lesson"] for v in data["visits"] for e in v["events"]
                   if e.get("lesson", {}).get("woven")]
        origin = json.loads((root.parent / "thirteen/events.json").read_text())
        parent = next(e["lesson"] for e in origin["forests"]["1-C"]["events"] if "lesson" in e)
        for index in (0, 6):
            place = unsettled(index)
            steps = [dict(tool=t, thing=item, place=place["name"]) for t, item in (
                ("build", "flowers"), ("clear", "hay"), ("build", "flowers"), ("build", "log pile"))]
            self.assertEqual(describe(steps), lesson["meaning"])
            self.assertEqual(describe(steps[2:]), parent["meaning"])
            now = 1800000000
            sites = [place] if index else [place, apply_steps(place, steps[2:], now)]
            for site in sites:
                self.assertEqual(apply_steps(site, steps, now), apply_steps(site, steps[2:], now))

    def test_default_template_only(self):
        for options in ({}, {"endpoint": "https://local.invalid"}, {"model": "other"}):
            response = {"choices": [{"message": {"content": '{"choose":2}'}, "finish_reason": "stop"}]}
            with patch.dict("os.environ", NEAR_API_KEY="fixture"), patch(
                "urllib.request.urlopen", return_value=BytesIO(json.dumps(response).encode())
            ) as call:
                move, _ = provider.ask([], attempts=1, **options)
            self.assertEqual(move, {"choose": 2})
            body = json.loads(call.call_args.args[0].data)
            if options:
                self.assertNotIn("chat_template_kwargs", body)
            else:
                self.assertEqual(body["chat_template_kwargs"], {"thinking": False, "enable_thinking": False})
            self.assertEqual(body["max_tokens"], 4000)

    def test_no_execution_from_partial_or_hidden_output(self):
        for finish, content in (("length", '{"move":"confirm"}'), ("stop", "")):
            message = dict(content=content, reasoning_content='{"move":"save"}')
            with self.assertRaises(provider.InvalidModelReply):
                provider.model_reply({"choices": [dict(message=message, finish_reason=finish)]})

    def test_invalid_invention_gets_one_retry_and_never_auto_casts(self):
        obs = dict(inherited="bloomwood", look={}, response={}, lesson_only=False)
        item = dict(id="example", obs=obs)
        for text in ("Bloomwood.", "gather wood, then plant flowers", "x" * 61):
            with TemporaryDirectory() as temp:
                ask = Mock(side_effect=[({"move": "invent", "text": text}, {}), ({"move": "leave"}, {})])
                self.assertEqual(decide(item, Path(temp), ask, DIRECT), {"move": "leave"})
                self.assertIn("new name", ask.call_args.args[0][0]["content"])
                self.assertEqual(ask.call_count, 2)
        self.assertEqual(resolve(dict(move="say", text="bloomwood"), obs)["move"], "say")
        self.assertEqual(resolve(dict(move="invent", text="greenwood"), obs)["move"], "invent")

    def test_unwanted_lesson_has_exit_and_free_speech_remains(self):
        obs = dict(response={"ask": True}, look={"parts": {1: "gather wood"}}, lesson_only=False)
        self.assertIn('"move":"cancel"', messages(obs, DIRECT)[0]["content"])
        self.assertEqual(resolve({"move": "cancel"}, obs), {"move": "cancel"})
        self.assertEqual(resolve({"teach": [1]}, obs)["text"], "gather wood")
        obs.update(response={}, look={"ideas": {1: "gather wood"}})
        speech = dict(move="say", text="quiet valley, then wear green")
        self.assertEqual(resolve(speech, obs), speech)
