"""Matched single-season decisions by independent submitted strategies."""

from pathlib import Path
import sys, random, json, csv, itertools, collections, statistics, importlib, copy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
import world
from actions import resolve
from research.common.runner import output_dir

POL = [importlib.import_module(f"players.p{i:02}") for i in range(1, 16)]
IDS = list(range(12))
MATS = {"timber": ["bench", "lantern"], "cloth": ["tent", "rug"], "seed": ["flowers", "sign"]}
PREFIX = "moss fern oak pine willow ash mist silver".split()
POOL = [p + s for p in PREFIX for s in "wood brook hill vale bank grove haven glen".split()]


def setup(seed, topology):
    rng = random.Random(seed)
    roster = rng.sample(range(15), 15)
    names = []
    for idx in roster[:12]:
        pol = POL[idx]
        order = [pol.TITLE] + pol.BACKUPS + rng.sample(POOL, len(POOL))
        names.append(next(x for x in order if x in POOL and x not in names))
    # Reciprocal pairs get the same first opportunity in every arm.
    pairs = rng.sample(IDS, 12)
    lead = {j: pairs[i ^ 1 if topology == "pairs" else (i + 1) % 12] for i, j in enumerate(pairs)}
    terrain = rng.sample(world.ORDER * 2, 12)
    bundles = [{a: 2, b: 1} for a, b in itertools.permutations(MATS, 2)] * 2
    return dict(
        topology=topology,
        roster=roster,
        names=names,
        lead=lead,
        terrain=terrain,
        replacements=dict(zip((4, 6, 8), rng.sample(IDS, 3))),
        stock=[rng.sample(bundles, 12) for _ in range(10)],
        order=[[rng.sample(IDS, 12) for _ in range(4)] for _ in range(10)],
    )


