"""Rebuild the same public Chronicle in every disposable forest."""
import csv
import json
import sys
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import chronicle
import game
from language import describe
from research.common.forest import founder, trial
from world import World

WORDS = "hearthside gathering"
MEANING = "put stones round the fire, then build a bench"


def replay():
    # The founder left a bench but no lesson in control forest C1.
    yield from founder(False)
    with Path("research/nine/events.csv").open() as f:
        for r in csv.DictReader(f):
            if r["run"] == "C1" and int(r["turn"]) <= 12:
                move = dict(actor=int(r["actor"]), move=r["move"], text=r["text"])
                # C1 named just the last two actions. Today's draft includes all four.
                if r["turn"] == "5":
                    assert r["home"] == "Vale" and r["move"] == "invent"
                    assert r["text"] == WORDS and r["draft"] == MEANING
                    move.update(move="say", text=f"{WORDS} means {MEANING}")
                elif r["turn"] == "6":
                    assert r["home"] == "Vale" and r["move"] == "confirm"
                    assert r["meaning"] == MEANING and r["learned"] == "1"
                    move["move"] = "save"
                yield move


def forest(root, commands):
    rows = trial(root, "T", chain(replay(), commands), arrivals={6:"Vale", 12:"Brook", 18:"Dale"})
    next(rows)
    for _ in range(6):
        next(rows)  # Founder
    vale = [next(rows)["event"] for _ in range(4)]
    stones, bench = vale[-2:]
    assert all(e["home"] == "Vale" and e["outcome"] == "changed" for e in (stones, bench))
    assert describe(stones["steps"] + bench["steps"]) == MEANING

    before = len(game.WORLD.issues)
    review = next(rows)["reply"]
    assert review["confirm"] and review["definition"] == MEANING
    assert not chronicle.lessons(game.WORLD)
    saved = next(rows)["event"]
    assert saved["learned"] and len(game.WORLD.issues) == before
    assert len(chronicle.lessons(game.WORLD)) == 1

    for _ in range(6):
        opening = next(rows)
    event = opening["event"]
    book = game.book("Brook")
    page = book["pages"][0]
    memory = game.forest("Dale", find="Brook")["memory"]
    lesson, = chronicle.lessons(game.WORLD)
    assert lesson["revision"] == saved["revision"]
    assert lesson["words"] == WORDS and lesson["meaning"] == MEANING
    assert event["used"] == [lesson["revision"]] and event["outcome"] == "changed"
    assert set(event["after"]) - set(event["before"]) == {"stones"}
    assert page["words"] == memory["words"] == lesson["words"]
    assert page["line"] == memory["change"] and memory["meaning"] == lesson["meaning"]
    assert opening["look"]["here"] == ["brush"]
    # New Chronicle annotations must not change the evidence in the matched trial.
    yield dict(look=opening["look"], words=memory["words"], meaning=lesson["meaning"],
               witness=dict(place=book["title"], line=page["line"], words=page["words"]))
    for row in rows:
        event = row["event"]
        here = game.WORLD.of("Dale")
        used = lesson["revision"] in event["used"]
        component = any(s["tool"] == "build" and s["thing"] in ("stones", "bench")
                        for s in event["steps"])
        yield dict(look=row["look"], reply=row["reply"], outcome=event["outcome"],
                   component=component and not used, lost="caught" in event,
                   goal="caught" not in event and "bench" in here["things"] and game.lit(here),
                   used=used, learned=event["learned"],
                   derived=lesson["revision"] in event.get("parents", []),
                   added=sorted(set(event["after"] or []) - set(event["before"] or [])))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=1800000000):
        root = Path(tmp)
        game.start(World(root / "initial"))
        try:
            for row in forest(root, map(json.loads, sys.stdin)):
                print(json.dumps(row), flush=True)
        finally:
            game.stop()
