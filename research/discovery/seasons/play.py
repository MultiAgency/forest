"""Three independent settlers choose simultaneously, one season at a time."""

import fcntl, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2]))
import world
from actions import resolve
from research.common.runner import output_dir

ARMS = {"jade": "A", "rust": "B", "pearl": "C", "slate": "D"}
POOL = {
    a + b
    for a in "moss fern oak pine willow ash mist silver".split()
    for b in "wood brook hill vale bank grove haven glen".split()
}
PAIRS = {"timber": ["bench", "lantern"], "cloth": ["tent", "rug"], "seed": ["flowers", "sign"]}


def start():
    return dict(
        rank={},
        season=0,
        pending={},
        homes=[],
        books=[[], [], []],
        vocab=[],
        known=[[0], [1], [2], [0]],
        history=[],
        scores=[],
    )


def settle(s):
    for i in range(3):
        s["homes"].append(next(t for t in s["rank"][str(i)] if t not in s["homes"]))
    s["season"] = 1
    reset(s)


def reset(s):
    s["sites"] = [
        dict(world.unsettled(i), title=h, things=["fire pit", "log pile"], fed=0)
        for i, h in enumerate(s["homes"])
    ]
    s["stock"] = []
    for i in range(3):
        k = (s["season"] - 1 + i) % 3
        items = list(PAIRS)
        s["stock"].append({items[k]: 2, items[(k + 1) % 3]: 1})
    s["stock"].append(dict.fromkeys(PAIRS, 1))


def view(s, i, arm):
    known = s["known"][i]
    homes = s["homes"]
    out = dict(season=s["season"], home=homes[i % 3], stock=s["stock"][i], places={}, words={})
    clues = {}
    if i == 0 and s["season"] >= 3:
        out["driftwood_inscription"] = homes[1]
        clues[homes[1]] = "inscription"
    for j in known:
        book = []
        for idx in s["books"][j]:
            e = s["history"][idx]
            line = str(e["season"]) + " " + e["action"]
            if arm != "A":
                for key, label in [("actor", "by"), ("origin", "from")]:
                    if key in e:
                        h = homes[e[key] % 3]
                        line += " " + label + " " + h
                        clues.setdefault(h, "provenance")
            book.append(line)
        out["places"][homes[j]] = book
    for v in s["vocab"]:
        if arm == "C" or set(known).intersection(v["sites"]):
            out["words"][v["token"]] = v["material"]
    if arm == "D":
        x, y = s["sites"][i % 3]["at"]
        options = [j for j in range(3) if j not in known]
        if options:
            h = homes[
                min(options, key=lambda j: sum(abs(a - b) for a, b in zip((x, y), s["sites"][j]["at"])))
            ]
            out["nearby"] = h
            clues.setdefault(h, "nearby")
    return out, clues


def act(s, i, cmd, arm, obs, clues, t):
    op, *args = cmd.split()
    home = i % 3
    e = dict(actor=i, season=s["season"], slot=t, action=cmd, ok=False)
    if op == "find":
        (h,) = args
        e["route"] = clues.get(h, "blind")
        if h in s["homes"]:
            j = s["homes"].index(h)
            if j in s["known"][i]:
                e["route"] = "known"
            else:
                s["known"][i].append(j)
                e.update(ok=True, target=j)
        return e
    if op == "teach":
        word, material = args
        if not word.isalpha() or material not in PAIRS:
            return e
        token = word + str(home)
        if any(v["token"] == token for v in s["vocab"]):
            return e
        s["vocab"].append(dict(token=token, material=material, creator=i, sites=[home]))
        e.update(ok=True, target=home, token=token, material=material)
        j = home
    elif op in ("use", "build"):
        place, what = args
        j = home if place == "home" else s["homes"].index(place)
        if j not in s["known"][i]:
            return e
        if op == "use":
            v = next(v for v in s["vocab"] if v["token"] == what)
            if what not in obs["words"] and not set(s["known"][i]).intersection(v["sites"]):
                return e
            material = v["material"]
            items = PAIRS[material]
            e.update(token=what, origin=v["creator"])
        else:
            material = next(k for k, pair in PAIRS.items() if what in pair)
            items = [what]
        if not s["stock"][i].get(material):
            return e
        c = s["sites"][j]
        after = resolve(c, [dict(tool="build", thing=item) for item in items], t * 60)
        added = world.Change(c, after).added
        if not added:
            return e
        s["stock"][i][material] -= 1
        s["sites"][j] = after
        if op == "use" and j not in v["sites"]:
            v["sites"].append(j)
        e.update(ok=True, target=j, material=material, added=added)
    else:
        return e
    s["books"][j].append(len(s["history"]))
    return e


def resolve_season(s, arm):
    n = s["season"]
    ids = [3] if n == 7 else [0, 1, 2]
    views = {i: view(s, i, arm) for i in ids}
    for t in range(3):
        order = ids[(n - 1 + t) % 3 :] + ids[: (n - 1 + t) % 3]
        for i in order:
            cmd = s["pending"][str(i)][t]
            try:
                e = act(s, i, cmd, arm, *views[i], t + 1)
            except (ValueError, StopIteration, IndexError):
                e = dict(actor=i, season=n, slot=t + 1, action=cmd, ok=False)
            s["history"].append(e)
    s["scores"].append([len(c["things"]) - 2 for c in s["sites"]])
    s["pending"] = {}
    s["season"] += 1
    if n < 7:
        reset(s)


def main():
    tag, player, *args = sys.argv[1:]
    arm = ARMS[tag]
    i = int(player)
    path = output_dir(ROOT) / (tag + ".json")
    target = None
    for _ in range(900):
        with path.open("a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            s = json.loads(f.read() or "null") or start()
            if target is None and args:
                args = [world.place_name(x).lower() for x in args]
                if s["season"] == 0:
                    assert (
                        i < 3
                        and player not in s["rank"]
                        and len(set(args)) == len(args) == 3
                        and set(args) <= POOL
                    )
                    s["rank"][player] = args
                    target = 1
                    if len(s["rank"]) == 3:
                        settle(s)
                else:
                    assert (
                        len(args) == 3
                        and player not in s["pending"]
                        and (i < 3 and s["season"] <= 6 or i == 3 and s["season"] == 7)
                    )
                    target = s["season"] + 1
                    s["pending"][player] = args
                    if len(s["pending"]) == (1 if i == 3 else 3):
                        resolve_season(s, arm)
                f.seek(0)
                f.truncate()
                json.dump(s, f, indent=1)
            if target is None or s["season"] >= target:
                print([(e["action"], e["ok"]) for e in s["history"] if e["actor"] == i][-3:])
                if 0 < s["season"] <= (6 if i < 3 else 7):
                    print(json.dumps(view(s, i, arm)[0]))
                else:
                    print("finished or waiting for names")
                return
        time.sleep(0.15)
    print("Pending. Read again with no arguments.")


if __name__ == "__main__":
    main()
