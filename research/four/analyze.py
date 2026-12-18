"""Replay every matched population and check the published summary before analysis."""
import csv
import sys
from collections import defaultdict
from itertools import combinations
from statistics import mean
from run import ROOT, output_dir, IDS, setup, run


def network(events):
    peers = {i: {i} for i in IDS}
    forms = defaultdict(set)
    for e in events:
        if not e["ok"]:
            continue
        move = e["move"].split()
        if move[0] == "find":
            i, j = e["seat"], e["target"]
            union = peers[i] | peers[j]
            for k in union:
                peers[k] = union
        if move[0] == "use":
            for item in e["added"]:
                forms[e["season"], e["seat"], item].add(move[2].split("@")[0])

    def agreement(seasons):
        # Compare only contemporaneous uses that produced the same item.
        same = [x == y for s in seasons for i, j in combinations(IDS, 2)
                for (n, seat, item), words in forms.items() if n == s and seat == i
                for x in words for y in forms.get((s, j, item), ())]
        return 100 * mean(same) if same else None

    return max(map(len, peers.values())), agreement(range(1, 4)), agreement(range(8, 11))


if __name__ == "__main__":
    source = output_dir(ROOT) if "--local" in sys.argv else ROOT
    with (source / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 320
    for topology in ("pairs", "ring"):
        metrics = defaultdict(list)
        for seed in range(40):
            start = setup(seed, topology)
            for arm in "BDEF":
                row, events = run(seed, arm, start)
                assert {k: str(v) for k, v in row.items()} == rows.pop(0)
                size, early, late = network(events)
                metrics[arm].append((row["links"], row["deliveries"], size, early, late))
        for arm, samples in metrics.items():
            print(topology, arm, "mean largest component, early and late agreement",
                  [round(mean(x for x in col if x is not None), 2) for col in list(zip(*samples))[2:]],
                  "fully connected", sum(x[2] == 12 for x in samples),
                  "wins vs B in links and deliveries",
                  [sum(x[k] > b[k] for x, b in zip(samples, metrics["B"])) for k in (0, 1)])
