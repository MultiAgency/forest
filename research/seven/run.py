"""Three independent groups, 18 decisions each, no retries."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.common.population import HEARTH, collect

if __name__ == "__main__":
    collect(ROOT / "state/seven", ("A1", "B1", "C1"), HEARTH, numbered=True)
