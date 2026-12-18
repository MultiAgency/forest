"""Offline, using the same observation and decision boundary as the paid study."""

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.twelve.analyze import validate_visits
from research.twelve.forest import START, TERRAINS, run
from research.twelve.run import resolve
from world import World


def speak(text):
    return dict(move="say", text=text)


def script(item):
    block, arm, changed, stage, turn = item["id"].split("-")
    hazard = TERRAINS[int(block)]
    clear = f"clear the {hazard}"
    brush, pit = "clear the brush", "build a fire pit"
    parent = "first glow"
    wait, save = dict(move="wait"), dict(move="save")
    if arm == "founding":
        moves = {
            "1": [
                speak(brush),
                speak(pit),
                dict(remember=parent),
                save,
                dict(move="invent", text="second glow"),
                dict(move="teach", text=parent + ", then gather wood"),
                save,
            ],
            "2": [speak(parent)],
            "3": [speak(parent)],
            "4": [],
            "5": [wait] * 5 + [speak(parent)],
            "6": [speak(clear)],
        }[stage]
    elif stage == "return":
        # Keep the old words usable. Adapt to the new site with a linked lesson.
        moves = [
            speak(parent),
            speak(f"evening glow means {clear}, then {parent}"),
            save,
            speak("evening glow"),
        ]
    elif stage == "transfer":
        moves = {
            "A": [
                dict(move="preview", text=parent),
                speak(parent),
                dict(move="cancel"),
                speak("second glow"),
            ],
            "B": [dict(move="find", text="Glen"), speak(f"{clear}, then {brush}, then {pit}")],
            "C": [dict(move="preview", text=parent), speak("second glow")],
            "D": [speak(clear), speak(parent), dict(remember="evening welcome"), save]
            if changed == "1"
            else [speak(parent)],
        }[arm]
    else:
        moves = {
            "A": [wait],
            "B": [speak("evening welcome")],
            "C": [speak(parent)],
            "D": [speak("evening welcome" if changed == "1" else parent)],
        }[arm]
    if int(turn) > len(moves) and item["obs"]["response"].get("ask"):
        return dict(move="cancel")
    return moves[int(turn) - 1] if int(turn) <= len(moves) else dict(move="leave")


def decide(items):
    items = json.loads(json.dumps(items))
    for item in items:
        b, arm, c, stage, turn = item["id"].split("-")
        obs = item["obs"]
        if stage == "transfer" and turn == "1":
            assert obs["inherited_language"] == (arm in "CD")
            assert all(("before" in page) == (arm in "BD") for page in obs["chronicle"])
        if arm == "B" and stage == "transfer" and turn == "2":
            assert all("before" in page for page in obs["response"]["pages"])
        if arm == "A" and stage == "transfer" and turn == "2":
            assert "steps" not in obs["response"]
        if arm == "C" and stage == "transfer" and turn == "2":
            assert obs["response"]["steps"]
    for b in "01":
        for c in "01":
            rows = [
                i["obs"] for i in items if i["id"].startswith(b + "-") and i["id"].endswith(c + "-transfer-1")
            ]
            if rows:
                assert len(rows) == 4
                for obs in rows:
                    for page in obs["chronicle"]:
                        assert ("before" in page) == ("before" in obs["chronicle"][0])
                common = copy.deepcopy(rows)
                for obs in common:
                    obs.pop("inherited_language")
                    for p in obs["chronicle"]:
                        p.pop("before", None)
                assert all(o == common[0] for o in common), [o["look"] for o in common]
    return [resolve(script(i), i["obs"]) for i in items]


def check(data):
    validate_visits(data)
    for f in data["frozen"]:
        block = f["block"]
        assert [p["works"] for p in f["probes"]["first glow"]] == [True, False], f
        visits = {(v["arm"], v["stage"], v["changed"]): v for v in data["visits"] if v["block"] == block}
        assert visits["", "5", True]["loss"]
        assert len(visits["", "1", False]["events"]) == 7
        for c in (False, True):

            def t(a, visits=visits, c=c):
                return visits[a, "transfer", c]

            assert t("A")["events"][1]["asked"] and t("A")["events"][3]["asked"]
            assert t("B")["success"] and t("D")["success"]
            assert t("C")["loss"] == c and t("C")["success"] != c
            assert visits["D", "retention", c]["success"]
            assert visits["B", "retention", c]["events"][0]["asked"]
            assert not visits["A", "retention", c]["success"]
        back = visits["return", "return", True]
        lost, review, saved, recovered = back["events"][:4]
        assert lost["outcome"] == "lost" and review["review"] and back["recovered"], back
        assert saved["lesson"]["parents"] == [1] and saved["lesson"]["replaces"] is None
        assert recovered["revisions"] == [saved["revision"], *lost["revisions"]]
        assert recovered["steps"][1:] == lost["steps"]
        assert visits["D", "transfer", True]["events"][2]["review"]
        assert visits["D", "transfer", True]["events"][3]["lesson"]["parents"] == [1]
        print(f"Block {block} passed", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            check(run(root, clock, decide))
        finally:
            game.stop()
