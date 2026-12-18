TITLE = "mistvale"
BACKUPS = ["willowbrook", "fernwood", "mossglen", "silverhaven"]

def choose(v, mem, rng):
    h, p, s = v['home'], v['places'], v['stock']
    a, words = [], {}
    for x in p.values():
        for token, mat in x['words'].items():
            words.setdefault(mat, token)
    names = [v['nearby'], v['lead']] + [x['sign'] for x in p.values()]
    new = next((n for n in names if n and n not in p), None)
    if new and len(p) < 6 and v['season'] < 9:
        a.append('find ' + new)
    for m in sorted(s, key=s.get):
        if m not in words and len(a) <= 2:
            w = dict(timber='bough', cloth='weave', seed='bloom')[m]
            a.append('teach '+w+' '+m)
            words[m] = w+'@'+h
        if m in words:
            a.append('use '+h+' '+words[m])
    others = [n for n in p if n != h]
    rng.shuffle(others)
    if v['can_sign'] and others and not p[h]['sign'] and len(p) >= 3:
        a.append('sign '+others[0])
    sends = ['send '+n for n in others if p[n]['need']==p[h]['offer']]
    brings = ['bring '+n for n in others if p[n]['offer']==p[h]['need']]
    a += sends[:1] or brings[:1]
    for m in s:
        if s[m]==2 and m in words:
            a += ['use '+n+' '+words[m] for n in others if m not in p[n]['stock']]
    if sends:
        a += brings[:1] + sends[1:]
    if new and 'find '+new not in a:
        a.append('find '+new)
    elif v['clue']:
        guesses = [v['clue']+z for z in 'wood brook hill vale bank grove haven glen'.split()]
        a += ['find '+n for n in guesses if n not in p and n not in mem]
    elif v['can_hint']:
        a.append('hint')
    for cmd in a[:4]:
        if cmd.startswith('find '):
            mem[cmd[5:]] = True
    return (a+['wait']*4)[:4]
