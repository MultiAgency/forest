"""Check all opening prompt pairs and replay all cached decisions offline."""
import argparse
import json
from pathlib import Path

from research.fourteen.analyze import validate
from research.fourteen.run import DIRECT, PROMPT
from research.thirteen.replay import replay_cached


def replay(directory, *, opening=False, revised=False, improved=False, observe=None):
    recorded = json.loads((directory / "report.json").read_text())
    total = validate(recorded, opening=opening)
    openings = {}
    for visit in recorded["visits"]:
        key = visit["branch"]
        path = directory / f'{key}-{visit["stage"]}-1-1.json'
        digest = json.loads(path.read_text())["digest"]
        # Only the published improved block repeated the revised block's openings.
        if improved and recorded.get("prompt_version", 1) == 1:
            baseline = directory.with_name("fourteen-revised") / path.name
            if digest != json.loads(baseline.read_text())["digest"]:
                raise RuntimeError(f"Changed opening for {key}")
        if openings.setdefault(key, digest) != digest:
            raise RuntimeError(f"Unmatched opening for {key}")
    args = ("--opening",) if opening else ()
    replay_cached(directory, recorded, total, DIRECT if opening or revised or improved else PROMPT,
                  "research/fourteen/forest.py", *args, archived=not improved, observe=observe)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--opening", action="store_true")
    mode.add_argument("--revised", action="store_true")
    mode.add_argument("--improved", action="store_true")
    args = parser.parse_args()
    suffix = "-opening" if args.opening else "-revised" if args.revised else "-improved" if args.improved else ""
    replay(Path("state/fourteen" + suffix), opening=args.opening, revised=args.revised, improved=args.improved)
