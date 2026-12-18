TITLE = 'willowhaven'
BACKUPS = ['fernvale', 'mistbrook', 'silverwood', 'oakglen']

def choose(v, mem, rng):
    h, p, stock = v['home'], v['places'], v['stock']
    others = [n for n in p if n != h]
    rng.shuffle(others)
    words = {m:t for n in others+[h] for t,m in p[n]['words'].items()}
    a = []
    leads = [v['lead'], v['nearby']] + [p[n]['sign'] for n in others+[h]]
    find = next((n for n in leads if n and n not in p), None)
    if find:
        a.append('find '+find)
    missing = [m for m in stock if m not in words]
    if missing:
        m = max(missing, key=stock.get)
        w = dict(timber='bower', cloth='weave', seed='bloom')[m]
        words[m] = w+'@'+h
        a.append('teach '+w+' '+m)
    for m in stock:
        if m in words:
            a.append('use '+h+' '+words[m])
        else:
            a.append('build '+h+' '+dict(timber='bench',cloth='tent',seed='flowers')[m])
    sources = [n for n in others if p[n]['offer']==p[h]['need']]
    if sources:
        a.append('bring '+sources[0])
    for m in stock:
        if stock[m]==2 and m in words:
            targets = [n for n in others if m not in p[n]['stock']]
            if targets:
                a.append('use '+targets[0]+' '+words[m])
    a.extend('send '+n for n in others if p[n]['need']==p[h]['offer'])
    if v['can_sign'] and others and not p[h]['sign']:
        a.append('sign '+others[0])
    if v['clue']:
        tries = mem.setdefault(v['clue'], [])
        names = [v['clue']+s for s in 'wood brook hill vale bank grove haven glen'.split()]
        opts = [n for n in names if n not in p and n not in tries]
        if opts and len(a)<4:
            tries.append(rng.choice(opts))
            a.append('find '+tries[-1])
    if v['can_hint']:
        a.append('hint')
    return (a+['wait']*4)[:4]
