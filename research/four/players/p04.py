TITLE = "willowbrook"
BACKUPS = ["mistvale", "silverglen", "fernhaven", "mossbank"]

def choose(v, mem, rng):
    h, p, s = v["home"], v["places"], v["stock"]
    others = sorted(x for x in p if x != h)
    rng.shuffle(others)
    moves = []
    seen = mem.setdefault("tried", [])
    for x in [v["lead"], v["nearby"]] + [p[y]["sign"] for y in others]:
        if x and x not in p and x not in seen:
            moves.append("find " + x)
            seen.append(x)
            break
    if not moves and len(p) < 5:
        guesses = [(v["clue"] or "") + t for t in "wood brook hill vale bank grove haven glen".split()]
        guesses = [x for x in guesses if x not in p and x not in seen]
        if v["clue"] and guesses:
            x = rng.choice(guesses)
            moves.append("find " + x)
            seen.append(x)
        elif v["can_hint"]:
            moves.append("hint")
    words = {}
    for x in [h] + others:
        for w, m in sorted(p[x]["words"].items()):
            words.setdefault(m, w)
    mats = sorted(s, key=lambda m: (-s[m], m))
    for m in mats:
        if m not in words and len(moves) < 3:
            moves.append("teach weave" + m + " " + m)
            words[m] = "weave" + m + "@" + h
        if m in words:
            moves.append("use " + h + " " + words[m])
    targets = [x for x in others if mats[0] not in p[x]["stock"]]
    if targets:
        moves.append("use " + targets[0] + " " + words[mats[0]])
    moves.extend("bring " + x for x in others if p[x]["offer"] == p[h]["need"])
    moves.extend("send " + x for x in others if p[x]["need"] == p[h]["offer"])
    if others and v["can_sign"] and not p[h]["sign"]:
        moves.append("sign " + others[0])
    if others and not targets:
        moves.append("use " + others[0] + " " + words[mats[0]])
    return (moves + ["wait"] * 4)[:4]
