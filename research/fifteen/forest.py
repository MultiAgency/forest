"""Six evenings in each of two independent, initially empty forests."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.fifteen.analyze import SCHEDULES
from research.thirteen.forest import START, exchange, visits
from world import World


def run(root, clock, submit):
    results = {}
    for arm, residents in SCHEDULES.items():
        stream = visits(root / arm, clock, "C", 1, residents=residents, record_feed=True)
        answer = None
        while True:
            try:
                item = stream.send(answer)
            except StopIteration as done:
                results[arm] = done.value
                break
            _, _, night, turn = item["id"].split("-")
            item["id"] = f"{arm}-{night}-{turn}"
            evening = int(night)
            returns = residents[evening:].count(residents[evening - 1])
            item["obs"].update(evening=evening, evenings_left_for_you=returns)
            answer, = submit([item])
    return {"forests": results}


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            print(json.dumps(run(root, clock, exchange)), flush=True)
        finally:
            game.stop()
