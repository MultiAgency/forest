TITLE = 'mistvale'
BACKUPS = ['silverglen', 'willowbrook', 'mosswood', 'oakhaven']

def choose(v, mem, rng):
    h, p = v['home'], v['places']
    a = []
    for move, ok in v['last']:
        if move.startswith('find ') and not ok:
            mem[move[5:]] = True
    leads = [v['lead'], v['nearby']] + [x['sign'] for x in p.values()]
    leads = [x for x in leads if x and x not in p and x not in mem]
    if leads:
        a.append('find ' + rng.choice(leads))
    elif v['clue']:
        guesses = [v['clue']+s for s in 'wood brook hill vale bank grove haven glen'.split()]
        guesses = [x for x in guesses if x not in p and x not in mem]
        if guesses:
            a.append('find ' + rng.choice(guesses))
    elif v['can_hint'] and len(p)<12 and v['season']<9:
        a.append('hint')
    words = {m:w for x in p.values() for w,m in x['words'].items()}
    mats = sorted(v['stock'], key=lambda m: -v['stock'][m])
    for m in mats:
        if m not in words:
            w = dict(timber='arch', seed='bud', cloth='weave')[m]
            a.append('teach '+w+' '+m)
            words[m] = w+'@'+h
            break
    for m in mats:
        if m in words:
            a.append('use '+h+' '+words[m])
    extras = []
    for m in mats:
        if v['stock'][m]>1 and m in words:
            targets = [n for n in p if m not in p[n]['stock']]
            if targets:
                extras.append('use '+rng.choice(targets)+' '+words[m])
    sources = [n for n in p if p[n]['offer']==p[h]['need']]
    if sources:
        extras.append('bring '+rng.choice(sources))
    rng.shuffle(extras)
    a.extend(extras)
    if v['can_sign'] and len(p)>2 and not p[h]['sign']:
        a.append('sign '+rng.choice([n for n in p if n!=h]))
    targets = [n for n in p if p[n]['need']==p[h]['offer']]
    rng.shuffle(targets)
    return (a+['send '+n for n in targets]+['wait']*4)[:4]
