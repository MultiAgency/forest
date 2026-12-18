"""Explore short Spark Forest routines without starting a server or touching a save."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
import actions
import chronicle
import world


FEED = {"tool": "feed", "thing": "log"}
GATHER = {"tool": "build", "thing": "log pile"}
LIGHT = {"tool": "build", "thing": "fire pit"}
STEPS = [FEED, GATHER, LIGHT] + [
    {"tool": tool, "thing": item}
    for item in ("bench", "mist") for tool in ("build", "clear")
]
NOW = 100_000


def expected_logs(stock, lit, steps):
    """Count fuel in order, independently of tend/resolve. None means refuse the whole turn."""
    for step in steps:
        if step == GATHER:
            stock = world.PILE
        elif step == LIGHT:
            lit = True
        elif step == FEED:
            if not lit or not stock:
                return None
            stock -= 1
    return stock


class Hearth(unittest.TestCase):
    def test_return(self):
        for age, stage in [(119, "blazing"), (120, "burning"), (419, "burning"),
                           (420, "embers"), (1019, "embers"), (1020, "cold"), (86400, "cold")]:
            with self.subTest(age=age):
                home = {"things": ["fire pit", "tent"], "fed": NOW - age}
                self.assertEqual(world.fire(home, NOW), stage)
                self.assertEqual(world.lit(home, NOW), stage != "cold")
                saved = deepcopy(home)
                with self.assertRaises(world.CannotTend):
                    actions.resolve(home, [GATHER if stage == "cold" else LIGHT, FEED], NOW)
                self.assertEqual(home, saved)
                stocked = actions.resolve(home, [GATHER], NOW)
                self.assertEqual(world.fire(stocked, NOW), stage)
                if stage == "cold":
                    with self.assertRaises(world.CannotTend):
                        actions.resolve(stocked, [FEED], NOW)
                    rekindled = actions.resolve(stocked, [LIGHT], NOW)
                    self.assertEqual(world.fire(rekindled, NOW), "blazing")
                    self.assertEqual(rekindled.get("tended", 0), 0)
                    self.assertEqual(world.logs(rekindled), world.logs(stocked))
                    stocked = rekindled
                self.assertEqual(world.logs(stocked), world.PILE)
                result = actions.resolve(stocked, [FEED], NOW)
                self.assertEqual(world.logs(result), world.PILE - 1)
                self.assertEqual(world.fire(result, NOW), "blazing")
                self.assertIn("tent", result["things"])

    def test_short_routines(self):
        accepted = blocked = 0
        for home, stock, lit in (
            ({"things": ["bench", "tent"]}, 0, False),
            ({"things": ["fire pit", "log pile"], "logs": 1, "fed": NOW - 500}, 1, True),
            ({"things": ["fire pit", "log pile"], "mist": True, "fed": NOW - 2000}, world.PILE, False),
        ):
            for steps in product(STEPS, repeat=3):
                before = deepcopy(home)
                expected = expected_logs(stock, lit, steps)
                with self.subTest(home=home, steps=steps):
                    try:
                        after = actions.resolve(before, steps, NOW)
                    except world.CannotTend as error:
                        self.assertIsNone(expected, f"Legal routine refused: {error}")
                        blocked += 1
                        continue
                    finally:
                        self.assertEqual(before, home)
                    self.assertIsNotNone(expected, "Routine ran despite missing wood or fire")
                    issue = dict(before=home["things"], after=after["things"],
                                 hearth_before=world.snapshot(home), hearth_after=world.snapshot(after))
                    changed = bool(world.Change.recorded(issue))
                    self.assertEqual(changed, bool(chronicle.passage(issue)))
                    self.assertEqual(changed, home != after)
                    self.assertEqual(after.get("tended", 0), steps.count(FEED))
                    self.assertEqual(world.logs(after), expected)
                    self.assertEqual("log pile" in after["things"], expected > 0)
                    accepted += 1
        self.assertGreater(min(accepted, blocked), 0)
        print(f"{accepted} completed routines and {blocked} expected refusals")


if __name__ == "__main__":
    unittest.main()
