"""Summarize the six populations without provider calls."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common.observations import export, report

if __name__ == "__main__":
    results = HERE / "events.csv"
    if "--export" in sys.argv:
        export(ROOT / "state/six", results, ("A1", "A2", "B1", "B2", "C1", "C2"))
    report(results, 108)
