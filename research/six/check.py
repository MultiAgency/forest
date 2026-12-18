"""Scripted mechanism checks. These are separate from model observations."""

from pathlib import Path
from tempfile import TemporaryDirectory

import game
from world import World
from research.common.forest import HOME, act, fresh, start
from research.six.forest import check

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    game.start(World(root / "init"))
    try:
        check(root)
        fresh(root / "spirit", 1)
        seen = start()
        assert "light a fire" not in seen["ideas"]
        prompt = act(dict(move="say", text="light a fire"), {})
        print(prompt["reply"])
        assert prompt.get("ask") and not game.WORLD.over()
        for n, words in enumerate(seen["ideas"]):
            fresh(root / "offers", n)
            start()
            reply = act(dict(move="say", text=words), {})
            print(words, "=>", reply.get("outcome") or reply["reply"][:80])
            assert reply.get("outcome") in ("changed", "lost")
        fresh(root / "transfer", 1)
        start()
        prev = {}
        for op, text in (
            ("invent", "dawncircle"),
            ("teach", "clear the brush, then build a fire pit"),
            ("confirm", ""),
        ):
            prev = act(dict(move=op, text=text), prev)
        assert prev.get("outcome") == "changed" and "fire pit" in game.look(HOME)["here"]
        game.enter("Vale", create=True)
        game.Dialogue("Vale", agent=True).say("build a fire pit")
        game.PENDING.join()
        assert game.WORLD.over()
        game.enter("Brook", create=True)
        game.Dialogue("Brook", agent=True).say("dawncircle")
        game.PENDING.join()
        things = game.look("Brook")["here"]
        assert "fire pit" in things and "brush" not in things and not game.WORLD.over()
        print("An inherited safe expression worked in a different clearing after a global fire.")
    finally:
        game.stop()
