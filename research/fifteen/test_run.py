"""Exercise both schedules and the retry ledger without a provider."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from research.fifteen.analyze import measures, validate


class Protocol(unittest.TestCase):
    def test_published_block(self):
        data = json.loads(Path(__file__).with_name("events.json").read_text())
        self.assertEqual((validate(data), len(data["attempts"])), (50, 59))
        returning = measures(data["forests"]["return"])
        rotating = measures(data["forests"]["rotate"])
        self.assertEqual(returning["fed_at_departure"], [False, True, None, True, True, True])
        self.assertEqual(rotating["fed_at_departure"], [False, False, True, False, False, False])
        self.assertEqual((returning["naming_screens"], rotating["naming_screens"]), (27, 15))
        self.assertFalse(any(s["lessons"] or s["cues_seen"] for s in (returning, rotating)))

    def test_waiting_cannot_feed_or_extinguish_the_fire(self):
        data = json.loads(Path(__file__).with_name("events.json").read_text())
        wait = next(e for e in data["forests"]["rotate"] if (e["evening"], e["turn"]) == (4, 6))
        self.assertEqual(wait["move"], "wait")
        for change in (dict(fed=True), dict(lit=False), dict(fed=True, outcome="changed"),
                       dict(move="say", outcome="unchanged", fed=True)):
            with self.subTest(change=change), patch.dict(wait, change), self.assertRaises(ValueError):
                validate(data)

    def test_matched_visits(self):
        data = dict(forests={}, attempts={}, budget=192)
        for arm in ("return", "rotate"):
            events = data["forests"][arm] = []
            for i in range(6):
                key = f"{arm}-{i+1}-1"
                data["attempts"][key + "-1"] = {}
                events.append(dict(resident=0 if arm == "return" and i < 5 else i,
                                   evening=i+1, turn=1, move="leave", lit=False))
        self.assertEqual(validate(data), 12)
        data["attempts"]["rotate-6-1-1"] = {"error": "text"}
        data["attempts"]["rotate-6-1-2"] = {"error": "text"}
        events[-1].update(move="missing", sequence_available=True)
        self.assertEqual(measures(events)["naming_screens"], 1)
        self.assertEqual(measures(events)["decisions"], 5)
        self.assertEqual(validate(data), 12)
        self.assertIsNone(measures(events)["fed_at_departure"][-1])
        events[-1]["resident"] = 0
        with self.assertRaises(ValueError):
            validate(data)

    def test_later_first_feed(self):
        events = [dict(evening=n, resident=int(n == 6), move="say", lit=True, fed=True, cast=1)
                  for n in range(1, 7)]
        events[0]["lesson"] = {"edition": 1}
        events[1]["fed"] = False
        # A second feed after regrowth still belongs to the same evening.
        events[3:3] = [dict(evening=3, move="say", outcome="lost", lit=False), dict(events[2])]
        scores = measures(events)
        self.assertEqual(scores["own_first_feed"], [3, 4, 5])
        self.assertEqual(scores["successor_first_feed"], [6])
