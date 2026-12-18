"""Track replacement residents across visits and score secondary outcomes."""
from itertools import groupby

HOMES = ("Glen", "Vale", "Brook")


def successors(events):
    """Score each replacement at arrival and on return, including early departures."""
    visits = {}
    for e in events:
        if not e.get("shock"):
            visits[e["home"], e["night"]] = e
    expected = {(home, n) for home in HOMES for n in range(1, 7)}
    if visits.keys() != expected:
        raise ValueError("Expected all three homes on each of six nights")
    outcomes = {}
    for home in HOMES:
        nights = [visits[home, n] for n in range(1, 7)]
        arrivals = [i for i in range(1, 6) if nights[i]["actor"] != nights[i-1]["actor"]]
        if len(arrivals) != 1 or arrivals[0] == 5:
            raise ValueError("Expected one replacement with a return visit")
        i = arrivals[0]
        found = bool(nights[i].get("goal"))
        later = bool(nights[-1].get("goal"))
        outcomes[home] = dict(arrival=i+1, discovered=found, retained=found and later,
                              delayed=not found and later)
    return outcomes


def summarize(events):
    moves = [e for e in events if not e.get("shock") and not e.get("left")]
    visits = [list(group) for _, group in groupby(
        (e for e in events if not e.get("shock")), key=lambda e: (e["night"], e["home"]))]
    costs = [next((e["turn"] for e in visit if e.get("goal")), None) for visit in visits]
    first = [n for n in costs if n is not None]
    # Each disruption starts a clock. A second loss before recovery censors the first.
    recovery = []
    pending = None
    for e in events:
        if e.get("left"):
            continue
        if e.get("shock") or e["loss"]:
            pending = dict(kind="shock" if e.get("shock") else "loss", elapsed=0, recovered=False)
            recovery.append(pending)
        elif pending is not None:
            pending["elapsed"] += 1
            if e["goal"]:
                pending["recovered"] = True
                pending = None
    return dict(visits=len(costs), reached=len(first), finished=sum(bool(v[-1].get("goal")) for v in visits),
                decisions=len(moves), first_costs=costs, mean_first=sum(first)/len(first) if first else None,
                adaptations=len({e["used"] for e in moves if e["improved"]}),
                **{key: sum(e[key] for e in moves)
                   for key in ("reuse", "matched", "survived", "improved", "returned", "loss")},
                recovery=recovery)
