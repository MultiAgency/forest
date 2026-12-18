TITLE = "mistgrove"
BACKUPS = ["ashbrook", "willowglen", "silverbank", "fernhaven"]

def choose(v, mem, rng):
    h, p, s = v["home"], v["places"], v["stock"]
    others = sorted(x for x in p if x != h)
    rng.shuffle(others)
    moves, words = [], {}
    for x in others + [h]:
        for token, material in p[x]["words"].items():
            words[material] = token
    leads = [v["lead"], v["nearby"]] + [p[x]["sign"] for x in others]
    lead = next((x for x in leads if x and x not in p), None)
    incoming = [x for x in others if p[x]["offer"] == p[h]["need"]]
    outgoing = [x for x in others if p[x]["need"] == p[h]["offer"]]
    if incoming:
        moves.append("bring " + incoming[0])
    elif outgoing:
        moves.append("send " + outgoing[0])
    if lead and (len(p) < 4 or not incoming):
        moves.append("find " + lead)
    for m in sorted(s, key=lambda m: (m not in words, -s[m])):
        if m not in words:
            w = {"seed":"bloom", "timber":"carve", "cloth":"weave"}[m]
            moves.append("teach " + w + " " + m)
            words[m] = w + "@" + h
        moves.append("use " + h + " " + words[m])
    m = max(s, key=s.get)
    targets = [x for x in others if m not in p[x]["stock"]]
    if targets:
        moves.append("use " + targets[0] + " " + words[m])
    if lead:
        moves.append("find " + lead)
    elif v["can_sign"] and others and not p[h]["sign"]:
        moves.append("sign " + others[0])
    if v["can_hint"]:
        moves.append("hint")
    return (moves + ["wait"] * 4)[:4]
