"""Audit Experiment 10's public event table, or regenerate it from local logs."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / "state/ten"
ARMS = ("availability", "understanding", "witnessing")
WORDS = "hearthside gathering"
PARTS = {"put stones round the fire", "build a bench"}


def summarize(events):
    choice = next((e for e in events if not e["learned"] and (e["used"] or e["component"])), None)
    first = "neither" if choice is None else "expression" if choice["used"] else "part"
    used = [e for e in events if e["used"] and not e["learned"]]
    variants = [e for e in events if e["learned"] and e["derived"]]
    return dict(first=first, first_turn=choice and choice["turn"],
                goal_turn=next((e["turn"] for e in events[:6] if e["goal"]), None),
                first_use=used[0]["turn"] if used else None,
                productive=any(e["outcome"] == "changed" for e in used),
                lessons=sum(e["learned"] for e in events), variant=bool(variants),
                variant_after_use=any(a["turn"] < b["turn"] for a in used for b in variants),
                losses=sum(e["lost"] for e in events))


def export():
    visits, events, attempts = [], [], []
    for block in range(3):
        for arm in ARMS:
            path = RAW / f"{block}-{arm}.jsonl"
            failed = RAW / "failed" / path.name
            key = dict(block=block+1, arm=arm)
            if failed.exists():
                stopped = [json.loads(l) for l in failed.read_text().splitlines()]
                assert stopped[-1].get("error") and stopped[-1]["attempt"] == 2
                attempts.extend(dict(**key, included=False, **r) for r in stopped)
            lines = path.read_text().splitlines()
            records = [json.loads(line) for line in lines]
            assert records and "events" in records[-1], f"incomplete {block}-{arm}"
            result = records.pop()
            assert (result["block"], result["arm"]) == (block, arm)
            batch = result["events"]
            assert [a["turn"] for a in records if "error" not in a] == list(range(1, len(batch)+1))
            for e in batch:
                logs = [a for a in records if a["turn"] == e["turn"]]
                assert [a["attempt"] for a in logs] in ([1], [1, 2])
                events.append(dict(**key, **e, attempts=len(logs), retry_reason=logs[0].get("error"),
                                   tokens=sum(a.get("tokens") or 0 for a in logs),
                                   missing_usage=sum(a.get("tokens") is None for a in logs)))
            attempts.extend(dict(**key, included=True, **r) for r in records)
            metrics = summarize(batch)
            assert all(metrics[k] == result[k] for k in ("first", "goal_turn", "variant", "variant_after_use"))
            visits.append(dict(**key, **metrics, replacement=failed.exists(), pending=result["pending"], requests=len(records),
                               encounter=result["encounter"]))
    assert len(list(RAW.glob("*.call"))) == len(attempts) <= 108
    attempts = [dict(a, error=a.get("error")) for a in attempts]
    audit(visits, events, attempts)
    for name, rows in (("visits", visits), ("events", events), ("attempts", attempts)):
        with (HERE / f"{name}.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k:json.dumps(v, ensure_ascii=False) if isinstance(v, (dict,list,bool)) else v
                                 for k,v in row.items()})


def read(name):
    with (HERE / f"{name}.csv").open() as f:
        for row in csv.DictReader(f):
            for k in row.keys() - {"arm","text","move","outcome","retry_reason","first","phase","error"}:
                row[k] = json.loads(row[k]) if row[k] else None
            yield row


def audit(visits, events, attempts):
    assert len(attempts) <= 108
    assert len(visits) == 9 and all(e["attempts"] in (1,2) for e in events)
    for block in range(1, 4):
        opening = None
        for arm in ARMS:
            visit, = [v for v in visits if v["block"] == block and v["arm"] == arm]
            group = [e for e in events if e["block"] == block and e["arm"] == arm]
            assert 6 <= len(group) <= 8 and [e["turn"] for e in group] == list(range(1, len(group)+1))
            calls = [a for a in attempts if a["block"] == block and a["arm"] == arm]
            assert any(not a["included"] for a in calls) == visit["replacement"]
            assert sum(e["attempts"] for e in group) == visit["requests"] == sum(a["included"] for a in calls)
            assert [a["turn"] for a in calls if a["included"] and not a["error"]] == list(range(1,len(group)+1))
            assert all(e["move"] in ("teach","save","cancel") for e in group[6:])
            opening = opening or group[0]["menu"]
            assert opening == group[0]["menu"] and PARTS | {WORDS} <= set(opening)
            assert all(visit[k] == v for k, v in summarize(group).items())
            evidence = visit["encounter"]
            if arm == "availability":
                assert evidence == {}
            elif arm == "understanding":
                assert evidence == dict(words=WORDS, meaning="put stones round the fire, then build a bench")
            else:
                assert evidence == dict(words=WORDS, place="Brook", line="Someone laid stones around the fire.")
    assert sum(v["requests"] for v in visits) == sum(e["attempts"] for e in events) <= 108


if __name__ == "__main__":
    if "--export" in sys.argv:
        export()
    visits, events = list(read("visits")), list(read("events"))
    attempts = list(read("attempts"))
    audit(visits, events, attempts)
    print(len(events), "decisions", len(attempts), "requests",
          sum(a["tokens"] or 0 for a in attempts), "reported tokens",
          sum(a["tokens"] is None for a in attempts), "missing")
    print(Counter(a["error"] for a in attempts if a["error"]))
    for arm in ARMS:
        rows = [v for v in visits if v["arm"] == arm]
        print(arm, Counter(v["first"] for v in rows), "goal turns", [v["goal_turn"] for v in rows],
              "productive visits", sum(v["productive"] for v in rows), "variants", sum(v["variant"] for v in rows))
