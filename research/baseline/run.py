"""Offline application timings. Run as a module in the pinned game image."""
import argparse
import csv
import hashlib
import platform
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from time import perf_counter_ns as now
from unittest.mock import patch

import game
from research.common.forest import act, fresh
from world import World

PLACES = ("Fern", "Moss")
SPEAKERS = ("Ash", "Elm")
WORDS = ("mist bell", "dawn song")
SEEDS = "rose oak sun rain pine ash cloud stone moss river frost lake".split()


def seed(root, size):
    fresh(root, size)
    for name in (*PLACES, *SPEAKERS):
        game.enter(name, create=True)
    for i, stem in enumerate((SEEDS * 3)[:size]):
        words = stem + " " + ("veil", "chime", "song")[i // len(SEEDS)]
        question = act(dict(move="say", text=words), {}, PLACES[0])
        review = act(dict(move="teach", text="wear silver" if i % 2 else "wear copper"), question, PLACES[0])
        result = act(dict(move="save"), review, PLACES[0])
        assert result.get("learned"), (words, result)
        for name in PLACES:
            result = act(dict(move="say", text=words), {}, name)
            assert result.get("outcome") == "changed", result
    return game.WORLD.root


class Meter(World):
    """Count file replacements including the recovery journal, before it is removed."""
    writes = 0
    saved = 0

    def _replace(self, path, value):
        super()._replace(path, value)
        self.writes += 1
        self.saved += path.stat().st_size


def trial(folder, size, pool, visitors, sample, writer):
    game.WORLD = world = Meter(folder)
    game.SPARK.load_grammar(folder / "grammar.json")
    replies = [{} for _ in range(visitors)]
    queued, started, finished = {}, {}, {}
    enqueue, work = game.start_action, game.work

    def submit(issue):
        queued[issue["id"]] = now()
        enqueue(issue)

    def settle(issue):
        started[issue["id"]] = now()
        work(issue)
        finished[issue["id"]] = now()

    phases = [
        ("speak", "say", lambda i: dict(text=WORDS[i])),
        ("review", "teach", lambda i: dict(question=replies[i]["question"], text="bring in the mist")),
        ("save", "confirm", lambda i: dict(replies[i], source="save")),
        ("cast", "say", lambda i: dict(text=WORDS[i])),
        ("book", "book", lambda i: {}),
    ]
    with patch.object(game, "start_action", submit), patch.object(game, "work", settle):
        for phase, action, body in phases:
            ready = Barrier(visitors, timeout=60)
            world.saved = world.writes = 0

            def request(i):
                who = (PLACES if phase in ("cast", "book") else SPEAKERS)[i]
                data = body(i)
                ready.wait()
                start = now()
                response = game.Dialogue(who).respond(action, data)
                return response, start, now()

            results = list(pool.map(request, range(visitors)))
            game.PENDING.join()
            for i, (reply, start, end) in enumerate(results):
                wait = 0
                if phase == "cast":
                    key = reply["issue"]
                    wait = started[key] - queued[key]
                    end = max(end, finished[key])
                    turn = game.last(PLACES[i])
                    assert turn["id"] == key and turn["outcome"] == "changed" and turn["spoken"] == WORDS[i], turn
                elif phase == "book":
                    assert reply["pages"][0]["words"] == WORDS[i], reply
                else:
                    assert reply.get(dict(speak="ask", review="confirm", save="learned")[phase]), reply
                replies[i] = reply
                if sample:
                    writer.writerow([size, visitors, sample, phase, i+1,
                                     round((end-start)/1e6, 3), round(wait/1e6, 3),
                                     world.writes if not i else "", world.saved if not i else ""])


def run(root, rounds, sizes=(2, 12)):
    files = sorted(Path(".").glob("*.py")) + [Path(__file__)]
    digest = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    print(platform.machine(), platform.python_version(), version("memory-kernel"), digest, file=sys.stderr)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("lessons visitors round phase visitor ms queue_ms batch_writes batch_bytes".split())
    seeds = {size: seed(root, size) for size in sizes}
    pairs = [(2, 1), (12, 2), (12, 1), (2, 2)]
    if 36 in sizes:
        pairs.extend([(36, 1), (36, 2)])
    with ThreadPoolExecutor(2) as pool:
        for sample in range(rounds+1):
            for size, visitors in pairs[::1 if sample % 2 else -1]:
                with TemporaryDirectory(dir=root) as tmp:
                    # Copy only persisted game files, never a previous trial.
                    folder = Path(tmp) / "run"
                    shutil.copytree(seeds[size], folder)
                    trial(folder, size, pool, visitors, sample, writer)
            print("round", sample, file=sys.stderr, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rounds", type=int, nargs="?", default=10)
    parser.add_argument("--scale", action="store_true", help="include 36 lessons and 72 prior casts")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("At least one measured round is required.")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            run(root, args.rounds, (2, 12, 36) if args.scale else (2, 12))
        finally:
            game.stop()
