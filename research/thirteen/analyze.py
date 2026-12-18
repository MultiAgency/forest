"""Recompute Experiment 13 counts from anonymous events, without inference."""
import json
from collections import Counter
from pathlib import Path

from research.twelve.analyze import validate_attempts


def measures(events):
    authors, occasions, inventions, first_light, endings = {}, {}, [], {}, {}
    reuse, passed, links, losses, saved = [], [], [], [], 0
    for i, e in enumerate(events, 1):
        night = e["evening"]
        endings[night] = e["lit"]
        if e["lit"]:
            first_light.setdefault(night, e["turn"])
        if e.get("routine"):
            occasions.setdefault((e["forest"], e["routine"]), set()).add(night)
        if lesson := e.get("lesson"):
            authors[lesson["edition"]] = e
            links.extend((p, lesson["edition"]) for p in lesson["parents"])
            if lesson["new"]:
                count = len(occasions.get((e["forest"], lesson["meaning"]), ()))
                inventions.append(dict(decision=i, evening=night, prior_occasions=count))
        if e.get("outcome") == "lost":
            losses.append(i)
        if e.get("cast") and e.get("outcome") == "changed":
            source = authors[e["cast"]]
            if source["resident"] != e["resident"]:
                reuse.append(e["cast"])
                saved += max(0, e["effective_steps"] - 1)
                if source["forest"] < e["forest"]:
                    passed.append(e["cast"])
    return dict(inventions=inventions, stranger_casts=reuse, woven=links,
                after_regrowth=passed, single_action_savings=saved, losses=losses,
                first_light=[first_light.get(n) for n in endings], lit_at_departure=list(endings.values()))


def validate(data):
    budget = data["budget"]
    if budget not in (288, 576):
        raise ValueError("Unknown budget")
    expected = {f"{i}-{arm}" for i in range(1, budget // 288 + 1) for arm in "ABC"}
    if set(data["forests"]) != expected:
        raise ValueError("Incomplete blocks")
    visits = []
    for key, row in data["forests"].items():
        events = row["events"]
        if json.loads(json.dumps(measures(events))) != row["measures"]:
            raise ValueError(f"Incorrect totals for {key}")
        ordered = []
        generation = 1
        for night, actor in enumerate((0, 0, 0, 1, 1, 2), 1):
            turns = [e for e in events if e["evening"] == night]
            if not turns or turns[0].get("before") not in (None, "cold"):
                raise ValueError("Missing visit or warm start")
            for index, event in enumerate(turns):
                if (event["resident"], event["turn"], event["forest"]) != (actor, index + 1, generation):
                    raise ValueError("Schedule mismatch")
                if event["move"] in ("leave", "missing") and index != len(turns) - 1:
                    raise ValueError("Decision after departure")
                if index >= 6 and event["move"] not in ("teach", "save", "cancel", "missing"):
                    raise ValueError("Extra action outside visit")
                if event.get("cue") and not key.endswith("-C"):
                    raise ValueError("Cue in a control")
                if event.get("saw_cue") and (not index or not turns[index-1].get("cue")):
                    raise ValueError("Unexpected cue exposure")
                generation += event.get("outcome") == "lost"
            missing = turns[-1]["move"] == "missing"
            visits.append(dict(branch=key, stage=night, missing=missing,
                               events=turns[:-1] if missing else turns))
            ordered.extend(turns)
        if ordered != events:
            raise ValueError("Unexpected event order")
    return validate_attempts(dict(data, visits=visits), budget)


def report(data):
    total = validate(data)
    attempts = list(data["attempts"].values())
    print(total, "decision slots,", len(attempts), "requests,",
          sum(a.get("tokens") or 0 for a in attempts), "reported tokens")
    print("Errors", Counter(a["error"] for a in attempts if "error" in a))
    for key, row in sorted(data["forests"].items()):
        events = row["events"]
        counts = Counter(e["move"] for e in events)
        for field in ("sequence_available", "named_sequence", "review", "cue", "saw_cue", "recall"):
            counts[field] = sum(bool(e.get(field)) for e in events)
        owners = {e["lesson"]["edition"]: e["resident"] for e in events if "lesson" in e}
        counts["stranger_attempts"] = sum("cast" in e and owners[e["cast"]] != e["resident"]
                                         for e in events)
        print(key, dict(counts))
        print(row["measures"])


if __name__ == "__main__":
    report(json.loads(Path(__file__).with_name("events.json").read_text()))
