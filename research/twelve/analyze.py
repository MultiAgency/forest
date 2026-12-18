"""Re-score the anonymous game record with no model calls or Kernel installation."""

import json
import sys
from collections import Counter
from pathlib import Path

from actions import resolve
from world import CannotTend, catches, check, lit, unsettled


def replay(index, requests):
    """Replay committed actions in their original groups. Check after every group."""
    place = unsettled(index)
    now = 1800000000
    for steps in requests:
        try:
            draft = resolve(place, steps, now)
        except CannotTend:
            return False
        if check(place, draft) or (lit(draft, now) and catches(draft["things"])):
            return False
        place = draft
    return lit(place, now)


def pair(hazard, requests):
    return tuple(replay(i, requests) for i in (4, 18 if hazard == "branches" else 28))


def score(v, history):
    events = v["events"]
    frozen = {l["revision"]: l for l in history["lessons"]}
    names = {l["words"].casefold() for l in frozen.values()}
    valid = [e for e in events if e.get("outcome") in ("changed", "unchanged", "lost")]
    plans = [e["steps"] for e in valid]
    first = next(
        (
            i
            for i, e in enumerate(events, 1)
            if any(s["tool"] == "build" and s["thing"] == "fire pit" for s in e.get("steps", []))
        ),
        None,
    )
    attempts = [e for e in events if e["move"] == "say" and e["text"].strip(" .?!").casefold() in names]
    direct = [e for e in valid if e.get("words") and e["revisions"][0] in frozen]
    use = [
        e for e in direct if e["outcome"] == "changed" and frozen[e["revisions"][0]]["actor"] != v["actor"]
    ]
    records = [e for e in events if e.get("lesson")]
    return dict(
        decisions=len(events),
        steps=sum(len(e.get("steps", [])) for e in events),
        lighting_attempts=int(first is not None),
        first_light=first,
        attempts=len(attempts),
        direct=len(direct),
        productive=len(use),
        repair=sum(bool(e.get("repair")) for e in events),
        refused=sum(e.get("outcome") == "refused" for e in events),
        unchanged=sum(e.get("outcome") == "unchanged" for e in events),
        lessons=len(records),
        losses=sum(e["outcome"] == "lost" for e in valid),
        inherited_losses=sum(e["outcome"] == "lost" for e in direct),
        robust=bool(v["success"] and all(pair(v["hazard"], plans))),
    )


def validate_visits(data):
    """Check every assigned visit and derive outcomes from events before counting wins."""
    blocks = [f["block"] for f in data["frozen"]]
    if sorted(blocks) != [0, 1] or len(data["visits"]) != 46:
        raise ValueError("Expected two distinct founding forests")
    expected = {("", str(i), i > 4) for i in range(1, 7)}
    expected.add(("return", "return", True))
    expected.update((arm, stage, changed) for arm in "ABCD"
                    for stage in ("transfer", "retention") for changed in (False, True))
    for block in blocks:
        rows = [v for v in data["visits"] if v["block"] == block]
        if len(rows) != len(expected) or {(v["arm"], v["stage"], v["changed"]) for v in rows} != expected:
            raise ValueError(f"Incomplete or duplicate assignments in block {block}")
    validate_outcomes(data["visits"])


def validate_outcomes(visits):
    """Reconstruct each final fire, including loss and regrowth, before trusting totals."""
    for v in visits:
        lost = False
        scene = v["initial"]
        for event in v["events"]:
            if event.get("outcome") == "lost":
                # The burning frame is followed by regrowth of the initial site.
                lost, scene = True, v["initial"]
            elif "after" in event:
                scene = event["after"]
        alive = scene["fire"] in ("blazing", "burning", "embers")
        success = None if v["missing"] else alive and not lost
        if v["success"] is not success or v["loss"] is not lost or v["recovered"] is not (alive and lost):
            raise ValueError(f'Outcome disagrees with events for {v["branch"]} {v["stage"]}')


def validate_attempts(data, budget):
    """Every decision has one request and at most one retry after a failure."""
    attempts = data["attempts"]
    if data.get("budget", budget) != budget or len(attempts) > budget:
        raise ValueError("Invalid request budget")
    used = set()
    decisions = 0
    for visit in data["visits"]:
        prefix = f'{visit["branch"]}-{visit["stage"]}'
        count = len(visit["events"]) + int(visit["missing"])
        if not 1 <= count <= 8:
            raise ValueError("Invalid decision count")
        decisions += count
        for turn in range(1, count + 1):
            for attempt in (1, 2):
                key = f"{prefix}-{turn}-{attempt}"
                if key not in attempts or key in used:
                    raise ValueError(f"Missing or duplicate request {key}")
                used.add(key)
                failed = "error" in attempts[key]
                if not failed:
                    break
            if failed != (visit["missing"] and turn == count):
                raise ValueError("Decision and ledger disagree")
    if used != set(attempts):
        raise ValueError("Unexpected requests")
    return decisions


