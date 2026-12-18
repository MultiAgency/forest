TITLE = "mistbrook"
BACKUPS = ["mossglen", "fernhaven", "willowbank", "silvervale"]

def choose(v, mem, rng):
    h, p = v["home"], v["places"]
    others = [n for n in p if n != h]
    rng.shuffle(others)
    moves = []
    leads = [v["lead"], v["nearby"]] + [p[n]["sign"] for n in others]
    target = next((n for n in leads if n and n not in p), None)
    if target:
        moves.append("find " + target)
    elif len(p) < 12 and v["season"] < 10:
        if v["clue"]:
            names = [v["clue"] + s for s in "wood brook hill vale bank grove haven glen".split()]
            tries = mem.setdefault("tries", [])
            options = [n for n in names if n not in p and n not in tries]
            if options:
                name = rng.choice(options)
                tries.append(name)
                moves.append("find " + name)
        elif v["can_hint"]:
            moves.append("hint")
    for n in others:
        if p[n]["offer"] == p[h]["need"]:
            moves.append("bring " + n)
            break
    else:
        for n in others:
            if p[n]["need"] == p[h]["offer"]:
                moves.append("send " + n)
                break
    words = {m:t for n in others+[h] for t,m in p[n]["words"].items()}
    stock = sorted(v["stock"], key=lambda m: (m not in words,-v["stock"][m]))
    for m in stock:
        if m not in words:
            word = {"timber":"arch","seed":"bloom","cloth":"weave"}[m]
            moves.append("teach " + word + " " + m)
            words[m] = word + "@" + h
        moves.append("use " + h + " " + words[m])
    if v["can_sign"] and others and not p[h]["sign"]:
        moves.append("sign " + others[0])
    for m in stock:
        if v["stock"][m] > 1:
            moves.extend("use " + n + " " + words[m] for n in others if m not in p[n]["stock"])
    return (moves + ["wait"] * 4)[:4]
