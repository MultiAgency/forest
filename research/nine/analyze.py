"""Audit the public event table without model calls. Export only complete runs."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.nine.design import SCHEDULE, TAGS, TEACH_UNTIL

RAW = HERE.parents[1] / "state/nine/return"
EVENTS = HERE / "events.csv"
FOUNDER = "bench-raising"
PARTS = {"clear the brush", "build a bench"}


def export_run(tag):
    rows = [json.loads(line) for line in (RAW / f"{tag}.jsonl").read_text().splitlines()]
    assert len(rows) == len(SCHEDULE)
    seed = rows[0]["seed"]
    assert bool(seed) == tag.startswith("I")
    labels = {seed: "founder"} if seed else {}
    for turn, (r, (actor, home, remaining)) in enumerate(zip(rows, SCHEDULE), 1):
        assert (r["turn"], r["actor"], r["home"]) == (turn, actor, home)
        if r["learned"]:
            assert turn <= TEACH_UNTIL
            labels[r["revision"]] = str(turn)
        yield dict(run=tag, turn=turn, actor=actor, home=home, remaining=remaining,
                   **{k: r.get(k) for k in ("forest", "move", "text", "outcome", "expression",
                                           "meaning", "draft", "error", "tokens")},
                   task=int(r["task"]), numbered=int(r["numbered"]), learned=int(r["learned"]),
                   added=", ".join(sorted(set(r["after"] or []) - set(r["before"] or []))),
                   removed=", ".join(sorted(set(r["before"] or []) - set(r["after"] or []))),
                   parents=" ".join(labels[v] for v in r.get("parents", [])),
                   used=" ".join(labels[v] for v in r["used"]),
                   options=json.dumps(r["ideas"], ensure_ascii=False))


def encounters(tag, rows):
    """One observation per inherited lesson per visit. Confirmations never count as adoption."""
    lessons = {}
    if tag.startswith("I"):
        lessons["founder"] = ("-1", FOUNDER, PARTS, set())
    for home in dict.fromkeys(r["home"] for r in rows):
        group = [r for r in rows if r["home"] == home]
        actor = group[0]["actor"]
        opening = set(json.loads(group[0]["options"]))
        assert PARTS <= opening
        for key, (author, name, parts, parents) in lessons.items():
            preview = tried = changed = adapted = reproposed = False
            path = ""
            for r in group:
                if r["learned"] == "1":
                    adapted |= key in r["parents"].split()
                    continue
                preview |= r["move"] == "preview" and r["text"] == name
                reproposed |= r["move"] == "invent" and r["text"] == name
                used = key in r["used"].split()
                tried |= used
                changed |= used and r["outcome"] == "changed"
                if not path and (parts | {name}) <= set(json.loads(r["options"])):
                    if used:
                        path = "expression" if r["text"] == name else "nested"
                    elif r["move"] == "say" and r["text"] in parts:
                        path = "part"
            yield dict(run=tag, home=home, actor=actor, author=author, revision=key, name=name,
                       visible=int(name in opening), together=int((parts | {name}) <= opening),
                       first_choice=path, preview=int(preview), invoked=int(tried), changed=int(changed),
                       reproposed=int(reproposed), adapted=int(adapted),
                       returned_to_author=int(any(lessons[v][0] == actor for v in parents)))
        for r in group:
            if r["learned"] == "1":
                lessons[r["turn"]] = (actor, r["expression"].removesuffix(" at {P}"),
                                      set(r["meaning"].split(", then ")), set(r["parents"].split()))


def report(rows):
    assert len(rows) == len(TAGS) * len(SCHEDULE)
    for pair in ("1", "2"):
        control, inherited = ([r for r in rows if r["run"] == arm + pair] for arm in "CI")
        for a, b in zip(control, inherited, strict=True):
            left, right = json.loads(a["options"]), json.loads(b["options"])
            common = set(left) & set(right)
            assert [w for w in left if w in common] == [w for w in right if w in common]
    print("moves", Counter(r["move"] for r in rows), "errors", Counter(r["error"] for r in rows if r["error"]))
    print("tokens", sum(int(r["tokens"] or 0) for r in rows))
    for tag in TAGS:
        group = [r for r in rows if r["run"] == tag]
        for home in dict.fromkeys(r["home"] for r in group):
            visit = [r for r in group if r["home"] == home]
            first = next((i for i, r in enumerate(visit, 1) if r["task"] == "1"), None)
            print(tag, home, "first completion", first, "end", visit[-1]["task"],
                  "losses", sum(r["outcome"] == "lost" for r in visit))
        for r in group:
            if r["learned"] == "1":
                print(tag, r["turn"], r["expression"], r["meaning"], "parents", r["parents"])
        yield from encounters(tag, group)


def write(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    if "--export" in sys.argv:
        write(EVENTS, [r for tag in TAGS for r in export_run(tag)])
    with EVENTS.open() as f:
        visits = list(report(list(csv.DictReader(f))))
    if "--export" in sys.argv:
        write(HERE / "encounters.csv", visits)
    for r in visits:
        print(r["run"], r["home"], r["name"], r["first_choice"], "invoked", r["invoked"],
              "changed", r["changed"], "adapted", r["adapted"])