def validate_reliability(data):
    visits = data["visits"]
    expected = {f"{b}-{suffix}" for b in (0, 1) for suffix in ("founding-0-1", "D-1-transfer")}
    actual = {f'{v["branch"]}-{v["stage"]}' for v in visits}
    if data.get("protocol") != "reliability" or len(visits) != len(expected) or actual != expected:
        raise ValueError("Invalid reliability assignments")
    validate_outcomes(visits)
    validate_attempts(data, 64)


def successor_costs(data):
    """Include retries and missing visits. Report only known usage, per arm and phase."""
    groups = {}
    for visit in data["visits"]:
        if visit["stage"] not in ("transfer", "retention"):
            continue
        key = visit["stage"], visit["arm"]
        totals = groups.setdefault(key, Counter())
        totals["assigned"] += 1
        totals["completed"] += int(not visit["missing"])
        totals["goals"] += int(visit["success"] is True)
        totals["decisions"] += len(visit["events"]) + int(visit["missing"])
        prefix = f'{visit["branch"]}-{visit["stage"]}-'
        for name, record in data["attempts"].items():
            if name.startswith(prefix):
                totals["requests"] += 1
                if record.get("tokens") is None:
                    totals["unknown"] += 1
                else:
                    totals["tokens"] += record["tokens"]
    return groups


def analyze_reliability(data):
    validate_reliability(data)
    attempts = data["attempts"]
    first = [a for k, a in attempts.items() if k.endswith("-1")]
    recovered = sum(k.endswith("-2") and "error" not in a for k, a in attempts.items())
    print(len(attempts), "requests,", sum(a.get("tokens") or 0 for a in attempts.values()),
          "reported tokens,", sum(a.get("tokens") is None for a in attempts.values()), "unknown")
    print(sum("error" not in a for a in first), "of", len(first), "valid first replies,",
          recovered, "successful retries")
    print("Errors", Counter(a["error"] for a in attempts.values() if "error" in a))
    for v in data["visits"]:
        print(v["branch"], len(v["events"]), "moves,", "missing" if v["missing"] else "complete",
              "pending", v["pending"], "success", v["success"], "loss", v["loss"])


def analyze(data):
    if data.get("protocol") == "reliability":
        return analyze_reliability(data)
    validate_visits(data)
    visits, attempts = data["visits"], data["attempts"]
    decisions = validate_attempts(data, 736)
    print(
        decisions,
        "decisions,",
        len(attempts),
        "requests,",
        sum(a.get("tokens") or 0 for a in attempts.values()),
        "reported tokens",
    )
    print("Errors", Counter(a["error"] for a in attempts.values() if "error" in a))
    print("Missing", sum(v["missing"] for v in visits))
    print("No first move", sum(not v["events"] for v in visits))
    print("Recoveries", sum(v["recovered"] for v in visits))
    print("stage arm assigned completed goals decisions requests reported_tokens unknown_usage requests_per_goal")
    for (stage, arm), totals in sorted(successor_costs(data).items()):
        per_goal = totals["requests"] / totals["goals"] if totals["goals"] else "—"
        print(stage, arm, *(totals[k] for k in ("assigned", "completed", "goals", "decisions",
                                               "requests", "tokens", "unknown")), per_goal)
    for h in data["frozen"]:
        block = h["block"]
        group = [v for v in visits if v["block"] == block]
        print("Block", block, group[0]["hazard"], "inherited", len(h["lessons"]))
        for name, cases in h["probes"].items():
            print(name, [(p["works"], p["repair"]) for p in cases])
        for label, rows in [
            ("founding", [v for v in group if not v["arm"]]),
            ("transfer", [v for v in group if v["stage"] == "transfer"]),
            ("retention", [v for v in group if v["stage"] == "retention"]),
            ("return", [v for v in group if v["stage"] == "return"]),
        ]:
            totals = Counter()
            for v in rows:
                stats = score(v, h if v["arm"] else {"lessons": []})
                totals.update({k: n for k, n in stats.items() if n and k != "first_light"})
            complete = sum(not v["missing"] for v in rows)
            print(
                label,
                sum(v["success"] is True for v in rows),
                "wins among",
                complete,
                "complete,",
                len(rows) - complete,
                "missing.",
                dict(totals),
            )
        for changed in (False, True):
            table = {(v["arm"], v["stage"]): v["success"] for v in group if v["changed"] == changed}
            t = [table[a, "transfer"] for a in "ABCD"]
            r = [table[a, "retention"] for a in "ABCD"]
            pairs = [None if None in p else all(p) for p in zip(t, r)]
            print("changed" if changed else "ordinary", "ABCD transfer", t, "both", pairs)
            print(
                "contrasts",
                {
                    name: None if None in (t[i], t[j]) else int(t[i]) - int(t[j])
                    for name, i, j in [("D-C", 3, 2), ("D-B", 3, 1), ("B-A", 1, 0), ("C-A", 2, 0)]
                },
            )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("events.json")
    analyze(json.loads(path.read_text()))
