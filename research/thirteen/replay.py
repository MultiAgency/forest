"""Replay local decisions against fresh saves without any provider or new call markers."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from research.common.runner import worker
from research.thirteen.analyze import validate
from research.thirteen.run import PROMPT
from research.twelve.run import decide


def offline(*args, **kwargs):
    raise RuntimeError("Uncached request on replay")


def replay(directory):
    recorded = json.loads((directory / "report.json").read_text())
    total = validate(recorded)
    blocks = recorded["budget"] // 288
    with TemporaryDirectory() as temp, worker("research/thirteen/forest.py", str(blocks)) as (row, submit):
        cache = Path(temp)
        for key in recorded["attempts"]:
            for suffix in (".call", ".json"):
                file = directory / (key + suffix)
                if file.exists():
                    (cache / file.name).write_bytes(file.read_bytes())
        checked = 0
        while "items" in row:
            answers = []
            for item in row["items"]:
                try:
                    answers.append(decide(item, cache, offline, PROMPT))
                except RuntimeError as exc:
                    raise RuntimeError(f"Replay failed at {item['id']}") from exc
            checked += len(answers)
            row = submit(answers)
        if checked != total or row["forests"] != recorded["forests"]:
            raise RuntimeError("Replay diverged")
    print(f"Reproduced {checked} decisions and all events without inference.")


if __name__ == "__main__":
    replay(Path("state/thirteen"))
