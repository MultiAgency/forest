import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from stewardship import changed_rows, commit, other_copies, prepare, snapshot
from world import World, claim_save


class Stewardship(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "local"
        World(self.root).join("Test Orchid")
        self.before = snapshot(self.root)

    def test_lock_and_unsettled_turns(self):
        lock = claim_save(self.root)
        self.addCleanup(os.close, lock)
        with self.assertRaises(RuntimeError):
            claim_save(self.root)
        for status in ("open", "building"):
            (self.root / "issues.json").write_text(json.dumps([{"status": status}]))
            with self.assertRaisesRegex(ValueError, "Unsettled"):
                snapshot(self.root)

    def test_preview_and_stale_plan(self):
        after, _, _ = prepare(self.before, "erase", "test  orchid")
        self.assertEqual(self.before, snapshot(self.root))
        World(self.root).join("Vale")
        with self.assertRaisesRegex(ValueError, "changed"):
            commit(self.root, self.before, after)
        self.assertIsNotNone(World(self.root).find("Test Orchid"))

    def test_interruption_and_recovery(self):
        after, _, _ = prepare(self.before, "erase", "orchid")
        with patch.object(World, "_finish", side_effect=OSError("interrupted")), self.assertRaises(OSError):
            commit(self.root, self.before, after)
        with self.assertRaisesRegex(ValueError, "Unfinished"):
            snapshot(self.root)
        self.assertNotIn("Orchid", (self.root / "pending.json").read_text())
        self.assertIsNone(World(self.root).find("Test Orchid"))
        self.assertEqual(snapshot(self.root), after)

    def test_protected_fields_and_original_row_numbers(self):
        data = {"issues.json": [{"source": "input", "said": "input"}]}
        with self.assertRaisesRegex(ValueError, "protected"):
            prepare(data, "erase", "input")
        rows = [{"id": i} for i in range(4)]
        self.assertEqual(changed_rows("grammar.json", rows, rows[1:]), [1])

    def test_other_copies_remain_untouched(self):
        _, _, match = prepare(self.before, "erase", "orchid")
        legacy = self.root / "moves.jsonl"
        legacy.write_text(r'{"text":"O\u0072chid"}')
        archive = self.root.parent / "archive.zip"
        archive.write_bytes(b"example")
        self.assertEqual(
            dict(other_copies(self.root, self.before, match, [archive])),
            {legacy: "possible match", archive: "manual review"},
        )
        self.assertEqual(legacy.read_text(), r'{"text":"O\u0072chid"}')

    def test_casefolded_alias_and_current_title_both_lead_to_same_place(self):
        world = World(self.root)
        world.join("Straße")
        world.name_clearing("Straße", "Neue Straße")
        self.assertIsNotNone(world.find("STRASSE"))
        for source, label in (("Brook", "Straße"), ("Pond", "Neue Straße")):
            c = world.join(source)
            c["things"].append("sign")
            c["sign"] = {"to": label}
            world.keep(c)
        before = snapshot(self.root)
        after, _, _ = prepare(before, "erase", "STRASSE")
        commit(self.root, before, after)
        world = World(self.root)
        self.assertIsNone(world.find("STRASSE"))
        targets = {world.find(source)["sign"]["to"] for source in ("Brook", "Pond")}
        self.assertEqual(len(targets), 1)
        self.assertIsNotNone(world.find(targets.pop()))

    def test_erased_alias_redirects_only_current_forest(self):
        world = World(self.root)
        world.name_clearing("Test Orchid", "Vale")
        before = snapshot(self.root)
        before["issues.json"] = [
            {"hearth_after": {"sign": {"to": "Test Orchid"}}},
            {"regrown": True},
            {"hearth_before": {"sign": {"to": "Test Orchid"}}},
        ]
        after, _, _ = prepare(before, "erase", "orchid")
        old, _, current = after["issues.json"]
        self.assertNotEqual(old["hearth_after"]["sign"]["to"], "Vale")
        self.assertEqual(current["hearth_before"]["sign"]["to"], "Vale")

    def test_observation_keys_are_decoded_and_normalized(self):
        report = self.root / "observations.jsonl"
        report.write_text(json.dumps({"changes_by_title": {"Café": 2}}) + "\n")
        _, _, match = prepare(self.before, "erase", "CAFE\u0301")
        self.assertEqual(list(other_copies(self.root, self.before, match, [])), [(report, "possible match")])

    def test_preview_withholds_reported_wording_inside_a_dependent_name(self):
        before = {"grammar.json": [{"id": "a"}, {"id": "b"}]}
        graph = {"a": ("Straße at {P}", set()), "b": ("Alte Straße at {P}", {"a"})}
        lines = []
        with patch("stewardship.dependencies", side_effect=[graph, {}]):
            prepare(before, "forget", "STRASSE", preview=lines.append)
        self.assertEqual(lines, ["Dependent spell in grammar.json row 2: [withheld]"])
