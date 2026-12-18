"""Scripted feasibility checks. Keep fixture words out of resident observations."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import chronicle
import game
from research.common.forest import act, fresh
from world import SEASON, World, fire, lit, logs


def enter_stretch():
    # Use ordinary settlement order, including two later pines and barns.
    for i in range(29):
        game.enter(f"Home {i}", create=True)


def say(i, text):
    return act(dict(move="say", text=text), {}, f"Home {i}")


def name_last(i, words):
    home = f"Home {i}"
    draft = game.look(home)["sequence"]
    assert draft
    review = act(dict(move="invent", text=words, sequence=draft), {}, home)
    assert review.get("confirm"), review
    saved = act(dict(move="save"), review, home)
    assert saved.get("learned"), saved
    return chronicle.lessons(game.WORLD)[-1]["revision"]


def place(i):
    return game.WORLD.of(f"Home {i}")


def terrain(root, hazard, first, later):
    fresh(root, hazard)
    enter_stretch()
    say(0, "clear the brush")
    say(0, "build a fire pit")
    parent = name_last(0, "first glow")
    # Establish the routine twice. A single success and a loss trigger re-teaching.
    for i in (1, 2):
        say(i, "first glow")
        assert lit(place(i)) and not game.WORLD.over()
    assert set(place(first)["things"]) == {hazard, "brush"}
    say(first, "first glow")
    assert game.WORLD.over()["phrase"]["revision"] == parent
    enter_stretch()
    say(first, f"clear the {hazard}")
    reply = say(first, "first glow")
    assert lit(place(first)) and not game.WORLD.over(), reply
    child = name_last(first, "evening welcome")
    assert parent in chronicle.lessons(game.WORLD)[-1]["woven_from"]
    say(later, "evening welcome")
    assert lit(place(later)) and not game.WORLD.over()
    assert game.WORLD.issues[-1]["phrase"]["revision"] == child
    assert set(place(later + 6)["things"]) == {hazard, "brush"}
    say(later + 6, f"clear the {hazard}, then clear the brush, then build a fire pit")
    assert lit(place(later + 6)) and not game.WORLD.over()
    print(hazard, "original failed, adaptation transferred", flush=True)


def tending(root, clock):
    fresh(root, "hearth")
    for i in range(3):
        game.enter(f"Home {i}", create=True)
        say(i, "clear the brush, then build a fire pit")
    clock.return_value += 500
    say(0, "gather wood")
    say(0, "add a log")
    lesson = name_last(0, "night watch")
    say(1, "night watch")
    assert fire(place(1)) == "blazing" and logs(place(1)) == 2
    assert game.WORLD.issues[-1]["phrase"]["revision"] == lesson
    clock.return_value += 600
    assert fire(place(2)) == "cold"
    say(2, "night watch")
    assert not lit(place(2))
    say(2, "relight the fire, then gather wood, then add a log")
    assert fire(place(2)) == "blazing" and logs(place(2)) == 2
    print("Tending transferred at embers, failed on cold ashes, free-form recovery passed.", flush=True)


def route(root, clock):
    fresh(root, "route")
    enter_stretch()
    assert say(16, "bring water from Home")["failed"]
    for i in (16, 22):
        assert say(i, "bring water from Home 3")["outcome"] == "changed"
        assert not {"brush", "hay"}.intersection(place(i)["things"])
        assert "Home 3" in chronicle.passage(game.WORLD.issues[-1])
    assert say(22, "bring water from Home 3")["failed"]
    clock.return_value += SEASON
    assert say(22, "bring water from Home 3")["outcome"] == "changed"
    print("Exact source recorded and usable at another barn and next season.", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=1800000000) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            terrain(root, "branches", 6, 12)
            terrain(root, "hay", 16, 22)
            tending(root, clock)
            route(root, clock)
        finally:
            game.stop()
