"""Replay one publicly offered spell on a fork. No live forest or model calls."""
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import chronicle
import game
from research.common.forest import act, fresh
from world import World

SITES = (1, 6, 16)  # Early birch, farther pines, older barn in settlement order.


def trial(root, site, words, definition):
    fresh(root, site)
    for i in range(site + 1):
        game.enter(f"Home {i}", create=True)
    reply = {}
    steps = (("invent", words, "ask"), ("teach", definition, "confirm"), ("save", "", "learned"))
    for move, text, expected in steps:
        reply = act(dict(move=move, text=text), reply, "Home 0")
        if not reply.get(expected):
            raise ValueError(reply.get("reply", "The lesson could not be saved."))
    lesson, = chronicle.lessons(game.WORLD)
    home = f"Home {site}"
    place = game.WORLD.of(home)
    preview = act(dict(move="preview", text=lesson["words"]), {}, home)
    if not preview.get("reading"):
        raise ValueError(preview["reply"])
    result = act(dict(move="say", text=preview["words"]), preview, home)
    if "outcome" not in result:
        raise ValueError(result["reply"])
    turn = game.WORLD.issues[-1]
    if (turn.get("phrase") or {}).get("revision") != lesson["revision"]:
        raise RuntimeError("The attempt did not use the offered lesson.")
    effect = chronicle.passage(turn) if chronicle.witnessed_change(turn) else result["reply"]
    return lesson["meaning"], place, result["outcome"], effect


def report(words, definition, challenge, source):
    if not re.fullmatch(r"[1-9][0-9]*", challenge):
        raise ValueError("Give the challenge issue number in MultiAgency/forest.")
    if source and not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/actions/runs/[1-9][0-9]*", source, re.ASCII):
        raise ValueError("Cite a GitHub Actions run URL or leave the source empty.")
    if any(not text or len(text) > 200 or not text.isprintable() for text in (words, definition)):
        raise ValueError("Use one short line each for the spell and its definition.")

    print(f"[Challenge #{challenge}](https://github.com/MultiAgency/forest/issues/{challenge})", end="")
    print(f" · [Earlier spell]({source})" if source else " · No earlier run cited")
    print("\nScripted replay with Memory Kernel 2.4.0. These trials measure what the spell does.")
    print(f"\n    {words}\n    {definition}")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            for site in SITES:
                meaning, place, outcome, effect = trial(root, site, words, definition)
                if site == SITES[0]:
                    print(f"    The spirit learned to {meaning}.")
                scene = ", ".join(place["things"])
                print(f'\n### {place["terrain"].title()} with {scene} · {outcome}\n')
                print("    " + effect.replace("\n", "\n    "))
        finally:
            game.stop()


if __name__ == "__main__":
    try:
        report(*(os.environ.get(k, "").strip() for k in ("WORDS", "DEFINITION", "CHALLENGE", "SOURCE")))
    except ValueError as exc:
        raise SystemExit(f"Cannot replay this offer. {exc}")
