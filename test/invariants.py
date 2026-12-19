"""Generated forests. Run with python3 test/invariants.py after installing requirements-dev.txt.

Hypothesis writes whole afternoons of joining, building, tending, undoing,
crashing and reopening, and checks what must hold after every step. Each forest
lives in its own temporary directory. Add --kernel in the game image to include
lessons with the real spirit.
"""
import copy
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import settings, strategies as st
from hypothesis.stateful import Bundle, RuleBasedStateMachine, invariant, precondition, rule

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import actions
import world
from world import BUILT, CannotTend, FIRE_TEXT, LICHEN, PILE, SKY, WILD, World

TITLES = st.sampled_from(["Ana", "Bo", "Cy", "Dee", "Eli", "Fen", "Straße", "Moon Bend"])
STEP = st.one_of(
    st.tuples(st.sampled_from(["build", "clear"]), st.sampled_from(sorted({*BUILT, *SKY} - {"sign"}))),
    st.tuples(st.just("clear"), st.sampled_from(sorted(WILD))),
    st.tuples(st.sampled_from(["build", "clear"]), st.sampled_from(["fire pit", "log pile"])),
    st.tuples(st.just("feed"), st.just("fire")),
    st.tuples(st.just("tint"), st.sampled_from(LICHEN)),
).map(lambda step: {"tool": step[0], "thing": step[1]})
STEPS = st.lists(STEP, min_size=1, max_size=4)
CRASH = st.sampled_from(["before the journal", "after the journal", "between files"])


def physical(clearing):
    """What a visitor would find there: the things, and the hearth and sky."""
    return clearing["things"], world.snapshot(clearing)


