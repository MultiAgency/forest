"""Check assignment, exposure and outcomes from public settlement records."""
import argparse
from collections import Counter
import json
from pathlib import Path

from research.twelve.analyze import validate_attempts
from world import FIRE_TEXT, PILE


def score(visit):
    events = visit["events"]
    state = visit["initial"]
    lost = False
    direct = []
    first = None
    for i, e in enumerate(events, 1):
        if e.get("use") == "direct":
            direct.append(e["outcome"])
        state = e.get("after", state)
        lost = e.get("outcome") == "lost"
        complete = not lost and state["lit"] and "flowers" in state["things"] and state["logs"] > 0
        if complete and first is None:
            first = i
    return dict(decisions=len(events), consulted=any(e.get("consult") for e in events),
                exposed=any(e["saw_memory"] for e in events), direct=direct,
                combined=sum(e.get("use") == "combined" for e in events),
                woven=sum(e.get("lesson", {}).get("woven", False) for e in events),
                lost=lost, first_complete=first,
                success=None if visit["missing"] else complete)


def validate(data, *, opening=False):
    visits = data["visits"]
    expected = {(f"{kind}-{site}", arm) for kind in ("flowers", "hearth")
                for site in ("familiar", "fresh", "changed") for arm in ("language", "evidence")}
    if len(visits) != 12 or {(v["branch"], v["stage"]) for v in visits} != expected:
        raise ValueError("Unmatched visits")
    starts = {}
    for v in visits:
        for state in [v["initial"], *(e["after"] for e in v["events"] if "after" in e)]:
            fire, logs, things = state["fire"], state["logs"], state["things"]
            burning = fire in FIRE_TEXT and fire != "cold"
            if ((fire is not None and fire not in FIRE_TEXT) or
                    (fire is not None) != ("fire pit" in things) or state.get("lit") is not burning):
                raise ValueError("Fire disagrees with clearing")
            if (type(logs) is not int or not 0 <= logs <= PILE or
                    (logs > 0) != ("log pile" in things)):
                raise ValueError("Logs disagree with clearing")
        if starts.setdefault(v["branch"], v["initial"]) != v["initial"]:
            raise ValueError("Different starting states")
        previous = {}
        for i, event in enumerate(v["events"]):
            if previous.get("outcome") == "lost" or previous.get("move") == "leave":
                raise ValueError("Action after departure")
            if i >= 6 and event["move"] not in ("teach", "save", "cancel"):
                raise ValueError("Extra decision outside a lesson")
            if "outcome" in event or "after" in event:
                if (event["move"] not in ("say", "confirm") or "after" not in event or
                        event.get("outcome") not in ("changed", "unchanged", "refused", "lost")):
                    raise ValueError("Settlement disagrees with move")
            if event["saw_memory"] != (v["stage"] == "evidence" and bool(previous.get("consult"))):
                raise ValueError("Memory exposure mismatch")
            previous = event
        if opening and len(v["events"]) + int(v["missing"]) != 1:
            raise ValueError("Expected one opening decision")
    return validate_attempts(data, 24 if opening else 192)


def summary(data):
    slots = validate(data)
    attempts = data["attempts"]
    results = [score(v) for v in data["visits"]]
    events = [e for v in data["visits"] for e in v["events"]]
    return dict(slots=slots, valid=sum(r["decisions"] for r in results),
                requests=len(attempts), failures=dict(Counter(a["error"] for a in attempts.values() if "error" in a)),
                retries=sum(k.endswith("-2") for k in attempts),
                tokens=sum(a.get("tokens") or 0 for a in attempts.values()),
                moves=dict(Counter(e["move"] for e in events)),
                lesson_turns=sum(e["move"] in ("teach", "confirm", "cancel", "save") for e in events),
                changed=sum(e.get("outcome") == "changed" for e in events),
                visits_with_change=sum(any(e.get("outcome") == "changed" for e in v["events"])
                                       for v in data["visits"]),
                lessons=sum("lesson" in e for e in events),
                woven=sum(r["woven"] for r in results),
                direct=sum(len(r["direct"]) for r in results),
                combined=sum(r["combined"] for r in results),
                completed=sum(r["success"] is not None for r in results),
                goals=sum(r["success"] is True for r in results),
                losses=sum(r["lost"] for r in results),
                consulted=sum(r["consulted"] for r in results),
                exposed=sum(r["exposed"] for r in results))


def compare(original, revised):
    def settings(data):
        return {(v["branch"], v["stage"]): v["initial"] for v in data["visits"]}
    if settings(original) != settings(revised) or original["memories"] != revised["memories"]:
        raise ValueError("Study conditions changed")
    return {"original": summary(original), "revised": summary(revised)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--revised", action="store_true")
    mode.add_argument("--improved", action="store_true")
    args = parser.parse_args()
    data = json.loads(Path(__file__).with_name("events.json").read_text())
    if args.improved:
        baseline = json.loads(Path(__file__).with_name("revised.json").read_text())
        data = json.loads(Path(__file__).with_name("improved.json").read_text())
        result = compare(baseline, data)
        print({"baseline": result["original"], "improved": result["revised"]})
        audit = json.loads(Path(__file__).with_name("naming.json").read_text())
        for block, visits in audit.items():
            print(block, "visits, decisions per observed feature")
            for tag in sorted({t for v in visits.values() for t in v}):
                counts = [len(v.get(tag, [])) for v in visits.values()]
                print(tag, sum(bool(n) for n in counts), sum(counts))
    elif args.revised:
        original = data
        data = json.loads(Path(__file__).with_name("revised.json").read_text())
        print(compare(original, data))
    else:
        print(summary(data))
    for visit in sorted(data["visits"], key=lambda v: (v["branch"], v["stage"])):
        print(visit["branch"], visit["stage"], score(visit))
