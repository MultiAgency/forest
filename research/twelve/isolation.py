"""Check a fork with no inherited words, private signs and a single failed transfer."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.twelve.forest import START, TITLES, Branch
from world import World


def check(root):
    parent = Branch(root, 0)
    a, b = (Branch(root, 0, arm, False, parent) for arm in "AB")
    a.activate()
    home = TITLES[0]

    def say(text, place=home):
        return a.turn(1, place, dict(move="say", text=text), {})

    say("leave a sign saying silver")
    assert game.WORLD.of(home)["sign"]["text"] == "silver"
    assert not a.respond(home, dict(move="find", text="Gle"), {}).get("now")
    say("clear the brush")
    say("build a fire pit")
    _, review = a.turn(
        1, home, dict(move="invent", text="first glow", sequence=game.look(home)["sequence"]), {}
    )
    lesson, _ = a.turn(1, home, dict(move="save"), review)
    assert lesson["lesson"]["words"] == "first glow"
    assert say("first glow", TITLES[1])[0]["outcome"] == "changed"
    assert say("first glow", TITLES[6])[0]["outcome"] == "lost"
    standing = game.SPARK.rows()[0].standing
    assert (standing.uses_ok, standing.uses_world, standing.uses_failed) == (1, 1, 0)
    assert not game.SPARK.wary([game.SPARK.rows()[0].id])
    for text in ("Do you remember first glow?", "What happened last time someone said first glow?"):
        pages = say(text)[1]["pages"]
        assert pages[-1]["place"] == TITLES[6] and "result" in pages[-1]
        assert all("before" in page for page in pages)  # these events are local to this branch
    assert say("clear the branches", TITLES[6])[0]["outcome"] == "changed"
    assert say("first glow", TITLES[6])[0]["outcome"] == "changed"
    for branch in (parent, b):
        branch.activate()
        assert not game.SPARK.known() and not game.WORLD.issues and not branch.history()
        assert "sign" not in game.WORLD.of(home)
    print("Empty inheritance, sign isolation, exact lookup and recovery after loss passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START):
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            check(root)
        finally:
            game.stop()
