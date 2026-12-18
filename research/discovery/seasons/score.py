"""Replay each submission and write descriptive forest-level outcomes."""

import sys
from play import output_dir, ARMS, ROOT, POOL, PAIRS, start, settle, resolve_season, view
import json, csv, itertools, collections


def match(pairs):
    eligible = [
        a == b
        for words in pairs.values()
        for (i, a), (j, b) in itertools.combinations(words, 2)
        if i != j
    ]
    return f"{sum(eligible)}/{len(eligible)}"


def score(tag, arm):
    raw = json.loads((source / (tag + ".json")).read_text())
    assert raw["season"] == 8 and len(raw["history"]) == 57
    s = start()
    s["rank"] = raw["rank"]
    assert all(len(set(v)) == 3 and set(v) <= POOL for v in s["rank"].values())
    settle(s)
    assert len(set(s["homes"])) == 3
    contact = []
    gifts = set()
    returned = set()
    vocab = set()
    transfers = set()
    cross = set()
    learned = collections.defaultdict(set)
    coin = collections.defaultdict(set)
    inherited = set()
    remote = set()
    routes = collections.Counter()
    aid = essential = cycles = 0
    histories = [collections.defaultdict(set) for _ in range(2)]
    for n in range(1, 8):
        stocks = [dict(v) for v in s["stock"]]
        ids = [0, 1, 2] if n < 7 else [3]
        views = {i: view(s, i, arm)[0] for i in ids}
        for i in ids:
            moves = sorted(
                (e for e in raw["history"] if e["actor"] == i and e["season"] == n),
                key=lambda e: e["slot"],
            )
            assert len(moves) == 3
            s["pending"][str(i)] = [e["action"] for e in moves]
        resolve_season(s, arm)
        added = [0] * 3
        season_gifts = set()
        for e in s["history"][-3 * len(ids) :]:
            i = e["actor"]
            j = e.get("target")
            op, *args = e["action"].split()
            if op == "find" and n <= 6:
                route = e["route"]
                routes[route + "_attempts"] += 1
                if e["ok"]:
                    routes[route] += 1
                    contact.append(((n - 1) * 3 + e["slot"], i, j))
            if not e["ok"]:
                continue
            if op == "teach" and n <= 6:
                w, m = args
                if w not in [k[:-1] for k in views[i]["words"]]:
                    coin[m].add((i, w))
            if "added" not in e:
                continue
            k = len(e["added"])
            added[j] += k
            m = e["material"]
            assert set(e["added"]) <= set(PAIRS[m])
            stocks[i][m] -= 1
            assert stocks[i][m] >= 0
            if n == 7:
                if op == "use" and e["origin"] != 3:
                    inherited.add(e["token"])
                    if e["origin"] != 0:
                        remote.add(e["token"])
                continue
            if i != j:
                aid += k
                if m not in stocks[j]:
                    essential += k
                if (j, i) in gifts:
                    returned.add(tuple(sorted((i, j))))
                gifts.add((i, j))
                season_gifts.add((i, j))
            if op == "use":
                token = e["token"]
                vocab.add(token[:-1])
                learned[m].add((i, token[:-1]))
                histories[(n - 1) // 3][m].add((i, token[:-1]))
                if e["origin"] != i:
                    transfers.add((i, token))
                    if j != e["origin"]:
                        cross.add((i, token))
        if all((k, (k + 1) % 3) in season_gifts for k in range(3)):
            cycles += 1
        assert added == s["scores"][-1] and max(added) <= 6
    assert s == raw
    choices = [s["rank"][str(i)][0] for i in range(3)]
    points = [sum(row) for row in s["scores"][:6]]
    return dict(
        arm=arm,
        homes=" ".join(s["homes"]),
        name_matches=sum(a == b for a, b in itertools.combinations(choices, 2)),
        blind_hits=routes["blind"],
        blind_attempts=routes["blind_attempts"],
        inscription=routes["inscription"],
        provenance=routes["provenance"],
        nearby=routes["nearby"],
        first=min((r for r, i, j in contact), default="none"),
        isolated=3 - len({x for _, i, j in contact for x in (i, j)}),
        undiscovered=3 - len({j for _, i, j in contact}),
        no_visits=3 - len({j for _, j in gifts}),
        directed_contacts=len(contact),
        transmissions=len(transfers),
        away_from_source=len(cross),
        forms=len(vocab),
        coining=match(coin),
        agreement=match(learned),
        first_half_agreement=match(histories[0]),
        second_half_agreement=match(histories[1]),
        cycle_seasons=cycles,
        reciprocal=len(returned),
        visitor_items=aid,
        missing_material_items=essential,
        inherited=len(inherited),
        remote_inherited=len(remote),
        recovered=s["scores"][6][0],
        seasons=" ".join(map(str, points)),
        total=sum(points),
        complete=sum(k == 6 for row in s["scores"][:6] for k in row),
        early=sum(points[:3]),
        late=sum(points[3:]),
    )


if __name__ == "__main__":
    output = output_dir(ROOT)
    source = output if "--local" in sys.argv else ROOT
    rows = [score(t, a) for t, a in ARMS.items()]
    with (output / "results.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(*r.values())
