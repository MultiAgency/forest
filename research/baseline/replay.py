"""Scripted lesson, transfer, loss and adaptation through real turns. No inference."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import chronicle
import game
from research.common.forest import act, fresh
from research.eleven.situations import enter_stretch, name_last, place, say
from world import World, lit


def replay(root, hazard, site):
    fresh(root, hazard)
    enter_stretch()
    name = f"Home {site}"
    phrase = "first glow"
    say(0, "clear the brush")
    say(0, "build a fire pit")
    original = name_last(0, phrase)
    assert say(1, phrase)["outcome"] == "changed" and lit(place(1))
    assert set(place(site)["things"]) == {"brush", hazard}
    assert say(site, phrase)["outcome"] == "lost"
    assert game.WORLD.over()["phrase"]["revision"] == original
    enter_stretch()
    chapter = game.book("Home 0")["chapters"][0]
    assert chapter["words"][0]["words"] == phrase and chapter["ending"]
    memory = say(site, f"Do you remember {phrase}?")["reply"]
    assert "Home 1 in an earlier forest" in memory and "a fire came to life" in memory, memory
    assert name in memory and hazard in memory and "forest fell" in memory, memory
    standing = game.SPARK.rows()[0].standing
    assert (standing.uses_ok, standing.uses_world, standing.uses_failed) == (1, 1, 0)
    variation = "winter glow"
    review = say(site, f"{variation} means clear the {hazard}, then {phrase}")
    assert review.get("confirm"), review
    assert chronicle.lessons(game.WORLD)[-1]["revision"] == original
    saved = act(dict(move="save"), review, name)
    assert saved.get("learned"), saved
    adapted = chronicle.lessons(game.WORLD)[-1]
    assert adapted["previous"] is None and adapted["woven_from"] == [original]

    # Reopen the save. Return to each of the two original starting scenes.
    fresh(root, hazard)
    assert say(site, variation)["outcome"] == "changed" and lit(place(site))
    assert say(1, phrase)["outcome"] == "changed" and lit(place(1))
    assert game.book("Home 0")["chapters"][0] == chapter
    assert not game.WORLD.over()
    uses = [t for t in game.WORLD.issues if t.get("spoken") in (phrase, variation)]
    assert [t["phrase"]["revision"] for t in uses] == [original, original, adapted["revision"], original]
    assert uses[2]["inside"][0]["revision"] == original
    assert uses[1]["before"] == uses[2]["before"]
    assert uses[0]["before"] == uses[3]["before"]
    assert uses[0]["steps"] == uses[3]["steps"]
    assert uses[1]["steps"] == uses[2]["steps"][1:]
    for t in uses:
        print(json.dumps(dict(terrain=hazard, issue=t["id"], place=t["title"], words=t["spoken"],
                              parent=phrase if t["spoken"] == variation else None,
                              before=t["before"], steps=[[s["tool"], s["thing"]] for s in t["steps"]],
                              after=t["after"], outcome=t["outcome"]), separators=(",", ":")))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=1800000000):
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            replay(root, "branches", 6)
            replay(root, "hay", 16)
        finally:
            game.stop()
