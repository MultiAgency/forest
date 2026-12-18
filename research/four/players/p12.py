TITLE = "willowbrook"
BACKUPS = ["mistvale", "mossglen", "fernhaven", "ashgrove"]

def choose(v, mem, rng):
    h, p, s = v["home"], v["places"], v["stock"]
    others = [x for x in p if x != h]
    rng.shuffle(others)
    actions = []
    for x in [v["lead"], v["nearby"]] + [p[y]["sign"] for y in others]:
        if x and x not in p:
            actions.append("find " + x)
            break
    words = {}
    for x in others + [h]:
        for token, m in p[x]["words"].items():
            words.setdefault(m, token)
    for m in sorted(s, key=s.get, reverse=True):
        if m not in words and len(actions) < 2:
            w = {"timber":"carve", "cloth":"weave", "seed":"sow"}[m]
            actions.append("teach " + w + " " + m)
            words[m] = w + "@" + h
        if m in words:
            actions.append("use " + h + " " + words[m])
    sources = [x for x in others if p[x]["offer"] == p[h]["need"]]
    targets = [x for x in others if p[x]["need"] == p[h]["offer"]]
    if sources:
        actions.append("bring " + sources[0])
    if targets:
        actions.append("send " + targets[0])
    if others and v["can_sign"] and not p[h]["sign"]:
        actions.append("sign " + others[0])
    for m in s:
        if s[m] == 2 and m in words and others:
            x = min(others, key=lambda y: p[y]["stock"].get(m, 0))
            actions.append("use " + x + " " + words[m])
    if v["can_hint"]:
        actions.append("hint")
    if v["clue"]:
        for end in rng.sample("wood brook hill vale bank grove haven glen".split(), 8):
            x = v["clue"] + end
            if x not in p:
                actions.append("find " + x)
    return (actions + ["wait"] * 4)[:4]
