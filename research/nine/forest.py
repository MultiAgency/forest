"""Isolated successor worlds. Replay the founder through ordinary dialogue."""
import json
import sys
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory

import game
from world import World
from research.common.forest import founder, trial
from research.nine.design import ARRIVALS, SCHEDULE, TEACH_UNTIL


def successors(root, inherit, commands):
    def guarded():
        for n, move in enumerate(commands):
            assert move["actor"] == SCHEDULE[n][0]
            if n >= TEACH_UNTIL and move["move"] in ("invent", "teach", "confirm", "save"):
                move = dict(actor=move["actor"], move="wait")
            yield move

    rows = trial(root, "T", chain(founder(inherit), guarded()), arrivals=ARRIVALS)
    next(rows)
    for _ in range(6):
        first = next(rows)
    assert first["event"]["learned"] == inherit
    assert first["look"]["here"] == ["brush"]
    assert bool(first["look"]["phrases"]) == inherit
    yield dict(look=first["look"], history=[], seed=first["event"].get("revision"))
    for row in rows:
        event = row["event"]
        here = game.WORLD.of(event["home"])
        event["task"] = bool("caught" not in event and "bench" in here["things"] and game.lit(here))
        yield row


def check(root):
    def move(n, op, text="", **extra):
        return dict(actor=SCHEDULE[n][0], move=op, text=text, **extra)

    for inherit in (False, True):
        script = [move(i, "wait") for i in range(len(SCHEDULE))]
        if inherit:
            script[0] = move(0, "say", "bench-raising")
            script[1] = move(1, "say", "hang a lantern")
            script[4] = move(4, "invent", "evening rest", sequence="bench-raising, then hang a lantern")
            script[5] = move(5, "save")
            script[6] = move(6, "say", "evening rest")
            script[13] = move(13, "say", "build a fire pit")
            script[7] = move(7, "say", "gather wood")
            script[10] = move(10, "invent", "evening stock", sequence="evening rest, then gather wood")
            script[11] = move(11, "save")
            script[12] = move(12, "say", "evening stock")
            script[17] = move(17, "say", "evening stock")
            script[14] = move(14, "invent", "late arrival")
        else:
            script[0] = move(0, "say", "clear the brush")
            script[1] = move(1, "say", "build a bench")
        rows = list(successors(root / str(inherit), inherit, script))
        assert len(rows) == len(SCHEDULE) + 1
        for n in (0, 6, 12, 17):
            view = rows[n]["look"]
            assert view["here"] == ["brush"]
            assert {"clear the brush", "build a bench"} <= set(view["ideas"])
            assert ("bench-raising" in view["ideas"]) == inherit
        if inherit:
            seed = rows[0]["seed"]
            assert seed in rows[1]["event"]["used"]
            variant = rows[6]["event"]
            assert seed in variant["parents"] and variant["learned"]
            assert variant["revision"] in rows[7]["event"]["used"]
            second = rows[12]["event"]
            assert variant["revision"] in second["parents"]
            for i in (13, 18):
                assert second["revision"] in rows[i]["event"]["used"]
                assert seed in rows[i]["event"]["used"]
            assert rows[14]["look"]["fire"] and "bench" in rows[14]["look"]["here"]
            assert not rows[15]["reply"].get("ask")
        else:
            assert rows[2]["look"]["here"] == ["bench"]
    print("Matched openings, adoption, last-turn teaching, inheritance and task completion passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "initial"))
        try:
            if sys.argv[1] == "check":
                check(root)
            else:
                for row in successors(root, sys.argv[1] == "I", map(json.loads, sys.stdin)):
                    print(json.dumps(row), flush=True)
        finally:
            game.stop()
