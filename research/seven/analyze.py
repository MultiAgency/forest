"""Report the three 18-decision hearth runs and compare with the open-ended pilot."""

import csv, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common.observations import export, report

if __name__ == "__main__":
    path = HERE / "events.csv"
    if "--export" in sys.argv:
        export(ROOT / "state/seven", path, ("A1", "B1", "C1"))
    report(path, 54)
    for study in (ROOT / "research/six/events.csv", path):
        with study.open() as f:
            rows = list(csv.DictReader(f))
        print(
            study.parent.name,
            "decisions",
            len(rows),
            "numbered",
            sum(bool(r.get("selection")) for r in rows),
            "submitted",
            sum(bool(r["outcome"]) for r in rows),
            "changed without loss",
            sum(r["outcome"] == "changed" for r in rows),
        )
    for tag in ("A1", "B1", "C1"):
        group = [r for r in rows if r["run"] == tag]
        print(
            tag,
            "losses",
            sum(r["outcome"] == "lost" for r in group),
            "successful ignitions at turns",
            [r["turn"] for r in group if r["ignition"] == "1" and r["outcome"] == "changed"],
            "post-turnover outcomes",
            [r["outcome"] for r in group if int(r["turn"]) >= 15],
        )
