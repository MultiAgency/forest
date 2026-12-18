"""Export public decisions and distinguish naming, adoption and derivation."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / "state/eight"
EVENTS = HERE / "events.csv"


def events(tag):
    rows = [json.loads(line) for line in (RAW / f"{tag}.jsonl").read_text().splitlines()]
    assert [r["turn"] for r in rows] == list(range(1, 19))
    authors = {}
    for r in rows:
        actor = r["actor"]
        assert actor == (r["turn"] - 1) // 6
        def borrowed(revisions):
            return any(authors[v] != actor for v in revisions if v in authors)

        adoption = r["outcome"] == "changed" and not r["learned"] and borrowed(r["used"])
        variation = r["learned"] and borrowed(r.get("parents", []))
        if r["learned"]:
            authors[r["revision"]] = actor
        yield dict(run=tag, **{k:r.get(k) for k in (
            "turn", "actor", "home", "forest", "move", "text", "outcome", "available_sequence",
            "expression", "meaning", "error", "tokens")},
            numbered=int(r["selection"] is not None), proposal=int(bool(r.get("sequence"))),
            learned=int(r["learned"]), adoption=int(adoption), variation=int(variation),
            ignition=int("fire pit" in (r["after"] or []) and "fire pit" not in (r["before"] or [])))


if __name__ == "__main__":
    if "--export" in sys.argv:
        rows = [r for tag in ("T1", "T2", "T3") for r in events(tag)]
        with EVENTS.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with EVENTS.open() as f:
        rows = list(csv.DictReader(f))
    for tag in ("T1", "T2", "T3", "all"):
        group = [r for r in rows if tag == "all" or r["run"] == tag]
        print(tag, Counter(r["move"] for r in group), Counter(r["outcome"] for r in group))
        print({k:sum(int(r[k] or 0) for r in group) for k in
               ("numbered", "proposal", "learned", "adoption", "variation", "ignition", "tokens")})
        print("errors", sum(bool(r["error"]) for r in group),
              "draft decisions", sum(bool(r["available_sequence"]) for r in group),
              "residents shown a draft", len({(r["run"],r["actor"]) for r in group if r["available_sequence"]}))
