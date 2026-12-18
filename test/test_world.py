"""Clearing rules, isolated drafts and restart recovery."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import actions
import chronicle
from world import World, check, fire, logs, valid_sign
from fixtures import execute, plan


class Forest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = World(Path(tmp.name))
        for player in ("Ana", "Bo", "Cy", "Di"):
            self.w.join(player)

    def test_a_fire_in_the_brush_is_the_end(self):
        safe = plan("birch clearing", ("clear", "brush"), ("build", "fire pit"), ("build", "tent"))
        self.assertFalse(execute(self.w, safe))
        unlit = plan("pine clearing", ("build", "bench"))
        self.assertFalse(execute(self.w, unlit))
        self.assertNotIn("caught", unlit)
        self.assertFalse(self.w.over())

        self.assertTrue(execute(self.w, plan("pine clearing", ("build", "stones"), ("build", "fire pit"))))
        self.assertEqual(self.w.over()["places"], 4)
        self.assertIn("brush", self.w.over()["caught"])
        self.w.regrow()
        self.assertFalse(self.w.over())
        self.assertEqual((self.w.clearings(), self.w.current()), ([], []))
        self.w.join("Ana")
        self.assertEqual([c["name"] for c in self.w.clearings()], ["pine clearing"])

    def test_further_in_there_is_more_to_catch(self):
        for n in range(14):
            self.w.join(f"p{n}")
        light = ("clear", "brush"), ("build", "fire pit")
        wild = {c["name"]: c["things"] for c in self.w.clearings() if c["things"] != ["brush"]}
        self.assertEqual(wild, {
            "far pine clearing": ["branches", "brush"],
            "little pine clearing": ["branches", "brush"],
            "little old barn": ["hay", "brush"],
        })
        self.assertFalse(execute(self.w, plan("far old barn", *light)))
        self.assertTrue(execute(self.w, plan("far pine clearing", *light)))
        self.assertIn("branches", self.w.over()["caught"])

    def test_clearing_title_survives_build_undo_and_restart(self):
        before = self.w.of("Ana")
        self.assertEqual(self.w.name_clearing("Ana", "  E\u0301toile   &  Pine "), "Étoile & Pine")
        for name in ("", "éTOILE & pine", "x" * 29, "<svg>", "hi\u202e", "...."):
            with self.assertRaises(ValueError):
                self.w.name_clearing("Bo", name)
        self.assertFalse(self.w.failed)
        self.assertEqual(self.w.of("Bo")["title"], "Bo")
        self.assertEqual(self.w.of("Ana"), dict(before, title="Étoile & Pine", aliases=["Ana"]))
        self.assertFalse(self.w.issues)
        issue = plan(before["name"], ("build", "sign"))
        self.assertFalse(execute(self.w, issue))
        self.w.name_clearing("Ana", "Star Hollow")
        self.w.undo(issue)
        self.assertEqual(World(self.w.root).of("Ana"), dict(before, title="Star Hollow", aliases=["Étoile & Pine", "Ana"]))
        self.assertEqual(self.w.of("Bo")["name"], "birch clearing")

    def test_title_belongs_to_one_forest(self):
        self.w.name_clearing("Ana", "Ash")
        self.assertTrue(execute(self.w, plan("pine clearing", ("build", "fire pit"))))
        self.w.regrow()
        self.assertEqual(self.w.join("Bo")["title"], "Bo")
        self.assertEqual(self.w.name_clearing("Bo", "Ash"), "Ash")

    def test_the_forest_can_change_during_a_build(self):
        issue = plan("birch clearing", ("build", "bench"), ("build", "fire pit"))

        def join_during_build(issue, draft):
            self.w.join("Eli")
            return actions.apply(issue, draft)

        self.assertTrue(execute(self.w, issue, join_during_build))
        self.assertTrue(self.w.of("Eli"))

    def test_failed_draft_is_discarded(self):
        def interrupt(issue, draft):
            draft["things"].append("bench")
            raise RuntimeError("interrupted")

        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            execute(self.w, plan("pine clearing"), interrupt)
        self.assertEqual(self.w.named("pine clearing")["things"], ["brush"])

    def test_identity_change_and_stale_draft_are_refused(self):
        issue = self.w.add_issue(plan("pine clearing"))
        self.assertTrue(self.w.build(issue, lambda _, c: dict(c, name="birch clearing")))
        def rename(_, draft):
            self.w.name_clearing("Ana", "Auburn")
            return dict(draft, things=["bench"])
        self.assertTrue(self.w.build(issue, rename))
        self.assertEqual(self.w.find("Auburn")["things"], ["brush"])
        self.assertEqual(self.w.named("birch clearing")["things"], ["brush"])

    def test_hidden_characters_are_invalid_in_signs(self):
        self.assertFalse(valid_sign({"text": "left\u202eright"}))

    def test_sign_limit_and_legacy_inscriptions(self):
        for field in ("text", "to"):
            self.assertTrue(valid_sign({field: "é" * 28}))
            self.assertFalse(valid_sign({field: "é" * 29}))
        prior = {"things": ["sign"], "sign": {"text": "x" * 120}}
        self.assertFalse(check(prior, dict(prior, things=["sign", "bench"])))
        self.assertIn("invalid sign", check(prior, dict(prior, sign={"text": "y" * 29})))
        self.assertFalse(check(prior, dict(prior, sign={"text": "y" * 28})))

    def test_the_forest_has_no_end(self):
        for n in range(100): self.w.join(f"p{n}")
        self.assertEqual(len({c["name"] for c in self.w.clearings()}), 104); self.assertTrue(self.w.free())

    def test_what_is_read_is_what_is_on_disk(self):
        self.w.join("Agent 1"); self.w.clearings()[0]["things"].append("bench")  # a reader's copy is its own
        self.assertEqual(World(self.w.root).clearings(), self.w.clearings()); self.assertNotIn("agent", self.w.of("Agent 1"))

    def test_tending_and_return(self):
        name = "pine clearing"
        execute(self.w, plan(name, ("clear", "brush"), ("build", "log pile"), ("build", "fire pit"), ("build", "tent")))
        c = self.w.named(name)
        for age, stage in [(0,"blazing"), (119,"blazing"), (120,"burning"), (419,"burning"),
                           (420,"embers"), (1019,"embers"), (1020,"cold"), (86400,"cold")]:
            self.assertEqual(fire(c, c["fed"] + age), stage)
        self.assertEqual(logs(c), 3)
        for left in (2, 1, 0):
            issue = plan(name, ("feed", "log"))
            before = self.w.named(name)
            self.assertFalse(execute(self.w, issue))
            after = self.w.named(name)
            self.assertEqual(after["tended"], 3 - left)
            self.assertEqual(logs(after), left)
            self.assertEqual(fire(after), "blazing")
        self.w.undo(issue)
        self.assertEqual(self.w.named(name), before)
        self.assertEqual(World(self.w.root).named(name), before)

    def test_sign_inscriptions_survive_reloads_and_undo(self):
        name = "pine clearing"
        def write(sign):
            issue = plan(name, ("build", "sign"))
            issue["steps"][0]["sign"] = sign
            self.assertFalse(execute(self.w, issue))
            return issue
        first = write({"to": "Mosswood"})
        self.assertIn("Mosswood", chronicle.passage(first))
        edit = write({"text": "Please bring wood."})
        self.assertEqual(edit["before"], edit["after"])
        self.assertNotIn("Please bring wood.", chronicle.passage(edit))
        self.assertEqual(World(self.w.root).named(name)["sign"], {"text": "Please bring wood."})
        self.assertFalse(chronicle.passage(write({"text": "Please bring wood."})))
        self.w.undo(edit)
        self.assertEqual(self.w.named(name)["sign"], {"to": "Mosswood"})
        clear = plan(name, ("clear", "sign"))
        self.assertFalse(execute(self.w, clear))
        self.assertNotIn("sign", self.w.named(name))
        self.w.undo(clear)
        self.assertEqual(World(self.w.root).named(name)["sign"], {"to": "Mosswood"})

    def test_sky_does_not_change_the_fire(self):
        name = "pine clearing"
        execute(self.w, plan(name, ("clear", "brush"), ("build", "fire pit"), ("build", "log pile"), ("feed", "log")))
        before = self.w.named(name)
        issue = plan(name, ("build", "mist"), ("build", "aurora"))
        self.assertFalse(execute(self.w, issue))
        self.assertEqual(World(self.w.root).named(name), dict(before, mist=True, aurora=True))
        self.w.undo(issue)
        self.assertEqual(self.w.named(name), before)

    def test_undo(self):
        issue = plan("birch clearing", ("build", "bench"))
        execute(self.w, issue)
        self.assertTrue(self.w.undo(issue))
        self.assertEqual(self.w.named("birch clearing")["things"], ["brush"])


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.w = World(self.root)
        self.w.join("Ana")

    def test_failed_queue_write_never_becomes_a_pending_turn(self):
        with patch.object(self.w, "_replace", side_effect=OSError), self.assertRaises(OSError):
            self.w.add_issue(dict(plan("pine clearing"), status="open"))
        self.assertEqual(self.w.current(), [])
        execute(self.w, plan("pine clearing", ("build", "bench")))
        self.assertEqual([(i["id"], i["status"]) for i in World(self.root).issues], [(1, "merged")])

    def test_crash_after_installing_clearing(self):
        issue = plan("pine clearing", ("build", "mist"))
        issue["status"] = "building"
        replace = self.w._replace
        def interrupt(path, value):
            if path.name == "issues.json" and self.w.journal.exists():
                raise OSError("interrupted between files")
            replace(path, value)
        with patch.object(self.w, "_replace", interrupt), self.assertRaises(OSError):
            execute(self.w, issue)
        self.assertTrue(self.w.failed)
        self.assertTrue(self.w.journal.exists())
        self.assertTrue(json.loads((self.root / "clearings/pine-clearing.json").read_text())["mist"])
        for _ in range(2):
            reopened = World(self.root)
            self.assertEqual(len(reopened.issues), 1)
            restored = reopened.issues[0]
            self.assertEqual(restored["status"], "merged")
            self.assertEqual(restored["hearth_after"], {"mist": True})
            self.assertTrue(reopened.of("Ana")["mist"])
            self.assertFalse(reopened.journal.exists())
        reopened.undo(restored)
        self.assertNotIn("mist", World(self.root).of("Ana"))

    def test_interrupted_worker_is_not_replayed(self):
        for status in ("open", "building"):
            self.w.add_issue(dict(plan("pine clearing", ("build", "mist")), status=status))
        reopened = World(self.root)
        self.assertNotIn("mist", reopened.of("Ana"))
        for i in reopened.current():
            self.assertEqual(i["status"], "refused")
            self.assertTrue(i["line"] and i["interrupted"])

    def test_opening_an_old_place_requires_no_player_record(self):
        c = self.w.of("Ana")
        c.pop("ref")
        c.update(owner="Past keeper", title="Quiet Bend")
        self.w.keep(c)
        old = World(self.root)
        self.assertNotIn("owner", old.find("quiet bend"))
        old.name_clearing("Quiet Bend", "Moon Bend")
        self.assertEqual(World(self.root).find("quiet bend")["title"], "Moon Bend")
        self.assertFalse((self.root / "keys.json").exists())
        self.assertFalse((self.root / "players.json").exists())

    def test_unnamed_place_does_not_take_an_existing_title(self):
        c = self.w.of("Ana")
        c.pop("ref")
        c.pop("title")
        self.w.keep(dict(c, owner="A former keeper"))
        self.w.join("Birch")
        self.w.name_clearing("Birch", "Moon Bend")
        self.w.keep(dict(self.w.of("Birch"), aliases=["Pine Clearing"]))
        old = World(self.root)
        self.assertEqual(old.find("pine clearing")["name"], "birch clearing")
        self.assertEqual(old.find("pine clearing 2")["name"], "pine clearing")
        self.assertNotIn("owner", old.find("pine clearing 2"))

    def test_regrowth_replaces_same_path(self):
        self.w.join("Bo")
        execute(self.w, plan("pine clearing", ("build", "fire pit")))
        with patch.object(self.w, "_finish", side_effect=OSError), self.assertRaises(OSError):
            with self.w.batch():
                self.w.regrow()
                self.w.join("Cy")
        reopened = World(self.root)
        self.assertEqual([c["ref"] for c in reopened.clearings()], ["Cy"])
        self.assertFalse(reopened.current())
