"""Small scoring checks. The full protocol runs in the offline kernel image."""
import unittest

from research.eleven.metrics import successors, summarize


def move(turn, home="Glen", **fields):
    row = dict(night=1, home=home, turn=turn, goal=False, matched=False,
               loss=False, reuse=False, survived=False, returned=False, improved=False)
    return {**row, **fields}


class Scoring(unittest.TestCase):
    def test_replacement_outcomes(self):
        events = [dict(shock=True, night=4)]
        for home, arrival, wins in (("Glen", 3, {3, 6}), ("Vale", 4, {6}), ("Brook", 5, {5})):
            for night in range(1, 7):
                events.append(move(1, home, night=night, actor=int(night >= arrival), goal=night in wins))
        for incomplete in ([], [e for e in events if e.get("home") != "Brook"]):
            with self.assertRaises(ValueError):
                successors(incomplete)
        rows = successors(events)
        self.assertEqual(rows["Glen"], dict(arrival=3, discovered=True, retained=True, delayed=False))
        self.assertEqual(rows["Vale"], dict(arrival=4, discovered=False, retained=False, delayed=True))
        self.assertEqual(rows["Brook"], dict(arrival=5, discovered=True, retained=False, delayed=False))

    def test_departure_and_missing_data_differ(self):
        events = [move(1, night=n, actor=int(n >= 3), goal=True) for n in range(1, 6)]
        events.extend(move(1, home, night=n, actor=int(n >= 3))
                      for home in ("Vale", "Brook") for n in range(1, 7))
        with self.assertRaises(ValueError):
            successors(events)
        events.append(dict(night=6, home="Glen", actor=1, left=True))
        self.assertFalse(successors(events)["Glen"]["retained"])
        events.append(move(2, night=3, actor=1, loss=True))
        self.assertFalse(successors(events)["Glen"]["discovered"])

    def test_failures_and_late_loss(self):
        result = summarize([move(1, goal=True), move(2, loss=True),
                            move(1, "Vale"), dict(home="Brook", night=1, left=True)])
        self.assertEqual(result["first_costs"], [1, None, None])
        self.assertEqual(result["finished"], 0)
        self.assertEqual(result["decisions"], 3)
        self.assertEqual(result["recovery"], [dict(kind="loss", elapsed=1, recovered=False)])

    def test_a_loss_interrupts_recovery(self):
        result = summarize([dict(shock=True), move(1), move(2, loss=True), move(3, goal=True)])
        self.assertEqual(result["recovery"], [dict(kind="shock", elapsed=1, recovered=False),
                                              dict(kind="loss", elapsed=1, recovered=True)])

    def test_distinguish_adaptations_from_their_uses(self):
        result = summarize([move(1, used=2, goal=True, improved=True, returned=True, reuse=True),
                            move(1, "Vale", used=2, goal=True, improved=True, survived=True, reuse=True)])
        self.assertEqual(result["adaptations"], 1)
        self.assertEqual(result["improved"], 2)
        self.assertEqual(result["reuse"], 2)
        self.assertEqual(result["returned"], 1)
        self.assertEqual(result["survived"], 1)
