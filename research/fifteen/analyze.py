"""Count later use separately from learning and immediate confirmation."""

from world import FIRE_TEXT

SCHEDULES = {"return": (0, 0, 0, 0, 0, 5), "rotate": tuple(range(6))}
BUDGET = sum(map(len, SCHEDULES.values())) * 8 * 2  # Eight turns, one retry each.


def measures(events):
    authors = {}
    own, others, successor, completed = [], [], [], []
    for night in range(1, 7):
        rows = [e for e in events if e["evening"] == night]
        fed = first_feed_seen = False
        for e in rows:
            if lesson := e.get("lesson"):
                authors[lesson["edition"]] = (night, e["resident"])
            if e.get("outcome") == "lost":
                fed = False
            if e.get("fed") and e["lit"]:
                if e.get("cast"):
                    learned, author = authors[e["cast"]]
                    if learned < night and not first_feed_seen:
                        if night == 6:
                            successor.append(night)
                        elif author == e["resident"]:
                            own.append(night)
                        else:
                            others.append(night)
                fed = first_feed_seen = True
        completed.append(None if rows[-1]["move"] == "missing" else fed and rows[-1]["lit"])
    return dict(decisions=sum(e["move"] != "missing" for e in events),
                naming_screens=sum(bool(e.get("sequence_available")) for e in events),
                cues_seen=sum(bool(e.get("saw_cue")) for e in events),
                lessons=len(authors), fed_at_departure=completed,
                own_first_feed=own, other_first_feed=others, successor_first_feed=successor,
                losses=sum(e.get("outcome") == "lost" for e in events))


def validate(data):
    from research.twelve.analyze import validate_attempts

    visits = []
    if set(data["forests"]) != set(SCHEDULES):
        raise ValueError("Expected two forests")
    for arm, events in data["forests"].items():
        if [e["evening"] for e in events] != sorted(e["evening"] for e in events):
            raise ValueError("Out of order")
        for night, resident in enumerate(SCHEDULES[arm], 1):
            rows = [e for e in events if e["evening"] == night]
            if not rows or rows[0].get("before") not in (None, "cold"):
                raise ValueError("Missing evening or warm start")
            lit = False
            for turn, e in enumerate(rows, 1):
                if (turn, resident) != (e["turn"], e["resident"]):
                    raise ValueError("Unexpected schedule")
                if turn > 6 and e["move"] not in ("teach", "save", "cancel", "missing"):
                    raise ValueError("Extra ordinary decision")
                if e["move"] in ("leave", "missing") and turn != len(rows):
                    raise ValueError("Decision after departure")
                # Each evening takes at most eight seconds. A warm hearth cannot cool between turns.
                before, outcome, fed = e.get("before"), e.get("outcome"), e.get("fed", False)
                if e["move"] != "missing" and ((before is not None and before not in FIRE_TEXT) or
                                               (before not in (None, "cold")) != lit):
                    raise ValueError("Inconsistent fire before move")
                if outcome is not None and (e["move"] not in ("say", "confirm") or
                                            outcome not in ("changed", "unchanged", "refused", "lost")):
                    raise ValueError("Settlement disagrees with move")
                if type(fed) is not bool or (fed and outcome not in ("changed", "lost")):
                    raise ValueError("Feed without a settled change")
                if (type(e.get("lit")) is not bool or (outcome == "lost" and e["lit"]) or
                        (outcome not in ("changed", "lost") and e["lit"] != lit)):
                    raise ValueError("Inconsistent fire after move")
                lit = e["lit"]
            missing = rows[-1]["move"] == "missing"
            visits.append(dict(branch=arm, stage=night, missing=missing,
                               events=rows[:-1] if missing else rows))
    count = validate_attempts(dict(data, visits=visits), BUDGET)
    if count != sum(map(len, data["forests"].values())):
        raise ValueError("Unexpected extra evening")
    return count


if __name__ == "__main__":
    import json
    from pathlib import Path
    data = json.loads(Path(__file__).with_name("events.json").read_text())
    print(validate(data), "decision slots,", len(data["attempts"]), "requests")
    for arm, events in data["forests"].items():
        print(arm, measures(events))
