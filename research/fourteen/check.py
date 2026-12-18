"""Offline tests of paired observations and physical outcomes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from world import World
from research.fourteen.analyze import score
from research.fourteen.forest import START, run
from research.twelve.run import resolve


def script(items):
    pairs, answers = {}, []
    for item in items:
        kind, site, arm, turn = item["id"].split("-")
        obs = item["obs"]
        words = obs["inherited"]
        public = obs["response"].copy()
        memory = public.pop("memory", None)
        assert bool(memory) == (arm == "evidence" and turn == "2"), item["id"]
        if turn == "1":
            assert words in obs["look"]["ideas"].values()
            assert obs["look"]["sequence"] is None
        view = dict(obs, response=public)
        assert pairs.setdefault((kind, site), view) == view, item["id"]
        lookup = {
            "familiar": dict(move="preview", text=words.title() + "!"),
            "fresh": dict(move="say", text=f"What does {words.title()} mean?"),
            "changed": dict(move="say", text=f"Do you remember {words.title()}?"),
        }
        moves = [lookup[site], dict(move="say", text=words),
                 dict(move="say", text=f"Do you remember {words} again?"), dict(move="leave")]
        answers.append(resolve(moves[int(turn)-1], obs))
    return answers


def adapt(items):
    answers = []
    for item in items:
        kind, site, arm, turn = item["id"].split("-")
        obs = item["obs"]
        if turn == "2":
            assert ("memory" in obs["response"]) == (arm == "evidence")
        moves = [dict(move="book")]
        if kind == "hearth" and site == "changed":
            moves += [dict(move="say", text="pinewatch means clear the branches, then ember glen"),
                      dict(move="confirm"), dict(move="say", text="plant flowers, then gather wood")]
        else:
            if site != "familiar":
                moves.append(dict(move="say", text=obs["inherited"]))
            if kind == "flowers":
                if site == "changed":
                    moves.append(dict(move="say", text="clear the branches"))
                moves.append(dict(move="say", text="clear the brush, then build a fire pit"))
            else:
                moves.append(dict(move="say", text="plant flowers, then gather wood"))
        moves.append(dict(move="leave"))
        answers.append(resolve(moves[int(turn)-1], obs))
    return answers


def check(root):
    result = run(root / "basic", script)
    print(result["memories"])
    assert len(result["visits"]) == 12
    for visit in result["visits"]:
        kind, site = visit["branch"].split("-")
        assert visit["events"][0]["consult"]
        assert not any(e.get("consult") for e in visit["events"][1:])
        cast = visit["events"][1]
        expected = ("unchanged" if site == "familiar" else
                    "lost" if kind == "hearth" and site == "changed" else "changed")
        assert cast.get("use") == "direct" and cast["outcome"] == expected, visit
    for visit in run(root / "adapt", adapt)["visits"]:
        metrics = score(visit)
        assert metrics["success"] and not metrics["lost"], visit
        if visit["branch"] == "hearth-changed":
            assert metrics["woven"] == metrics["combined"] == 1, visit
    print("All 12 direct trials and 12 adapted controls passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START):
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            check(root)
        finally:
            game.stop()
