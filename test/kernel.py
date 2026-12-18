"""Integration tests sharing one kernel process with a fresh world per test."""
import json
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
import actions
import agents
import chronicle
from world import World, fire, logs


class Spirit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global game
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        import game
        game.start(World(Path(root.name)))
        cls.addClassCleanup(game.stop)

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        # Reuse the engine process, never another test's taught words.
        game.WORLD = World(Path(root.name))
        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")
        # Most tests inspect the result immediately. Only the queue test needs a worker.
        self.enqueue = game.start_action
        self.enterContext(patch.object(game, "start_action", game.work))
        self.addCleanup(game.PENDING.join)
        self.talks = {}
        for name in ("Ann", "Bo", "Cy"):
            game.enter(name, create=True)

    def at(self, name):
        return self.talks.setdefault(name, game.Dialogue(name))

    def confirm(self, player):
        talk = self.at(player)
        review = talk.export(talk.question.review(), game.WORLD.of(player)) if talk.question else {}
        fresh = game.Dialogue(player, agent=talk.agent)
        answer = fresh.respond("confirm", review)
        talk.question = fresh.question
        return answer

    def undo(self, player, response):
        result = self.at(player).undo(response["issue"], response["undo"])
        self.assertEqual(game.last(player)["status"], "undone", result)
        self.assertNotIn("ask", result)
        self.assertNotIn("question", result)

    def repair(self, player):
        # Seed a failing phrase to exercise revisions independently of local Undo.
        turn = game.last(player)
        target = turn["used"][0]
        for _ in range(max(1, game.SPARK.phrase(target)["ok"])):
            game.SPARK.record([target], "failed", player)
        self.assertTrue(self.at(player).say(turn["said"])["ask"])

    def test_offline_retirement_follows_successors_and_reteaching(self):
        from stewardship import snapshot, prepare, commit
        ann = self.at("Ann")
        def teach(name, definition):
            self.assertTrue(ann.invent(name)["ask"])
            self.assertTrue(ann.teach(definition)["confirm"])
            self.assertTrue(ann.confirm(ann.question.version, try_now=False)["learned"])
        teach("moonbeam", "wear silver")
        teach("glowtime", "moonbeam, then build a bench")
        teach("duskgarden", "glowtime, then plant flowers")
        teach("riversong", "bring in the mist")
        ann.say("moonbeam")
        self.repair("Ann")
        ann.teach("wear copper")
        self.assertTrue(self.confirm("Ann")["learned"])
        self.at("Bo").say("duskgarden")
        self.assertIn("flowers", game.WORLD.of("Bo")["things"])
        root = game.WORLD.root
        before = snapshot(root)
        preview = []
        after, counts, _ = prepare(before, "forget", "Moonbeam", preview=preview.append)
        self.assertEqual(len(preview), 2)
        self.assertIn("glowtime", " ".join(preview))
        self.assertIn("duskgarden", " ".join(preview))
        self.assertNotIn("moonbeam", " ".join(preview).lower())
        self.assertEqual(counts["dependent spells"], 2)
        self.assertEqual(game.forest("Bo")["arrival_memory"]["words"], "duskgarden")
        self.assertEqual(snapshot(root), before)
        commit(root, before, after)
        game.WORLD = World(root)
        game.SPARK.load_grammar(root / "grammar.json")
        self.assertEqual(len(game.SPARK.rows()), 1)
        self.assertIn("flowers", game.WORLD.of("Bo")["things"])
        self.assertNotIn("duskgarden", json.dumps(game.book("Bo")))
        self.assertFalse(game.forest("Bo")["phrases"])
        self.assertIsNone(game.forest("Bo")["arrival_memory"])
        self.assertIn("issue", self.at("Cy").say("riversong"))
        teach("moonbeam", "plant flowers")
        self.assertIsNone(chronicle.lessons(game.WORLD)[-1]["previous"])
        self.assertNotIn("issue", self.at("Cy").say("duskgarden"))
        self.assertNotIn("bench", game.WORLD.of("Cy")["things"])
        # Erasure also covers retired records from a previous operation.
        original = snapshot(root)
        clean, _, _ = prepare(original, "erase", "moonbeam")
        self.assertNotIn("moonbeam", json.dumps(clean).lower())

    def test_offline_erasure_includes_aliases_and_nested_uses(self):
        from stewardship import snapshot, prepare, commit
        game.enter("Azurequill", create=True)
        d = self.at("Azurequill")
        for word, meaning in (("azurequill","wear copper"), ("morningdew","azurequill, then gather wood"),
                              ("softglow","bring in the mist")):
            d.invent(word)
            self.assertTrue(d.teach(meaning)["confirm"])
            self.assertTrue(d.confirm(d.question.version, try_now=False)["learned"])
        d.say("morningdew")
        d.say("leave a sign saying Look for Azurequill")
        d.say("take down the sign")
        self.at("Bo").say("leave a sign pointing to Azurequill")
        self.at("Bo").say("take down the sign")
        self.at("Cy").say("leave a sign pointing to Azurequill")
        game.name_clearing("Azurequill","New Vale")
        root = game.WORLD.root
        before = snapshot(root)
        after, counts, _ = prepare(before,"erase","AZUREQUILL")
        self.assertEqual(counts["dependent spells"],1)
        self.assertNotIn("azurequill",json.dumps(after).lower())
        commit(root,before,after)
        game.WORLD = World(root)
        game.SPARK.load_grammar(root / "grammar.json")
        self.assertIsNone(game.WORLD.find("Azurequill"))
        here = game.WORLD.find("New Vale")
        self.assertEqual(game.look("Cy")["sign"], {"to": "New Vale"})
        self.assertTrue(game.WORLD.undo(game.last("Bo")))
        self.assertEqual(game.look("Bo")["sign"], {"to": "New Vale"})
        self.assertEqual(here["lichen"],"copper")
        self.assertEqual(game.SPARK.known()[0]["by"],here["ref"])
        self.assertIn("softglow",game.forest(here["ref"])["phrases"])
        self.assertIn("issue",self.at("Bo").say("softglow"))
        self.assertNotIn("azurequill",json.dumps(game.book(here["ref"])).lower())

    def test_overlong_moves_never_run_a_prefix(self):
        d = self.at("Ann")
        first = "wear silver, then bring in the mist, then plant flowers, then pitch a tent, then hang a lantern, then hang a kettle, then hang a hammock, then hang bunting, then call the aurora, then build a fire pit"
        self.assertEqual(len(first), 200)
        for tail in ("!", ", then clear the brush"):
            self.assertTrue(d.respond("say", {"text": first + tail})["failed"])
        q = d.respond("invent", {"text": "first light"})["question"]
        self.assertTrue(d.respond("teach", dict(question=q, text=first + "!"))["failed"])
        self.assertTrue(d.respond("confirm", dict(question=q, definition=first + "!"))["failed"])
        self.assertFalse(game.WORLD.issues)
        self.assertFalse(game.SPARK.known())
        for length in (199, 200):
            self.assertIn("issue", d.respond("say", {"text":"build" + " "*(length-10) + "bench"}))

    def test_no_wild_growth_from_actions_or_inherited_slots(self):
        ann = self.at("Ann")
        ann.say("make a cozy bench")
        ann.teach("build a bench, then lay a rug")
        self.assertTrue(self.confirm("Ann")["learned"])
        bo = self.at("Bo")
        bo.say("clear the brush, then build a fire pit")
        before = game.WORLD.of("Bo")
        for item in ("hay", "brush", "branches"):
            for text in ("build the " + item, "make a cozy " + item):
                self.assertNotIn("reading", bo.preview(text))
                self.assertNotIn("issue", bo.say(text))
        self.assertEqual(game.WORLD.of("Bo"), before)
        self.assertFalse(game.WORLD.over())
        self.assertIn("issue", bo.say("make a cozy hammock"))

    def test_shared_demonstration_preserves_public_parents_and_effective_steps(self):
        ann, bo = self.at("Ann"), self.at("Bo")
        ann.say("mistfall")
        ann.teach("bring in the mist")
        self.confirm("Ann")
        bo.say("mistfall, then hang a lantern")
        draft = game.forest("Bo")["sequence"]
        self.assertEqual(draft, "mistfall, then hang a lantern")
        review = bo.respond("invent", dict(text="soft night", sequence=draft))
        self.assertTrue(bo.respond("confirm", dict(review, source="save"))["learned"])
        parent, child = chronicle.lessons(game.WORLD)
        self.assertEqual(child["woven_from"], [parent["revision"]])
        self.repair("Ann")
        ann.teach("wear copper")
        self.confirm("Ann")
        self.at("Cy").say("soft night")
        cy = game.WORLD.of("Cy")
        self.assertEqual(cy["lichen"], "copper")
        self.assertNotIn("mist", cy)
        self.assertIn("lantern", cy["things"])
        bo.say("build a bench")
        bo.say("build a bench, then pitch a tent")
        self.assertEqual(game.forest("Bo")["sequence"], "build a bench, then pitch a tent")
        bo.say("clear the brush, then build a fire pit, then gather wood")
        bo.say("add a log, then add a log")
        self.assertEqual(game.forest("Bo")["sequence"],
                         "build a bench, then pitch a tent, then clear the brush, then build a fire pit, "
                         "then gather wood, then add a log, then add a log")

    def test_resident_direction_cannot_replace_a_late_sign(self):
        with patch.object(game, "start_action") as queue:
            game.Dialogue("Ann", agent=True).say("leave a sign pointing to Bo")
        self.at("Ann").say("leave a sign saying Welcome home")
        pending = queue.call_args.args[0]
        game.work(pending)
        self.assertEqual(pending["status"], "refused")
        self.assertEqual(game.look("Ann")["sign"], {"text": "Welcome home"})
        self.at("Ann").say("leave a sign pointing to Bo")
        self.assertEqual(game.look("Ann")["sign"], {"to": "Bo"})

    def test_poll_reuses_geography_and_lessons_but_recomputes_fire(self):
        ann = self.at("Ann")
        ann.say("first glow")
        ann.teach("clear the brush, then build a fire pit")
        first = self.confirm("Ann")
        view = game.forest("Ann")
        self.assertNotIn("familiar", view)
        view["clearings"][0]["things"].clear()
        fed = game.WORLD.of("Ann")["fed"]
        with patch.object(Path, "read_text", side_effect=AssertionError("poll read disk")), \
                patch.object(game.WORLD, "clearings", side_effect=AssertionError("map rebuilt")), \
                patch("time.time", return_value=fed + 1021):
            cold = game.forest(mark=view["mark"], issue=first["issue"])
            self.assertEqual(cold["fires"], 0)
            self.assertEqual(cold["clearings"][0]["fire"], "cold")
            self.assertEqual(cold["phrases"], ["first glow"])
            self.assertIn("gather wood", cold["receipt"]["line"])
            self.assertIsNotNone(cold["receipt"]["sprig"])
            self.assertEqual(game.forest("Bo", find="Ann")["memory"]["words"], "first glow")
        self.assertEqual(World(game.WORLD.root).lessons, game.WORLD.lessons)

    def test_failure_logs_omit_drafts_and_exception_messages(self):
        output = StringIO()
        private = "unpublished words"
        ann = self.at("Ann")
        with redirect_stdout(output), redirect_stderr(output):
            self.assertTrue(ann.say(private)["ask"])
            with patch.object(game.SPARK, "validate", return_value=[private]):
                self.assertTrue(ann.teach("build a bench")["ask"])
            self.assertEqual(output.getvalue(), "")
            with patch.object(game.WORLD, "build", side_effect=ValueError(private)):
                self.at("Bo").say("build a bench")
        self.assertEqual(game.last("Bo")["status"], "refused")
        self.assertIn("ValueError", output.getvalue())
        self.assertIn("work:", output.getvalue())
        self.assertNotIn(private, output.getvalue())
        self.assertNotIn(private, json.dumps(game.WORLD.issues))

    def test_private_demonstration_uses_the_complete_reviewed_meaning(self):
        def review(request, meaning, visual=True):
            question = game.Dialogue("Ann").respond("say", {"text": request})["question"]
            result = game.Dialogue("Ann").respond("teach", dict(text=meaning, question=question, visual=visual))
            self.assertTrue(result.get("confirm"), result)
            return result

        original = game.WORLD.of("Ann")
        words = "moonlichen"
        definition = "wear silver, then bring in the mist"
        plain = review(words, definition, False)
        shown = review(words, definition)
        self.assertEqual(shown.pop("demonstration"), {"lichen": "silver", "mist": True})
        self.assertEqual(shown, plain)
        # Built things are listed in order, once each. The browser decides whether it can picture them all.
        self.assertEqual(review(words, "wear copper, then build a fire pit")["demonstration"],
                         {"lichen": "copper", "things": ["fire pit"]})
        self.assertEqual(review(words, "lay a rug, then hang a lantern, then lay a rug")["demonstration"],
                         {"things": ["rug", "lantern"]})
        self.assertNotIn("demonstration", review(words, "hang a lantern, then clear the brush"))
        self.assertNotIn("demonstration", review("build a bench, then moonlichen", definition))
        self.assertEqual(game.WORLD.of("Ann"), original)
        self.assertFalse(game.WORLD.issues)
        self.assertFalse(game.SPARK.known())
        self.assertFalse(game.book("Ann")["words"])
        saved = game.Dialogue("Ann").respond("confirm", dict(shown, source="save", demonstration={"fire":"blazing"}))
        self.assertTrue(saved.get("learned"), saved)
        self.assertEqual(saved["sprig"], game.book("Ann")["sprigs"][words])
        self.assertEqual(saved["sprig"], self.at("Bo").preview(words)["sprig"])
        self.assertEqual(game.WORLD.of("Ann"), original)
        standing = game.SPARK.known()
        woven = review("moon veil", "moonlichen, then clear the mist, then call the aurora")
        self.assertEqual(woven["demonstration"], {"lichen":"silver", "mist":False, "aurora":True})
        self.assertEqual(game.SPARK.known(), standing)
        self.assertFalse(game.WORLD.issues)

    def test_launch_retries_only_a_missing_engine_identity(self):
        import kernel_runtime as runtime
        engine = self.enterContext(patch.object(runtime, "RuntimeEngine")).return_value
        native = self.enterContext(patch.object(runtime.pipeline, "proc_identity", return_value=None))
        translated = self.enterContext(patch.object(runtime, "_rosetta_child"))
        self.enterContext(patch.object(runtime, "runtime_binary", return_value=Path("/fcg")))
        self.enterContext(patch.object(runtime.time, "sleep"))
        observed = []
        engine.start.side_effect = lambda: observed.append(runtime.pipeline.proc_identity(123))

        translated.side_effect = [None, {"pid": 123}]
        runtime.start_engine(None)
        self.assertIs(runtime.pipeline.proc_identity, native)
        translated.side_effect = None
        translated.return_value = None
        runtime.start_engine(None)
        translated.reset_mock()
        native.return_value = {"pid": 999}
        runtime.start_engine(None)
        translated.assert_not_called()
        self.assertEqual(observed, [{"pid": 123}, None, {"pid": 999}])

    def test_unreadable_lesson_preserves_the_definition_and_old_grammar(self):
        for source in ("save", "input"):
            ask = game.Dialogue("Ann").respond("invent", {"text": "hearth ring"})
            review = game.Dialogue("Ann").respond("teach", dict(question=ask["question"], text="build a bench"))
            reply = game.Dialogue("Ann").respond("confirm", dict(review, source=source))
            self.assertTrue(reply.get("name_needed"), reply)
            self.assertNotIn("learned", reply)
            self.assertFalse(game.chronicle.lessons(game.WORLD))
            self.assertFalse(game.SPARK.known())
            self.assertFalse(game.WORLD.issues)
        self.at("Ann").invent("dawn ring")
        self.at("Ann").teach(review["definition"])
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertIn("reading", self.at("Bo").preview("dawn ring"))
        before = game.SPARK.known()
        self.assertFalse(game.SPARK.confirm("dawn ring at {P}", ["build a lantern at {P}"], "Bo",
                                            verify=lambda _: False))
        self.assertEqual(game.SPARK.known(), before)
        self.assertIn("bench", self.at("Bo").preview("dawn ring")["reply"])

    def test_independent_clauses_cannot_discredit_or_promote_a_lesson(self):
        self.at("Ann").invent("evening bells")
        self.at("Ann").teach("hang a lantern")
        self.confirm("Ann")
        before = game.SPARK.known()
        self.at("Bo").say("hang a lantern")
        self.at("Bo").say("evening bells, then build a bench")
        self.assertEqual(game.SPARK.known(), before)
        self.at("Bo").say("evening bells, then build a fire pit")
        self.assertTrue(game.WORLD.over())
        self.assertEqual(game.SPARK.known(), before)
        game.enter("Cy", create=True)
        game.enter("Ann", create=True)
        self.assertIsNone(self.at("Cy").preview("evening bells")["origin"])
        self.assertIn("issue", self.at("Cy").say("evening bells"))
        self.assertIn("lantern", game.WORLD.of("Cy")["things"])

    def test_polite_use_is_the_same_event_everywhere(self):
        self.at("Ann").invent("evening bells")
        self.at("Ann").teach("hang a lantern")
        self.confirm("Ann")
        self.at("Bo").say("please evening bells")
        self.assertEqual(game.book("Bo")["pages"][0]["words"], "evening bells")
        self.assertEqual(game.forest("Ann", find="Bo")["memory"]["words"], "evening bells")
        self.assertIn("Bo", self.at("Ann").say("where was evening bells used?")["reply"])
        self.assertIn("evening bells", game.forest("Ann", since=0)["echoes"][0][1])
        before = game.SPARK.known()[0]
        self.at("Bo").invent("dawn ring")
        review = self.at("Bo").teach("evening bells, then put stones round the fire")
        self.assertIn("evening bells", review["reply"])
        self.confirm("Bo")
        self.assertIn(before, game.SPARK.known())

    def test_courtesy_comma_survives_teaching_and_attribution(self):
        ask = game.Dialogue("Ann").respond("say", dict(text="Please, moonlichen"))
        review = game.Dialogue("Ann").respond("teach", dict(question=ask["question"], text="wear silver"))
        self.assertTrue(review.get("confirm"), review)
        saved = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
        self.assertTrue(saved.get("learned"), saved)
        self.assertFalse(game.WORLD.issues)

        bo = self.at("Bo")
        preview = bo.preview("Could you, Moonlichen?")
        use = bo.respond("say", dict(text="Please, moonlichen", reading=preview["reading"]))
        self.assertEqual(game.last("Bo")["spoken"], "moonlichen")
        self.assertEqual(game.forest("Ann", find="Bo")["memory"]["words"], "moonlichen")
        self.assertIn("Bo", chronicle.last_telling(game.WORLD, "moonlichen"))
        child = bo.respond("say", dict(text="Call that silverfall", observed=use["issue"]))
        self.assertEqual(child["definition"], "moonlichen")
        self.assertIn("follows changes", child["reply"])
        self.assertNotIn("reading", bo.preview("Please, moonlichen, then hang a lantern"))

    def test_grammar_and_standing_belong_to_one_save(self):
        words = "silver sunset"
        self.at("Ann").say(words)
        self.at("Ann").teach("wear silver")
        self.assertTrue(self.confirm("Ann")["learned"])
        saved = game.SPARK.known()
        reading = self.at("Bo").preview(words)["reading"]

        game.SPARK.load_grammar(game.WORLD.root / "empty.json")
        self.assertEqual(game.SPARK.known(), [])
        self.assertNotIn("reading", self.at("Bo").preview(words))

        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")
        self.assertEqual(game.SPARK.known(), saved)
        self.assertEqual(self.at("Bo").preview(words)["reading"], reading)

    def test_delivery_by_name_and_undo(self):
        talk = self.at("Ann")
        self.assertIn("flowers", talk.say("what do we need?")["reply"])
        self.assertTrue(talk.say("bring flowers from Bo")["failed"])
        self.assertTrue(talk.say("bring flowers from Nobody")["failed"])
        self.assertFalse(game.WORLD.issues)
        before = game.WORLD.of("Cy")
        delivery = talk.say("bring flowers from cy")
        self.assertEqual(game.WORLD.of("Cy"), before)
        self.assertEqual(game.look("Ann")["ecology"]["supplied_by"], "Cy")
        self.assertIn("flowers from Cy", game.book("Ann")["pages"][0]["line"])
        self.assertTrue(talk.say("bring flowers from Cy")["failed"])
        self.undo("Ann", delivery)
        self.assertIsNone(game.look("Ann")["ecology"]["supplied_by"])
        self.assertEqual(game.look("Ann")["here"], ["brush"])

    def test_commands_never_become_lessons_even_from_a_restored_question(self):
        talk = self.at("Ann")
        mark = game.forest("Ann")["mark"]
        for words in ("trace moon glow", "bring flowers from cy", "where was mist invented",
                      "what do we need", "name this clearing moss", "leave a sign saying dusk"):
            with self.subTest(words=words):
                self.assertTrue(talk.invent(words)["name_needed"])
                self.assertIsNone(talk.question)
                for inventing in (True, False):
                    question = dict(words=words, request=words, mark=mark, inventing=inventing)
                    for move in ("teach", "confirm"):
                        answer = game.Dialogue("Ann").respond(move, {
                            "question": question, "text": "hang a lantern",
                            "definition": "hang a lantern", "proposal": "old",
                        })
                        self.assertTrue(answer.get("name_needed") or answer.get("stale"), answer)
                        self.assertNotIn("confirm", answer)
        self.assertFalse(game.SPARK.known())
        self.assertFalse(game.WORLD.issues)
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush"])
        self.assertFalse(chronicle.lessons(game.WORLD))

    def test_old_command_names_require_a_choice_and_preserve_the_reviewed_effect(self):
        teacher = self.at("Bo")
        teacher.say("moon glow")
        teacher.teach("wear silver")
        self.confirm("Bo")
        # Simulate lessons saved before these commands existed, then reopen the grammar.
        for name in ("trace moon glow", "trace that", "bring flowers from cy"):
            self.assertTrue(game.SPARK.confirm(name+" at {P}", ["build a lantern at {P}"], "Bo"))
        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")

        def visit(move, words, **extra):
            return game.Dialogue("Ann").respond(move, dict(text=words, **extra))

        before = game.WORLD.of("Ann")
        for words, form in (("TRACE   Moon Glow!", "trace moon glow at {P}"),
                            ("bring flowers from Cy", "bring flowers from cy at {P}")):
            preview = visit("preview", words)
            self.assertIn("hang a lantern", preview["reply"])
            choice = visit("say", words)
            self.assertTrue(choice["command"])
            self.assertEqual(choice["reading"], preview["reading"])
            self.assertNotIn("issue", choice)
            self.assertNotIn("issue", visit("say", words, reading="expired"))
            self.assertEqual(game.WORLD.of("Ann"), before)
            result = visit("say", words, reading=choice["reading"])
            self.assertIn("issue", result)
            self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "lantern"])
            self.assertEqual(game.last("Ann")["phrase"]["form"], form)
            self.undo("Ann", result)
            self.assertEqual(game.WORLD.of("Ann"), before)

        follow_up = visit("say", "trace that", about="moon glow")
        self.assertEqual(follow_up["command"], "Trace expression")
        self.assertEqual(follow_up["about"], "moon glow")
        self.assertIn("wear silver", visit("command", "trace that", about=follow_up["about"])["reply"])
        self.assertIn("provenance", visit("command", "trace moon glow"))
        self.assertTrue(visit("command", "moon glow")["failed"])
        self.assertTrue(visit("command", "bring flowers from Cy", reading=choice["reading"])["failed"])
        self.assertEqual(game.WORLD.of("Ann"), before)
        self.assertIn("issue", visit("command", "bring flowers from Cy"))
        self.assertEqual(game.WORLD.of("Ann")["things"], ["flowers"])
        self.assertIsNone(game.last("Ann")["phrase"])

    def test_revisiting_a_failed_legacy_lesson_can_repair_only_that_lesson(self):
        words = "bring flowers from cy"
        self.assertTrue(game.SPARK.confirm(words+" at {P}", ["build a lantern at {P}"], "Bo"))

        def visit(move, **body):
            return game.Dialogue("Ann").respond(move, body)

        choice = visit("say", text="Bring\u00a0flowers from Cy")
        self.assertIn("command", choice)
        used = visit("say", text=words, reading=choice["reading"])
        self.undo("Ann", used)
        self.assertFalse(game.SPARK.wary(game.last("Ann")["used"]))
        game.SPARK.record(game.last("Ann")["used"], "failed", "Ann")
        retry = visit("say", text=words, reading=choice["reading"])
        review = visit("teach", question=retry["question"], text="build a bench")
        self.assertTrue(review.get("confirm"), review)
        self.assertTrue(visit("confirm", **review)["learned"])
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "bench"])
        stale = visit("say", text=words, reading=choice["reading"])
        self.assertNotIn("issue", stale)
        self.assertIn("bench", stale["reply"])
        self.assertNotEqual(stale["reading"], choice["reading"])
        self.assertIsNone(game.look("Ann")["ecology"]["supplied_by"])

    def test_local_signs_are_literal_and_follow_full_names(self):
        visitor = game.Dialogue("Ann", agent=True)
        for command in ("leave a sign pointing to Missing", "leave a sign saying", "leave a sign saying <b>",
                        "leave a sign saying " + "x"*29):
            self.assertTrue(visitor.say(command)["failed"])
        self.assertFalse(game.WORLD.issues)
        self.assertIsNone(game.WORLD.find("Missing"))
        game.enter("Boo", create=True)
        visitor.say("leave a sign pointing to bo")
        self.assertEqual(game.look("Ann")["sign"], {"to": "Bo"})
        self.assertNotIn("sign", game.look("Cy"))
        self.assertEqual(game.look("Cy", "Ann")["neighbours"][0]["sign"], {"to": "Bo"})
        self.assertIn("An agent", game.book("Ann")["pages"][0]["line"])
        self.assertFalse(game.book("Bo")["pages"])
        game.name_clearing("Bo", "Willow")
        self.assertEqual(game.look("Cy", "Bo")["neighbours"][0]["title"], "Willow")
        words = "Gather wood, then lay stones"
        visitor.say("leave a sign saying " + words)
        self.assertEqual(game.look("Ann")["sign"], {"text": words})
        self.assertEqual(game.look("Ann")["here"], ["brush", "sign"])
        game.last("Ann")["line"] = "Old narration: " + words
        seen = game.look("Ann", issue=game.last("Ann")["id"])
        for line in (game.book("Ann")["pages"][0]["line"], seen["look"], seen["last"]["line"], seen["receipt"]["line"]):
            self.assertNotIn(words, line)
        self.assertFalse(game.SPARK.known())
        removed = self.at("Ann").say("take down the sign")
        self.assertNotIn("sign", game.look("Ann"))
        self.undo("Ann", removed)
        self.assertEqual(game.look("Ann")["sign"], {"text": words})

    def test_only_the_latest_change_with_its_private_receipt_can_be_undone(self):
        def visit(action, **body):
            return game.Dialogue("Ann").respond(action, body)

        old = visit("say", text="build a bench")
        new = visit("say", text="hang a lantern")
        number = new["issue"]
        public = [game.forest("Ann", issue=number), game.look("Ann", issue=number), game.book("Ann")]
        self.assertNotIn(new["undo"], json.dumps(public))
        self.assertNotIn(new["undo"], (game.WORLD.root / "issues.json").read_text())
        for body in (old, {"issue": number}, dict(new, undo=old["undo"]), dict(new, undo="🍂"),
                     dict(new, issue=True), dict(new, issue=str(number)), dict(new, undo=4)):
            self.assertTrue(visit("undo", **body)["stale"])
            self.assertIn("lantern", game.WORLD.of("Ann")["things"])
        self.assertTrue(game.Dialogue("Bo").respond("undo", new)["stale"])
        self.assertNotIn("stale", visit("undo", **new))
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "bench"])
        self.assertTrue(visit("undo", **new)["stale"])
        self.assertTrue(visit("undo", **old)["stale"])
        self.assertEqual(game.look("Ann", issue=number)["receipt"]["status"], "undone")
        self.assertNotIn("undo", game.Dialogue("Ann", agent=True).say("wear copper"))

    def test_feed_preview_cannot_spend_a_different_supply(self):
        self.at("Ann").say("clear the brush, then build a fire pit, then gather wood")
        self.at("Ann").invent("kindle night")
        self.at("Ann").teach("add a log")
        self.confirm("Ann")
        preview = self.at("Ann").preview("kindle night")
        self.at("Ann").say("add a log")
        before = game.last("Ann")
        answer = game.Dialogue("Ann").respond("say", dict(preview, text="kindle night"))
        self.assertIn("fire has changed", answer["reply"])
        self.assertEqual(game.last("Ann"), before)
        self.assertEqual(logs(game.WORLD.of("Ann")), 1)

    def test_feed_then_clear_reports_the_final_hearth(self):
        for item in ("fire pit", "log pile"):
            with self.subTest(item=item):
                self.at("Bo").say("clear the brush, then build a fire pit, then gather wood")
                turn = self.at("Bo").say(f"add a log, then remove the {item}")
                receipt = game.look("Bo", issue=turn["issue"])["receipt"]
                story = game.book("Bo")["pages"][0]["line"]
                self.assertNotIn(item, game.WORLD.of("Bo")["things"])
                self.assertIn("fed the fire", story)
                self.assertNotIn("last log", story)
                self.assertIn(story.replace("Someone", "I"), receipt["line"])
                if item == "fire pit":
                    self.assertIn("fed the fire. I cleared the fire pit.", receipt["line"])

    def test_no_op_preserves_the_last_real_change_for_undo(self):
        first = self.at("Ann").say("build a bench")
        self.at("Ann").say("build a bench")
        self.assertEqual(game.forest("Ann")["last"]["undoable"], first["issue"])
        self.assertNotIn("stale", game.Dialogue("Ann").respond("undo", first))
        self.assertNotIn("bench", game.WORLD.of("Ann")["things"])
        self.assertIsNone(game.forest("Ann")["last"]["undoable"])

    def test_poll_reads_one_consistent_snapshot(self):
        mark = game.forest("Ann")["mark"]
        world = game.WORLD
        with patch.object(world, "clearings", wraps=world.clearings) as places, patch.object(
            world, "current", wraps=world.current
        ) as turns:
            self.assertTrue(game.forest(mark=mark, since=1, find="Bo")["you"])
            places.assert_not_called()
            turns.assert_called_once()
            game.name_clearing("Bo", "Birch")
            renamed = game.forest(mark=mark, find="Bo")
            self.assertEqual(next(c["title"] for c in renamed["clearings"] if c["ref"] == "Bo"), "Birch")

    def test_shared_place_aliases_and_regrowth(self):
        self.assertTrue(game.enter("Fir")["missing"])
        first = game.enter("  Fir ", create=True)
        self.assertNotIn("key", first)
        ref = game.at(first["mark"])
        self.assertEqual(game.enter("fir", create=True)["mark"], first["mark"])
        self.assertEqual(len(game.WORLD.clearings()), 4)
        game.name_clearing(ref, "Needles")
        game.WORLD = World(game.WORLD.root)
        self.assertEqual(game.enter("Fir")["title"], "Needles")
        self.assertEqual(game.enter("Needles")["mark"], first["mark"])
        self.at("Ann").say("build a fire pit")
        self.assertTrue(game.WORLD.over())
        self.assertTrue(game.enter("Fir")["missing"])
        self.assertTrue(game.WORLD.over())
        self.assertNotEqual(game.enter("Fir", create=True)["mark"], first["mark"])
        self.assertFalse(game.at(first["mark"]))

    def test_trial_needs_a_boolean_and_a_blocked_cast_keeps_the_lesson(self):
        visit = lambda move, **body: game.Dialogue("Ann").respond(move, body)
        for words, trial in [("dewbell", False), ("dewdrop", "false")]:
            review = visit("say", text=f"{words} means plant flowers")
            saved = visit("confirm", **review, try_now=trial)
            self.assertTrue(saved["learned"])
            self.assertNotIn("issue", saved)
        review = visit("say", text="ashfall means build a fire pit and add a log")
        trial = visit("confirm", **review, try_now=True)
        receipt = game.forest("Ann", issue=trial["issue"])["receipt"]
        self.assertEqual(receipt["status"], "refused")
        self.assertIn("I learned the spell.", receipt["line"])
        self.assertIn("out of logs", receipt["line"])
        self.assertNotIn("changed", receipt)
        self.assertIn("reading", self.at("Bo").preview("ashfall"))

    def test_two_visits_share_work_but_never_a_pending_lesson(self):
        visit = lambda move, **body: game.Dialogue("Ann").respond(move, body)
        q = visit("say", text="early bird")["question"]
        review = visit("teach", text="gather wood", question=q)
        self.assertNotIn("question", visit("listen"))
        self.assertNotIn("definition", visit("listen"))
        self.assertTrue(game.Dialogue("Cy").respond("teach", {"question": q})["stale"])
        other = visit("say", text="build a bench")
        confirm = visit("confirm", **review)
        self.assertTrue(confirm["learned"])
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush","bench","log pile"])
        self.assertTrue(visit("undo", **other)["stale"])
        seen = game.forest("Ann", issue=other["issue"])
        self.assertEqual(seen["last"]["id"], confirm["issue"])
        self.assertEqual(seen["receipt"]["id"], other["issue"])
        self.assertNotEqual(seen["last"]["line"], seen["receipt"]["line"])
        self.assertEqual(seen["receipt"]["line"], "I added a bench.")
        self.assertNotIn("spell", seen["receipt"])
        result = game.forest("Ann", issue=confirm["issue"])["receipt"]
        self.assertEqual(result["spell"], "early bird")
        self.assertTrue(result["learned"])
        self.assertEqual(result["line"], "I stacked firewood.")
        self.assertIsNone(game.look("Bo", issue=other["issue"])["receipt"])
        self.assertNotIn("issue", visit("confirm", **review))
        self.assertEqual(len(game.book("Ann")["pages"]), 2)
        self.assertFalse((game.WORLD.root / "keys.json").exists())

    def test_undo_leaves_the_lesson_available_for_variations(self):
        visit = lambda move, **body: game.Dialogue("Ann").respond(move, body)
        question = visit("say", text="please gather wood, then evening star")["question"]
        review = visit("teach", text="hang a lantern", question=question)
        turn = visit("confirm", **review)
        standing = game.SPARK.known()
        self.undo("Ann", turn)
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush"])
        self.assertEqual(game.SPARK.known(), standing)
        self.assertFalse(game.book("Ann")["pages"])
        legacy = dict(question, correction=turn["issue"])
        self.assertTrue(visit("teach", question=legacy, text="wear copper")["stale"])
        self.assertTrue(visit("confirm", question=legacy, definition="wear copper")["stale"])

        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")
        peer = self.at("Bo")
        self.assertIn("hang a lantern", peer.preview("evening star")["reply"])
        peer.invent("copper evening")
        self.assertTrue(peer.teach("evening star, then wear copper")["confirm"])
        self.assertIsNone(game.last("Bo"))
        self.assertTrue(self.confirm("Bo")["learned"])
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "copper")
        self.assertIn("issue", visit("say", text="evening star"))
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "lantern"])
        self.assertNotIn("lichen", game.WORLD.of("Ann"))

    def test_settling_a_ridge_does_not_change_words(self):
        self.at("Ann").say("bridge song")
        self.at("Ann").teach("wear silver")
        self.confirm("Ann")
        before = self.at("Bo").preview("bridge song")
        for name in ("Dee", "Eli", "Fay"):
            game.enter(name, create=True)
        self.assertEqual(game.WORLD.of("Fay")["name"], "ridge")
        self.assertEqual(self.at("Bo").preview("bridge song")["reading"], before["reading"])
        self.at("Bo").say("bridge song")
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")
        self.assertIn("Open that clearing", self.at("Ann").say("build a tent at the ridge")["reply"])
        self.assertNotIn("tent", game.WORLD.of("Fay")["things"])
        self.assertIn("issue", self.at("Fay").say("build a bench at my clearing"))

    def test_only_the_reviewed_proposal_can_be_published(self):
        self.at("Bo").say("blue dawn")
        first = self.at("Bo").teach("build a bench")
        self.at("Bo").say("after dark")
        second = self.at("Bo").teach("hang a lantern")
        for proposal in (None, first["proposal"]):
            stale = self.at("Bo").confirm(proposal)
            self.assertEqual(stale["proposal"], second["proposal"])
            self.assertIn("after dark", stale["reply"])
            self.assertFalse(game.chronicle.lessons(game.WORLD))
            self.assertIsNone(game.last("Bo"))
        self.assertTrue(self.at("Bo").confirm(second["proposal"])["learned"])
        self.assertNotIn("learned", self.at("Bo").confirm(second["proposal"]))
        self.assertEqual(len(game.WORLD.issues), 1)

    def test_edit_and_cancel_are_bound_to_one_question(self):
        # Each request starts with a fresh dialogue, just as it does over HTTP.
        def visit(action, **fields):
            return game.Dialogue("Bo").respond(action, fields)

        question = visit("say", text="blue dawn")["question"]
        review = visit("teach", question=question, text="gather wood")
        self.assertTrue(review["confirm"])
        for invalid in (None, review["proposal"], dict(question, mark="another place")):
            self.assertTrue(visit("teach", question=invalid, text="wear silver")["stale"])
        retry = visit("teach", question=question, text="sing starlight")
        self.assertTrue(retry["ask"])
        self.assertNotIn("proposal", retry)
        edited = visit("teach", question=retry["question"], text="wear silver")
        self.assertNotEqual(review["proposal"], edited["proposal"])
        stale = visit("confirm", **dict(edited, proposal=review["proposal"]))
        self.assertEqual(stale["proposal"], edited["proposal"])
        self.assertNotIn("learned", stale)
        self.assertNotIn("question", visit("cancel", question=question))
        self.assertNotIn("question", visit("listen"))
        self.assertFalse(game.chronicle.lessons(game.WORLD))
        self.assertIsNone(game.last("Bo"))

    def test_preview_reports_only_public_actions_without_acting(self):
        talk = self.at("Ann")
        talk.say("evening rest")
        review = talk.teach("put stones round the fire, then build a bench")
        talk.confirm(review["proposal"], try_now=False)
        preview = game.Dialogue("Bo", agent=True).respond("preview", {"text":"evening rest"})
        self.assertEqual(preview["steps"], [{"tool":"build", "thing":"stones"},
                                            {"tool":"build", "thing":"bench"}])
        self.assertTrue(preview["reading"])
        self.assertIsNone(game.last("Bo"))

    def test_first_trial_warns_before_sharing_or_casting(self):
        game.name_clearing("Ann", "Pine Hollow")
        before = game.WORLD.clearings()
        words = "start a fire"
        question = game.Dialogue("Ann").respond("say", {"text": words})["question"]
        review = game.Dialogue("Ann").respond("teach", dict(question=question, text="build a fire pit"))
        self.assertIs(review["forest_loss"], True)
        self.assertTrue(review["reply"].startswith("If we try it here, we’d lose the forest. The dry brush would catch fire."))
        self.assertEqual(review["warning"].strip(), "If we try it here, we’d lose the forest. The dry brush would catch fire.")
        self.assertTrue(review["reply"].endswith("Shall I remember it for the whole forest, without trying it here?"))
        self.assertFalse(chronicle.lessons(game.WORLD))
        self.assertFalse(game.WORLD.issues)
        self.assertEqual(game.WORLD.clearings(), before)

        saved = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
        self.assertTrue(saved["learned"])
        self.assertNotIn("issue", saved)
        self.assertFalse(game.WORLD.issues)
        self.assertEqual(game.WORLD.clearings(), before)
        preview = self.at("Ann").preview(words)
        self.assertTrue(preview["forest_loss"])
        self.assertEqual(preview["warning"].strip(), "We’d lose the forest here. The dry brush would catch fire.")
        self.assertTrue(preview["reply"].startswith(preview["warning"]))

    def test_trial_warns_only_for_a_complete_executable_request(self):
        talk = self.at("Ann")
        talk.say("clear the brush, then bright morning")
        safe = talk.teach("build a fire pit")
        self.assertFalse(safe["forest_loss"])
        self.assertNotIn("catch fire", safe["reply"])
        self.assertTrue(safe["reply"].endswith("Shall I remember it for the whole forest and try it here?"))
        talk.say("bright morning, then build a fire pit")
        risky = talk.teach("gather wood")
        self.assertTrue(risky["forest_loss"])
        self.assertIn("dry brush would catch fire", risky["reply"])
        self.assertTrue(risky["reply"].endswith("without trying it here?"))
        blocked = talk.say("hungry dawn means build a fire pit, then add a log")
        self.assertFalse(blocked["forest_loss"])
        self.assertNotIn("catch fire", blocked["reply"])
        self.assertFalse(game.WORLD.issues)

        # Even an edited name for recent work can only save the lesson.
        talk.say("gather wood")
        memory = talk.say("call that firelight")
        self.assertIn("confirm", memory)
        self.assertTrue(memory["reply"].endswith("Shall I remember it for the whole forest?"))
        edited = talk.teach("build a fire pit")
        self.assertFalse(edited.get("forest_loss"))
        self.assertNotIn("catch fire", edited["reply"])
        self.assertNotIn("issue", talk.confirm(edited["proposal"]))
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "log pile"])

    def test_trial_forecasts_every_use_of_the_proposed_pattern(self):
        def visit(move, **body):
            return game.Dialogue("Ann").respond(move, body)

        words = "make a cozy bench, then make a cozy fire pit"
        question = visit("say", text=words)["question"]
        safe = visit("teach", question=question, text="build a bench, then clear the brush")
        self.assertIs(safe["forest_loss"], False)
        self.assertIn("clear the brush, then build a fire pit", safe["reply"])

        review = visit("teach", question=question, text="build a bench, then hang a lantern")
        self.assertIs(review["forest_loss"], True, review["reply"])
        self.assertIn("The dry brush would catch fire.", review["reply"])
        self.assertIn("For the whole request I'll build a bench, then hang a lantern, "
                      "then build a fire pit, then hang a lantern.", review["reply"])
        self.assertFalse(game.SPARK.known())
        self.assertFalse(game.WORLD.issues)

        self.assertIn("issue", visit("confirm", **review, source="input"))
        self.assertEqual([step["thing"] for step in game.last("Ann")["steps"]],
                         ["bench", "lantern", "fire pit", "lantern"])
        self.assertIn("dry brush", game.WORLD.over()["caught"])

    def test_emberveil_preview_warns_before_losing_the_forest(self):
        ann = self.at("Ann")
        meaning = ("clear the brush, then build a fire pit, then gather wood, "
                   "then add a log, then wear silver, then bring in the mist")
        ann.invent("emberveil")
        review = ann.teach(meaning)
        self.assertTrue(ann.confirm(review["proposal"], try_now=False)["learned"])
        for title in ("Glen", "Reed", "Fern", "Willow"):
            game.enter(title, create=True)
        before = game.WORLD.clearings()
        with patch.object(game.WORLD, "put", wraps=game.WORLD.put) as write:
            safe = self.at("Bo").preview("emberveil")
            preview = self.at("Willow").respond("preview", {"text": "emberveil"})
            direct = self.at("Willow").respond("say", {"text": "emberveil", "source": "input"})
            self.assertEqual(direct["reading"], preview["reading"])
            self.assertEqual(direct["warning"], preview["warning"])
            write.assert_not_called()
        self.assertEqual(game.WORLD.clearings(), before)
        self.assertFalse(game.WORLD.issues)
        self.assertIs(safe["forest_loss"], False)
        self.assertIs(preview["forest_loss"], True)
        self.assertEqual(safe["sprig"], preview["sprig"])
        self.assertEqual(safe["reply"], f"“emberveil” means {meaning}. I learned those words at Ann.")
        self.assertEqual(preview["reply"], "We’d lose the forest here. The low branches would catch fire. " + safe["reply"])

        self.at("Willow").respond("say", dict(preview, text="emberveil"))
        self.assertIn("low branches", game.WORLD.over()["caught"])
        self.assertNotIn("brush", game.WORLD.of("Willow")["things"])
        self.assertEqual(logs(game.WORLD.of("Willow")), 2)

    def test_a_risky_step_cannot_authorize_a_longer_request(self):
        ann = self.at("Ann")
        step = ann.respond("say", {"text": "build a fire pit"})
        self.assertTrue(step["forest_loss"])
        words = "gather wood, then build a fire pit"
        combined = ann.respond("say", {"text": words, "reading": step["reading"]})
        self.assertTrue(combined["whole_request"])
        self.assertNotEqual(combined["reading"], step["reading"])
        self.assertFalse(game.WORLD.issues)
        self.assertIn("issue", ann.respond("say", dict(combined, text=words)))
        self.assertIn("dry brush", game.WORLD.over()["caught"])

    def test_an_agent_reviews_a_forest_loss_before_casting(self):
        agent = game.Dialogue("Ann", agent=True)
        step = agent.respond("say", {"text": "build a fire pit"})
        self.assertTrue(step["forest_loss"])
        self.assertIn("dry brush", step["warning"])
        self.assertFalse(game.WORLD.issues)
        self.assertIn("issue", agent.respond("say", {"text": "wear copper"}))
        game.PENDING.join()
        self.assertIsNone(game.WORLD.over())
        self.assertIn("issue", agent.respond("say", {"text": step["words"], "reading": step["reading"]}))
        game.PENDING.join()
        self.assertIn("dry brush", game.WORLD.over()["caught"])

    def test_a_scripted_run_keeps_its_unreviewed_outcomes(self):
        scripted = game.Dialogue("Ann", agent=True, scripted=True)
        self.assertIn("issue", scripted.respond("say", {"text": "build a fire pit"}))
        game.PENDING.join()
        self.assertIn("dry brush", game.WORLD.over()["caught"])

    def test_preview_names_remaining_fuel_only_if_the_fire_can_be_lit(self):
        ann = self.at("Ann")
        for name, steps in (("first glow", "build a fire pit"),
                            ("hungry glow", "build a fire pit, then add a log")):
            ann.invent(name)
            review = ann.teach(steps)
            self.assertTrue(ann.confirm(review["proposal"], try_now=False)["learned"])
        self.assertIn("dry brush would catch fire", ann.preview("first glow")["reply"])
        for n in range(3, 17):
            game.WORLD.join(f"Place {n}")
        barn = self.at("Place 16")
        self.assertIn("hay and dry brush would catch fire", barn.preview("first glow")["reply"])
        blocked = barn.preview("hungry glow")
        self.assertIs(blocked["forest_loss"], False)
        self.assertIn("out of logs", blocked["reply"])
        self.assertNotIn("lose the forest", blocked["reply"])

    def test_steps_named_in_one_line_are_reviewed_like_a_definition(self):
        ann = self.at("Ann")
        before = game.forest("Ann")
        review = ann.say("lay a rug, then hang a lantern. Let's call that hearthen")
        self.assertTrue(review.get("confirm"), review)
        self.assertEqual(review["definition"], "lay a rug, then hang a lantern")
        self.assertTrue(review["reply"].startswith("“hearthen” means lay a rug, then hang a lantern."), review["reply"])
        self.assertEqual(game.forest("Ann"), before)
        self.assertTrue(ann.confirm(review["proposal"])["learned"])
        self.assertIn("hearthen", game.forest("Ann")["phrases"])
        self.assertLessEqual({"rug", "lantern"}, set(game.WORLD.of("Ann")["things"]))

    def test_a_name_closes_the_steps_before_it(self):
        # Naming the steps as proposed, or only the last of them, ends the offer.
        for player, name, correction in (("Ann", "hearthen", None), ("Bo", "snugwick", "lay a rug, then hang a lantern")):
            with self.subTest(correction=correction):
                talk = self.at(player)
                for step in ("clear the brush", "build a fire pit", "lay a rug", "hang a lantern"):
                    talk.say(step)
                review = talk.say(f"Let's call that {name}")
                if correction:
                    review = talk.teach(correction)
                self.assertTrue(talk.confirm(review["proposal"], try_now=False)["learned"])
                self.assertIsNone(game.forest(player)["sequence"])
                for step in ("gather wood", "plant flowers"):
                    talk.say(step)
                self.assertEqual(game.forest(player)["sequence"], "gather wood, then plant flowers")

    def test_preview_rechecks_what_would_catch_fire_after_undo(self):
        ann = self.at("Ann")
        words = "glow hour"
        review = ann.say(words + " means build a fire pit, then hang a lantern")
        ann.confirm(review["proposal"], try_now=False)
        visitor = game.Dialogue("Ann")
        cleared = visitor.say("clear the brush")
        safe = ann.preview(words)
        self.assertFalse(safe["forest_loss"])
        self.undo("Ann", cleared)
        before = game.forest("Ann")
        revised = ann.say(words, "book", safe["reading"])
        self.assertNotIn("issue", revised)
        self.assertNotEqual(safe["reading"], revised["reading"])
        self.assertTrue(revised["reply"].startswith("We’d lose the forest here. The dry brush would catch fire."))
        self.assertEqual(game.forest("Ann"), before)
        visitor.say("plant flowers")  # The warning still covers this clearing.
        ann.say(words, "book", revised["reading"])
        self.assertIn("dry brush", game.WORLD.over()["caught"])

    def test_queued_first_trial_cannot_lose_the_forest_without_warning(self):
        ann = self.at("Ann")
        review = ann.say("hungry dawn means build a fire pit, then add a log")
        self.assertFalse(review["forest_loss"])  # No wood when reviewed.
        with patch.object(game, "start_action") as queue:
            game.Dialogue("Ann").say("gather wood")
            self.assertTrue(self.confirm("Ann")["learned"])
        for call in queue.call_args_list:
            game.work(call.args[0])
        self.assertEqual(game.last("Ann")["status"], "refused")
        self.assertIn("clearing changed", game.last("Ann")["line"])
        self.assertIsNone(game.WORLD.over())
        self.assertEqual(game.WORLD.of("Ann")["things"], ["brush", "log pile"])
        self.assertTrue(ann.preview("hungry dawn")["forest_loss"])

    def test_confirmation_rechecks_the_other_clauses(self):
        self.at("Ann").say("quiet evening")
        self.at("Ann").teach("wear copper")
        self.confirm("Ann")
        self.at("Bo").say("quiet evening, then flowers bloom")
        review = self.at("Bo").teach("plant flowers")
        self.assertIn("wear copper", review["reply"])
        self.repair("Ann")
        self.at("Ann").teach("gather wood")
        self.confirm("Ann")
        revised = self.at("Bo").confirm(review["proposal"])
        self.assertIn("gather wood", revised["reply"])
        self.assertNotEqual(revised["proposal"], review["proposal"])
        self.assertNotIn("flowers bloom", game.forest("Bo")["phrases"])
        self.assertIsNone(game.last("Bo"))
        self.assertTrue(self.at("Bo").confirm(revised["proposal"])["learned"])
        self.assertEqual(game.WORLD.of("Bo")["things"], ["brush", "log pile", "flowers"])
        self.assertEqual(game.chronicle.lessons(game.WORLD)[-1]["woven_from"], [])
        self.assertIn("I learned “flowers bloom”", game.last("Bo")["line"])
        self.assertFalse(game.forest("Bo")["last"]["composed"])
        self.at("Cy").say("flowers bloom")
        self.assertNotIn("log pile", game.WORLD.of("Cy")["things"])

    def test_undo_keeps_every_lesson_in_a_compound_request(self):
        self.at("Ann").say("evening bells")
        self.at("Ann").teach("gather wood")
        self.confirm("Ann")
        self.at("Bo").say("evening bells, then autumn garden")
        self.at("Bo").teach("plant flowers")
        learned = self.confirm("Bo")
        self.assertNotIn("taught_by", learned)
        self.assertIn("evening bells", game.forest("Ann", since=0)["echoes"][0][1])
        before = game.SPARK.known()
        self.undo("Bo", learned)
        self.assertEqual(game.WORLD.of("Bo")["things"], ["brush"])
        self.assertEqual(game.SPARK.known(), before)
        combined = self.at("Cy").say("evening bells, then autumn garden")
        self.assertEqual(game.WORLD.of("Cy")["things"], ["brush", "log pile", "flowers"])
        standing = game.SPARK.known()
        self.undo("Cy", combined)
        self.assertEqual(game.SPARK.known(), standing)

    def test_map_requires_exact_names_and_keeps_discoveries_local(self):
        game.name_clearing("Ann", "Mosslight")
        game.name_clearing("Bo", "Étoile du Soir")
        self.assertFalse(game.forest("")["clearings"])
        self.assertEqual([c["ref"] for c in game.forest("Ann")["clearings"]], ["Ann"])
        for query in ("birch clearing", "Étoile", "meadow", ""):
            unseen = game.forest("", find=query)
            self.assertIsNone(unseen["match"])
            self.assertFalse(unseen["clearings"])
        found = game.forest("", find="  e\u0301toile  DU soir ")
        place, = found["clearings"]
        self.assertEqual(found["match"], place["name"])
        self.assertEqual(place["title"], "Étoile du Soir")
        trail = [place["mark"]]
        self.assertEqual(len(game.forest("Ann", known=trail)["clearings"]), 2)
        self.assertEqual(len(game.forest("Ann")["clearings"]), 1)
        self.assertFalse(game.WORLD.issues)
        game.name_clearing("Bo", "Evening Star")
        self.assertNotIn("title", game.name_clearing("Cy", "Étoile du Soir"))
        self.assertEqual(game.forest("", known=trail)["clearings"][0]["title"], "Evening Star")
        self.assertEqual(game.forest("", find="Étoile du Soir")["clearings"][0]["ref"], "Bo")

    def test_map_does_not_reveal_a_new_forest_or_the_end_of_an_unknown_place(self):
        game.name_clearing("Ann", "Mosslight")
        known = [game.forest("", find="Mosslight")["clearings"][0]["mark"]]
        self.at("Ann").say("clear the brush, then build a fire pit")
        self.assertEqual(game.forest("Bo")["fires"], 1)
        self.assertNotIn("news", game.forest("Bo"))
        self.assertTrue(game.forest("", known=known)["clearings"][0]["lit"])
        self.at("Bo").say("build a fire pit")
        self.assertFalse(game.forest("", find="Mosslight")["clearings"])
        self.assertEqual(len(game.forest("", known=known)["clearings"]), 1)
        game.enter("Ann", create=True)
        game.name_clearing("Ann", "Mosslight")
        self.assertFalse(game.forest("", known=known)["clearings"])

    def test_arrival_remembers_only_a_witnessed_effect_here(self):
        ann, bo = self.at("Ann"), self.at("Bo")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        self.assertTrue(ann.invent("moonbeam")["ask"])
        review = ann.teach("plant flowers, then build a bench")
        learned = ann.confirm(review["proposal"], try_now=False)
        self.assertTrue(learned["learned"])
        self.assertIn("moonbeam", game.forest("Ann")["phrases"])
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        bo.say("plant flowers")
        use = bo.say("moonbeam")
        visit = game.forest("Bo")
        self.assertEqual(visit["arrival_memory"], {
            "mark": visit["mark"], "words": "moonbeam", "trace": f"{use['issue']}:bench",
            "change": "Someone built this bench.", "sprig": learned["sprig"],
            "conditions": "It’s cold tonight. Dry brush rustles underfoot.",
        })
        self.assertIsNone(visit["memory"])
        self.assertIsNone(game.forest("Ann", find="Bo")["arrival_memory"])
        ask = {"text": "What words did they use?", "observed": visit["last"]["id"]}
        answer = game.Dialogue("Bo").respond("say", ask)
        self.assertEqual(answer, {"reply": "Someone built this bench. They said “moonbeam”.", "about": "moonbeam",
                                  "arrival": visit["arrival_memory"]["trace"], "sprig": learned["sprig"]})
        for text in ("What words did they use to build the bench?", "What words built the bench?"):
            self.assertEqual(game.Dialogue("Bo").respond("say", {**ask, "text": text}), answer)
        self.assertNotIn("about", game.Dialogue("Ann").respond("say", ask))
        self.undo("Bo", use)
        self.assertIsNone(game.forest("Bo")["arrival_memory"])
        self.assertNotIn("moonbeam", game.Dialogue("Bo").respond("say", ask)["reply"])
        bo.say("moonbeam, then hang a lantern")
        bo.say("moonbeam")  # The direct attempt changed nothing.
        self.assertIsNone(game.forest("Bo")["arrival_memory"])

    def test_return_names_a_surviving_weaving_and_respects_undo(self):
        ann = self.at("Ann")
        ann.say("mothlight means hang a lantern and plant flowers")
        first = self.confirm("Ann")["issue"]
        before = game.forest("Ann")["arrival_memory"]
        self.assertNotIn("woven", before)
        ann.say("mistwing means mothlight, then bring in the mist")
        cast = self.confirm("Ann")
        visit = game.forest("Ann", after=first)
        memory = visit["arrival_memory"]
        self.assertEqual(memory["woven"], "Someone wove “mothlight” into “mistwing” and brought in this mist.")
        ask = dict(text="What changed while I was away?", after=first, observed=cast["issue"], arrival=memory["trace"])
        answer = game.Dialogue("Ann").respond("say", ask)
        self.assertEqual(answer["reply"], memory["woven"])
        self.assertEqual(answer["about"], "mistwing")
        self.assertEqual(game.last("Ann")["id"], cast["issue"])
        self.assertNotIn("woven", game.forest("Ann", after=cast["issue"])["arrival_memory"])
        self.assertIn("Nothing has changed", ann.say("What changed?", after=cast["issue"])["reply"])
        self.undo("Ann", cast)
        self.assertNotIn("mistwing", game.Dialogue("Ann").respond("say", ask)["reply"])
        self.assertEqual(game.forest("Ann", after=first)["arrival_memory"], before)
        self.assertIn("Nothing has changed", ann.say("What changed here?", after=first)["reply"])

    def test_return_questions_only_recount_local_changes(self):
        ann = self.at("Ann")
        self.assertIn("Nothing has changed", ann.say("What changed?")["reply"])
        ann.say("moonbeam means plant flowers")
        first = self.confirm("Ann")["issue"]
        self.at("Bo").say("hang a lantern")
        self.assertIn("Nothing has changed", ann.say("What changed?", after=first)["reply"])
        ann.say("bring in the mist")
        self.assertEqual(ann.say("What changed?", after=first)["reply"], "Mist gathered.")
        ann.say("clear the mist")
        self.assertNotIn("moonbeam", ann.say("What changed?", after=first)["reply"])

    def test_arrival_does_not_credit_replaced_or_vanished_details(self):
        ann = self.at("Ann")
        ann.invent("mist garden")
        ann.teach("plant flowers, then bring in the mist")
        self.confirm("Ann")
        self.assertEqual(game.forest("Ann")["arrival_memory"]["change"], "Someone brought in this mist.")
        ann.say("clear the mist")
        self.assertEqual(game.forest("Ann")["arrival_memory"]["change"], "Someone planted flowers here.")
        ann.say("clear the flowers")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        self.assertEqual(game.forest("", find="Ann")["memory"]["words"], "mist garden")
        ann.say("plant flowers, then bring in the mist")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])

    def test_arrival_question_does_not_switch_to_a_newer_spell(self):
        ann = self.at("Ann")
        ann.say("mothlight means hang a lantern")
        first = self.confirm("Ann")
        ann.say("moonbeam means wear silver")
        self.confirm("Ann")
        visitor = game.Dialogue("Ann")
        stale = visitor.respond("say", {"text": "What did they say?", "observed": first["issue"]})
        self.assertNotIn("about", stale)
        self.assertNotIn("moonbeam", stale["reply"])
        self.assertEqual(visitor.respond("say", {"text": "What words?"})["about"], "moonbeam")

    def test_arrival_needs_a_live_hearth_and_the_words_that_tended_it(self):
        ann = self.at("Ann")
        ann.say("clear the brush, then build a fire pit, then gather wood")
        ann.say("add a log")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        ann.invent("keep the gold")
        ann.teach("add a log")
        self.confirm("Ann")
        fed = game.WORLD.of("Ann")["fed"]
        with patch("time.time", return_value=fed + 420):
            self.assertEqual(game.forest("Ann")["arrival_memory"]["change"], "Someone fed the fire here.")
            more = ann.say("add a log")
            self.assertIsNone(game.forest("Ann")["arrival_memory"])
            self.undo("Ann", more)
            self.assertEqual(game.forest("Ann")["arrival_memory"]["words"], "keep the gold")
        with patch("time.time", return_value=fed + 1020):
            self.assertIsNone(game.forest("Ann")["arrival_memory"])
            self.assertEqual(game.forest("", find="Ann")["memory"]["words"], "keep the gold")
            ann.say("relight the fire")
            self.assertTrue(game.lit(game.WORLD.of("Ann")))
            self.assertIsNone(game.forest("Ann")["arrival_memory"])

    def test_arrival_and_inspection_leave_the_saved_forest_untouched(self):
        from stewardship import snapshot
        ann = self.at("Ann")
        ann.invent("evening lace")
        ann.teach("bring in the mist")
        self.confirm("Ann")
        def saved():
            return snapshot(game.WORLD.root), game.WORLD.of("Ann"), game.SPARK.known(), game.book("Ann")
        initial = saved()
        for _ in range(2):
            mark = game.enter("Ann")["mark"]
            self.assertEqual(game.forest(mark=mark)["arrival_memory"]["words"], "evening lace")
            visitor = game.Dialogue("Ann")
            self.assertEqual(visitor.respond("book", {}), initial[-1])
            self.assertEqual(visitor.respond("say", {"text": "Which spell did they cast?"})["about"], "evening lace")
            self.assertIn("reading", visitor.respond("preview", {"text": "evening lace"}))
            visitor.respond("cancel", {})
        self.assertEqual(initial, saved())

    def test_map_memory_follows_visible_changes_without_playing_a_turn(self):
        game.name_clearing("Ann", "Ember Vale")
        self.at("Ann").say("clear the brush, then build a fire pit")
        self.at("Ann").say("gather wood")
        for phrase, meaning in [("keep the gold", "add a log"), ("evening lace", "bring in the mist")]:
            self.at("Ann").invent(phrase)
            self.at("Ann").teach(meaning)
            self.confirm("Ann")
        home = game.WORLD.of("Ann")
        before = (len(game.WORLD.issues), game.SPARK.known())
        place = game.forest("", find="Ember Vale")["clearings"][0]
        mark = place["mark"]
        self.assertIsNone(game.forest("", focus=mark)["memory"])
        self.assertIsNone(game.forest("", known=[mark])["memory"])
        for elapsed, expected in [(0, "keep the gold"), (420, "keep the gold"),
                                  (1019, "keep the gold"), (1020, "evening lace")]:
            with patch("time.time", return_value=home["fed"] + elapsed):
                memory = game.forest("", known=[mark], focus=mark)["memory"]
                self.assertEqual(memory["words"], expected)
                self.assertEqual(game.forest("Ann")["arrival_memory"]["words"], expected)
                self.assertEqual(memory["mark"], mark)
                self.assertEqual(len(memory["sprig"]), 2)
        self.assertEqual(game.WORLD.of("Ann"), home)
        self.assertEqual((len(game.WORLD.issues), game.SPARK.known()), before)
        self.assertIsNone(game.last("Bo"))
        game.name_clearing("Ann", "Elsewhere")
        self.assertEqual(game.forest("", find="Elsewhere")["memory"]["words"], "keep the gold")

    def test_return_by_name_does_not_recommend_remote_spells(self):
        game.name_clearing("Cy", "Cinder Vale")
        for player in ("Ann", "Bo", "Cy"):
            self.at(player).say("clear the brush, then build a fire pit, then gather wood")
        game.name_clearing("Ann", "Night Pines")
        home = game.WORLD.of("Cy")
        with patch("time.time", return_value=home["fed"] + 1100):
            for player, words, meaning in [("Ann", "wake the coals", "relight the fire"),
                                           ("Bo", "welcome home", "wake the coals, then hang a lantern")]:
                self.at(player).invent(words)
                self.at(player).teach(meaning)
                self.assertTrue(self.confirm(player)["learned"])
            before = (len(game.WORLD.issues), game.SPARK.known(), self.at("Cy").about, game.WORLD.clearings())
            self.assertFalse(game.forest("", find="Cinder")["clearings"])
            visit = game.forest("", find="Cinder Vale")
            self.assertIsNone(visit["you"])
            self.assertIsNone(visit["memory"])  # Neither expression has been used here.
            self.assertNotIn("fire_words", visit["clearings"][0])
            for words in ("wake the coals", "welcome home"):
                self.assertNotIn(words, json.dumps(visit))
                self.assertNotIn(words, json.dumps(game.forest("Cy")))
            self.assertEqual(before, (len(game.WORLD.issues), game.SPARK.known(), self.at("Cy").about, game.WORLD.clearings()))

    def test_map_shows_the_same_partial_change_as_the_chronicle(self):
        self.at("Ann").invent("hearthside gathering")
        self.at("Ann").teach("put stones round the fire, then build a bench")
        self.confirm("Ann")
        self.at("Bo").say("build a bench")
        self.at("Bo").say("hearthside gathering")
        memory = game.forest("Cy", find="Bo")["memory"]
        self.assertIn("bench", memory["meaning"])
        self.assertEqual(memory["change"], "Someone laid stones around the fire.")
        self.assertEqual(memory["change"], game.book("Bo")["pages"][0]["line"])
        moments = game.book("Ann")["words"][0]["memory"]["moments"]
        self.assertIn("bench", moments[0]["change"])
        self.assertEqual(moments[-1]["change"], memory["change"])

    def test_spell_story_survives_regrowth_and_shows_partial_uses(self):
        words = "hearthside gathering"
        game.name_clearing("Ann", "Vale")
        ann = self.at("Ann")
        ann.invent(words)
        ann.teach("put stones round the fire, then build a bench")
        self.assertTrue(ann.confirm(ann.question.version, try_now=False)["learned"])
        self.at("Bo").say("build a fire pit")
        for name in ("Brook", "Dale", "Grove"):
            game.enter(name, create=True)
            if name != "Grove": self.at(name).say("build a bench")
            self.at(name).say(words)
        book = game.book("Grove")
        story = book["words"][0]
        self.assertEqual(story["origin"]["where"], "at Vale")
        self.assertEqual(story["origin"]["forest"], 1)
        scenes = story["memory"]["moments"]
        self.assertEqual([m["title"] for m in scenes], ["Brook", "Dale", "Grove"])
        self.assertEqual([m["already"] for m in scenes], [["bench"], ["bench"], []])
        self.assertTrue(all(m["meaning"] == story["origin"]["meaning"] for m in scenes))
        self.assertTrue(all(m["forest"] == 2 and m["taught"] == "at Vale" for m in scenes))
        self.assertEqual(scenes[1]["change"], "Someone laid stones around the fire.")
        self.assertIn("bench", scenes[2]["change"])
        self.assertEqual(game.book("Grove"), book)
        game.enter("Vale", create=True)
        self.assertIsNone(game.book("Vale")["chapters"][0]["words"][0]["memory"])

    def test_spell_story_keeps_endpoints_and_a_weaving_among_many_visits(self):
        ann = self.at("Ann")
        ann.invent("river veil")
        ann.teach("bring in the mist")
        self.confirm("Ann")
        ann.invent("pale morning")
        ann.teach("river veil, then wear silver")
        ann.confirm(ann.question.version, try_now=False)
        for i in range(9):
            place = f"Leaf {i}"
            game.enter(place, create=True)
            self.at(place).say("pale morning" if i == 7 else "river veil")
        memory = game.book("Ann")["words"][0]["memory"]
        self.assertEqual(memory["places"], 10)
        scenes = memory["moments"]
        self.assertEqual(len(scenes), 6)
        self.assertEqual([scenes[0]["title"], scenes[-1]["title"]], ["Ann", "Leaf 8"])
        nested, = [m for m in scenes if m["nested"]]
        self.assertEqual(nested["words"], "pale morning")
        self.assertEqual(nested["meaning"], "bring in the mist, then wear silver")
        self.assertIn("silver", nested["change"])

    def test_map_only_quotes_live_exact_and_effective_uses(self):
        game.name_clearing("Bo", "Stillwater")
        self.at("Ann").invent("sunthread")
        self.at("Ann").teach("hang a lantern")
        self.confirm("Ann")
        def memory(): return game.forest("", find="Stillwater")["memory"]
        self.at("Bo").say("sunthread, then build a bench")
        self.assertIsNone(memory())
        self.at("Bo").say("sunthread")  # unchanged
        self.assertIsNone(memory())
        self.at("Bo").say("clear the lantern")
        use = self.at("Bo").say("sunthread")
        self.assertEqual(memory()["meaning"], "hang a lantern")
        self.undo("Bo", use)
        self.assertIsNone(memory())
        self.repair("Bo")
        self.at("Bo").teach("wear silver")
        self.assertIsNone(memory())
        revised = self.confirm("Bo")
        self.assertEqual(memory()["meaning"], "wear silver")
        self.undo("Bo", revised)
        self.assertIsNone(memory())

    def test_the_name_when_the_words_were_spoken(self):
        proposed = self.at("Ann").say("call this place Mosslight")
        self.assertEqual(proposed["naming"], "Mosslight")
        self.assertEqual(game.WORLD.of("Ann")["title"], "Ann")
        self.assertIsNone(self.at("Ann").question)
        self.assertEqual(game.name_clearing("Ann", proposed["naming"])["title"], "Mosslight")
        self.assertFalse(game.look("Bo")["neighbours"])
        self.assertEqual(game.look("Bo", "Mosslight")["neighbours"][0]["title"], "Mosslight")
        self.at("Ann").invent("hushglow")
        self.at("Ann").teach("wear copper")
        self.confirm("Ann")
        self.assertEqual(self.at("Bo").preview("hushglow")["origin"], "Mosslight")
        game.name_clearing("Ann", "New Moss")
        game.name_clearing("Bo", "Birchsong")
        self.at("Bo").say("hushglow")
        game.name_clearing("Bo", "Birdsong")
        self.at("Bo").say("wear green")
        self.at("Bo").say("hushglow")
        echoes = [line for _, line, *_ in game.forest("Ann", since=0)["echoes"]]
        self.assertIn("at Birchsong", echoes[0])
        self.assertIn("at Birdsong", echoes[1])
        book = game.book("Ann")
        self.assertEqual(book["title"], "New Moss")
        entry = next(e for e in book["words"] if e["words"] == "hushglow")
        self.assertIn("at Mosslight", entry["notes"][0])
        self.assertEqual(entry["memory"]["places"], 2)
        self.assertEqual([m["title"] for m in entry["memory"]["moments"]], ["Mosslight", "Birchsong", "Birdsong"])
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "copper")

    def test_ordinary_requests_leave_words_to_the_visitor(self):
        ann = self.at("Ann")
        result = ann.say("Plant flowers along the path, then set aside firewood in reserve.")
        self.assertIn("issue", result)
        self.assertEqual(game.look("Ann")["sequence"], "plant flowers, then gather wood")
        self.assertFalse(chronicle.lessons(game.WORLD))
        self.assertIsNone(ann.question)
        review = ann.respond("say", dict(text="Bloomwood.", observed=result["issue"]))
        self.assertTrue(review.get("confirm"), review)
        self.assertEqual(review["definition"], "plant flowers, then gather wood")
        self.assertFalse(chronicle.lessons(game.WORLD))

    def test_everyday_clauses_are_reviewed_on_both_sides_of_a_lesson(self):
        for name, request, plan, item in (
            ("Ann", "Plant flowers along the path, then moonlichen",
             "plant flowers, then wear silver", "flowers"),
            ("Bo", "Mistbloom, then gather dry firewood",
             "wear silver, then gather wood", "log pile"),
        ):
            talk = self.at(name)
            self.assertTrue(talk.say(request).get("ask"))
            review = talk.teach("wear silver")
            self.assertIn(f"For the whole request I'll {plan}.", review["reply"])
            self.assertNotIn(item, game.WORLD.of(name)["things"])
            self.assertIn("issue", self.confirm(name))
            self.assertIn(item, game.WORLD.of(name)["things"])
            self.assertEqual(game.WORLD.of(name)["lichen"], "silver")

    def test_everyday_definitions_can_be_reviewed_corrected_and_composed(self):
        ann = self.at("Ann")
        review = ann.respond("say", dict(text="Nightfall means set aside firewood, then bring in the mist"))
        self.assertTrue(review.get("confirm"), review)
        self.assertIn("gather wood, then bring in the mist", review["reply"])
        edit = game.Dialogue("Ann").respond("teach", dict(review, text="just the mist"))
        self.assertEqual(edit["definition"], "bring in the mist")
        review = game.Dialogue("Ann").respond("teach", dict(edit, text="gather dry firewood"))
        self.assertTrue(game.Dialogue("Ann").respond("confirm", dict(review, source="save"))["learned"])
        child = ann.respond("say", dict(text="Daybreak means plant flowers along the path, then nightfall"))
        self.assertTrue(child.get("confirm"), child)
        self.assertTrue(game.Dialogue("Ann").respond("confirm", dict(child, source="save"))["learned"])
        self.assertFalse(game.WORLD.issues)
        parent, descendant = chronicle.lessons(game.WORLD)
        self.assertEqual(descendant["woven_from"], [parent["revision"]])
        self.assertIn("issue", self.at("Bo").say("daybreak"))
        self.assertEqual(game.last("Bo")["spoken"], "daybreak")
        self.assertIn("flowers", game.WORLD.of("Bo")["things"])
        self.assertTrue(logs(game.WORLD.of("Bo")))

    def test_courtesy_preserves_clarification(self):
        for request in ("plant flowers beyond the hedge", "gather wood for the next visitors"):
            for prefix in ("", "Please ", "Please, ", "Could you ", "Could you, ", "Can you ", "Can you please "):
                reply = self.at("Ann").say(prefix + request)
                self.assertEqual(reply, {"reply": "I’m not sure how to do that. Can you say it another way?"})
                self.assertIsNone(self.at("Ann").question)
        self.assertFalse(game.WORLD.issues)

    def test_courtesy_comma_and_equivalent_action_lists(self):
        talk = self.at("Ann")
        self.assertIn("issue", talk.say("Please, gather dry firewood."))
        self.assertTrue(logs(game.WORLD.of("Ann")))
        for link in (" and ", ", then ", ", "):
            talk = self.at("Bo")
            request = link.join(("gather wood", "plant flowers", "moonlichen"))
            self.assertTrue(talk.say(request).get("ask"))
            review = talk.teach("wear silver")
            self.assertIn("gather wood, then plant flowers, then wear silver", review["reply"])
            talk.cancel()
            self.assertIsNone(game.last("Bo"))
            unclear = link.join(("gather wood", "plant flowers", "lead the way home"))
            self.assertEqual(set(talk.say(unclear)), {"reply"})
            self.assertIsNone(talk.question)
        self.assertEqual(set(talk.say("First, clear the brush, then gather wood.")), {"reply"})
        self.assertIsNone(talk.question)
        self.assertIsNone(game.last("Bo"))

    def test_clarification_neither_acts_nor_starts_a_lesson(self):
        for agent in (True, False):
            talk = game.Dialogue("Bo", agent=agent)
            for words in ("Gather wood, then build a fire pit, then lead the way home.",
                          "Plant flowers beyond the hedge.",
                          "Gather dry firewood from the ridge, then plant flowers."):
                reply = talk.respond("say", dict(text=words))
                self.assertEqual(set(reply), {"reply"}, reply)
                self.assertIsNone(talk.question)
                self.assertFalse(game.WORLD.issues)
            self.assertTrue(talk.say("silver dusk").get("ask"))
        self.assertIn("issue", self.at("Bo").say("Gather dry firewood."))

    def test_ordinary_wording_keeps_the_entire_request_and_local_conditions(self):
        for name in ("Dale", "Eve", "Fay", "Glen"):
            game.enter(name, create=True)
        words = "Clear the brush, build the fire pit, then plant flowers along the open path."
        self.assertIn("issue", self.at("Ann").say(words))
        self.assertFalse(game.WORLD.over())
        self.assertIn("flowers", game.WORLD.of("Ann")["things"])
        self.assertIn("issue", self.at("Glen").say(words))
        self.assertEqual(game.last("Glen")["outcome"], "lost")
        self.assertFalse(chronicle.lessons(game.WORLD))

    def test_learned_phrase_precedes_ordinary_wording(self):
        ann = self.at("Ann")
        pending = self.at("Cy").respond("say", dict(text="Nightfall means set aside firewood"))
        self.assertTrue(pending.get("confirm"), pending)
        draft = ann.respond("say", dict(text="Set aside firewood means wear silver"))
        self.assertTrue(draft.get("confirm"), draft)
        saved = game.Dialogue("Ann").respond("confirm", dict(draft, source="save"))
        self.assertTrue(saved.get("learned"), saved)
        revised = game.Dialogue("Cy").respond("confirm", dict(pending, source="save"))
        self.assertTrue(revised.get("confirm"), revised)
        self.assertIn("wear silver", revised["reply"])
        self.assertEqual(len(chronicle.lessons(game.WORLD)), 1)
        self.assertIn("issue", self.at("Bo").say("Plant flowers along the path, then set aside firewood"))
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")
        self.assertEqual(logs(game.WORLD.of("Bo")), 0)
        self.assertIn("flowers", game.WORLD.of("Bo")["things"])

    def test_conversation_leaves_the_forest_alone_and_spells_take_priority(self):
        ann = self.at("Ann")
        for words in ("Hello!", "Are you lonely?", "Thank you", "How do we survive?", "What can you do?",
                      "Can you hear me", "I gather more wood, then add a log to keep the hearth blazing.",
                      "Last time a fire pit went up among resin-heavy low branches, the whole forest went with it."):
            self.assertEqual(set(ann.say(words)), {"reply"})
            self.assertIsNone(ann.question)
        self.assertFalse(game.WORLD.issues)
        self.assertTrue(ann.say("moonlichen").get("ask"))
        self.assertTrue(ann.invent("hello").get("ask"))
        self.assertTrue(ann.teach("wear silver").get("confirm"))
        self.assertTrue(ann.confirm(ann.question.version, try_now=False)["learned"])
        self.assertIn("issue", self.at("Bo").say("hello"))
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")
        self.assertIn("issue", ann.say("Can you gather wood?"))

    def test_questions_lead_from_a_trace_to_a_private_lesson(self):
        def say(text, **context):
            return game.Dialogue("Ann").respond("say", dict(text=text, **context))

        self.assertIn("build a fire pit", say("Could you light a little fire for us?")["reply"])
        self.assertTrue(say("light a fire")["ask"])
        self.assertIn("dewbell means", say("how do I teach?")["reply"])
        self.assertFalse(game.WORLD.issues)
        self.assertFalse(game.SPARK.known())
        review = say("mothlight means hang a lantern and plant flowers")
        game.Dialogue("Ann").respond("confirm", dict(review, try_now=True))
        before = game.forest("Ann")
        words = say("What words did they use?")["about"]
        help_line = say("How can I build on their spell?", about=words)
        self.assertEqual(set(help_line), {"reply"})
        self.assertIn("silverwing means mothlight, then wear silver", help_line["reply"])
        example = say("silverwing means mothlight, then wear silver")
        self.assertTrue(example.get("confirm"), example)
        self.assertIn("follows changes to “mothlight”", example["reply"])
        self.assertEqual(game.forest("Ann"), before)
        self.assertNotIn("silverwing", say("trace mothlight")["reply"])

    def test_tracing_a_parent_after_undo_distinguishes_words_from_effects(self):
        ann = self.at("Ann")
        for words in ("mothlight means hang a lantern and plant flowers",
                      "mistwing means mothlight and bring in the mist"):
            review = ann.respond("say", {"text": words})
            cast = ann.respond("confirm", dict(review, try_now=True))
        self.undo("Ann", cast)
        before = game.forest("Ann")
        trace = ann.say("trace mothlight")
        self.assertEqual(trace["reply"].count("Ann (Forest 1)"), 1)
        self.assertIn("I hear those words in “mistwing”", trace["reply"])
        self.assertIn("hang a lantern, then plant flowers", trace["reply"])
        self.assertEqual(len(trace["provenance"]["uses"]), 1)
        child = ann.say("trace mistwing")
        self.assertIn("“mothlight”", child["reply"])
        self.assertFalse(child["provenance"]["uses"])
        self.assertNotIn("change that clearing", child["reply"])
        self.assertEqual(game.forest("Ann"), before)

    def test_a_greeting_can_be_named_borrowed_and_woven_by_talking(self):
        def say(place, text):
            return game.Dialogue(place).respond("say", {"text": text})

        self.assertNotIn("ask", say("Ann", "Hello!"))
        say("Ann", "plant flowers")
        self.assertNotIn("confirm", say("Ann", "Wildrose"))
        self.assertNotIn("confirm", say("Ann", "hello"))
        review = say("Ann", "Let's call that hello.")
        self.assertEqual(review["definition"], "plant flowers")
        self.assertFalse(game.SPARK.known())
        self.assertTrue(game.Dialogue("Ann").respond("confirm", review)["learned"])
        self.assertEqual(len(game.WORLD.issues), 1)
        hello = say("Bo", "Hello!")
        self.assertIn("flowers", game.WORLD.of("Bo")["things"])
        why = game.Dialogue("Bo").respond("say", dict(text="Why did you do that?", about=hello["about"]))
        self.assertIn("plant flowers", why["reply"])
        say("Bo", "hang a lantern")
        review = say("Bo", "Call that welcome home")
        self.assertEqual(review["definition"], "hello, then hang a lantern")
        self.assertTrue(game.Dialogue("Bo").respond("confirm", review)["learned"])
        self.assertEqual(len(game.WORLD.issues), 3)
        self.assertIn("welcome home", say("Ann", "What other spells use hello?")["reply"])
        say("Cy", "Welcome home!")
        self.assertEqual(game.last("Cy")["inside"][0]["form"], "hello at {P}")
        self.assertIn("lantern", game.WORLD.of("Cy")["things"])
        self.assertIn("Bo", say("Cy", "What happened the last time someone said hello?")["reply"])
        self.assertNotIn("issue", say("Ann", "Call that hello"))
        self.assertEqual(len(game.WORLD.issues), 4)

    def test_definition_by_speaking_needs_review_and_keeps_references(self):
        ann = self.at("Ann")
        draft = ann.respond("say", {"text":"Dawn means wear silver, then bring in the mist."})
        revised = ann.respond("teach", dict(draft, text="Just the mist."))
        self.assertEqual(revised["definition"], "bring in the mist")
        self.assertNotEqual(draft["proposal"], revised["proposal"])
        # The pinned grammar cannot read "dawn" back on its own. A new
        # name must keep the correction and leave no half-taught phrase.
        self.assertTrue(ann.respond("confirm", dict(revised, source="save"))["name_needed"])
        self.assertFalse(game.SPARK.known())
        retry = ann.respond("invent", {"text":"dawn fog"})
        renamed = ann.respond("teach", dict(retry, text=revised["definition"]))
        self.assertTrue(ann.respond("confirm", dict(renamed, source="save"))["learned"])
        self.assertFalse(game.WORLD.issues)
        child = ann.respond("say", {"text":"Silver dawn means dawn fog, then wear silver"})
        self.assertIn("follows changes", child["reply"])
        self.assertTrue(ann.respond("confirm", dict(child, source="save"))["learned"])
        conflict = ann.respond("say", {"text":"Dawn fog means build a bench"})
        self.assertTrue(conflict["name_needed"])
        self.assertEqual(conflict["definition"], "build a bench")
        self.assertFalse(game.WORLD.issues)
        self.at("Bo").say("silver dawn")
        self.assertTrue(game.WORLD.of("Bo")["mist"])
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")

    def test_recollection_contrasts_the_same_spell_across_forests_without_replaying_it(self):
        ann = self.at("Ann")
        ann.invent("first glow")
        ann.teach("clear the brush, then build a fire pit")
        ann.confirm(ann.question.version, try_now=False)
        self.at("Bo").say("first glow")
        for title in ("Glen", "Reed", "Fern", "Willow"):
            game.enter(title, create=True)
        self.at("Willow").say("first glow")
        self.assertTrue(game.WORLD.over())
        game.enter("Ash", create=True)
        ash = self.at("Ash")
        ash.say("first glow")
        before = game.book("Ash"), game.SPARK.known(), len(game.WORLD.issues)
        reply = ash.say("Do you remember first glow?")["reply"]
        self.assertIn("at Willow in an earlier forest", reply)
        self.assertIn("low branches", reply)
        self.assertIn("At Ash", reply)
        self.assertIn("a fire came to life", reply)
        self.assertNotIn("Bo", reply)
        self.assertNotIn("Willow", ash.say("What happened last time?")["reply"])
        self.assertEqual((game.book("Ash"), game.SPARK.known(), len(game.WORLD.issues)), before)
        self.assertNotIn("Willow", ash.say("Where has first glow worked?")["reply"])

    def test_recollection_chooses_related_starting_scenes_and_omits_duplicate_results(self):
        ann = self.at("Ann")
        ann.invent("hearthside gathering")
        ann.teach("build a bench, then put stones round the fire")
        self.confirm("Ann")
        for place in ("Bo", "Cy"):
            self.at(place).say("build a bench")
            self.at(place).say("hearthside gathering")
        for title in ("Fern", "Vale", "Reed", "Brook"):
            game.enter(title, create=True)
        # Brook and Ann are both pines. A more recent full cast happened at Fern.
        self.at("Fern").say("hearthside gathering")
        answer = self.at("Brook").say("Do you remember hearthside gathering?")["reply"]
        self.assertIn("At Ann, a bench and a ring of stones appeared.", answer)
        self.assertIn("At Cy, I found a bench already there. A ring of stones appeared.", answer)
        self.assertNotIn("At Fern", answer)
        self.assertNotIn("At Bo", answer)
        self.assertIn("at Fern", self.at("Brook").say("What happened last time?")["reply"])

    def test_recollection_excludes_mixed_nested_and_retired_casts(self):
        ann = self.at("Ann")
        for name, body in (("moonlichen", "wear silver"), ("silver dusk", "moonlichen, then hang a lantern")):
            ann.invent(name)
            ann.teach(body)
            self.assertTrue(ann.confirm(ann.question.version, try_now=False)["learned"])
        self.at("Bo").say("silver dusk")
        self.at("Cy").say("moonlichen, then build a bench")
        self.assertIn("no memory", ann.say("Do you remember moonlichen?")["reply"])
        ann.say("moonlichen")
        self.assertIn("At Ann", ann.say("Do you remember moonlichen?")["reply"])
        game.last("Ann")["retired"] = True
        self.assertIn("no memory", ann.say("Do you remember moonlichen?")["reply"])

    def test_recall_uses_the_historical_effect_and_respects_undo(self):
        ann, bo = self.at("Ann"), self.at("Bo")
        draft = ann.respond("say", {"text":"River veil means bring in the mist"})
        ann.respond("confirm", dict(draft, source="save"))
        self.assertIn("no memory", bo.say("Do you remember river veil?")["reply"])
        first = bo.say("river veil")
        self.assertIn("Mist gathered", bo.say("What happened last time?")["reply"])
        self.undo("Bo", first)
        self.assertIn("taken back", bo.say("What happened last time?")["reply"])
        self.assertIn("no memory", bo.say("Do you remember river veil?")["reply"])
        bo.say("river veil")
        self.repair("Bo")
        bo.teach("wear copper")
        bo.confirm(bo.question.version, try_now=False)
        answer = ann.say("Do you remember river veil?")["reply"]
        self.assertIn("wear copper", answer)
        self.assertIn("Mist gathered", answer)
        ann.say("river veil")
        contrast = ann.say("Do you remember river veil?")["reply"]
        self.assertIn("Back then at Bo, the words meant bring in the mist", contrast)
        self.assertIn("lichen turned copper", contrast)
        ann.say("river veil")
        self.assertIn("Nothing changed", ann.say("What happened last time?")["reply"])
        self.assertEqual(game.SPARK.rows()[0].standing.uses_ok, 1)

    def test_naming_six_separate_turns_keeps_the_whole_routine_without_replay(self):
        ann = self.at("Ann")
        steps = ["clear the brush", "build a fire pit", "gather wood", "add a log",
                 "wear silver", "bring in the mist"]
        for step in steps:
            ann.say(step)
        before = game.WORLD.of("Ann")
        self.assertEqual(logs(before), 2)
        draft = ", then ".join(steps)
        self.assertEqual(game.look("Ann")["sequence"], draft)
        review = ann.respond("say", dict(text="Call that emberveil", observed=6))
        self.assertEqual(review["definition"], draft)
        self.assertEqual(review["question"]["memory"], 6)
        self.assertFalse(game.SPARK.known())
        saved = game.Dialogue("Ann").respond("confirm", dict(review, source="input"))
        self.assertTrue(saved["learned"])
        self.assertNotIn("issue", saved)
        self.assertEqual(len(game.WORLD.issues), 6)
        self.assertEqual(game.WORLD.of("Ann"), before)
        self.at("Bo").say("emberveil")
        self.assertEqual(game.describe(game.last("Bo")["steps"]), draft)
        self.assertEqual(logs(game.WORLD.of("Bo")), 2)

    def test_recent_sequence_keeps_whole_clauses_within_the_limit(self):
        mine = game.WORLD.of("Ann")
        turn = dict(id=1, clearing=mine["name"], status="merged", outcome="changed", at=1,
                    steps=[dict(tool="tint", thing="silver")])
        words = ["a"*60, "b"*60, "c"*60, "d"*60]
        turns = [dict(turn, spoken=word) for word in words]
        self.assertEqual(game.recent_sequence(mine, turns), ", then ".join(words[1:]))
        full = dict(turn, performed=["gather wood", "a"*48])
        exact = ", then ".join(["gather wood", "a"*48, *words[-2:]])
        self.assertEqual(len(exact), 200)
        self.assertEqual(game.recent_sequence(mine, [full, *turns[-2:]]), exact)
        full["performed"][1] += "a"
        self.assertEqual(game.recent_sequence(mine, [full, *turns[-2:]]),
                         ", then ".join(["a"*49, *words[-2:]]))

    def test_recent_sequence_stops_at_interruptions_and_gaps(self):
        mine = game.WORLD.of("Ann")
        turn = dict(id=1, clearing=mine["name"], status="merged", outcome="changed", at=100,
                    steps=[dict(tool="tint", thing="silver")])
        latest = [dict(turn, at=220, spoken="mistfall"), dict(turn, at=339, spoken="nightfall")]
        for interruption in (dict(status="refused"), dict(status="undone"), dict(retired=True),
                             dict(outcome="unchanged"), dict(clearing="elsewhere"), dict(at=100),
                             dict(steps=[dict(tool="supply", thing="timber")]), dict(performed=[None])):
            with self.subTest(interruption=interruption):
                barrier = {**turn, "at":150, **interruption}
                self.assertEqual(game.recent_sequence(mine, [turn, barrier, *latest]), "mistfall, then nightfall")
                self.assertIsNone(game.recent_sequence(mine, [turn, barrier, latest[0]]))
        self.assertEqual(game.recent_sequence(mine, [dict(turn, at=101), *latest]),
                         "wear silver, then mistfall, then nightfall")

    def test_speaking_a_name_proposes_a_local_memory(self):
        ann = self.at("Ann")
        ann.say("wear silver")
        ann.say("bring in the mist")
        self.assertTrue(self.at("Bo").say("Moonlichen.")["ask"])
        for words in ("Thanks!", "What can you do?", "fire", "Call that fire"):
            self.assertEqual(set(ann.respond("say", {"text":words})), {"reply"})
        for words in ("Moonlichen.", "Call that moonlichen", "Let’s call it silver dusk",
                      "Remember that as moonlichen", "I'll name it moonlichen"):
            review = ann.respond("say", {"text":words})
            self.assertTrue(review.get("confirm"), review)
            self.assertEqual(review["definition"], "wear silver, then bring in the mist")
            self.assertEqual(review["question"]["memory"], 2)
            # The spirit offers its reading of recent steps as a guess the visitor can correct.
            self.assertIn("… for what we just did: “wear silver, then bring in the mist”? "
                          "Shall I remember it for the whole forest?", review["reply"])
        corrected = ann.teach("bring in the mist")
        self.assertTrue(corrected["reply"].endswith("… So that means “bring in the mist”. "
                                                    "Shall I remember it for the whole forest?"), corrected["reply"])
        review = ann.respond("say", {"text":"Moonlichen."})
        self.assertFalse(game.SPARK.known())
        saved = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
        self.assertTrue(saved.get("learned"), saved)
        self.assertEqual(len(game.WORLD.issues), 2)
        self.assertIn("issue", self.at("Bo").say("Moonlichen."))
        self.assertTrue(game.WORLD.of("Bo")["mist"])
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")
        self.assertNotIn("issue", ann.say("Call that Moonlichen"))
        self.assertEqual(len(game.WORLD.issues), 3)

    def test_correct_or_decline_a_memory(self):
        ann = self.at("Ann")
        ann.say("wear silver, then bring in the mist")
        first = ann.respond("say", {"text":"moonlichen"})
        ann.cancel()
        self.assertFalse(game.SPARK.known())
        revised = game.Dialogue("Ann").respond("teach", dict(first, text="Just the mist."))
        self.assertEqual(revised["definition"], "bring in the mist")
        self.assertNotEqual(revised["proposal"], first["proposal"])
        self.assertTrue(game.Dialogue("Ann").respond("confirm", dict(revised, source="save"))["learned"])
        self.at("Bo").say("moonlichen")
        self.assertTrue(game.WORLD.of("Bo")["mist"])
        self.assertNotIn("lichen", game.WORLD.of("Bo"))

    def test_interrupted_memory_needs_a_new_review_of_the_original_steps(self):
        ann = self.at("Ann")
        ann.say("wear silver, then bring in the mist")
        review = ann.respond("say", {"text":"moonlichen"})
        game.Dialogue("Ann").say("build a bench")
        self.assertNotIn("confirm", ann.respond("say", {"text":"moonlichen","observed":1}))
        again = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
        self.assertTrue(again["confirm"])
        self.assertNotEqual(again["proposal"], review["proposal"])
        self.assertEqual(again["question"], review["question"])
        self.assertEqual(again["definition"], review["definition"])
        self.assertIn("clearing changed", again["reply"])
        self.assertNotIn("bench", again["reply"])
        self.assertEqual(game.Dialogue("Ann").respond("confirm", review), again)
        self.assertFalse(game.SPARK.known())
        self.assertTrue(game.Dialogue("Ann").respond("confirm", again)["learned"])
        self.assertEqual(len(game.WORLD.issues), 2)
        self.at("Bo").say("moonlichen")
        self.assertEqual(len(game.last("Bo")["steps"]), 2)
        self.assertEqual(game.WORLD.of("Bo")["lichen"], "silver")
        self.assertTrue(game.WORLD.of("Bo")["mist"])

    def test_interrupted_memory_keeps_edits_and_rejects_unrelated_turns(self):
        ann = self.at("Ann")
        ann.say("wear silver, then bring in the mist")
        review = ann.respond("say", {"text":"moonlichen"})
        self.at("Bo").say("build a bench")
        for number in (None, True, 2, 999):
            other = dict(review, question=dict(review["question"], memory=number))
            self.assertTrue(game.Dialogue("Ann").respond("confirm", other)["stale"])
        game.Dialogue("Ann").say("plant flowers")
        revised = game.Dialogue("Ann").respond("teach", dict(review, text="Just the mist."))
        self.assertEqual(revised["definition"], "bring in the mist")
        game.Dialogue("Ann").say("build a bench")
        again = game.Dialogue("Ann").respond("confirm", revised)
        self.assertEqual(again["definition"], revised["definition"])
        self.assertNotEqual(again["proposal"], revised["proposal"])
        self.assertFalse(game.SPARK.known())
        self.assertTrue(game.Dialogue("Ann").respond("confirm", again)["learned"])
        self.assertEqual(len(game.WORLD.issues), 4)

    def test_live_dialogue_also_rechecks_the_demonstration_before_saving(self):
        ann = self.at("Ann")
        ann.say("wear silver")
        review = ann.say("call that moonlichen")
        game.Dialogue("Ann").say("plant flowers")
        again = ann.confirm(review["proposal"])
        self.assertTrue(again["confirm"])
        self.assertEqual(again["definition"], "wear silver")
        self.assertFalse(game.SPARK.known())
        self.assertTrue(ann.confirm(again["proposal"])["learned"])
        self.assertEqual(len(game.WORLD.issues), 2)

    def test_third_evening_invites_a_name_without_replaying_the_routine(self):
        ann = self.at("Ann")
        start = game.WORLD.of("Ann")["since"]
        with patch("time.time", return_value=start) as clock:
            ann.say("clear the brush, then build a fire pit")
            for evening in range(3):
                clock.return_value += 180
                if evening == 1:
                    ann.say("collect wood, then add a log")
                else:
                    ann.say("gather wood")
                    ann.say("add a log")
                last = game.look("Ann")["last"]
                self.assertEqual("We’ve done this before." in last["line"], evening == 2)
                self.assertNotIn("We’ve done", last["change"])
            self.assertFalse(game.SPARK.known())
            self.assertIsNone(ann.question)
            before = game.WORLD.of("Ann"), len(game.WORLD.issues)
            review = ann.respond("say", dict(text="Emberkeep.", observed=last["id"]))
            self.assertEqual(review["definition"], "gather wood, then add a log")
            self.assertTrue(review["confirm"])
            self.assertFalse(game.SPARK.known())
            saved = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
            self.assertTrue(saved["learned"])
            self.assertEqual((game.WORLD.of("Ann"), len(game.WORLD.issues)), before)

    def test_repetition_crosses_clearings_but_never_supplies_a_name(self):
        game.enter("Dale", create=True)
        for name in ("Ann", "Bo", "Cy", "Dale"):
            self.at(name).say("wear silver, then bring in the mist")
            line = game.last(name)["line"]
            self.assertEqual("We’ve done this before." in line, name == "Cy")
            self.assertNotIn("Ann", line)
            self.assertFalse(game.SPARK.known())

    def test_repetition_is_quiet_for_known_sequences_and_rapid_repeats(self):
        ann = self.at("Ann")
        ann.invent("moonlichen")
        ann.teach("wear silver, then bring in the mist")
        ann.confirm(ann.question.version, try_now=False)
        for name in ("Ann", "Bo", "Cy"):
            self.at(name).say("wear silver, then bring in the mist")
            self.assertNotIn("We’ve done", game.last(name)["line"])
        with patch("time.time", return_value=game.WORLD.of("Ann")["since"]):
            ann.say("clear the brush, then build a fire pit")
            for _ in range(5):
                ann.say("gather wood, then add a log")
                self.assertNotIn("We’ve done", game.last("Ann")["line"])

    def test_repetition_does_not_join_distant_steps_or_reach_through_regrowth(self):
        start = game.WORLD.of("Ann")["since"]
        with patch("time.time", return_value=start) as clock:
            for name in ("Ann", "Bo", "Cy"):
                talk = self.at(name)
                talk.say("wear silver")
                clock.return_value += 180
                talk.say("bring in the mist")
                self.assertNotIn("We’ve done", game.last(name)["line"])
            for name in ("Ann", "Bo"):
                self.at(name).say("plant flowers, then hang a lantern")
            self.at("Cy").say("build a fire pit")
            self.assertTrue(game.WORLD.over())
            game.enter("Dale", create=True)
            self.at("Dale").say("plant flowers, then hang a lantern")
            self.assertNotIn("We’ve done", game.last("Dale")["line"])

    def test_repetition_ignores_undo_and_unchanged_steps(self):
        for name in ("Ann", "Bo", "Cy"):
            talk = self.at(name)
            talk.say("wear green, then bring in the mist")
            self.assertIsNone(game.look(name)["sequence"])
            self.assertNotIn("We’ve done", game.last(name)["line"])
            result = talk.say("plant flowers, then hang a lantern")
            self.assertNotIn("We’ve done", game.last(name)["line"])
            if name == "Ann":
                self.undo(name, result)

    def test_name_recent_steps_without_replaying(self):
        def view():
            return agents.options(game.look("Ann"), None)
        self.assertFalse(view()["ideas"])
        self.assertIn("gather wood", agents.options(game.look("Ann"), {"actions":True})["ideas"].values())
        ann = self.at("Ann")
        ann.say("clear the brush")
        self.assertIsNone(view()["sequence"])
        ann.say("gather wood")
        self.assertIsNone(game.look("Bo")["sequence"])
        self.assertEqual(view()["sequence"], "clear the brush, then gather wood")
        move = agents.select({"remember":"turning leaves"}, view())
        review = game.Dialogue("Ann").respond("invent", move)
        self.assertTrue(review["confirm"], review)
        self.assertFalse(game.SPARK.known())
        saved = game.Dialogue("Ann").respond("confirm", dict(review, source="save"))
        self.assertTrue(saved["learned"], saved)
        self.assertEqual(len(game.WORLD.issues), 2)
        self.assertEqual(game.SPARK.known()[0]["ok"], 0)
        self.at("Bo").say("turning leaves")
        self.assertEqual(game.last("Bo")["outcome"], "changed")
        self.assertEqual(game.SPARK.known()[0]["ok"], 1)
        self.at("Bo").say("build a bench")
        self.assertEqual(game.look("Bo")["sequence"], "turning leaves, then build a bench")
        ann.say("leave a sign saying hello")
        self.assertIsNone(view()["sequence"])
        self.assertNotIn("confirm", game.Dialogue("Ann").respond("invent", dict(move, text="rain basket")))

    def test_selected_parts_are_learned_and_reused_in_another_clearing(self):
        ann = self.at("Ann")
        question = ann.say("light a fire")
        self.assertTrue(question["ask"])
        view = agents.options(game.look("Ann"), question)
        numbers = {word:i for i,word in view["parts"].items()}
        lesson = agents.select({"teach":[numbers["clear the brush"],numbers["build a fire pit"]]},view)
        self.assertTrue(ann.teach(lesson["text"])["confirm"])
        self.assertFalse(game.WORLD.issues)
        self.assertTrue(self.confirm("Ann")["learned"])
        other = agents.options(game.look("Bo"), None)
        self.assertNotIn("light a fire", other["ideas"].values())
        self.at("Bo").say("light a fire")
        self.assertTrue(game.last("Bo")["used"])
        self.assertEqual(game.WORLD.of("Bo")["things"],["fire pit"])
        self.assertEqual(game.SPARK.known()[0]["ok"],2)
        self.assertNotIn("add a log",game.look("Bo")["ideas"])
        self.assertIn("add a log",game.look("Bo")["parts"])
        self.assertIn("clear the brush",game.look("Bo")["parts"])
        self.assertNotIn("clear the brush",game.look("Bo")["ideas"])

    def test_remote_spell_takes_precedence_over_map_shortcut(self):
        words = "find starlight"
        lookup = {"text": words, "source": "lookup"}
        self.assertTrue(self.at("Bo").respond("say", lookup)["lookup"])
        self.assertIsNone(game.last("Bo"))
        self.assertTrue(self.at("Ann").invent(words)["ask"])
        self.at("Ann").teach("call the aurora")
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertNotIn(words, game.forest("Bo")["phrases"])
        self.assertIn("issue", self.at("Bo").respond("say", lookup))
        self.assertTrue(game.WORLD.of("Bo")["aurora"])

    def test_shared_execution_without_a_directory(self):
        words = "sparkwhisper"
        self.assertTrue(self.at("Ann").invent(words)["ask"])
        self.at("Ann").teach("gather wood")
        self.assertTrue(self.confirm("Ann")["learned"])
        before = game.SPARK.known()
        for view in (game.forest("Bo"), game.look("Bo"), game.book("Bo"), self.at("Bo").listen()):
            self.assertNotIn(words, json.dumps(view))
        self.assertIn(words, game.book("Ann")["sprigs"])
        preview = self.at("Bo").preview(words)
        self.assertEqual(before, game.SPARK.known())
        self.assertIsNone(game.last("Bo"))
        self.at("Bo").say(words, "book", preview["reading"])
        self.assertEqual(logs(game.WORLD.of("Bo")), 3)
        self.assertIn(words, game.book("Bo")["sprigs"])
        self.assertNotIn(words, game.look("Bo")["parts"])
        self.assertNotIn(words, game.look("Bo")["ideas"])
        self.assertNotIn(words, json.dumps(game.book("Cy")))

    def test_invent_borrow_and_weave(self):
        self.assertTrue(self.at("Ann").invent("moonlichen")["ask"])
        self.assertTrue(self.at("Ann").teach("wear silver, then bring in the mist")["confirm"])
        self.assertNotIn("moonlichen", game.forest("Bo")["phrases"])
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertNotIn("moonlichen", game.forest("Bo")["phrases"])
        self.assertEqual(game.WORLD.of("Ann")["lichen"], "silver")
        self.assertIn("silver", game.book("Ann")["pages"][0]["line"])
        before = game.SPARK.known()
        preview = self.at("Bo").preview("moonlichen")
        self.assertIn("wear silver", preview["reply"])
        self.assertIn("at Ann", preview["reply"])
        self.assertNotIn("sprig", self.at("Bo").listen())
        self.assertEqual(game.book("Ann")["sprigs"]["moonlichen"], preview["sprig"])
        self.assertIsNone(game.last("Bo"))
        self.assertFalse(game.forest("Ann", since=0)["echoes"])
        self.assertEqual(before, game.SPARK.known())
        self.at("Bo").say("moonlichen", "book", preview["reading"])
        self.assertTrue(game.WORLD.of("Bo")["mist"])
        self.assertFalse(game.forest("Bo")["last"]["composed"])
        self.assertEqual(len(game.forest("Ann", since=0)["echoes"]), 1)
        self.assertTrue(self.at("Bo").invent("silver dusk")["ask"])
        proposal = self.at("Bo").teach("moonlichen, then hang a lantern")
        self.assertIn("wear silver", proposal["reply"])
        self.assertTrue(self.confirm("Bo")["learned"])
        self.assertIn("lantern", game.WORLD.of("Bo")["things"])
        echo = game.forest("Ann", 0)["echoes"][-1]
        self.assertIn("At Bo, someone wove “moonlichen” into “silver dusk”", echo[1])
        self.assertEqual(echo[2], "silver dusk")
        self.assertIn("hang a lantern", self.at("Ann").preview(echo[2])["reply"])
        self.assertNotIn("lantern", game.WORLD.of("Ann")["things"])
        child = next(e for e in game.book("Bo")["words"] if e["words"] == "silver dusk")
        self.assertEqual(child["sprig"][0], preview["sprig"][0])
        self.assertNotEqual(child["sprig"][1], preview["sprig"][1])
        self.assertIn("Woven from “moonlichen”, taught at Ann", " ".join(child["notes"]))
        self.assertEqual(child["origin"]["parents"], [dict(words="moonlichen", sprig=preview["sprig"])])
        use = self.at("Cy").say("silver dusk")
        self.assertEqual(game.WORLD.of("Cy")["lichen"], "silver")
        self.assertTrue(game.forest("Cy")["last"]["composed"])
        self.assertIn("lantern", game.WORLD.of("Cy")["things"])
        self.assertIn("silver dusk", game.book("Ann")["words"][0]["memory"]["woven"])
        visitor = self.at("Cy")
        count = len(game.WORLD.issues)
        self.assertIn("I hear those words in “silver dusk”", visitor.say("trace moonlichen")["reply"])
        child_trace = visitor.say("trace silver dusk")["reply"]
        self.assertIn("First taught at Bo (Forest 1)", child_trace)
        self.assertIn("It changed Bo (Forest 1), Cy (Forest 1)", child_trace)
        self.assertIn("follows changes to “moonlichen” from Ann (Forest 1)", child_trace)
        self.assertIn("Bo", visitor.say("where was silver dusk invented?")["reply"])
        self.assertIn("moonlichen", visitor.say("what other expressions does it use?")["reply"])
        self.assertIn("Cy", visitor.say("where has silver dusk been used successfully?")["reply"])
        self.assertEqual(len(game.WORLD.issues), count)
        self.undo("Cy", use)
        self.assertNotIn("Cy", visitor.say("where has silver dusk been used successfully?")["reply"])
        base = next(p for p in game.SPARK.known() if p["form"] == "moonlichen at {P}")
        self.assertEqual(base["wrong"], 0)
        self.assertNotIn("lichen", game.WORLD.of("Cy"))
        self.assertFalse(game.forest("Cy")["last"]["composed"])
        preview = self.at("Cy").preview("silver dusk")
        self.repair("Ann")
        self.at("Ann").teach("wear copper")
        self.confirm("Ann")
        reply = self.at("Cy").say("silver dusk", "book", preview["reading"])
        self.assertIn("wear copper", reply["reply"])
        self.assertNotIn("issue", reply)
        self.assertNotIn("lichen", game.WORLD.of("Cy"))
        self.at("Cy").say("silver dusk", "book", reply["reading"])
        self.assertEqual(game.WORLD.of("Cy")["lichen"], "copper")
        self.assertIn("lantern", game.WORLD.of("Cy")["things"])
        history = " ".join(next(e for e in game.book("Bo")["words"] if e["words"] == "silver dusk")["notes"])
        self.assertIn("taught at Ann", history)
        self.assertIn("wear silver", history)
        self.assertIn("wear copper", history)
        trace = self.at("Cy").say("how has the meaning of silver dusk changed?")
        self.assertIn("wear silver", trace["reply"])
        self.assertIn("wear copper", trace["reply"])
        self.assertEqual(trace["provenance"]["dependencies"][0]["words"], "moonlichen")
        self.at("Cy").say("silver dusk")
        self.assertEqual(game.last("Cy")["outcome"], "unchanged")
        self.assertFalse(game.forest("Cy")["last"]["composed"])

    def test_invent_does_not_execute_or_replace_a_name(self):
        self.assertTrue(self.at("Bo").invent("wear copper")["name_needed"])
        self.assertIsNone(game.last("Bo"))
        for player in ("Ann", "Bo"):
            self.assertTrue(self.at(player).invent("amber veil")["ask"])
            self.assertTrue(self.at(player).teach("wear copper" if player == "Ann" else "wear silver")["confirm"])
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertTrue(self.confirm("Bo")["name_needed"])
        self.assertIsNone(game.last("Bo"))
        self.assertIn("wear copper", self.at("Bo").preview("amber veil")["reply"])
        self.at("Bo").invent("dawn bell")
        self.assertTrue(self.at("Bo").teach("wear silver")["confirm"])
        self.at("Bo").cancel()
        self.assertNotIn("learned", self.confirm("Bo"))
        self.assertNotIn("dawn bell", game.forest("Bo")["phrases"])

    def test_an_unanswered_question_cannot_replace_words_that_now_work(self):
        def visit(move, **body):
            return game.Dialogue("Bo").respond(move, body)

        question = visit("say", text="evening hush")["question"]
        review = visit("teach", question=question, text="wear silver")
        self.at("Ann").say("evening hush")
        self.at("Ann").teach("hang a lantern")
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertTrue(visit("confirm", **review).get("name_needed"))
        self.assertTrue(visit("teach", question=question, text="wear copper").get("name_needed"))
        native = dict(question, words="build a bench", request="build a bench")
        self.assertTrue(visit("teach", question=native, text="wear copper").get("name_needed"))
        self.assertIsNone(game.last("Bo"))
        self.assertIn("hang a lantern", visit("preview", text="evening hush")["reply"])
        self.assertEqual(len(chronicle.lessons(game.WORLD)), 1)

    def test_changed_dependency_needs_a_new_confirmation(self):
        self.at("Ann").say("hold the dawn")
        self.at("Ann").teach("gather wood")
        self.confirm("Ann")
        self.at("Bo").say("greet the hills")
        self.assertTrue(self.at("Bo").teach("hold the dawn, then hang a lantern")["confirm"])
        self.repair("Ann")
        self.at("Ann").teach("bring in the mist")
        self.confirm("Ann")
        before = game.WORLD.of("Bo")
        reply = self.confirm("Bo")
        self.assertTrue(reply["confirm"])
        self.assertIn("mist", reply["reply"])
        self.assertEqual(before, game.WORLD.of("Bo"))
        self.assertIsNone(game.last("Bo"))
        self.assertEqual(len(game.chronicle.lessons(game.WORLD)), 2)
        self.assertTrue(self.confirm("Bo")["learned"])
        self.assertTrue(game.WORLD.of("Bo")["mist"])
        self.assertIn("lantern", game.WORLD.of("Bo")["things"])
        self.assertIn("mist", game.chronicle.lessons(game.WORLD)[-1]["meaning"])

    def test_review_expires_even_when_a_nested_meaning_changes_back(self):
        def visit(move, **body):
            return game.Dialogue("Cy").respond(move, body)

        self.at("Ann").say("dew drop")
        self.at("Ann").teach("wear silver")
        self.assertTrue(self.confirm("Ann")["learned"])
        self.at("Bo").say("morning dew")
        self.at("Bo").teach("dew drop, then hang a lantern")
        self.assertTrue(self.confirm("Bo")["learned"])
        question = visit("invent", text="morning garden")["question"]
        review = visit("teach", question=question, text="morning dew, then plant flowers")
        for color in ("copper", "silver"):
            self.repair("Ann")
            self.at("Ann").teach("wear " + color)
            self.assertTrue(self.confirm("Ann")["learned"])

        revised = visit("confirm", **review)
        self.assertTrue(revised["confirm"])
        self.assertNotEqual(revised["proposal"], review["proposal"])
        self.assertIn("wear silver, then hang a lantern, then plant flowers", revised["reply"])
        self.assertIsNone(game.last("Cy"))
        self.assertNotIn("morning garden", game.forest("Cy")["phrases"])
        self.assertTrue(visit("confirm", **revised)["learned"])
        self.assertEqual(game.WORLD.of("Cy")["lichen"], "silver")

    def test_unrelated_lesson_does_not_invalidate_confirmation(self):
        self.at("Bo").say("morning chorus")
        self.assertTrue(self.at("Bo").teach("hang a lantern")["confirm"])
        self.at("Ann").say("quiet clearing")
        self.assertTrue(self.at("Ann").teach("build a bench")["confirm"])
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertTrue(self.confirm("Bo")["learned"])
        self.assertIn("lantern", game.WORLD.of("Bo")["things"])

    def test_poll_cannot_mix_a_new_reply_with_the_old_clearing(self):
        queued = []
        with patch.object(game, "start_action", queued.append):
            self.at("Ann").say("wear silver")
        world = game.WORLD
        read = world.clearings
        attempted = threading.Event()

        def finish():
            # If the read still owns the lock, let it finish first.
            if not world.lock.acquire(blocking=False):
                attempted.set()
                game.work(queued[0])
                return
            try:
                game.work(queued[0])
            finally:
                world.lock.release()
                attempted.set()

        worker = threading.Thread(target=finish)
        def interrupted_read():
            places = read()
            if worker.ident is None:
                worker.start()
                self.assertTrue(attempted.wait(5))
            return places

        with patch.object(world, "clearings", interrupted_read):
            view = game.forest("Ann")
        worker.join(5)
        self.assertFalse(worker.is_alive())
        home = next(c for c in view["clearings"] if c["name"] == view["you"])
        self.assertEqual(view["last"]["status"] == "merged", home.get("lichen") == "silver")
        self.assertEqual(world.of("Ann")["lichen"], "silver")

    def test_one_worker_preserves_submission_order(self):
        started, release = threading.Event(), threading.Event()
        order = []
        original = actions.apply
        def pause_first(issue, draft):
            order.append(issue["id"])
            if len(order) == 1:
                started.set()
                release.wait(10)
            return original(issue, draft)
        with patch.object(game, "start_action", self.enqueue), patch.object(actions, "apply", pause_first):
            try:
                first = self.at("Ann").say("build a bench")["issue"]
                self.assertTrue(started.wait(5))
                second = self.at("Bo").say("build a tent")["issue"]
                third = self.at("Ann").say("clear the bench")["issue"]
            finally:
                release.set()
                game.PENDING.join()
        self.assertEqual(order, [first, second, third])
        self.assertEqual([i["status"] for i in game.WORLD.current()], ["merged"] * 3)
        self.assertNotIn("bench", game.WORLD.of("Ann")["things"])

    def test_public_ending_remains_after_regrowth_without_lessons(self):
        self.assertEqual(game.book("Ann")["chapters"], [])
        self.at("Cy").say("build a fire pit")
        ending = game.lost(game.WORLD.over())
        game.enter("Next", create=True)
        chapter = game.book("Next")["chapters"][0]
        self.assertEqual(chapter["ending"], ending)
        self.assertIn("build a fire pit", ending["line"])
        self.assertIn("brush", ending["line"])
        self.assertFalse(chapter["words"])

    def test_book_through_regrowth(self):
        game.enter("Moss", create=True)
        self.at("Moss").agent = True
        words = "evening hush"
        self.at("Ann").say(words)
        self.at("Ann").teach("bring in the mist")
        self.assertFalse(game.book("Ann")["words"])
        self.confirm("Ann")
        self.assertNotIn("margin", game.book("Ann")["pages"][0])
        self.at("Bo").say(words)
        self.at("Bo").say(words)
        self.assertEqual(len(game.book("Bo")["pages"]), 1)
        self.assertEqual(game.book("Bo")["pages"][0]["margin"], "Taught at Ann")
        use = game.Dialogue("Moss").say(words)
        self.assertIn("borrowed the words at Bo", game.book("Ann")["words"][0]["notes"][-1])
        self.undo("Moss", use)
        self.assertFalse(game.book("Moss")["pages"])
        self.repair("Moss")
        self.at("Moss").teach("call the aurora")
        self.assertTrue(self.confirm("Moss")["learned"])
        self.assertEqual(game.book("Bo")["pages"][0]["margin"], "Taught at Ann")
        self.at("Cy").say("build a fire pit")
        self.assertEqual(game.book("Bo")["chapters"][0]["places"], 4)
        self.assertNotIn(words, json.dumps(game.book("Cy")))
        game.enter("Ann", create=True)
        game.WORLD = World(game.WORLD.root)
        book = game.book("Ann")
        self.assertEqual(book["number"], 2)
        self.assertEqual(game.forest("Ann")["rings"], 1)
        self.assertFalse(book["words"])
        self.assertFalse(book["pages"])
        entry = book["chapters"][0]["words"][0]
        self.assertEqual(entry["words"], words)
        self.assertIn("bring in the mist", entry["notes"][0])
        self.assertIn("call the aurora", entry["notes"][1])
        self.assertIn("An agent", entry["notes"][1])
        self.assertEqual(entry["memory"]["places"], 3)
        self.assertEqual([m["title"] for m in entry["memory"]["moments"]], ["Ann", "Bo", "Moss"])
        self.assertEqual([m["meaning"] for m in entry["memory"]["moments"]],
                         ["bring in the mist", "bring in the mist", "call the aurora"])
        self.assertEqual([m["change"] for m in entry["memory"]["moments"]],
                         ["Mist gathered.", "Mist gathered.", "The aurora appeared."])
        self.assertTrue(entry["memory"]["moments"][-1]["agent"])
        self.at("Ann").say(words)
        self.assertTrue(game.WORLD.of("Ann")["aurora"])
        self.assertNotIn("mist", game.WORLD.of("Ann"))
        self.assertEqual(game.book("Ann")["pages"][0]["words"], words)
        self.assertEqual(game.book("Ann")["pages"][0]["margin"], "Taught at Moss · Forest 1")
        self.assertEqual(game.book("Ann")["chapters"], book["chapters"])
        memory = game.book("Ann")["words"][0]["memory"]
        self.assertEqual(memory["places"], 4)
        self.assertEqual([m["forest"] for m in memory["moments"]], [1, 1, 1, 2])

    def test_recover_grammar_and_change_together(self):
        words = "quiet weather"
        self.at("Ann").say(words)
        self.at("Ann").teach("bring in the mist")
        self.confirm("Ann")
        w = game.WORLD
        replace = w._replace
        def interrupt(path, value):
            if path.name == "grammar.json": raise OSError("lost process before saving standing")
            replace(path, value)
        with patch.object(w, "_replace", interrupt), self.assertRaises(OSError):
            self.at("Cy").say(words)
        expected = [row.to_json() for row in game.SPARK.rows()]
        for _ in range(2):
            game.WORLD = World(w.root)
            self.assertEqual(game.last("Cy")["status"], "merged")
            self.assertTrue(game.WORLD.of("Cy")["mist"])
            self.assertEqual(json.loads((w.root / "grammar.json").read_text()),
                             json.loads(json.dumps(expected)))
            self.assertEqual(len(game.forest("Ann", since=0)["echoes"]), 1)

    def test_namesake_does_not_inherit_credit_across_regrowth(self):
        self.at("Ann").say("silver sky")
        self.at("Ann").teach("call the aurora")
        self.confirm("Ann")
        prior = game.forest("Ann")["mark"]
        self.assertEqual(game.forest("Ann")["arrival_memory"]["words"], "silver sky")
        self.at("Cy").say("build a fire pit")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        game.enter("Bo", create=True)
        game.enter("Ann", create=True)
        game.WORLD = World(game.WORLD.root)
        self.assertNotEqual(prior, game.forest("Ann")["mark"])
        self.at("Ann").say("call the aurora")
        self.assertIsNone(game.forest("Ann")["arrival_memory"])
        self.assertNotIn("You taught", self.at("Ann").say("who taught you silver sky?")["reply"])
        self.at("Bo").say("silver sky", "book")
        self.assertEqual(game.last("Bo")["source"], "book")
        self.assertFalse(game.forest("Ann", since=0)["echoes"])

    def test_correction_travels(self):
        game.enter("Moss", create=True)
        self.at("Moss").agent = True
        base, routine = "bank the glow", "close the day"
        self.at("Ann").say(base)
        self.at("Ann").teach("gather wood")
        self.confirm("Ann")
        self.at("Bo").say(base, "suggestion")
        self.at("Moss").say(routine)
        self.at("Moss").teach(base + ", then hang a lantern")
        self.assertTrue(self.confirm("Moss")["learned"])
        self.at("Cy").say("clear the brush, then build a fire pit")
        original = game.WORLD.of("Cy")
        with patch("time.time", return_value=original["fed"] + 430):
            self.at("Cy").say(routine)
            old = game.last("Cy")
            self.assertEqual(old["outcome"], "changed")
            self.assertEqual(fire(game.WORLD.of("Cy")), "embers")
            # Restore the fixture without recording a rejection of the longer routine.
            game.WORLD.keep(original)
            self.repair("Bo")
            self.at("Bo").teach("gather wood, then add a log")
            self.assertTrue(self.confirm("Bo")["learned"])
            self.at("Cy").say(routine)
            here = game.WORLD.of("Cy")
            self.assertEqual((fire(here), logs(here)), ("blazing", 2))
            self.assertIn("lantern", here["things"])
            new = game.last("Cy")
            self.assertEqual(old["phrase"]["revision"], new["phrase"]["revision"])
            self.assertNotEqual(old["inside"][0]["revision"], new["inside"][0]["revision"])
            self.assertEqual(old["inside"][0]["expression"], new["inside"][0]["expression"])
            self.assertEqual(game.chronicle.lessons(game.WORLD)[-1]["previous"], old["inside"][0]["revision"])
        notes = game.book("Moss")["words"][0]["notes"]
        self.assertEqual(sum("revision from Bo" in note and "add a log" in note for note in notes), 1)
        self.at("Ann").say("build a fire pit")
        self.assertTrue(game.WORLD.over())
        game.enter("Dee", create=True)
        self.at("Dee").say("clear the brush, then build a fire pit")
        self.at("Dee").say(routine, "book")
        self.assertEqual(logs(game.WORLD.of("Dee")), 2)
        self.assertIn("lantern", game.WORLD.of("Dee")["things"])

    def test_conditions_survive(self):
        for words in ("build a fire so long as the brush is gone", "build a fire inside a ring of stones",
                      "build a fire inside the tent only after clearing the brush"):
            with self.subTest(words=words):
                self.assertEqual(set(self.at("Ann").say(words)), {"reply"})
                self.assertIsNone(self.at("Ann").question)
                self.assertIsNone(game.last("Ann"))
        self.assertTrue(self.at("Ann").say("build a fire, then do something mysterious").get("ask"))
        self.assertIsNone(game.last("Ann"))

    def test_reordering_has_no_credit_echo_or_memory(self):
        self.at("Ann").say("fresh seat")
        self.assertTrue(self.at("Ann").teach("clear the bench, then build a bench")["confirm"])
        self.confirm("Ann")
        self.at("Bo").say("build a bench, then build a tent")
        before = game.WORLD.of("Bo")
        self.assertLess(before["things"].index("bench"), before["things"].index("tent"))
        pages = game.book("Bo")["pages"]
        with patch.object(game.SPARK, "record") as record:
            same = self.at("Bo").say("fresh seat")
            self.assertEqual(game.last("Bo")["outcome"], "unchanged")
            self.assertEqual(game.WORLD.of("Bo"), before)
            self.assertEqual(game.book("Bo")["pages"], pages)
            self.assertFalse(game.forest("Ann", since=0)["echoes"])
            self.assertTrue(self.at("Bo").undo(same["issue"], same["undo"])["stale"])
            record.assert_not_called()

    def test_undo_never_counts_as_a_rejected_lesson(self):
        self.at("Bo").say("make camp")
        self.assertTrue(self.at("Bo").teach("build a bench")["confirm"])
        taught = self.confirm("Bo")
        self.at("Cy").say("make camp")
        before = game.SPARK.known()
        self.undo("Bo", taught)
        self.assertEqual(game.SPARK.known(), before)
        self.assertIn("issue", self.at("Ann").say("make camp"))
        self.assertEqual(game.WORLD.of("Bo")["things"], ["brush"])

    def test_sky_words(self):
        before = game.WORLD.of("Cy")
        self.assertTrue(self.at("Ann").say("midnight veil")["ask"])
        meaning = "bring in the mist, then call the aurora"
        self.assertIn(meaning, self.at("Ann").teach(meaning)["reply"])
        self.confirm("Ann")
        self.assertEqual(game.WORLD.of("Cy"), before)
        self.assertIn(meaning, self.at("Cy").say("what does midnight veil mean?")["reply"])
        use = self.at("Cy").say("midnight veil")
        self.assertIn("at Ann", use["reply"])
        self.assertEqual(game.WORLD.of("Cy"), dict(before, mist=True, aurora=True))
        view = game.forest("Cy")
        self.assertIn("Mist gathered", view["last"]["change"])
        self.assertNotIn("midnight veil", view["asks"])
        self.assertIn("midnight veil", view["phrases"])
        self.assertIn("bring in the mist", view["ideas"])
        self.assertNotIn("bring in the mist", view["asks"])
        self.assertIn("clear the mist", view["asks"])
        self.assertNotIn("light a fire", game.look("Bo")["ideas"])
        self.assertIn("build a fire pit", game.look("Bo")["ideas"])
        self.assertIn("clear the brush", game.look("Bo")["ideas"])
        echoes = game.forest("Ann", since=0)["echoes"]
        self.assertEqual(len(echoes), 1)
        self.assertIn("brought in the mist and called the aurora", echoes[0][1])
        self.undo("Cy", use)
        self.assertEqual(game.WORLD.of("Cy"), before)
        self.at("Ann").say("clear the mist")
        self.assertNotIn("mist", game.WORLD.of("Ann"))
        self.assertNotIn("midnight veil", game.forest("Ann")["asks"])
        self.assertTrue(game.WORLD.of("Ann")["aurora"])
        self.at("Ann").say("gather wood")
        self.assertNotIn("Mist", game.forest("Ann")["last"]["change"])
        self.at("Cy").say("call the aurora, then add a log")
        self.assertEqual(game.last("Cy")["status"], "refused")
        self.assertEqual(game.WORLD.of("Cy"), before)

    def test_shared_words(self):
        self.assertTrue(self.at("Ann").say("welcome spring")["ask"])
        self.assertTrue(self.at("Ann").teach("plant flowers")["confirm"])
        self.confirm("Ann")
        self.assertNotIn("welcome spring", game.forest("Cy")["asks"])
        before = game.SPARK.known()
        issue = game.last("Cy")
        self.assertIn("plant flowers", self.at("Cy").say("What does “welcome spring” mean?")["reply"])
        self.assertIn("at Ann", self.at("Cy").say("Who taught you that?")["reply"])
        self.assertIn("haven't been taught", self.at("Cy").say("Who taught you build a fire?")["reply"])
        self.assertEqual(game.last("Cy"), issue)
        self.assertEqual(game.SPARK.known(), before)
        self.assertTrue(self.at("Bo").say("make it lovely")["ask"])
        self.assertTrue(self.at("Bo").teach("welcome spring, then lay a rug")["confirm"])
        taught = self.confirm("Bo")
        first = taught["issue"]
        second = self.at("Cy").say("make it lovely")["issue"]
        self.assertEqual([n for n, *_ in game.forest("Ann", since=0)["echoes"]], [first, second])
        self.assertEqual([n for n, *_ in game.forest("Bo", since=first)["echoes"]], [second])
        self.assertFalse(game.forest("Ann", second)["echoes"])
        self.assertIn("plant flowers, then lay a rug", self.at("Cy").say("What does that mean?")["reply"])

        self.at("Cy").say("make it lovely")  # Already built.
        self.assertFalse(game.forest("Ann", since=second)["echoes"])
        standing = game.SPARK.known()
        memory = game.book("Ann")["words"][0]["memory"]
        self.assertEqual(memory["places"], 3)
        self.assertEqual(memory["woven"], ["make it lovely"])
        self.assertEqual(memory["moments"][-1]["issue"], second)
        self.assertTrue(memory["moments"][-1]["nested"])
        self.assertEqual(memory["moments"][-1]["words"], "make it lovely")
        self.assertIn("rug", memory["moments"][-1]["change"])
        self.assertEqual(game.SPARK.known(), standing)
        self.undo("Bo", taught)
        self.assertEqual(game.book("Ann")["words"][0]["memory"]["places"], 2)
        self.assertEqual([n for n, *_ in game.forest("Ann", since=0)["echoes"]], [second])

    def test_ending_after_another_player_restarts(self):
        mark = game.forest("Ann")["mark"]
        issue = self.at("Ann").say("Build a fire!")["issue"]
        game.last("Ann")["stood"] = 19.8
        end = game.forest("Cy")["over"]
        self.assertIn("19 seconds", end["score"])
        self.assertNotIn("Build a fire!", end["line"])
        self.assertIn("build a fire pit", end["line"])
        game.last("Ann")["line"] = "Legacy ending with raw words"
        self.assertEqual(game.forest("Ann")["last"]["line"], end["line"])
        receipt = game.look(mark=mark, issue=issue)["receipt"]
        self.assertEqual(receipt["line"], end["line"])
        self.assertEqual(receipt["outcome"], "lost")
        game.enter("Bo", create=True)
        self.assertTrue(game.look(mark=mark, issue=issue)["expired"])
        self.assertIsNone(game.forest(mark=mark)["you"])

    def test_loss_is_a_world_outcome_and_the_spirit_remembers_it_after_regrowth(self):
        words = "start the evening"
        self.assertNotEqual(game.forest("Bo")["asks"][0], words)
        self.assertTrue(self.at("Bo").say(words)["ask"])
        review = self.at("Bo").teach("build a fire pit")
        self.assertTrue(review["confirm"])
        self.assertTrue(review["forest_loss"])
        self.assertFalse(game.WORLD.over())
        self.confirm("Bo")
        self.assertTrue(game.WORLD.over())
        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")
        standing = game.SPARK.rows()[0].standing
        self.assertEqual((standing.uses_ok, standing.uses_failed, standing.uses_world), (0, 0, 1))
        game.enter("Cy", create=True)
        self.assertNotEqual(game.forest("Cy")["asks"][0], words)
        game.enter("Bo", create=True)
        before = game.SPARK.known()
        self.assertNotEqual(game.forest("Bo")["asks"][0], words)
        self.at("Bo").say("gather wood")
        self.assertNotEqual(game.forest("Bo")["asks"][0], words)
        bo = self.at("Bo")
        previous = game.last("Bo")
        answer = bo.say("Do you remember start the evening?")["reply"]
        self.assertIn("build a fire pit", answer)
        self.assertIn("at Bo in an earlier forest", answer)
        self.assertIn("forest fell", bo.say("What happened last time?")["reply"])
        self.assertNotIn("at Bo", bo.say("where has it worked?")["reply"])
        self.assertEqual(game.SPARK.known(), before)
        self.assertEqual(game.last("Bo"), previous)
        self.assertTrue(bo.say("start the evening means wear copper")["name_needed"])
        bo.say("clear the brush")
        self.assertIn("issue", bo.say(words))
        self.assertIsNone(game.WORLD.over())
        self.assertIn("lit a fire", bo.say("What happened last time?")["reply"])
        self.assertEqual(game.SPARK.rows()[0].standing.uses_ok, 1)

    def test_only_live_fires_score(self):
        self.at("Ann").say("clear the brush, then build a fire pit")
        start = game.WORLD.of("Ann")["fed"]
        with patch("time.time", return_value=start + 420):
            self.assertEqual(game.forest("Ann")["fires"], 1)
        with patch("time.time", return_value=start + 1020):
            self.assertEqual(game.forest("Ann")["fires"], 0)
            self.at("Ann").say("relight the fire")
            self.assertEqual(game.forest("Ann")["fires"], 1)
        with patch("time.time", return_value=start + 2040):
            self.at("Bo").say("build a fire pit")
        with patch("time.time", return_value=start + 5000):
            self.assertIn("1 lit clearing.", game.forest("Cy")["over"]["score"])

    def test_spirit_notices_the_place_without_proposing_a_spell(self):
        ann = self.at("Ann")
        self.assertIn("pines", ann.listen()["reply"])
        ann.say("hang a lantern, then bring in the mist")
        self.assertIn("moon", ann.listen()["reply"])
        ann.say("clear the mist")
        self.assertNotIn("mist", ann.listen()["reply"])
        ann.say("clear the brush, then build a fire pit, then hang a kettle")
        self.assertIn("kettle", ann.listen()["reply"])
        with patch("time.time", return_value=game.WORLD.of("Ann")["fed"] + 1020):
            self.assertIn("ashes", ann.listen()["reply"])

    def test_listening_interrupts_neither_a_lesson_nor_a_fire(self):
        self.assertEqual(self.at("Ann").listen()["cue"], "observe")
        self.at("Ann").say("clear the brush, then build a fire pit")
        self.assertEqual(self.at("Ann").listen()["cue"], "observe")
        self.at("Ann").say("gather wood")
        with patch("time.time", return_value=game.WORLD.of("Ann")["fed"] + 430):
            self.assertEqual(self.at("Ann").listen()["cue"], "observe")
        self.at("Ann").invent("keep the glow")
        self.assertNotIn("question", game.Dialogue("Ann").respond("listen", {}))
        check = self.at("Ann").teach("add a log")
        self.assertTrue(check["confirm"])
        self.assertNotIn("proposal", game.Dialogue("Ann").respond("listen", {}))
        self.assertTrue(self.confirm("Ann")["learned"])
        before = game.WORLD.of("Ann")
        count, standing = len(game.WORLD.issues), game.SPARK.known()
        with patch("time.time", return_value=before["fed"] + 430):
            for _ in range(3):
                idea = self.at("Ann").listen()
                self.assertNotIn("keep the glow", json.dumps(idea))
                self.assertEqual(idea["cue"], "observe")
        with patch("time.time", return_value=before["fed"] + 1020):
            self.assertEqual(self.at("Ann").listen()["cue"], "observe")
        self.assertEqual(game.WORLD.of("Ann"), before)
        self.assertEqual(len(game.WORLD.issues), count)
        self.assertEqual(game.SPARK.known(), standing)
        with patch("time.time", return_value=before["fed"] + 430):
            self.at("Ann").say("keep the glow")
            self.assertEqual(logs(game.WORLD.of("Ann")), logs(before) - 1)
            self.assertEqual(game.last("Ann")["source"], "input")
        with patch("time.time", return_value=before["fed"] + 860):
            self.at("Ann").say("keep the glow")
            self.assertEqual(logs(game.WORLD.of("Ann")), 0)
        with patch("time.time", return_value=before["fed"] + 1290):
            self.assertEqual(self.at("Ann").listen()["cue"], "observe")

    def test_taught_tending(self):
        for player in ("Ann", "Bo"):
            self.at(player).say("clear the brush, then build a fire pit")
        self.assertIn("gather wood", game.last("Ann")["line"])
        self.assertEqual(game.forest("Ann")["asks"][0], "gather wood")
        self.at("Ann").say("gather wood")
        self.assertEqual(game.forest("Ann")["asks"][0], "build a bench")
        self.assertIn("add a log", game.forest("Ann")["asks"])
        self.assertEqual(logs(game.WORLD.of("Ann")), 3)
        self.assertTrue(self.at("Ann").say("tend the fire")["ask"])
        self.assertTrue(self.at("Ann").teach("add a log")["confirm"])
        self.assertTrue(self.confirm("Ann")["learned"])
        self.assertNotIn("tend the fire", game.forest("Bo")["phrases"])
        self.assertIn("out of logs", self.at("Bo").preview("tend the fire")["reply"])
        self.assertNotIn("tend the fire", game.forest("Bo")["asks"])
        with patch("time.time", return_value=game.WORLD.of("Ann")["fed"] + 420):
            self.assertNotEqual(game.forest("Ann")["asks"][0], "tend the fire")
        self.assertEqual(logs(game.WORLD.of("Ann")), 2)
        standing = game.SPARK.known()
        self.at("Bo").say("tend the fire")
        self.assertEqual(game.SPARK.known(), standing)
        self.assertFalse(game.forest("Ann", since=0)["echoes"])
        self.assertEqual(game.last("Bo")["status"], "refused")
        self.assertIn("out of logs", game.last("Bo")["line"])
        with patch("time.time", return_value=game.WORLD.of("Ann")["fed"] + 420):
            self.assertNotIn("fire_words", game.forest("Ann"))
        self.at("Cy").say("clear the brush, then build a fire pit, then gather wood")
        self.at("Cy").say("tend the fire")
        self.assertIn("added a log", game.forest("Ann", since=0)["echoes"][0][1])
        self.assertTrue(self.at("Ann").say("settle in for the night")["ask"])
        self.assertTrue(self.at("Ann").teach("gather wood, tend the fire and hang a lantern")["confirm"])
        self.assertIn("issue", self.confirm("Ann"))
        self.assertNotIn("settle in for the night", game.forest("Bo")["asks"])
        self.assertIn("issue", self.at("Bo").say("settle in for the night"))
        self.assertEqual(logs(game.WORLD.of("Bo")), 2)
        self.assertIn("lantern", game.WORLD.of("Bo")["things"])
        self.assertIn("add a log", self.at("Bo").say("what does tend the fire mean?")["reply"])
        old = game.WORLD.of("Bo")
        with patch("time.time", return_value=old["fed"] + 1020):
            self.assertNotIn("tend the fire", game.forest("Bo")["asks"])
            self.assertNotIn("settle in for the night", game.forest("Bo")["asks"])
            self.assertEqual(game.WORLD.of("Bo"), old)
            self.at("Bo").say("add another log")
            self.assertEqual(game.WORLD.of("Bo"), old)
            relit = self.at("Bo").say("relight the fire")
            self.assertEqual(fire(game.WORLD.of("Bo")), "blazing")
            self.undo("Bo", relit)
            self.assertEqual(game.WORLD.of("Bo"), old)

    def test_pattern_review_shows_nested_steps_and_their_revisions(self):
        visit = lambda move, **body: game.Dialogue("Bo").respond(move, body)
        self.at("Ann").say("morning glow")
        self.at("Ann").teach("clear the bench, then wear copper")
        self.assertTrue(self.confirm("Ann")["learned"])
        visit("say", text="build a bench")
        question = visit("say", text="make a dappled tent")["question"]
        review = visit("teach", question=question, text="build a tent, then morning glow")
        self.assertIn("whatever you name", review["reply"])
        self.assertIn("pitch a tent, then clear the bench, then wear copper", review["reply"])
        before = game.WORLD.of("Bo")
        self.repair("Ann")
        self.at("Ann").teach("wear silver, then hang a lantern")
        self.assertTrue(self.confirm("Ann")["learned"])
        revised = visit("confirm", **review)
        self.assertTrue(revised["confirm"])
        self.assertNotEqual(revised["proposal"], review["proposal"])
        self.assertIn("pitch a tent, then wear silver, then hang a lantern", revised["reply"])
        self.assertNotIn("clear the bench", revised["reply"])
        self.assertEqual(game.WORLD.of("Bo"), before)
        self.assertTrue(visit("confirm", **revised)["learned"])
        here = game.WORLD.of("Bo")
        self.assertEqual(here["things"], ["brush", "bench", "tent", "lantern"])
        self.assertEqual(here["lichen"], "silver")
        self.assertIn("hang a hammock, then wear silver, then hang a lantern",
                      self.at("Cy").preview("make a dappled hammock")["reply"])

    def test_terrain_words_cannot_break_a_portable_spell(self):
        for i in range(3, 13):
            game.enter("Hill " + chr(97+i), create=True)
        hill = self.at("Hill m")
        self.assertEqual(game.WORLD.of("Hill m")["name"], "little pine clearing")
        for actor, words, steps in ((hill, "hearthside gathering", "build a bench"),
                                    (self.at("Ann"), "frost bloom", "wear silver")):
            actor.invent(words)
            actor.teach(steps)
            self.assertTrue(actor.confirm(actor.question.version, try_now=False)["learned"])
        for name in ("Ann", "Bo", "Hill m"):
            for words in ("hearthside gathering", "frost bloom"):
                self.assertIn("issue", self.at(name).say(words))
                turn = game.last(name)
                self.assertEqual(turn["steps"][0]["place"], game.WORLD.of(name)["name"])
                self.assertEqual(turn["spoken"], words)
        # “the pine clearing” is a local alias here. Birch is a different destination.
        self.assertNotIn("issue", hill.say("frost bloom at the birch clearing"))
        self.assertNotIn("issue", hill.say("frost bloom tomorrow"))

    def test_compound_pattern_moves_only_the_named_object(self):
        ann = self.at("Ann")
        self.assertTrue(ann.say("make a moon bright bench")["ask"])
        review = ann.teach("build a bench, then hang a lantern")
        self.assertIn("whatever you name", review["reply"])
        self.assertFalse(game.SPARK.known())
        self.confirm("Ann")
        self.at("Bo").say("make a moon bright hammock")
        self.assertEqual(game.WORLD.of("Bo")["things"], ["brush", "hammock", "lantern"])

    def test_scene_and_step_evidence_do_not_credit_a_refused_draft(self):
        ann = self.at("Ann")
        ann.say("build a bench")
        ann.invent("starseat")
        ann.teach("build a bench, then hang a lantern")
        self.confirm("Ann")
        self.assertIn("Only 1 of 2", ann.trace("starseat", "last")["reply"])
        ann.say("starseat")
        trail = ann.trace("starseat")["provenance"]
        self.assertEqual(len(trail["uses"]), 1)
        first, second = trail["attempts"]
        self.assertEqual(first["step_changes"], [False, True])
        self.assertNotIn("lantern", first["scene"]["things"])
        self.assertEqual(second["outcome"], "unchanged")
        ann.invent("emberseat")
        ann.teach("pitch a tent, then add a log")
        self.confirm("Ann")
        trail = ann.trace("emberseat")["provenance"]
        self.assertFalse(trail["uses"])
        attempt, = trail["attempts"]
        self.assertEqual((attempt["outcome"], attempt["blocked_step"]), ("refused", 2))
        self.assertIsNone(attempt["step_changes"])
        self.assertNotIn("tent", game.WORLD.of("Ann")["things"])
        self.assertIn("step 2", ann.trace("emberseat", "last")["reply"])
        self.assertIn("I stopped at step 2", ann.say("Do you remember emberseat?")["reply"])

    def test_observations_follow_the_clearing_without_starting_a_lesson(self):
        ann = self.at("Ann")
        ann.say("build a bench")
        self.assertIn("Yes", ann.say("Is there a bench here?")["reply"])
        self.assertNotIn("Yes", self.at("Bo").say("Is there a bench here?")["reply"])
        for line in ("What do you see?", "I feel at home", "I wish we could stay"):
            self.assertIn("bench", ann.say(line)["reply"])
            self.assertIsNone(ann.question)
        self.assertEqual(len(game.WORLD.issues), 1)

    def color_lesson(self, player, color, tail, effect="bring in the mist"):
        draft = self.at(player).respond("say", {"text": f"{color} {tail} means wear {color}, then {effect}"})
        self.assertTrue(draft.get("confirm"), draft)
        saved = game.Dialogue(player).respond("confirm", dict(draft, source="save"))
        self.assertTrue(saved.get("learned"), saved)

    def test_color_family(self):
        self.color_lesson("Ann", "silver", "veil")
        cy = self.at("Cy")
        self.assertTrue(cy.say("green veil")["ask"])
        self.color_lesson("Bo", "copper", "veil")
        self.assertNotIn("confirm", cy.say("pink veil"))
        review = cy.respond("say", dict(text="Green veil.", visual=True))
        self.assertTrue(review.get("confirm"), review)
        self.assertIn("Shall I remember the pattern for the whole forest and try it here?", review["reply"])
        self.assertEqual(review["demonstration"], dict(lichen="green", mist=True))
        self.assertFalse(game.WORLD.issues)
        self.assertEqual(len(game.SPARK.known()), 2)
        cy.cancel()
        self.assertEqual(len(game.SPARK.known()), 2)
        cy.say("wear silver")
        review = cy.respond("say", dict(text="Green veil."))
        result = game.Dialogue("Cy").respond("confirm", review)
        self.assertIn("issue", result)
        self.assertTrue(game.WORLD.of("Cy")["mist"])
        self.assertEqual(game.WORLD.of("Cy").get("lichen", "green"), "green")
        self.assertEqual(game.last("Cy")["spoken"], "green veil")
        a, b, family = chronicle.lessons(game.WORLD)
        self.assertEqual(set(family["woven_from"]), {a["revision"], b["revision"]})
        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")
        for color, lesson in (("green", family), ("silver", a), ("copper", b)):
            words = color + " veil"
            self.assertIn("issue", self.at("Bo").say(words))
            self.assertEqual(game.last("Bo")["phrase"]["revision"], lesson["revision"])
            self.assertIn("wear " + color, self.at("Bo").preview(words)["reply"])
        self.assertNotIn("issue", cy.say("pink veil"))

    def test_color_family_evidence(self):
        self.color_lesson("Ann", "green", "dream")
        self.color_lesson("Bo", "copper", "dream", "call the aurora")
        cy = self.at("Cy")
        self.assertNotIn("confirm", cy.say("silver dream"))
        self.color_lesson("Ann", "green", "hush")
        self.color_lesson("Bo", "copper", "hush")
        review = cy.respond("say", dict(text="Silver hush."))
        self.assertTrue(review.get("confirm"), review)
        self.assertNotIn("confirm", cy.say("silver hush, then build a bench"))
        edited = game.Dialogue("Cy").respond("teach", dict(review, text="just the mist"))
        self.assertNotIn("color_pattern", edited["question"])
        self.assertTrue(game.Dialogue("Cy").respond("confirm", edited)["learned"])
        self.assertEqual(chronicle.lessons(game.WORLD)[-1]["form"], "silver hush at {P}")
        self.assertNotIn("learned", game.Dialogue("Cy").respond("confirm", review))

    def test_color_family_withdrawal(self):
        from stewardship import snapshot, prepare, commit
        self.color_lesson("Ann", "silver", "dream")
        self.color_lesson("Bo", "copper", "dream")
        review = self.at("Cy").respond("say", dict(text="green dream"))
        self.assertTrue(review.get("confirm"), review)
        saved = game.Dialogue("Cy").respond("confirm", dict(review, source="save"))
        self.assertTrue(saved.get("learned"), saved)
        self.assertFalse(game.WORLD.issues)
        root = game.WORLD.root
        before = snapshot(root)
        after, counts, _ = prepare(before, "forget", "silver dream")
        self.assertEqual(counts["dependent spells"], 1)
        commit(root, before, after)
        game.WORLD = World(root)
        game.SPARK.load_grammar(root / "grammar.json")
        self.assertTrue(game.Dialogue("Cy").respond("confirm", review)["stale"])
        self.assertNotIn("issue", self.at("Cy").say("silver dream"))
        self.assertIn("issue", self.at("Cy").say("copper dream"))

    def test_variable_object(self):
        self.assertTrue(self.at("Ann").say("make a cozy bench")["ask"])
        draft = self.at("Ann").teach("build a bench, lay a rug, then hang a lantern")
        self.assertIn("whatever you name", draft["reply"])
        self.assertIn("issue", self.confirm("Ann"))
        self.assertIn("make a cozy bench", game.forest("Ann")["phrases"])
        self.assertNotIn("make a cozy bench", game.forest("Ann")["asks"])
        self.assertNotIn("make a cozy hammock", game.forest("Ann")["phrases"])
        self.assertNotIn("make a cozy hammock", game.forest("Cy")["phrases"])
        self.assertNotIn("make a cozy castle", game.forest("Cy")["phrases"])
        self.assertIn("issue", self.at("Cy").say("make a cozy hammock"))
        self.assertEqual(game.WORLD.of("Cy")["things"], ["brush", "hammock", "rug", "lantern"])
        self.assertIn("hang a hammock", self.at("Cy").say("what does that mean?")["reply"])
        self.assertFalse(game.book("Bo")["words"])
        self.assertEqual(game.book("Cy")["words"][0]["words"], "make a cozy hammock")
        self.assertIn("cozy hammock", game.forest("Ann", since=0)["echoes"][0][1])
        self.assertTrue(self.at("Bo").say("make a cozy castle")["ask"])

    def test_whole_request_after_teaching(self):
        self.assertTrue(self.at("Ann").say("clear the dry brush, then light a fire")["ask"])
        self.assertTrue(self.at("Ann").teach("build a fire pit")["confirm"])
        self.assertIn("issue", self.confirm("Ann"))
        self.assertEqual(game.WORLD.of("Ann")["things"], ["fire pit"])
        self.assertFalse(game.WORLD.over())
