import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import agents


class Residents(unittest.TestCase):
    def test_open_names_without_examples(self):
        with patch.object(agents, "ask", return_value=({"home": "42", "guess": "桃源"}, {})) as model:
            self.assertEqual(agents.found()["guess"], "桃源")
            self.assertNotIn("Moss", str(model.call_args))
            for title in ("Mosslight", "Fernhaven", "Willowbrook", "Mosswood"):
                self.assertNotIn(title, agents.RULES)
            self.assertEqual(model.call_args.kwargs["attempts"], 1)

    def test_same_home_separate_notes_and_resume(self):
        with TemporaryDirectory() as folder, patch.object(agents, "tell"):
            seen = []

            def observe(url, body=None):
                if url.endswith("/api/enter"):
                    return {"mark": "x", "title": "Home"}
                return {"clearing": "pines", "neighbours": []}

            def decide(messages):
                seen.append(json.loads(messages[-1]["content"])["memory"])
                return {"move": "wait", "memory": "note " + str(len(seen))}, {}

            with patch.object(agents, "call", side_effect=observe), patch.object(
                agents, "decide", side_effect=decide
            ):
                for i in (0, 1, 0):
                    path = Path(folder) / f"{i}.json"
                    if not path.exists():
                        agents.store(path, {"home": "Home"})
                    agents.play("http://test", "Home", 1, "", path)
            self.assertEqual(seen, ["", "", "note 1"])

    def test_lookup_is_exact_and_visit_does_not_create(self):
        look = {"clearing": "pines"}
        calls = [{"mark": "x"}, look, {"neighbours": []}, look, {"missing": True}, look]
        moves = [({"move": m, "text": "A & B"}, {}) for m in ("find", "enter")]
        with patch.object(agents, "call", side_effect=calls) as call, patch.object(
            agents, "ask", side_effect=moves
        ), patch.object(agents, "tell"):
            agents.play("http://test", "Home", 2, "")
        self.assertTrue(call.call_args_list[2].args[0].endswith("find=A%20%26%20B"))
        self.assertFalse(call.call_args_list[4].args[1]["create"])
