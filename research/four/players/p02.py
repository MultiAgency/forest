TITLE = "willowglen"
BACKUPS = ["fernvale", "mossbrook", "mistwood", "silvergrove"]

def choose(v, mem, rng):
    h, p, s = v["home"], v["places"], v["stock"]
    moves, words = [], {}
    for place in p.values():
        for token, material in place["words"].items():
            words.setdefault(material, token)
    for cmd, ok in v["last"]:
        if cmd.startswith("find "):
            mem[cmd[5:]] = True
    leads = [v["lead"], v["nearby"]] + [a["sign"] for a in p.values()]
    if v["clue"]:
        tails = "wood brook hill vale bank grove haven glen".split()
        rng.shuffle(tails)
        leads += [v["clue"] + tail for tail in tails]
    target = next((n for n in leads if n and n not in p and n not in mem), None)
    others = [n for n in p if n != h]
    rng.shuffle(others)
    sources = [n for n in others if p[n]["offer"] == p[h]["need"]]
    sinks = [n for n in others if p[n]["need"] == p[h]["offer"]]
    if sources:
        moves.append("bring " + sources[0])
    elif sinks:
        moves.append("send " + sinks[0])
    double = max(s, key=s.get)
    def furnish(n, m):
        if m not in words:
            w = {"timber":"carve", "cloth":"weave", "seed":"bloom"}[m]
            moves.append("teach " + w + " " + m)
            words[m] = w + "@" + h
        moves.append("use " + n + " " + words[m])
    needy = [n for n in others if double not in p[n]["stock"]]
    if needy and double in words:
        furnish(needy[0], double)
    if target and (len(p) < 4 or not sources or not needy):
        moves.append("find " + target)
    elif v["can_sign"] and others and not p[h]["sign"]:
        moves.append("sign " + others[0])
    for m in sorted(s, key=lambda m: m not in words):
        furnish(h, m)
    if target and "find " + target not in moves:
        moves.append("find " + target)
    elif v["can_hint"]:
        moves.append("hint")
    return (moves + ["wait"] * 4)[:4]
