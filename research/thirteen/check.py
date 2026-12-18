"""Offline positive controls. Fixture words enter only through scripted moves."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.thirteen.forest import CUE, START, measures, population
from world import World


def script(night, turn, obs):
    routine = "build a fire pit, then gather wood, then add a log"
    name = "emberkeep"
    save = dict(move="save")
    moves = {
        1: ["clear the brush", routine],
        2: [routine],
        3: [routine, dict(remember=name), save],
        4: [name, name, "evening glow means emberkeep, then wear silver", save],
        5: [name, "Do you remember emberkeep?"],
        6: ["evening glow", name],
    }[night]
    choice = moves[turn-1] if turn <= len(moves) else dict(move="leave")
    if isinstance(choice, str):
        choice = dict(move="say", text=choice)
    return choice


def disruption(night, turn, obs):
    if night == 1:
        return [dict(move="say", text="emberkeep means clear the brush, then build a fire pit"),
                dict(move="save"), dict(move="say", text="build a fire pit"),
                dict(move="leave")][turn - 1]
    if night == 4 and turn == 1:
        return dict(move="say", text="emberkeep")
    return dict(move="leave")


def check(root, clock):
    observed, scores = {}, {}
    for arm in "ABC":
        views = observed[arm] = {}

        def decide(night, turn, obs):
            views[night, turn] = obs
            choice = script(night, turn, obs)
            if (night, turn) == (1, 1):
                choice["intention"] = "return at dusk"
            return choice

        events = population(root, clock, arm, decide)
        scores[arm] = measures(events)
        assert all(e["before"] == "cold" for e in events if e["turn"] == 1 and e["evening"] > 1)
        assert views[2, 1]["intention"] == "return at dusk"
        assert views[4, 1]["intention"] == ""
        assert "emberkeep" not in json.dumps(views[3, 2])
        assert "emberkeep" in views[4, 1]["look"]["ideas"].values()
        assert "evening glow" in views[6, 1]["look"]["ideas"].values()
        assert sum(bool(e.get("cue")) for e in events) == int(arm == "C")
        assert sum(bool(e.get("recall")) for e in events) == 1

    a, b, c = (observed[k] for k in "ABC")
    assert a.keys() == b.keys() == c.keys()
    for key in a:
        if key == (3, 2):
            assert c[key]["response"]["reply"] == b[key]["response"]["reply"] + CUE
            c[key]["response"]["reply"] = b[key]["response"]["reply"]
        if key == (5, 3):
            assert a[key]["response"]["reply"] != b[key]["response"]["reply"]
            a[key]["response"]["reply"] = b[key]["response"]["reply"]
        assert a[key] == b[key] == c[key], (key, a[key], b[key], c[key])
    score = scores["A"]
    assert score == scores["B"] == scores["C"]
    assert score["inventions"][0] == dict(decision=8, evening=3, prior_occasions=3)
    assert score["woven"] == [(1, 2)]
    assert score["stranger_casts"] == [1, 1, 1, 2, 1]
    assert score["first_light"] == [2, 1, 1, 1, 1, 1]
    assert all(score["lit_at_departure"]) and not score["losses"]
    print("Matched scripted controls", json.dumps(score))
    lost = measures(population(root / "loss", clock, "A", disruption))
    assert lost["losses"] == [3] and lost["after_regrowth"] == [1], lost
    print("Regrowth control", json.dumps(lost))

    def decline(night, turn, obs):
        if night < 3 or (night, turn) == (3, 1):
            return script(night, turn, obs)
        return dict(move="leave")

    quiet = population(root / "unnamed", clock, "C", decline)
    assert sum(bool(e.get("cue")) for e in quiet) == 1
    assert not measures(quiet)["inventions"] and not game.SPARK.known()
    print("Unnamed control passed")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            check(root, clock)
        finally:
            game.stop()
