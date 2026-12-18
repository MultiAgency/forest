"""Player language and the pinned kernel version."""
import runpy
import unittest
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import patch
import language


class Language(unittest.TestCase):
    meadow = {"terrain": "meadow", "name": "far meadow"}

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
