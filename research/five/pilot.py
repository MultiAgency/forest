"""A small opening-round comparison. Each model participant chooses independently."""

import json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import agents

NAMES = [
    a + b
    for a in "Moss Fern Oak Pine Willow Ash Mist Silver".split()
    for b in "wood brook hill vale bank grove haven glen".split()
]
SAVE = ROOT / "state/five"


def choose(seat):
    arm, i = seat
    path = SAVE / f"{arm}{i}.json"
    if path.exists():
        return json.loads(path.read_text())
    rng = random.Random(i)
    names = rng.sample(NAMES, 64)
    if arm in "CD":
        result = agents.found(names if arm == "C" else None)
    else:

        def generate():
            return "".join(
                rng.choice("bcdfghjklmnprstvw") + rng.choice("aeiou") for _ in range(rng.randint(2, 6))
            ).capitalize()

        home, guess = names[:2] if arm == "A" else (generate(), generate())
        result = dict(home=home, guess=guess)
    path.write_text(json.dumps(result))
    return result


if __name__ == "__main__":
    SAVE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        for arm in "ABCD":
            rows = list(pool.map(choose, [(arm, i) for i in range(3)]))
            homes = [r["home"].casefold() for r in rows]
            print(
                arm,
                rows,
                "distinct",
                len(set(homes)),
                "hits",
                sum(r["guess"].casefold() in homes[:i] + homes[i + 1 :] for i, r in enumerate(rows)),
                flush=True,
            )

    if "--play" in sys.argv:
        for arm, port in (("C", 8803), ("D", 8804)):
            url = f"http://127.0.0.1:{port}"
            folder = SAVE / arm
            folder.mkdir(mode=0o700)
            for i in range(3):
                agents.store(folder / f"{i}.json", dict(choose((arm, i)), url=url))
            # Reopen the files before the final decision to test continuity.
            # Preserve the original pilot treatment, including the guide examples.
            rules = agents.call(url + "/play.md")
            agents.run(url, 3, 2, folder, rules)
            agents.run(url, 3, 1, folder, rules)
