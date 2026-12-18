"""Drive the real isolated pilot through every retry and both lesson-only turns."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from provider import InvalidModelReply
from research.twelve.run import RETRY, study


def scripted(prompt, *, attempts):
    assert attempts == 1
    if RETRY["truncated"] not in prompt[0]["content"]:
        raise InvalidModelReply("truncated")
    obs = json.loads(prompt[1]["content"])
    if obs["response"].get("ask"):
        assert obs["lesson_only"]
        move = dict(move="teach", text="wear silver")
    elif obs["response"].get("confirm"):
        assert obs["lesson_only"]
        move = dict(move="save")
    elif obs["decisions_left"] == 1:
        move = dict(move="invent", text="silver dawn" if not obs["chronicle"] else "copper dusk")
    else:
        move = dict(move="wait")
    return move, {"total_tokens": 1}


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        study(root, 64, ask=scripted)
        report = json.loads((root / "report.json").read_text())
        assert len(report["attempts"]) == 64
        for visit in report["visits"]:
            assert not visit["missing"] and not visit["pending"]
            assert visit["events"][-1]["lesson"]
        print("Four complete visits, 32 simulated truncations, 32 recovered decisions, 64 reservations.")
