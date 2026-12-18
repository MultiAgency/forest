"""Three independent groups, 18 decisions each, no retries."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.common.population import HEARTH, collect

PROMPT = HEARTH + """
Use {"move":"actions"} to see available actions.
You have six turns here. Other inhabitants will tend new clearings after you.
They inherit shared expressions. Your private note stays with you."""

if __name__ == "__main__":
    collect(ROOT / "state/eight", ("T1", "T2", "T3"), PROMPT, numbered=True)
