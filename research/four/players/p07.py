TITLE = "willowbrook"
BACKUPS = ["mistvale", "fernglen", "ashgrove", "silverbank"]

def choose(v, mem, rng):
    home, places = v["home"], v["places"]
    here = places[home]
    actions = []
    words = {}
    for p in places.values():
        for token, mat in p["words"].items():
            words.setdefault(mat, token)
    others = sorted(n for n in places if n != home)
    rng.shuffle(others)
    supply = [n for n in others if places[n]["offer"] == here["need"]]
    demand = [n for n in others if places[n]["need"] == here["offer"]]
    leads = [v["nearby"], v["lead"]] + [places[n]["sign"] for n in others]
    new = next((n for n in leads if n and n not in places), None)
    if new and (not supply or len(others) < 4):
        actions.append("find " + new)
    mats = sorted(v["stock"], key=lambda m: (m not in words, -v["stock"][m]))
    if not words:
        mats.reverse()
    for m in mats:
        if m not in words:
            if len(actions) >= 3:
                continue
            actions.append("teach " + m + " " + m)
            words[m] = m + "@" + home
        actions.append("use " + home + " " + words[m])
    if supply:
        actions.append("bring " + supply[0])
    elif demand:
        actions.append("send " + demand[0])
    for m in mats:
        if v["stock"][m] == 2 and m in words and others:
            dest = min(others, key=lambda n: places[n]["stock"].get(m, 0))
            actions.append("use " + dest + " " + words[m])
    if new and "find " + new not in actions:
        actions.append("find " + new)
    if v["can_sign"] and others and not here["sign"]:
        actions.append("sign " + others[0])
    if v["can_hint"]:
        actions.append("hint")
    return (actions + ["wait"] * 4)[:4]
