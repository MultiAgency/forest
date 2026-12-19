"""Generated lessons with the real spirit. Run in the game image: python3 test/invariants.py --kernel

Every request goes through a fresh Dialogue, as the server's do, so nothing
lives between them but the save and what the visitor's tab sends back.
"""
import copy
import tempfile
from pathlib import Path
from unittest.mock import patch

from hypothesis import settings, strategies as st
from hypothesis.stateful import Bundle, RuleBasedStateMachine, invariant, precondition, rule

import game
import world
from world import World

VISITORS = ["Ann", "Bo", "Cy"]
NAMES = ["dewbell", "moonbeam", "glowtime", "riversong", "duskgarden"]
# Plain requests, and what each leaves in a clearing.
PLAIN = {"plant flowers": "flowers", "build a bench": "bench", "hang a lantern": "lantern",
         "lay a rug": "rug", "build a tent": "tent", "gather wood": "log pile"}
VISITOR, NAME, WORDS = st.sampled_from(VISITORS), st.sampled_from(NAMES), st.sampled_from(sorted(PLAIN))
CHOICE = st.sampled_from(["share", "share", "cast", "cast", "leave", "another proposal", "reopen first"])


class Lessons(RuleBasedStateMachine):
    receipts = Bundle("receipts")

    def __init__(self):
        super().__init__()
        self.tmp = tempfile.TemporaryDirectory()
        self.direct = patch.object(game, "start_action", game.work)
        self.direct.start()
        self.open()
        for name in VISITORS: game.enter(name, create=True)
        self.spells = {}     # name -> what the model expects a cast to leave behind
        self.changes = {v: 0 for v in VISITORS}
        self.made = {}       # turn id -> (visitor, their clearing's count of changes after it, what was there before)

    def open(self):
        game.WORLD = World(Path(self.tmp.name))
        game.SPARK.load_grammar(game.WORLD.root / "grammar.json")

    def teardown(self):
        game.PENDING.join()
        self.direct.stop()
        self.tmp.cleanup()

    def land(self): return {c["ref"]: (c["things"], world.snapshot(c)) for c in game.WORLD.clearings()}
    def taught(self): return sorted(row["form"] for row in game.SPARK.known())
    def turns(self): return len(game.WORLD.issues)
    def visit(self, who, move, **body): return game.Dialogue(who).respond(move, body)

    def settle(self, who, reply, before, expected=()):
        """Judge one visitor's turn against the land as it was."""
        after = self.land()
        assert {k: v for k, v in after.items() if k != who} == {k: v for k, v in before.items() if k != who}, \
            "a turn touches only the clearing it was asked in"
        if "issue" not in reply:
            assert after == before, "words that start no turn change nothing"
            return None
        receipt = game.forest(who, issue=reply["issue"])["receipt"]
        if receipt["status"] != "merged":
            assert after == before, "a refused turn leaves the clearing as it was"
            return None
        assert set(expected) <= set(after[who][0]), "a spell does here what it was taught to do"
        if after[who] != before[who]: self.changes[who] += 1
        self.made[reply["issue"]] = (who, self.changes[who], before[who])
        return {"issue": reply["issue"], "undo": reply.get("undo"), "who": who}

    @rule(target=receipts, who=VISITOR, words=st.one_of(WORDS, NAME))
    def say(self, who, words):
        before, taught = self.land(), self.taught()
        reply = self.visit(who, "say", text=words)
        assert self.taught() == taught, "asking teaches nothing"
        expected = self.spells.get(words, [PLAIN[words]] if words in PLAIN else ())
        if words in NAMES and words not in self.spells:
            assert "issue" not in reply, "words nobody shared do nothing"
        return self.settle(who, reply, before, expected) or {"issue": None, "undo": None, "who": who}

    @rule(target=receipts, who=VISITOR, name=NAME, first=st.one_of(WORDS, NAME), second=st.none() | WORDS, choice=CHOICE)
    def teach(self, who, name, first, second, choice):
        nothing = {"issue": None, "undo": None, "who": who}
        if first in NAMES and first not in self.spells: return nothing
        meaning = first if second is None else f"{first}, then {second}"
        leaves = [*self.spells.get(first, [PLAIN.get(first)]), *([PLAIN[second]] if second else [])]
        before, taught, turns = self.land(), self.taught(), self.turns()
        review = self.visit(who, "say", text=f"{name} means {meaning}")
        # A review is private: nothing is built, nothing is shared, nothing is queued.
        assert self.land() == before and self.taught() == taught and self.turns() == turns
        if name in self.spells or name == first:
            assert not review.get("confirm"), "shared words keep their meaning"
            return nothing
        assert review.get("confirm"), review["reply"]
        if choice == "leave": return nothing
        if choice == "another proposal":
            stale = self.visit(who, "confirm", **{**review, "proposal": review["proposal"][::-1]}, try_now=True)
            assert not stale.get("learned") and "issue" not in stale, "only the proposal on screen can be approved"
            assert self.land() == before and self.taught() == taught and self.turns() == turns
            return nothing
        if choice == "reopen first": self.open()
        answer = self.visit(who, "confirm", **review, try_now=choice != "share")
        assert answer.get("learned"), answer["reply"]
        self.spells[name] = leaves
        assert len(self.taught()) == len(taught) + 1, "one lesson, one spell"
        if choice == "share":
            assert "issue" not in answer and "undo" not in answer
            assert self.land() == before and self.turns() == turns, "sharing without casting leaves the land alone"
            return nothing
        assert self.turns() == turns + 1, "one approval, one cast"
        return self.settle(who, answer, before, leaves) or nothing

    @rule(receipt=receipts, proof=receipts)
    def undo(self, receipt, proof):
        """Any visit's receipt, with any receipt's proof. Only a matching pair for the latest change works."""
        if receipt["issue"] is None or proof["undo"] is None: return
        who = receipt["who"]
        before, taught = self.land(), self.taught()
        answer = self.visit(who, "undo", issue=receipt["issue"], undo=proof["undo"])
        after = self.land()
        assert self.taught() == taught, "Undo takes back the change, never the words"
        assert {k: v for k, v in after.items() if k != who} == {k: v for k, v in before.items() if k != who}
        _, count, was = self.made[receipt["issue"]]
        if answer.get("stale"):
            assert after == before, "a refused Undo changes nothing"
            assert proof is not receipt or self.changes[who] != count or game.last(who)["status"] == "undone" \
                or was == before[who], "the latest change, with its own proof, can be taken back"
        else:
            assert proof["issue"] == receipt["issue"], "a receipt's proof opens only its own turn"
            assert self.changes[who] == count, "Undo cannot reach past a later change"
            assert after[who] == was, "Undo puts back exactly what was there"
            self.changes[who] += 1

    @rule()
    def reopen(self):
        before, taught, turns = self.land(), self.taught(), copy.deepcopy(game.WORLD.issues)
        self.open()
        assert self.land() == before and self.taught() == taught and game.WORLD.issues == turns, \
            "reopening keeps the land, the words and the record"

    @invariant()
    def the_forest_stands(self):
        assert not game.WORLD.over() and not game.WORLD.failed
        assert len(self.taught()) == len(self.spells)
        for c in game.WORLD.clearings():
            assert world.check(c, c) == [] and 0 <= world.logs(c) <= world.PILE


class GeneratedLessons(Lessons.TestCase):
    settings = settings(max_examples=30, stateful_step_count=25, deadline=None)

    @classmethod
    def setUpClass(cls):
        # One kernel process for every generated forest.
        root = tempfile.TemporaryDirectory()
        cls.addClassCleanup(root.cleanup)
        game.start(World(Path(root.name)))
        cls.addClassCleanup(game.stop)