def run(seed, arm, z):
    names = z["names"]
    agents = z["roster"][:12]
    books = [
        dict(words={}, records=[], sign=None, offer=world.ECOLOGY[t][0], need=world.ECOLOGY[t][1])
        for t in z["terrain"]
    ]

    def blank(i):
        return dict(mem={}, known=[i], last=[], clue=None, leads={names[z["lead"][i]]: "lead"})

    states = [blank(i) for i in IDS]
    routes = collections.defaultdict(set)
    meetings = set()
    contributions = set()
    tokens = {}
    transfers = set()
    inherited = set()
    forms = set()
    lexical = [set() for _ in IDS]
    count = collections.Counter()
    logs = []
    first = 41

    def record(j, i):
        if i != j and names[i] not in books[j]["records"]:
            books[j]["records"].append(names[i])

    for n in range(10):
        if n in z["replacements"]:
            i = z["replacements"][n]
            agents[i] = z["roster"][12 + list(z["replacements"]).index(n)]
            states[i] = blank(i)
        stock = copy.deepcopy(z["stock"][n])
        plans = []
        sites = [dict(world.unsettled(i), things=[], terrain=z["terrain"][i]) for i in IDS]
        for i in IDS:
            books[i]["stock"] = stock[i]
        for i, a in enumerate(agents):
            state = states[i]
            known = state["known"]
            leads = state["leads"]
            for j in known:
                for h in books[j]["records"]:
                    leads.setdefault(h, "record")
                if books[j]["sign"]:
                    leads.setdefault(books[j]["sign"], "sign")
            nearby = None
            if arm == "D" and len(known) < 12:
                nearest = min(
                    (j for j in IDS if j not in known),
                    key=lambda j: (abs(i // 2 - j // 2) + abs(i % 2 - j % 2), j),
                )
                nearby = names[nearest]
                leads.setdefault(nearby, "nearby")
            v = dict(
                home=names[i],
                season=n + 1,
                stock=stock[i],
                places={names[j]: books[j] for j in known},
                lead=names[z["lead"][i]],
                nearby=nearby,
                clue=state["clue"],
                can_hint=arm == "E",
                can_sign=arm == "F",
                last=state["last"],
            )
            state["visible"] = {t for j in known for t in books[j]["words"]}
            moves = POL[a].choose(
                copy.deepcopy(v), state["mem"], random.Random(100000 * seed + 100 * n + i)
            )
            assert len(moves) == 4, (a, moves)
            plans.append(moves)
            state["last"] = []
        for slot, order in enumerate(z["order"][n]):
            for i in order:
                a = agents[i]
                st = states[i]
                known = st["known"]
                cmd = plans[i][slot].strip().lower()
                e = dict(season=n + 1, slot=slot + 1, actor=a, seat=i, move=cmd, ok=False)
                logs.append(e)
                try:
                    op, *args = cmd.split()
                    if op == "find":
                        (h,) = args
                        route = st["leads"].get(
                            h, "partial" if st["clue"] and h.startswith(st["clue"]) else "blind"
                        )
                        if h in names and names.index(h) in known:
                            continue
                        count[route + "_tries"] += 1
                        e["route"] = route
                        if h not in names:
                            continue
                        j = names.index(h)
                        known.append(j)
                        meetings.add((i, j))
                        first = min(first, n * 4 + slot + 1)
                        count[route] += 1
                    elif op == "hint" and arm == "E":
                        unknown = [h for j, h in enumerate(names) if j not in known]
                        if not unknown:
                            continue
                        answer = random.Random(100000 * seed + 100 * n + i).choice(unknown)
                        st["clue"] = next(p for p in PREFIX if answer.startswith(p))
                        e["clue"] = st["clue"]
                        count["hints"] += 1
                        j = i
                    elif op == "sign" and arm == "F":
                        j = names.index(args[0])
                        if i == j or j not in known or books[i]["sign"] == names[j]:
                            continue
                        books[i]["sign"] = names[j]
                        count["posted"] += 1
                    elif op == "teach":
                        word, m = args
                        token = word + "@" + names[i]
                        if not word.isalpha() or m not in MATS or token in tokens:
                            continue
                        tokens[token] = (i, a, m)
                        books[i]["words"][token] = m
                        st["visible"].add(token)
                        j = i
                    elif op in ("send", "bring"):
                        other = names.index(args[0])
                        if other == i or other not in known:
                            continue
                        donor, j = (i, other) if op == "send" else (other, i)
                        if books[donor]["offer"] != books[j]["need"] or sites[j].get("delivery"):
                            continue
                        # Score the delivery separately from the furnishing task.
                        step = dict(
                            tool="supply",
                            thing=books[j]["need"],
                            source=names[donor],
                            until=(n + 1) * world.SEASON,
                        )
                        after = resolve(sites[j], [step], n * world.SEASON)
                        sites[j]["delivery"] = after["delivery"]
                        e["donor"] = donor
                        routes[donor, j].add(n)
                        record(j, donor)
                        count["deliveries"] += 1
                        if op == "send":
                            contributions.add((a, agents[j]))
                    elif op in ("use", "build"):
                        dest, what = args
                        j = i if dest in ("home", names[i]) else names.index(dest)
                        if j not in known:
                            continue
                        if op == "use":
                            if what not in st["visible"]:
                                continue
                            src, writer, m = tokens[what]
                            items = MATS[m]
                        else:
                            m = next(k for k, p in MATS.items() if what in p)
                            items = [what]
                        if not stock[i].get(m):
                            continue
                        after = resolve(
                            sites[j], [dict(tool="build", thing=x) for x in items], n * world.SEASON
                        )
                        added = world.Change(sites[j], after).added
                        if not added:
                            continue
                        e["added"] = added
                        sites[j] = after
                        stock[i][m] -= 1
                        if j != i:
                            contributions.add((a, agents[j]))
                            count["visitor_items"] += len(added)
                        record(j, i)
                        if op == "use":
                            books[j]["words"][what] = m
                            record(j, src)
                            word = what.split("@")[0]
                            forms.add(word)
                            lexical[i].add((m, word))
                            if src != i:
                                transfers.add((a, what))
                            elif writer != a:
                                inherited.add((a, what))
                    else:
                        continue
                    e.update(ok=True, target=j)
                except (ValueError, IndexError, StopIteration):
                    continue
                finally:
                    st["last"].append((cmd, e["ok"]))
        count["items"] += sum(len(c["things"]) for c in sites)
        count["full"] += sum(len(c["things"]) == 6 for c in sites)
    assert len(logs) == 480
    same = [
        x == y
        for i, j in itertools.combinations(IDS, 2)
        for m, x in lexical[i]
        for k, y in lexical[j]
        if k == m
    ]
    return (
        dict(
            topology=z["topology"],
            seed=seed,
            arm=arm,
            first=first,
            isolated=12 - len({x for p in meetings for x in p}),
            links=len(meetings),
            repeated_routes=sum(len(v) >= 2 for v in routes.values()),
            reciprocal=sum((y, x) in contributions for x, y in contributions) // 2,
            forms=len(forms),
            agreement=round(100 * statistics.mean(same), 2) if same else None,
            transfers=len(transfers),
            inherited=len(inherited),
            **{
                k: count[k]
                for k in "blind_tries blind lead record nearby hints partial_tries partial posted sign deliveries items visitor_items full".split()
            },
        ),
        logs,
    )


if __name__ == "__main__":
    output = output_dir(ROOT)
    rows = []
    for topology in ("pairs", "ring"):
        for seed in range(40):
            z = setup(seed, topology)
            for arm in "BDEF":
                row, events = run(seed, arm, z)
                rows.append(row)
                assert 0 <= row["items"] <= 720 and row["deliveries"] <= 120
                if seed == 0 and topology == "ring":
                    (output / f"{arm}.json").write_text(json.dumps(dict(setup=z, events=events), indent=1))
    with (output / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for t in ("pairs", "ring"):
        for arm in "BDEF":
            print(
                t,
                arm,
                {
                    k: round(
                        statistics.mean(r[k] for r in rows if r["arm"] == arm and r["topology"] == t), 2
                    )
                    for k in rows[0]
                    if k not in ("topology", "seed", "arm")
                },
            )
