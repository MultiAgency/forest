TITLE = "mistgrove"
BACKUPS = ["mossbank", "silverbrook", "fernhaven", "willowglen"]

def choose(v, mem, rng):
    h, p, s = v["home"], v["places"], v["stock"]
    others = [x for x in p if x != h]
    rng.shuffle(others)
    words = {m:t for x in p for t,m in p[x]["words"].items()}
    items = {"timber":"bench", "cloth":"tent", "seed":"flowers"}
    moves = []
    leads = [v["lead"], v["nearby"]] + [p[x]["sign"] for x in others]
    target = next((x for x in leads if x and x not in p), None)
    if target and len(p) < 12:
        moves.append("find "+target)
    elif v["clue"] and len(p) < 12:
        guesses = [v["clue"]+z for z in "wood brook hill vale bank grove haven glen".split()]
        choices = [x for x in guesses if x not in p and x not in mem]
        if choices:
            x = rng.choice(choices)
            mem[x] = True
            moves.append("find "+x)
    elif v["can_hint"] and len(p) < 12 and v["season"] < 10:
        moves.append("hint")
    for m in sorted(s, key=s.get, reverse=True):
        if m not in words and len(moves) < 2:
            w = {"timber":"arbor","cloth":"weave","seed":"bloom"}[m]
            moves.append("teach "+w+" "+m)
            words[m] = w+"@"+h
        moves.append("use "+h+" "+words[m] if m in words else "build "+h+" "+items[m])
    m = max(s,key=s.get)
    for x in others:
        if m not in p[x]["stock"] and m in words:
            moves.append("use "+x+" "+words[m])
            break
    moves.extend("bring "+x for x in others if p[x]["offer"] == p[h]["need"])
    moves.extend("send "+x for x in others if p[x]["need"] == p[h]["offer"])
    if v["can_sign"] and others:
        moves.append("sign "+others[0])
    if m not in words:
        moves.append("build "+h+" "+{"timber":"lantern","cloth":"rug","seed":"sign"}[m])
    return (moves+["wait"]*4)[:4]
