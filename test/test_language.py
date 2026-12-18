"""Player language and the pinned kernel version."""
import runpy
import unittest
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import patch
import language
import world


class Language(unittest.TestCase):
    meadow = {"terrain": "meadow", "name": "far meadow"}

    def test_inspiration_questions_point_to_ideas(self):
        for words in ("Ideas", "Any ideas?", "What can we do?", "How do I make a spell?"):
            self.assertIn("Ideas", language.conversation(words))
        self.assertIsNone(language.conversation("bright ideas"))

    def test_lighting_a_fire_is_a_fallback_for_lesson_steps_only(self):
        for words in ("light a fire", "light the campfire", "please start a small fire", "kindle our fire"):
            clause = language.heard(words)
            self.assertEqual(language.ordinary_action(clause, teaching=True), "build a fire pit")
            self.assertIsNone(language.ordinary_action(clause))
        for words in ("light a lantern", "light a fire at the ridge", "never light a fire"):
            self.assertIsNone(language.ordinary_action(words, teaching=True))

    def test_asking_how_to_teach_gets_one_example(self):
        for words in ("How do I teach?", "How can we teach you?", "How do I teach a spell?",
                      "how can I teach you a new spell"):
            self.assertIn("dewbell means plant flowers", language.conversation(words))
        self.assertIsNone(language.conversation("dewbell means plant flowers"))

    def test_weaving_help_uses_a_lesson_example_only_with_a_topic(self):
        for words in ("How can I build on their spell?", "How do we weave those words?"):
            reply = language.conversation(words, about="mothlight")
            self.assertIn("silverwing means mothlight, then wear silver", reply)
            self.assertIn("If “mothlight” changes, yours will follow", reply)
            for topic in (None, "silverwing", "trace mothlight"):
                self.assertNotIn("silverwing means", language.conversation(words, about=topic))
        self.assertIsNone(language.conversation("weave their words"))

    def test_unresolved_fire_questions_follow_the_hearth(self):
        empty = {"things":[]}
        pit = {"things":["fire pit"], "fed":100}
        for words in ("Could you light a little fire for us?", "How can we start a campfire?"):
            self.assertIn("build a fire pit", language.conversation(words, mine=empty))
            with patch("world.time.time", return_value=101):
                self.assertIn("Flames", language.conversation(words, mine=pit))
            with patch("world.time.time", return_value=2000):
                self.assertIn("relight", language.conversation(words, mine=pit))
        self.assertIsNone(language.conversation("light a fire", mine=empty))
        for words in ("Could you light a fire at the ridge?", "Could you light a lantern?"):
            self.assertNotIn("fire pit", language.conversation(words, mine=empty))

    def test_flowers_can_outlast_the_seasons_gift(self):
        pines = world.unsettled(0)
        pines["things"].append("flowers")
        need = world.ecology(pines, 100)
        self.assertIn("Bring flowers from a meadow this season", need["line"])
        why = "Why do we still need flowers?"
        with patch("world.time.time", return_value=100):
            for words in (why, "Do we have flowers?", "Do we still need flowers?",
                          "Why does the map still ask for flowers?", "Why do we need flowers if we already have them?"):
                reply = language.conversation(words, mine=pines)
                self.assertIn("grow here", reply)
                self.assertIn("from a meadow", reply)
            world.tend(pines, dict(tool="supply", thing="flowers", source="Fern", until=need["renews"]), 100)
            self.assertIn("Fern", language.conversation(why, mine=pines))
        with patch("world.time.time", return_value=need["renews"]):
            self.assertIn("from a meadow", language.conversation(why, mine=pines))

    def test_local_words_travel_without_a_fixed_address(self):
        sentence = language.whole(language.heard("please gather wood"), self.meadow)
        self.assertEqual(sentence, "build a log pile at the far meadow")
        form = language.portable(sentence, self.meadow)
        self.assertEqual(form, "build a log pile at {P}")
        self.assertEqual(language.told(language.plain(form, self.meadow)), "gather wood")

    def test_a_place_is_only_a_location_at_the_end_of_a_request(self):
        self.assertEqual(language.whole("meadow song", self.meadow), "meadow song at the far meadow")
        explicit = "build a bench at the ridge"
        self.assertEqual(language.whole(explicit, self.meadow), explicit)
        self.assertEqual(language.portable(explicit, self.meadow), explicit)

    def test_cleanup_aliases_leave_names_alone(self):
        self.assertEqual(language.heard("turning leaves"), "turning leaves")
        self.assertEqual(language.heard("clear the dry leaves"), "clear the brush")
        self.assertEqual(language.heard("cut down the weeds"), "clear the brush")

    def test_compound_requests_carry_the_verb(self):
        self.assertEqual(language.split("build stones, a bench, then a lantern"),
                         ["build stones", "build a bench", "build a lantern"])

    def test_inventions_and_definitions_are_different_inputs(self):
        self.assertEqual(language.phrase_name("  Wake   the Woods!  "), "wake the woods")
        self.assertIsNone(language.phrase_name("wake the woods, then gather wood"))
        self.assertIsNone(language.phrase_name("what does moon rise mean?"))
        for intro in ("I mean to", "Wake the woods means", ""):
            text = f"{intro} hang a lantern.".strip()
            self.assertEqual(language.definition(text, "wake the woods"), "build a lantern")

    def test_only_complete_commands_reserve_names(self):
        for words in (
            "  TRACE   moon glow! ", "what do we need?", "what does this clearing need",
            "what does moon glow do", "what do moon glow mean", "who taught you moon glow",
            "where was moon glow invented", "where was moon glow first taught",
            "where has moon glow been used successfully", "where has moon glow worked",
            "how has the meaning of moon glow changed", "how has moon glow’s meaning changed",
            "what other expressions does moon glow use", "what words does moon glow use",
            "BRING  flowers FROM Rowan", "write a sign saying dusk", "leave a sign pointing to oak",
            "rename this place", "call our clearing moss", "name my place fern",
        ):
            with self.subTest(words=words):
                self.assertIsNone(language.phrase_name(words))
        for name in ("traces of spring", "trace", "bring flowers", "where the moss grows",
                     "bring starlight from afar", "not like that", "find the moon"):
            self.assertEqual(language.phrase_name(name), name)

    def test_asking_for_remembered_words_can_name_what_they_made(self):
        # Visitors ask about the thing they're looking at. The answer still
        # names the remembered change, so a mismatched object can't mislead.
        for text in (
            "What words did they use?", "What words did they use to build the bench?",
            "what words did they use for the bench", "Which words did they use on the lantern?",
            "What did they say to light the fire?", "What were the words for the bench?",
            "What words built the bench?", "which spell planted these flowers",
            "What spell did they cast here?", "what words made this",
        ):
            with self.subTest(text=text):
                self.assertEqual(language.command(text), language.Command("arrival"))
                self.assertIsNone(language.phrase_name(text))
        self.assertEqual(language.command("what words does moon glow use"), language.Command("parts", "moon glow"))
        for text in ("what words do you know", "what spell should I use", "what words did they use means hang a lantern"):
            with self.subTest(text=text):
                self.assertNotEqual(getattr(language.command(text), "kind", None), "arrival")

    def test_return_questions_are_whole_commands(self):
        for words in ("What changed?", "What changed while I was away?", "What changed here?",
                      "What's new in this clearing?", "What’s changed since my last visit?",
                      "Has anything changed since I left?"):
            with self.subTest(words=words):
                self.assertEqual(language.command(words), language.Command("changes"))
        self.assertIsNone(language.command("what changed, then hang a lantern"))
        self.assertEqual(language.command("write a sign saying What changed?").kind, "message")
        self.assertEqual(language.command("how has mothlight changed?").kind, "history")

    def test_steps_named_in_the_same_breath_are_a_definition(self):
        for words, name, steps in (
                ("lay a rug, then hang a lantern. Let's call that hearthen", "hearthen", "lay a rug, then hang a lantern"),
                ("Plant flowers and call it dewbell!", "dewbell", "Plant flowers"),
                ("wear silver, then bring in the mist; we’ll name this “moonlichen”.", "moonlichen",
                 "wear silver, then bring in the mist"),
                ("hang a lantern, then call it lantern greeting", "lantern greeting", "hang a lantern")):
            with self.subTest(words=words):
                self.assertEqual(language.command(words), language.Command("define", name, steps))
        # Naming alone, renaming a clearing and an ordinary question keep their meanings.
        self.assertEqual(language.command("Let's call that hearthen"), language.Command("spell", "hearthen"))
        self.assertEqual(language.command("call this place Fern Hollow").kind, "rename")
        self.assertIsNone(language.command("what do you call that thing"))
        # Renaming a clearing or ending the evening never names a spell.
        for words in ("lay a rug. call this place Fern Hollow", "hang a lantern and call it a day",
                      "Let's call it a night"):
            with self.subTest(words=words):
                self.assertNotIn(getattr(language.command(words), "kind", None), ("define", "spell"))

    def test_a_pattern_has_to_build_the_named_object_first(self):
        example = "make a cozy bench at {P}"
        self.assertEqual(language.pattern_prefix(example, "build a bench at {P}"), "make a cozy")
        self.assertEqual(language.pattern_prefix("build an amber-lit bench at {P}", "build a bench at {P}"),
                         "build an amber-lit")
        self.assertIsNone(language.pattern_prefix("admire a golden bench at {P}", "build a bench at {P}"))
        self.assertIsNone(language.pattern_prefix(example, "build a rug at {P}"))
        self.assertIsNone(language.pattern_prefix(example, "clear the bench at {P}"))
        form = "make a cozy {X} at {P}"
        self.assertEqual(language.concrete(form, "make a cosy hammock"), "make a cozy hammock at {P}")
        self.assertEqual(language.plain(form, self.meadow), "make a cozy something")


class KernelVersion(unittest.TestCase):
    def test_refuse_other_versions_before_loading_a_forest(self):
        for installed in ("2.3.1", "2.4.1", "2.4.0rc1", None):
            with self.subTest(installed=installed), patch("importlib.metadata.version", return_value=installed) as version:
                if installed is None:
                    version.side_effect = PackageNotFoundError("memory-kernel")
                with self.assertRaisesRegex(RuntimeError, "requires Bonfires Memory Kernel 2[.]4[.]0"):
                    runpy.run_path(str(Path(__file__).resolve().parents[1] / "kernel_runtime.py"))
                version.assert_called_once_with("memory-kernel")
