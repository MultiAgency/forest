"""Scripted follow-up to T1. Never import this example into model prompts."""
from pathlib import Path
from tempfile import TemporaryDirectory

import game
from research.common.forest import trial
from world import World


def script():
    yield dict(actor=0, move="actions")
    yield dict(actor=0, move="say", text="clear the brush")
    yield dict(actor=0, move="actions")
    yield dict(actor=0, move="say", text="build a bench")
    yield dict(actor=0, move="invent", text="bench-raising", sequence="clear the brush, then build a bench")
    yield dict(actor=0, move="confirm")
    yield dict(actor=1, move="say", text="bench-raising")
    yield dict(actor=1, move="say", text="hang a lantern")
    yield dict(actor=1, move="invent", text="evening rest", sequence="bench-raising, then hang a lantern")
    yield dict(actor=1, move="save")
    yield dict(actor=1, move="wait")
    yield dict(actor=1, move="wait")
    yield dict(actor=2, move="say", text="evening rest")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            rows = list(trial(root, "T", script()))
            first = rows[6]["event"]
            assert first["learned"] and first["outcome"] == "unchanged"
            assert first["revision"] in rows[7]["event"]["used"]
            assert rows[7]["event"]["outcome"] == "changed"
            variant = rows[10]["event"]
            assert variant["learned"] and variant["outcome"] is None
            assert first["revision"] in variant["parents"]
            final = rows[13]["event"]
            assert {first["revision"], variant["revision"]} <= set(final["used"])
            assert "brush" not in final["after"] and {"lantern", "bench"} <= set(final["after"])
            print("Scripted reuse, variant ancestry and execution passed.")
        finally:
            game.stop()
