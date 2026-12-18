"""Check lifetime records and export public decisions for experiments 6 and 7."""
from collections import Counter
import csv
import json


def export(raw, results, tags):
    rows = []
    for tag in tags:
        data = [json.loads(line) for line in (raw / f"{tag}.jsonl").read_text().splitlines()]
        assert len(data) == 18 and [r["turn"] for r in data] == list(range(1, 19))
        forest = 1
        for r in data:
            assert r["forest"] == forest
            assert r["chapters"] == (0 if tag[0] == "A" else forest - 1)
            if r["outcome"] == "lost":
                forest += 1
            rows.append(
                dict(
                    run=tag,
                    **{
                        k: r.get(k)
                        for k in (
                            "turn",
                            "actor",
                            "forest",
                            "chapters",
                            "move",
                            "text",
                            "reply",
                            "outcome",
                            "caught",
                            "stood",
                            "learned",
                            "expression",
                            "error",
                            "tokens",
                        )
                    },
                    suggested=int(r["move"] == "say" and r["text"] in r["ideas"]),
                    steps=json.dumps(r["steps"], ensure_ascii=False),
                    ignition=int(
                        "fire pit" in (r["after"] or []) and "fire pit" not in (r["before"] or [])
                    ),
                )
            )
            if "selection" in r:
                choice = r["selection"]
                if choice is not None and not r["error"]:
                    indices = choice if isinstance(choice, list) else [choice]
                    assert all(type(i) is int and 1 <= i <= len(r["ideas"]) for i in indices)
                    assert r["text"] == ", then ".join(r["ideas"][i - 1] for i in indices)
                rows[-1].update(selection=choice, options=json.dumps(r["ideas"], ensure_ascii=False))
    with results.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(results, expected):
    with results.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == expected
    for run in sorted({r["run"] for r in rows}):
        sub = [r for r in rows if r["run"] == run]
        lengths = Counter(r["forest"] for r in sub)
        finished = {r["forest"] for r in sub if r["outcome"] == "lost"}
        print(
            run,
            "lifetimes",
            [str(n) + ("" if g in finished else "+") for g, n in lengths.items()],
            "ignitions",
            sum(int(r["ignition"]) for r in sub),
            "lessons",
            sum(r["learned"] == "True" for r in sub),
            "errors",
            sum(bool(r["error"]) for r in sub),
        )

    def category(r):
        if r["error"]:
            return "model error"
        if r["outcome"]:
            return r["outcome"]
        if r["reply"] == "Unknown move.":
            return "invalid move"
        if "I don't know those words yet" in r["reply"]:
            return "asked for definition"
        if r["reply"].startswith("I don't follow"):
            return "unparsed definition"
        return "other dialogue"

    print(Counter(category(r) for r in rows))
    print("Exact suggestion uses", sum(int(r["suggested"]) for r in rows))
    print("Residents acting", len({(r["run"], r["actor"]) for r in rows}))
    for arm in "ABC":
        group = [r for r in rows if r["run"][0] == arm]
        print(
            arm,
            "changed",
            sum(r["outcome"] == "changed" for r in group),
            "after regrowth",
            sum(int(r["forest"]) > 1 for r in group),
        )
    print(
        "Signs",
        sum(
            any(s["thing"] == "sign" for s in json.loads(r["steps"]))
            for r in rows
            if r["outcome"] == "changed"
        ),
    )
    print(Counter(r["outcome"] or "no submission" for r in rows))
    print("Tokens", sum(int(r["tokens"] or 0) for r in rows))
