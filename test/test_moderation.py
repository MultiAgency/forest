"""Public withdrawal is reversible and separate from the saved forest."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import moderation


class Withdrawal(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "private" / "terms.sqlite3"

    def test_visibility(self):
        self.assertIsNone(moderation.load(self.path))
        self.assertTrue(moderation.update("hide", "Blue   moon", self.path))
        self.assertFalse(moderation.update("hide", "blue moon", self.path))
        rule = moderation.load(self.path)
        data = dict(clearings=[dict(title="Blue Moon", aliases=["blue moon"], sign={"text":"BLUE MOON"})],
                    arrival_memory={"words":"Blue moon", "change":"Someone fed the fire here."},
                    memory={"words":"Blue moon"}, words=[{"words":"blue moon"},{"words":"moonlight"}],
                    sprigs={"Blue Moon":[1,2],"moonlight":[3,4]}, sequence="blue moon, then gather wood",
                    echoes=[[3,"They said Blue Moon","Blue Moon"]], last={"line":"Blue moon!"},
                    chapters=[{"words":[{"words":"Blue Moon"}]}], pages=[{"line":"Blue moon","words":"blue moon"}])
        public = moderation.public(rule,data)
        self.assertNotIn("blue moon",json.dumps(public).lower())
        self.assertIsNone(public["memory"])
        self.assertIsNone(public["arrival_memory"])
        self.assertIsNone(public["sequence"])
        self.assertIsNone(public["clearings"][0]["sign"])
        self.assertEqual(public["sprigs"],{"moonlight":[3,4]})
        self.assertEqual(public["words"],[{"words":"moonlight"}])
        self.assertEqual(len(public["echoes"][0]),2)
        self.assertEqual(data["memory"]["words"],"Blue moon")
        self.assertTrue(moderation.update("restore","BLUE MOON",self.path))
        self.assertIsNone(moderation.load(self.path))

    def test_pending_and_new_submissions(self):
        moderation.update("hide","dusk",self.path)
        rule = moderation.load(self.path)
        for body in ({"text":"Dusk!"},{"text":"leave a sign saying dusk"},
                     {"definition":"dusk, then gather wood"},{"question":{"words":"Dusk"}}):
            self.assertTrue(moderation.refused(rule,body))
        self.assertFalse(moderation.refused(rule,{"text":"dusky"}))
        self.assertEqual(moderation.public(rule,{"status":"dusk"}),{"status":"dusk"})

    def test_literal_matches(self):
        moderation.update("hide","café.*",self.path)
        rule = moderation.load(self.path)
        self.assertTrue(moderation.blocked(rule,"a cafe\u0301.*"))
        self.assertFalse(moderation.blocked(rule,"café nice"))
        with self.assertRaises(ValueError):
            moderation.update("hide","  ",self.path)
