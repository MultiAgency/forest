TITLE = "mistvale"
BACKUPS = ["fernglen", "mossbrook", "willowhaven", "silverwood"]

def choose(v, mem, rng):
    h, places = v["home"], v["places"]
    home = places[h]
    others = [p for p in places if p != h]
    rng.shuffle(others)
    words = {}
    for p in others + [h]:
        for token, material in places[p]["words"].items():
            words[material] = token
    moves = []
    leads = [v["lead"], v["nearby"]] + [places[p]["sign"] for p in others]
    target = next((p for p in leads if p and p not in places), None)
    if target:
        moves.append("find " + target)
    sources = [p for p in others if places[p]["offer"] == home["need"]]
    sinks = [p for p in others if places[p]["need"] == home["offer"]]
    if sources:
        moves.append("bring " + sources[0])
    elif sinks:
        moves.append("send " + sinks[0])
    stock = v["stock"]
    for m in sorted(stock, key=lambda m: (m not in words, -stock[m])):
        if m not in words and len(moves) < 3:
            word = {"timber":"beam", "cloth":"weave", "seed":"bloom"}[m]
            moves.append("teach " + word + " " + m)
            words[m] = word + "@" + h
        if m in words:
            moves.append("use " + h + " " + words[m])
        else:
            item = {"timber":"bench", "cloth":"tent", "seed":"flowers"}[m]
            moves.append("build " + h + " " + item)
    extra = max(stock, key=stock.get)
    if others and extra in words:
        dest = min(others, key=lambda p: places[p]["stock"].get(extra, 0))
        moves.append("use " + dest + " " + words[extra])
    if v["can_sign"] and others and not home["sign"]:
        moves.append("sign " + others[-1])
    if v["can_hint"] and not target:
        moves.append("hint")
    return (moves + ["wait"] * 4)[:4]
