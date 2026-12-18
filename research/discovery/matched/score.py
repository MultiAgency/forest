"""Recompute all states and metrics from sealed submissions."""

import sys
from run import output_dir, R, TAGS, IDS, setup, start, play, view, owner, MAT
import json, csv, itertools, collections, statistics


def score(tag):
    block, arm = TAGS[tag]
    d = json.loads((source / (tag + ".json")).read_text())
    z = d["setup"]
    assert z == setup(block)
    s = start(z)
    counts = collections.Counter()
    first = 19
    contact = set()
    transfers = set()
    helped = set()
    leads = set()
    used = set()
    coin = set()
    inherited = set()
    by_home = [set() for _ in IDS]
    per_wave = []
    for w, moves in enumerate(d["choices"]):
        assert set(moves) == set(map(str, IDS)) and all(len(v) == 6 for v in moves.values())
        views = [view(z, s, i, arm)[0] for i in IDS]
        for i in IDS:
            _, hints = view(z, s, i, arm)
            for h, route in hints.items():
                if route == "record" and h not in views[i]["places"]:
                    leads.add((owner(z, i, w), h))
        used_now = set()
        play(z, s, arm, moves)
        for n in (2 * w, 2 * w + 1):
            stock = [x.copy() for x in z["stock"][n]]
            added = [0] * 6
            for e in s["log"][18 * n : 18 * n + 18]:
                i = e["id"]
                a = e["actor"]
                j = e.get("target")
                assert a == owner(z, i, w)
                op, *args = e["move"].split()
                if op == "find":
                    route = e["route"]
                    counts[route + "_attempts"] += 1
                    if e["ok"]:
                        counts[route] += 1
                        first = min(first, n * 3 + e["slot"])
                        contact.add((i, j))
                if op in ("use", "build") and args[0] not in ("home", z["homes"][i]):
                    counts["attempted"] += 1
                    counts["worked"] += int(e["ok"])
                    counts["absent_name"] += int(args[0] not in z["homes"])
                if not e["ok"]:
                    continue
                if op == "teach":
                    if args[0] not in [word[:-1] for word in views[i]["words"]]:
                        coin.add((a, e["mat"], args[0]))
                    continue
                if "added" not in e:
                    continue
                m = e["mat"]
                k = len(e["added"])
                added[j] += k
                stock[i][m] -= 1
                assert stock[i][m] >= 0 and set(e["added"]) <= set(MAT[m])
                if i != j:
                    counts["visitor_items"] += k
                    if m not in stock[j]:
                        counts["missing_material_items"] += k
                    peer = owner(z, j, w)
                    if (peer, a) in helped and (a, peer) not in helped:
                        counts["returns"] += 1
                    helped.add((a, peer))
                if op == "use":
                    tok = e["token"]
                    used.add((a, m, tok[:-1]))
                    used_now.add((a, m, tok[:-1]))
                    by_home[i].add((m, tok[:-1]))
                    if i != e["origin"] % 6:
                        transfers.add((a, tok))
                    if a >= 6 and e["origin"] == i:
                        inherited.add((a, tok))
            assert added == s["scores"][n] and max(added) <= 6
        per_wave.append(used_now)
    # Audit records after each season, including those the sealed schedule never exposed.
    delayed = set()
    seen = [[i % 6] for i in range(12)]
    refs = [set() for i in IDS]
    for n in IDS:
        for e in s["log"][18 * n : 18 * n + 18]:
            if not e["ok"]:
                continue
            if "route" in e:
                seen[e["actor"]].append(e["target"])
            else:
                refs[e["target"]].add(e["id"])
                if "origin" in e:
                    refs[e["target"]].add(e["origin"] % 6)
        for i in IDS:
            a = owner(z, i, n // 2)
            for h in set().union(*(refs[j] for j in seen[a])) - set(seen[a]):
                delayed.add((a, z["homes"][h]))
    assert s == d["result"] and len(s["log"]) == 108

    def agreement(values):
        pairs = [
            x == y for (a, m, x), (b, l, y) in itertools.combinations(values, 2) if a != b and m == l
        ]
        return f"{sum(pairs)}/{len(pairs)}"

    def jac(near):
        pairs = [
            len(by_home[i] & by_home[j]) / len(by_home[i] | by_home[j])
            for i, j in itertools.combinations(IDS, 2)
            if (abs(i // 2 - j // 2) + abs(i % 2 - j % 2) == 1) == near and by_home[i] | by_home[j]
        ]
        return round(statistics.mean(pairs), 3)

    points = list(map(sum, s["scores"]))
    return dict(
        block=block + 1,
        arm=arm,
        tag=tag,
        total=sum(points),
        seasons=" ".join(map(str, points)),
        full=sum(v == 6 for row in s["scores"] for v in row),
        blind_hits=counts["blind"],
        blind_attempts=counts["blind_attempts"],
        leads=len(leads),
        unshown=len(delayed - leads),
        record=counts["record"],
        nearby=counts["nearby"],
        inscription=counts["inscription"],
        first=first,
        isolated=6 - len({x for p in contact for x in p}),
        undiscovered=6 - len({j for _, j in contact}),
        transfers=len(transfers),
        forms=len({w for _, _, w in used}),
        returned=counts["returns"],
        help=counts["visitor_items"],
        needed=counts["missing_material_items"],
        attempted=counts["attempted"],
        worked=counts["worked"],
        absent_name=counts["absent_name"],
        inherited=len(inherited),
        successors=len({a for a, _ in inherited}),
        coining=agreement(coin),
        early=agreement(per_wave[0]),
        late=agreement(per_wave[-1]),
        near=jac(True),
        far=jac(False),
    )


if __name__ == "__main__":
    output = output_dir(R)
    source = output if "--local" in sys.argv else R
    rows = sorted([score(tag) for tag in TAGS], key=lambda x: (x["block"], x["arm"]))
    with (output / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for arm in "BD":
        sub = [r for r in rows if r["arm"] == arm]
        print(arm, {k: sum(r[k] for r in sub) for k in sub[0] if isinstance(sub[0][k], int)})
