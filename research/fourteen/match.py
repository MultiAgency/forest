"""Verify the improved spirit gets the exact revised-block opening prompts offline."""
import hashlib
import json
from pathlib import Path

from research.common.runner import worker
from research.fourteen.run import DIRECT
from research.twelve.run import messages


def check():
    base = Path("state/fourteen-revised")
    baseline = json.loads(Path(__file__).with_name("revised.json").read_text())
    with worker("research/fourteen/forest.py", "--opening") as (row, submit):
        items = row["items"]
        assert len(set(item["id"] for item in items)) == len(items) == 12
        for item in items:
            prompt = messages(item["obs"], DIRECT, legacy=True)
            digest = hashlib.sha256(json.dumps(prompt, sort_keys=True).encode()).hexdigest()
            if digest != json.loads((base / (item["id"] + "-1.json")).read_text())["digest"]:
                raise RuntimeError(f'Changed opening {item["id"]}')
        initial = submit([dict(move="leave") for _ in items])
    def starts(data):
        return {(v["branch"], v["stage"]): v["initial"] for v in data["visits"]}

    assert starts(initial) == starts(baseline)
    assert initial["memories"] == baseline["memories"]
    print("All 12 prompts, initial scenes and staged histories matched.")


if __name__ == "__main__":
    check()
