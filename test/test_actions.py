"""Action resolution."""
import unittest
from unittest.mock import patch
import actions
import chronicle
import world
from world import CannotTend, Change, check
from fixtures import plan


class ActionSelection(unittest.TestCase):
    def test_hazards_can_only_be_cleared(self):
        for index, item in ((0, "brush"), (6, "branches"), (16, "hay")):
            site = world.unsettled(index)
            cleared = actions.resolve(site, plan("home", ("clear", item))["steps"], 10)
            self.assertNotIn(item, cleared["things"])
            self.assertFalse(check(site, cleared))
            self.assertTrue(check(cleared, site))
            with self.assertRaises(CannotTend):
                actions.resolve(cleared, plan("home", ("build", item))["steps"], 10)

    def test_all_agent_changes_share_one_speaker(self):
        story = chronicle.passage(dict(agent=True, before=["brush"], after=["bench"]))
        self.assertEqual(story, "An agent cleared the brush. An agent added a bench.")

    def test_all_seasonal_needs_renew_and_deliveries_do_not_stack(self):
        for i in range(6):
            c = world.unsettled(i)
            local = world.ecology(c, 100)
            step = dict(tool="supply", thing=local["need"], source="Ann", until=local["renews"])
            after = actions.resolve(c, [step], 100)
            self.assertIn(world.ECOLOGY[c["terrain"]][3], after["things"])
            self.assertEqual(world.ecology(after, 101)["supplied_by"], "Ann")
            with self.assertRaises(CannotTend):
                actions.resolve(after, [step], 101)
            with self.assertRaises(CannotTend):
                actions.resolve(c, [step], local["renews"])
            self.assertIsNone(world.ecology(after, local["renews"])["supplied_by"])

    def test_offer_expires_before_a_queued_turn_spends_wood(self):
        before = {"things": ["fire pit", "log pile"], "logs": 2, "fed": 100}
        issue = plan("home", ("feed", "log"))
        issue["hearth"] = actions.hearth(before, 600)
        with patch("time.time", return_value=601):
            for changed in (dict(before, logs=1), dict(before, fed=600)):
                with self.assertRaises(CannotTend):
                    actions.apply(issue, changed)

    def test_sprig_lineage_uses_confirmed_editions(self):
        rows = [dict(revision="a", expression="aaaaaaaa"),
                dict(revision="b", expression="bbbbbbbb", woven_from=["a"]),
                dict(revision="c", expression="cccccccc", woven_from=["b"])]
        first = chronicle.sprigs(rows)
        rows.append(dict(revision="d", expression="bbbbbbbb", previous="b"))
        updated = chronicle.sprigs(rows)
        self.assertEqual(first, {r:updated[r] for r in first})
        self.assertEqual(first["a"][0], first["c"][0])
        self.assertNotEqual(first["a"][1], first["c"][1])
        self.assertEqual(updated["d"][1], first["b"][1])
        self.assertNotEqual(updated["d"][0], first["b"][0])

    def test_lichen_is_a_reversible_effect(self):
        base = {"things": ["bench"]}
        steps = plan("home", ("tint", "silver"))["steps"]
        silver = actions.resolve(base, steps, 10)
        self.assertEqual(Change(base, silver).lichen, "silver")
        self.assertFalse(Change(silver, actions.resolve(silver, steps, 11)))
        self.assertEqual(actions.resolve(silver, plan("home", ("tint", "green"))["steps"], 12), base)
        with self.assertRaises(CannotTend):
            actions.resolve(base, [*steps, {"tool": "feed", "thing": "log"}], 13)
        self.assertEqual(base, {"things": ["bench"]})
        self.assertTrue(check(base, dict(base, lichen="gold")))

    def test_order_only_changes_and_legacy_defaults(self):
        before = {"things": ["bench", "tent", "log pile"]}
        steps = plan("home", ("clear", "bench"), ("build", "bench"), ("build", "log pile"))["steps"]
        self.assertEqual(actions.resolve(before, steps, 10), before)
        issue = dict(before=before["things"], after=["tent", "log pile", "bench"], hearth_after={"logs": 3})
        self.assertFalse(Change.recorded(issue))
        self.assertEqual(chronicle.passage(issue), "")
        issue["hearth_after"]["mist"] = True
        self.assertTrue(Change.recorded(issue))
        self.assertEqual(chronicle.passage(issue), "Mist gathered.")
        issue["hearth_before"] = issue.pop("hearth_after")
        self.assertEqual(chronicle.passage(issue), "The mist faded.")

    def test_hearth_facts_survive_replay(self):
        for item, old, new, line in [
            ("log pile", {"logs": 1}, {"logs": 3}, "Someone replenished the woodpile."),
            ("fire pit", {"fed": 10}, {"fed": 20}, "Someone rekindled the fire."),
            ("fire pit", {"fed": 10}, {"fed": 10, "tended": 1}, "Someone fed the fire."),
        ]:
            with self.subTest(line=line):
                issue = dict(before=[item], after=[item], hearth_before=old, hearth_after=new)
                self.assertTrue(Change.recorded(issue))
                self.assertEqual(chronicle.passage(issue), line)

    def test_rebuilding_a_lit_pit_only_refreshes_it_when_fed(self):
        before = {"things": ["fire pit", "log pile"], "fed": 100, "logs": 2}
        steps = plan("home", ("clear", "fire pit"), ("build", "fire pit"))["steps"]
        self.assertEqual(actions.resolve(before, steps, 600), before)
        fed = actions.resolve(before, [*steps, {"tool": "feed", "thing": "log"}], 600)
        self.assertEqual((fed["fed"], fed["logs"]), (600, 1))
        self.assertEqual(actions.resolve(before, steps, 1200)["fed"], 1200)

    def test_preview_and_draft_agree(self):
        before = {"things": ["fire pit"], "fed": 100}
        issue = plan("pine clearing", ("build", "bench"), ("build", "log pile"), ("feed", "log"))
        preview = actions.resolve(before, issue["steps"], 600)
        with patch("time.time", return_value=600):
            self.assertEqual(preview, actions.apply(issue, before))
        self.assertEqual(before, {"things": ["fire pit"], "fed": 100})
        self.assertIn("bench", preview["things"])
        self.assertEqual(preview["logs"], 2)
