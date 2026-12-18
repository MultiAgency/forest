"""Validate complete paired rounds and summarize application latency and storage."""
import csv
import sys
from collections import defaultdict
from math import ceil
from statistics import mean, median


def summary(rows):
    phases = ("speak", "review", "save", "cast", "book")
    groups = defaultdict(list)
    batches = defaultdict(list)
    for row in rows:
        key = tuple(int(row[f]) for f in ("lessons", "visitors", "round"))
        batches[(*key, row["phase"])].append(row)
    rounds = max(key[2] for key in batches)
    sizes = {key[0] for key in batches}
    assert sizes in ({2, 12}, {2, 12, 36})
    for size in sorted(sizes):
        for visitors in (1, 2):
            for sample in range(1, rounds+1):
                for phase in phases:
                    batch = batches.pop((size, visitors, sample, phase))
                    assert [int(r["visitor"]) for r in batch] == list(range(1, visitors+1))
                    assert all(bool(r["batch_bytes"]) == (i == 0) for i, r in enumerate(batch))
                    groups[size, visitors, phase].extend(batch)
    assert not batches
    print("lessons visitors phase n median_ms p95_ms median_queue_ms writes_per_request bytes_per_request")
    for (size, visitors, phase), group in groups.items():
        latency = sorted(float(row["ms"]) for row in group)
        queue = [float(row["queue_ms"]) for row in group]
        writes = mean(int(row["batch_writes"] or 0) for row in group)
        saved = mean(int(row["batch_bytes"] or 0) for row in group)
        n = len(group)
        print(size, visitors, phase, n, round(median(latency), 2), latency[ceil(.95*n)-1],
              round(median(queue), 3), writes, round(saved))


if __name__ == "__main__":
    summary(csv.DictReader(sys.stdin))
