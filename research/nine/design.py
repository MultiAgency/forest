"""Two teaching windows, a new witness and the first resident returning."""
WINDOWS = ((0, "Vale", 6), (1, "Brook", 6), (2, "Dale", 5), (0, "Grove", 4))
SCHEDULE = [(actor, home, remaining) for actor, home, length in WINDOWS
            for remaining in range(length, 0, -1)]
ARRIVALS = {6 + n: home for n, (_, home, _) in enumerate(SCHEDULE)
            if not n or home != SCHEDULE[n - 1][1]}
TAGS = ("C1", "I1", "C2", "I2", "C3")
TEACH_UNTIL = sum(w[2] for w in WINDOWS[:2])
