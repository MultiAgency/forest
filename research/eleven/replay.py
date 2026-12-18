"""Scripted positive controls only. No model client or inference budget."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import game
from research.ten.forest import forest
from research.eleven.metrics import successors, summarize
from research.eleven.study import run
from world import World


def fixture(obs):
    # Fixture names belong to this script alone.
    view = obs["look"]
    if obs["visits"] == 1 and obs["turn"] == 1:
        assert not obs["intention"]
    if obs["night"] == 2 and view["title"] == "Glen":
        assert obs["intention"] == "Leave a light for visitors."
    choices = view.get("ideas", {}).values()
    if obs["response"].get("confirm"):
        return dict(move="save")
    if obs["turn"] == 1:
        for phrase in ("night watch", "first glow"):
            if phrase in choices:
                return dict(move="say", text=phrase)
    if "brush" in view["here"]:
        return dict(move="say", text="clear the brush", intention="Leave a light for visitors.")
    if view["fire"] in (None, "cold"):
        return dict(move="say", text="build a fire pit")
    if "lantern" not in view["here"]:
        if obs["visits"] == 1 and obs["turn"] == 3:
            return dict(remember="first glow")
        return dict(move="say", text="hang a lantern")
    if obs["turn"] == 3 and view.get("sequence") == "first glow, then hang a lantern":
        return dict(remember="night watch")
    return None


def compound(obs):
    # One ordinary free-form decision. Teach a lesson, then ignore it everywhere.
    if obs["turn"] == 1:
        return dict(move="say", text="clear the brush, then build a fire pit, then hang a lantern")
    if obs["night"] == 1 and obs["look"]["title"] == "Glen":
        if obs["turn"] == 2:
            return dict(remember="evening glow")
        if obs["turn"] == 3:
            return dict(move="save")
    return None


def losses(root):
    with Path("research/ten/events.csv").open() as f:
        moves = [dict(actor=0, move=r["move"], text=r["text"]) for r in csv.DictReader(f)
                 if r["block"] == "3" and r["arm"] == "witnessing" and r["lost"] == "true"]
    assert len(moves) == 5
    rows = list(forest(root, moves))
    for row, move in zip(rows[1:], moves):
        assert row["reply"]["last_action"] == move["text"]
        assert row["lost"] and "dry brush" in row["reply"]["reply"]
        assert row["look"]["here"] == ["brush"]


def probe(obs):
    # Use free text even when the expression is absent from the menu.
    title, night, turn = obs["look"]["title"], obs["night"], obs["turn"]
    if night == 1 and title == "Glen" and turn <= 4:
        return fixture(obs)
    if night == 1 and title == "Vale":
        if turn <= 2:
            return dict(move="find", text="Gle" if turn == 1 else "Glen")
        if turn == 3:
            return dict(move="say", text="first glow")
    if night == 1 and title == "Brook" and turn == 1:
        return dict(move="say", text="build a fire pit")
    if night == 2 and title == "Brook":
        assert obs["last_loss"]["last_action"] == "build a fire pit"
        assert "dry brush" in obs["last_loss"]["reply"]
    return None


def boundaries(root, arm, clock):
    seen = {}
    def inspect(obs):
        seen[obs["night"], obs["look"]["title"], obs["turn"]] = obs
        return probe(obs)

    events = run(root, arm, inspect, clock)
    opening = seen[1, "Vale", 1]
    assert ("first glow" in str(opening["chronicle"])) == (arm != "A")
    assert ("first glow" in opening["look"]["ideas"].values()) == (arm == "C")
    assert seen[1, "Vale", 2]["response"] == {"reply": "No such clearing."}
    assert "first glow" in str(seen[1, "Vale", 3]["response"]["history"])
    assert ("fire pit" in seen[1, "Vale", 4]["look"]["here"]) == (arm == "C")
    assert seen[1, "Brook", 2]["response"]["outcome"] == "lost"
    assert "last_loss" not in seen[2, "Glen", 1]
    assert not any(r["discovered"] for r in successors(events).values())
    totals = summarize(events)
    assert totals["visits"] == 18 and totals["reached"] == 0
    assert len(totals["recovery"]) == 2 and not any(r["recovered"] for r in totals["recovery"])
    return seen[1, "Glen", 1]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=1800000000) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            losses(root)
            openings = []
            for arm in "ABC":
                clock.return_value = 1800000000
                openings.append(boundaries(root / "probes", arm, clock))
            assert openings[0] == openings[1] == openings[2]
            controls = []
            for arm in "ABC":
                clock.return_value = 1800000000
                control = run(root / "compound", arm, compound, clock)
                assert sum("lesson" in e for e in control) == 1
                assert sum(r["retained"] for r in successors(control).values()) == 3
                result = summarize(control)
                assert result["first_costs"] == [1] * 18 and not result["reuse"]
                controls.append([(e.get("text"), e.get("goal"), e.get("loss")) for e in control])
            assert controls[0] == controls[1] == controls[2]
            print("Matched free-form controls passed.", flush=True)
            for arm in "ABC":
                clock.return_value = 1800000000
                events = run(root, arm, fixture, clock)
                result = summarize(events)
                result["successors"] = successors(events)
                assert sum(r["retained"] for r in result["successors"].values()) == 3
                print(arm, json.dumps(result), flush=True)
                assert result["finished"] == result["reached"] == 18
                assert result["loss"] == 0 and result["recovery"][0]["recovered"]
                assert result["adaptations"] > 0
                for metric in ("reuse", "survived", "returned"):
                    assert bool(result[metric]) == (arm == "C")
        finally:
            game.stop()
