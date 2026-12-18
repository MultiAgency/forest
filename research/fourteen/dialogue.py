"""Compare one response at a time, holding each original visitor's history fixed."""
import json
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.common.forest import fresh
from research.common.recorded import original_dialogue
from research.fourteen.forest import START, Visit, run
from world import World


def category(reply):
    if reply.get("ask"):
        return "teach"
    if reply.get("confirm"):
        return "review"
    return reply.get("outcome", "conversation")


def check(root, cache):
    counts = Counter()
    respond = Visit.respond

    def compare(self, move, prior):
        if move["move"] == "say":
            path = game.WORLD.root
            with TemporaryDirectory(dir=root) as tmp:
                shutil.copytree(path, Path(tmp) / "copy")
                fresh(Path(tmp), "copy")
                candidate, _ = respond(self, move, prior)
                self.activate()
        with original_dialogue():
            result = respond(self, move, prior)
        if move["move"] == "say":
            counts[category(result[0]), category(candidate)] += 1
        return result

    def decisions(items):
        for item in items:
            for attempt in (1, 2):
                record = json.loads((cache / f'{item["id"]}-{attempt}.json').read_text())
                if "move" in record:
                    yield record["move"]
                    break
            else:
                raise ValueError("Expected a complete decision")

    with patch.object(Visit, "respond", compare):
        result = run(root, lambda items: list(decisions(items)))
    expected = json.loads(Path(__file__).with_name("revised.json").read_text())
    assert result["visits"] == expected["visits"]
    for (before, after), count in sorted(counts.items()):
        print(before, "->", after, count)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START):
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            check(root, Path("state/fourteen-revised"))
        finally:
            game.stop()