class Forest(RuleBasedStateMachine):
    """The save, driven the way the worker drives it: queue a turn, build its draft, install it."""
    places = Bundle("places")
    turns = Bundle("turns")

    def __init__(self):
        super().__init__()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.now = 1_000_000.0
        clock = patch.object(world, "time", types.SimpleNamespace(time=lambda: self.now))
        clock.start()
        self.stop = clock.stop
        assert actions.time is not world.time
        self.actions = patch.object(actions, "time", world.time)
        self.actions.start()
        self.world = World(self.root)
        # The model: who is where, how many logs each has, and how often each has changed.
        self.identity = {}    # title, casefolded -> the place's permanent name
        self.logs = {}        # place -> logs left
        self.changes = {}     # place -> how many turns have changed it
        self.merged = {}      # turn id -> (place, its count of changes after the turn, what was there before)
        self.fed = 0          # logs burned in this forest's whole life

    def teardown(self):
        self.actions.stop()
        self.stop()
        self.tmp.cleanup()

    # Reading

    def held(self, name): return copy.deepcopy(self.world.held[name])
    def others(self, name): return {n: copy.deepcopy(c) for n, c in self.world.held.items() if n != name}
    def over(self): return self.world.over() is not None
    def settled(self): return not self.world.failed and not self.over()

    def expect_logs(self, name, steps):
        """Count logs through a plan. None when the plan asks for a log that is not there."""
        left = self.logs[name]
        for step in steps:
            if step["thing"] == "log pile": left = PILE if step["tool"] == "build" else 0
            elif step["tool"] == "feed":
                if not left: return None
                left -= 1
        return left

    def turn(self, name, steps, apply=actions.apply):
        """One visitor's turn, as the worker runs it. Returns the turn and whether it was blocked."""
        issue = self.world.add_issue({"clearing": name, "steps": copy.deepcopy(steps), "status": "open"})
        try:
            problems = self.world.build(issue, apply)
        except CannotTend as blocked:
            self.world.update(issue, status="refused", line=str(blocked))
            return issue, True
        if problems: self.world.update(issue, status="refused", line="That went wrong.")
        return issue, bool(problems)

    def record(self, name, issue, before):
        """Bring the model up to date with a turn that was installed."""
        if physical(self.world.held[name]) != physical(before):
            self.changes[name] += 1
        self.merged[issue["id"]] = (name, self.changes[name], physical(before))

    # Rules

    @rule(target=places, title=TITLES)
    @precondition(lambda self: self.settled())
    def arrive(self, title):
        before = copy.deepcopy(self.world.held)
        here = self.world.join(title)
        known = self.identity.get(title.casefold())
        if known:
            assert here["name"] == known, "a known name leads to the same place"
            assert self.world.held == before, "arriving somewhere known changes nothing"
        else:
            assert here["name"] not in before, "a new name opens a new place"
            assert {n: c for n, c in self.world.held.items() if n != here["name"]} == before
            self.identity[title.casefold()] = here["name"]
            self.logs[here["name"]] = 0
            self.changes[here["name"]] = 0
        return here["name"]

    @rule(name=places, title=TITLES)
    @precondition(lambda self: self.settled())
    def rename(self, name, title):
        if name not in self.world.held: return
        before, others = self.held(name), self.others(name)
        ref, taken = before["ref"], self.identity.get(title.casefold())
        try:
            self.world.name_clearing(ref, title)
        except ValueError:
            assert taken and taken != name, "only another place's name is refused"
            assert self.held(name) == before
        else:
            assert not taken or taken == name
            self.identity[title.casefold()] = name
            after = self.held(name)
            for key in ("name", "ref", "at", "terrain", "since", "generation"):
                assert after[key] == before[key], f"a new name keeps the place's {key}"
            assert physical(after) == physical(before), "a new name moves nothing"
        assert self.others(name) == others
        for known, place in self.identity.items():
            assert self.world.find(known)["name"] == place, "every name it ever had still leads there"

    @rule(target=turns, name=places, steps=STEPS)
    @precondition(lambda self: self.settled())
    def act(self, name, steps):
        if name not in self.world.held: return None
        before, others, expected = self.held(name), self.others(name), self.expect_logs(name, steps)
        issue, blocked = self.turn(name, steps)
        after = self.held(name)
        assert self.others(name) == others, "a turn touches one clearing"
        if expected is None: assert blocked, "there was no log to burn"
        if blocked:
            assert after == before, "a blocked plan leaves the whole clearing as it was"
            assert issue["status"] == "refused"
            return None
        assert issue["status"] == "merged"
        if physical(after) != physical(before):
            # A plan that changed something ran to its end, so the logs add up.
            assert world.logs(after) == expected, "logs are spent one at a time"
            self.fed += after.get("tended", 0) - before.get("tended", 0)
            self.logs[name] = expected
        self.record(name, issue, before)
        return issue["id"]

    @rule(target=turns, name=places, first=STEPS, second=STEPS)
    @precondition(lambda self: self.settled())
    def two_visitors(self, name, first, second):
        """A second visitor's turn lands while the first one's draft is being built."""
        if name not in self.world.held: return None
        before, others, landed = self.held(name), self.others(name), {}

        def interrupted(issue, draft):
            landed["issue"], landed["blocked"] = self.turn(name, second)
            landed["after"] = self.held(name)
            return actions.apply(issue, draft)

        expected = self.expect_logs(name, second)
        slow, refused = self.turn(name, first, interrupted)
        quick, after = landed["issue"], self.held(name)
        assert self.others(name) == others
        if landed["after"] != before:
            assert refused and slow["status"] == "refused", "a draft of a clearing that has changed is discarded"
            assert after == landed["after"], "the later turn is what stands"
        if after == landed["after"]:
            if not landed["blocked"]:
                if physical(after) != physical(before):
                    self.fed += after.get("tended", 0) - before.get("tended", 0)
                    self.logs[name] = expected
                self.record(name, quick, before)
            return quick["id"] if not landed["blocked"] else None
        # The quick turn changed nothing, so the slow one went ahead from the same clearing.
        assert not refused and landed["after"] == before
        if not landed["blocked"]: self.record(name, quick, before)
        self.fed += after.get("tended", 0) - before.get("tended", 0)
        self.logs[name] = world.logs(after)
        self.record(name, slow, before)
        return slow["id"]

    @rule(turn=turns)
    @precondition(lambda self: self.settled())
    def undo(self, turn):
        issue = next((i for i in self.world.current() if i["id"] == turn), None)
        if not issue or issue["status"] != "merged": return
        name, count, was = self.merged[turn]
        before, others = self.held(name), self.others(name)
        taken_back = self.world.undo(issue)
        after = self.held(name)
        assert self.others(name) == others
        if self.changes[name] == count:
            assert taken_back, "the latest change can be taken back"
        if taken_back:
            assert physical(after) == was, "Undo puts back exactly what was there"
            assert issue["status"] == "undone"
            if physical(after) != physical(before):
                self.changes[name] += 1
            self.fed -= before.get("tended", 0) - after.get("tended", 0)
            self.logs[name] = world.logs(after)
        else:
            assert self.changes[name] > count, "only a later change stops Undo"
            assert after == before and issue["status"] == "merged", "a refused Undo changes nothing"

    @rule(seconds=st.sampled_from([1, 60, 119, 121, 300, 421, 600, 1021, 3600, 6 * 3600]))
    def wait(self, seconds):
        before = copy.deepcopy(self.world.held)
        self.now += seconds
        assert self.world.held == before, "time alone writes nothing"

    @rule()
    @precondition(lambda self: not self.world.failed)
    def reopen(self):
        clearings, issues = self.world.clearings(), copy.deepcopy(self.world.issues)
        self.world = World(self.root)
        assert self.world.clearings() == clearings, "reopening finds every clearing as it was left"
        assert self.world.issues == issues, "reopening replays nothing"

    @rule(name=places, steps=STEPS, crash=CRASH)
    @precondition(lambda self: self.settled())
    def crash(self, name, steps, crash):
        """The save is interrupted during a turn. The forest is reopened, twice."""
        if name not in self.world.held: return
        before, others, count = self.held(name), self.others(name), len(self.world.issues)
        replace, finish = self.world._replace, self.world._finish

        def fail(path, value):
            journaled = self.world.journal.exists()
            if (crash == "before the journal" and path == self.world.journal
                    or crash == "between files" and journaled and path.name == "issues.json"):
                raise OSError("interrupted")
            replace(path, value)

        def stop(writes): raise OSError("interrupted")

        seam = (patch.object(self.world, "_finish", stop) if crash == "after the journal"
                else patch.object(self.world, "_replace", fail))
        intended = None
        try:
            with seam:
                issue, blocked = self.turn(name, steps)
        except OSError:
            assert self.world.failed
            # Memory may be ahead of the disk. What it holds is what was decided.
            intended, decided = self.held(name), self.world.issues[-1]["status"]
        for _ in range(2):
            self.world = World(self.root)
            assert not self.world.journal.exists()
            assert len(self.world.issues) == count + 1, "the turn is on record once"
            assert self.others(name) == others
        issue, after = self.world.issues[-1], self.held(name)
        assert issue["status"] in ("merged", "refused"), "no turn is left waiting for a worker"
        if intended is None:
            if blocked: assert after == before
        elif crash == "before the journal":
            assert after == before and issue["status"] == "refused" and issue["interrupted"]
        else:
            assert after == intended and issue["status"] == decided, "a journaled decision is finished, once"
        if issue["status"] == "merged":
            assert after.get("tended", 0) - before.get("tended", 0) <= sum(s["tool"] == "feed" for s in steps)
            self.fed += after.get("tended", 0) - before.get("tended", 0)
            self.logs[name] = world.logs(after)
            self.record(name, issue, before)
        else:
            assert after == before, "a refused turn leaves the clearing as it was"

    @rule()
    @precondition(lambda self: not self.world.failed and self.over())
    def regrow(self):
        issues = len(self.world.issues)
        self.world.regrow()
        assert not self.world.held and not self.world.current() and not self.over()
        assert len(self.world.issues) == issues, "the lost forest keeps its history"
        assert not list((self.root / "clearings").glob("*.json"))
        self.identity.clear(); self.logs.clear(); self.changes.clear(); self.merged.clear()
        self.fed = 0

    # What always holds

    @invariant()
    def resources_are_valid(self):
        for name, c in self.world.held.items():
            things = c["things"]
            assert len(things) == len(set(things)) and set(things) <= {*BUILT, *WILD}
            assert world.check(c, c) == [], world.check(c, c)
            assert 0 <= world.logs(c) <= PILE and ("logs" in c) <= ("log pile" in things)
            assert world.logs(c) == self.logs[name], "the pile holds what the model counted"
            assert ("fed" in c) <= ("fire pit" in things) and c.get("fed", 0) <= self.now
            assert world.fire(c, self.now) in (None, *FIRE_TEXT)
            assert c.get("lichen", "green") in LICHEN

    @invariant()
    def every_log_burned_was_counted(self):
        assert sum(c.get("tended", 0) for c in self.world.held.values()) == self.fed

    @invariant()
    def places_keep_their_names(self):
        if self.world.failed: return
        assert {c["name"] for c in self.world.clearings()} == set(self.identity.values())
        assert len({tuple(c["at"]) for c in self.world.held.values()}) == len(self.world.held)

    @invariant()
    def the_disk_holds_what_the_forest_holds(self):
        if self.world.failed: return
        assert not self.world.journal.exists()
        saved = {c["name"]: c for c in (json.loads(p.read_text()) for p in (self.root / "clearings").glob("*.json"))}
        assert saved == self.world.held
        issues = self.root / "issues.json"
        assert (json.loads(issues.read_text()) if issues.exists() else []) == self.world.issues
        assert [i["id"] for i in self.world.issues] == list(range(1, len(self.world.issues) + 1))
        assert not list(self.root.rglob("*.new"))


Forest.TestCase.settings = settings(max_examples=200, stateful_step_count=40, deadline=None)
GeneratedForest = Forest.TestCase


if __name__ == "__main__":
    if "--kernel" in sys.argv:
        sys.argv.remove("--kernel")
        from invariants_kernel import GeneratedLessons  # noqa: F401
    unittest.main()
