"""Six homes. Two seasons per sealed decision. Replay from submissions."""

import json, sys, random, fcntl
from pathlib import Path

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R.parents[2]))
import world
from actions import resolve
from research.common.runner import output_dir

TAGS = {
    "alder": (0, "B"),
    "spruce": (0, "D"),
    "birch": (1, "D"),
    "cedar": (1, "B"),
    "hazel": (2, "B"),
    "aspen": (2, "D"),
}
MAT = {"timber": ["bench", "lantern"], "cloth": ["tent", "rug"], "seed": ["flowers", "sign"]}
IDS = list(range(6))


def setup(block):
    rng = random.Random(5080 + block)
    ballots = [
        v
        for p in sorted((R.parent / "seasons").glob("*.json"))
        for v in json.loads(p.read_text())["rank"].values()
    ]
    rng.shuffle(ballots)
    homes = []
    chosen = []
    for row in ballots:
        options = [w for w in row if w not in homes]
        if options:
            homes.append(options[0])
            chosen.append(row)
        if len(homes) == 6:
            break
    assert len(homes) == 6
    bundles = [{x: 2, y: 1} for x in MAT for y in MAT if x != y]
    stock = [rng.sample(bundles, 6) for _ in IDS]
    orders = [[rng.sample(IDS, 6) for _ in range(3)] for _ in IDS]
    return dict(homes=homes, ranks=chosen, stock=stock, orders=orders, replace=rng.sample(IDS, 2))


def owner(z, i, w):
    return i + 6 if i in z["replace"][:w] else i


def start(z):
    return dict(
        books=[[] for _ in IDS], known=[[i % 6] for i in range(12)], words={}, log=[], scores=[], wave=0
    )


def view(z, s, i, arm):
    w = s["wave"]
    a = owner(z, i, w)
    names = z["homes"]
    known = s["known"][a]
    obs = dict(
        wave=w + 1,
        home=names[i],
        suffix=str(i),
        supplies=[z["stock"][n][i] for n in (2 * w, 2 * w + 1)],
        places={},
        words={},
    )
    hints = {}
    for j in known:
        entries = []
        for k in s["books"][j]:
            e = s["log"][k]
            by = names[e["id"]]
            line = f"{e['season']} {e['move']} by {by}"
            hints[by] = "record"
            if "origin" in e:
                src = names[e["origin"] % 6]
                hints[src] = "record"
                line += " from " + src
            entries.append(line)
        obs["places"][names[j]] = entries
    for key, v in s["words"].items():
        if set(v["sites"]).intersection(known):
            obs["words"][key] = v["mat"]
    if w >= 1 and i == 0:
        obs["inscription"] = names[3]
        hints.setdefault(names[3], "inscription")
    if arm == "D" and len(known) < 6:

        def dist(j):
            return abs(i // 2 - j // 2) + abs(i % 2 - j % 2), j

        h = names[min(set(IDS) - set(known), key=dist)]
        obs["nearby"] = h
        hints.setdefault(h, "nearby")
    return obs, hints


def play(z, s, arm, moves):
    w = s["wave"]
    names = z["homes"]
    views = [view(z, s, i, arm) for i in IDS]
    for n in (w * 2, w * 2 + 1):
        stock = [x.copy() for x in z["stock"][n]]
        sites = [
            dict(world.unsettled(j), title=h, things=["fire pit", "log pile"], fed=0)
            for j, h in enumerate(names)
        ]
        for slot, order in enumerate(z["orders"][n]):
            for i in order:
                a = owner(z, i, w)
                known = s["known"][a]
                cmd = moves[str(i)][3 * (n % 2) + slot]
                e = dict(id=i, actor=a, season=n + 1, slot=slot + 1, move=cmd, ok=False)
                s["log"].append(e)
                obs, hints = views[i]
                try:
                    op, *args = cmd.split()
                    if op == "find":
                        (h,) = args
                        e["route"] = hints.get(h, "blind")
                        if h not in names:
                            continue
                        j = names.index(h)
                        if j in known:
                            e["route"] = "known"
                            continue
                        known.append(j)
                        e.update(ok=True, target=j)
                        continue
                    if op == "teach":
                        word, mat = args
                        token = word + str(i)
                        if not word.isalpha() or mat not in MAT or token in s["words"]:
                            continue
                        s["words"][token] = dict(mat=mat, creator=a, sites=[i])
                        j = i
                        e.update(mat=mat, token=token)
                    elif op in ("use", "build"):
                        place, what = args
                        j = i if place == "home" else names.index(place)
                        if j not in known:
                            continue
                        if op == "use":
                            v = s["words"].get(what)
                            if not v or (what not in obs["words"] and v["creator"] != a):
                                continue
                            mat = v["mat"]
                            items = MAT[mat]
                            e.update(token=what, origin=v["creator"])
                        else:
                            mat = next(k for k, p in MAT.items() if what in p)
                            items = [what]
                        if not stock[i].get(mat):
                            continue
                        after = resolve(
                            sites[j], [dict(tool="build", thing=item) for item in items], slot * 60
                        )
                        added = world.Change(sites[j], after).added
                        if not added:
                            continue
                        sites[j] = after
                        stock[i][mat] -= 1
                        if op == "use" and j not in v["sites"]:
                            v["sites"].append(j)
                        e.update(mat=mat, added=added)
                    else:
                        continue
                    e.update(ok=True, target=j)
                    s["books"][j].append(len(s["log"]) - 1)
                except (ValueError, StopIteration):
                    continue
        s["scores"].append([len(c["things"]) - 2 for c in sites])
    s["wave"] += 1


def main():
    tag, seat, wave, *actions = sys.argv[1:]
    i = int(seat)
    w = int(wave) - 1
    b, arm = TAGS[tag]
    path = output_dir(R) / (tag + ".json")
    with path.open("a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        d = json.loads(f.read() or "null") or dict(setup=setup(b), choices=[{}, {}, {}])
        z = d["setup"]
        s = start(z)
        for k in range(w):
            assert len(d["choices"][k]) == 6, "prior wave pending"
            play(z, s, arm, d["choices"][k])
        assert i in IDS and w in range(3)
        if not actions:
            print(json.dumps(view(z, s, i, arm)[0]))
            print(
                "Previous outcomes:",
                [(e["move"], e["ok"]) for e in s["log"] if e["actor"] == owner(z, i, w)][-6:],
            )
        else:
            assert len(actions) == 6 and seat not in d["choices"][w]
            d["choices"][w][seat] = [world.place_name(c).lower() for c in actions]
            if len(d["choices"][w]) == 6:
                play(z, s, arm, d["choices"][w])
                d["result"] = s
            f.seek(0)
            f.truncate()
            json.dump(d, f, indent=1)
            print("sealed")


if __name__ == "__main__":
    main()
