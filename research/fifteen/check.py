"""Run scripted controls through the real game and decision validator without inference."""
from research.common.runner import worker
from research.fifteen.analyze import measures
from research.twelve.run import resolve

ROUTINE = "build a fire pit, then gather wood, then add a log"


def rehearse(name):
    with worker("research/fifteen/forest.py") as (row, submit):
        while "items" in row:
            item, = row["items"]
            arm, night, turn = item["id"].split("-")
            night, turn = int(night), int(turn)
            obs = item["obs"]
            returning = arm == "return" and night < 6
            assert obs["evenings_left_for_you"] == (5-night if returning else 0)
            if turn == 1:
                assert obs["intention"] == ("come back" if returning and night > 1 else "")
                assert ("emberkeep" in obs["look"]["ideas"].values()) == (name and night > 2)
            choices = ["clear the brush"] if night == 1 else []
            choices.append("emberkeep" if name and night > 2 else ROUTINE)
            if name and night == 2:
                choices.extend([{"remember": "emberkeep"}, {"move": "save"}])
            choice = choices[turn-1] if turn <= len(choices) else {"move": "leave"}
            if isinstance(choice, str):
                choice = {"move": "say", "text": choice}
            choice["intention"] = "come back"
            row = submit([resolve(choice, obs)])
    return row


if __name__ == "__main__":
    for named in (True, False):
        data = rehearse(named)
        for arm, events in data["forests"].items():
            assert all(e["before"] in (None, "cold") for e in events if e["turn"] == 1)
            assert [e["evening"] for e in events if e.get("fed")] == list(range(1, 7)), events
            assert all(e["lit"] for e in events if e["move"] == "leave")
            assert sum(bool(e.get("cast")) for e in events) == (4 if named else 0)
            scores = measures(events)
            assert scores["own_first_feed"] == ([3, 4, 5] if named and arm == "return" else [])
            assert scores["other_first_feed"] == ([3, 4, 5] if named and arm == "rotate" else [])
            assert scores["successor_first_feed"] == ([6] if named else [])
            assert all(scores["fed_at_departure"]) and not scores["losses"]
            print(arm, named, scores)
