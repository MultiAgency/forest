"""Experiment 6 regression checks and the original worker entry point."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import game
from research.common.forest import trial
from world import World


def check(root):
    def move(op, text=""):
        return dict(actor=0, move=op, text=text)

    for arm in "ABC":
        seq = [
            move("invent", "moonseat"),
            move("teach", "build a bench"),
            move("confirm"),
            move("say", "build a fire pit"),
            move("say", "moonseat"),
        ]
        rows = list(trial(root / arm, arm, seq))
        assert rows[3]["event"]["learned"], rows[3]
        burned = rows[4]
        assert burned["event"]["caught"] and burned["look"]["here"] == ["brush"]
        assert bool(burned["history"]) == (arm != "A")
        if arm != "A":
            assert "moonseat" in json.dumps(burned["history"])
        assert ("bench" in rows[5]["look"]["here"]) == (arm == "C"), rows[5]
        print(arm, "passed", flush=True)
    rows = list(trial(root / "safe", "A", [move("say", "clear the brush, then build a fire pit")]))
    assert rows[-1]["event"]["outcome"] == "changed" and "fire pit" in rows[-1]["look"]["here"]
    print("Safe ignition passed", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            if sys.argv[1] == "check":
                check(root)
            else:
                for row in trial(root, sys.argv[1], map(json.loads, sys.stdin)):
                    print(json.dumps(row), flush=True)
        finally:
            game.stop()
