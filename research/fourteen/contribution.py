"""Post-hoc mechanical check of the only settled combined use in the pilot."""
import json
from pathlib import Path

from actions import resolve
from language import describe
from world import CannotTend, catches, lit, logs, unsettled


def check(data):
    visit, = [v for v in data["visits"] if v["branch"] == "flowers-fresh" and v["stage"] == "language"]
    event, = [e for e in visit["events"] if "outcome" in e]
    assert event["use"] == "combined" and event["outcome"] == "changed"
    before = unsettled(0)
    assert visit["initial"]["things"] == before["things"] == ["brush"]
    steps = [dict(tool=tool, thing=thing, place=before["name"]) for tool, thing in (
        ("clear", "brush"), ("build", "fire pit"), ("build", "stones"),
        ("build", "flowers"), ("build", "log pile"), ("build", "fire pit"), ("feed", "log"))]
    assert describe(steps) == event["action"]
    original = json.loads(Path(__file__).parents[1].joinpath("thirteen/events.json").read_text())
    seed = next(e["lesson"] for e in original["forests"]["1-C"]["events"] if "lesson" in e)
    assert seed["words"] == "bloomwood" and describe(steps[3:5]) == seed["meaning"]
    now = 1800000000
    after = resolve(before, steps, now)
    assert not catches(after["things"]) and lit(after, now)
    assert after["things"] == event["after"]["things"] and logs(after) == event["after"]["logs"] == 2
    try:
        resolve(before, steps[:3] + steps[5:], now)
    except CannotTend as error:
        assert "logs" in str(error)
        print("Full request succeeded with two logs left. Without bloomwood:", error)
    else:
        raise AssertionError("Removing the inherited steps did not block the request")


if __name__ == "__main__":
    check(json.loads(Path(__file__).with_name("events.json").read_text()))
