TITLE = 'mistbank'
BACKUPS = ['willowglen','ashbrook','silvervale','fernhill']

def choose(v, mem, rng):
    h, p, stock = v['home'], v['places'], v['stock']
    names = [n for n in p if n != h]
    rng.shuffle(names)
    tokens = {m:w for n in names+[h] for w,m in p[n]['words'].items()}
    moves = []
    materials = sorted(stock, key=stock.get, reverse=True)
    for m in materials:
        if m not in tokens:
            word = {'seed':'bloom','timber':'carve','cloth':'weave'}[m]
            moves.append('teach '+word+' '+m)
            tokens[m] = word+'@'+h
            break
    for m in materials:
        if m in tokens:
            moves.append('use '+h+' '+tokens[m])
        else:
            moves.append('build '+h+' '+{'seed':'flowers','timber':'bench','cloth':'tent'}[m])
    m = materials[0]
    gifts = ['use '+n+' '+tokens[m] for n in names if m not in p[n]['stock']]
    bring = ['bring '+n for n in names if p[n]['offer']==p[h]['need']]
    send = ['send '+n for n in names if p[n]['need']==p[h]['offer']]
    leads = [v['nearby'],v['lead']]+[p[n]['sign'] for n in names]
    explore = ['find '+n for n in leads if n and n not in p]
    if not explore and v['clue']:
        options = [v['clue']+s for s in 'wood brook hill vale bank grove haven glen'.split()]
        explore = ['find '+n for n in options if n not in p and n not in mem]
        rng.shuffle(explore)
    if not explore and v['can_hint']:
        explore = ['hint']
    signs = ['sign '+names[0]] if names and v['can_sign'] and not p[h]['sign'] else []
    priorities = [bring,gifts,send,signs,explore]
    if len(names)<3 and v['season']<10:
        priorities.insert(0,explore)
    for choices in priorities:
        if choices and len(moves)<4 and choices[0] not in moves:
            moves.append(choices[0])
            if choices[0].startswith('find '):
                mem[choices[0][5:]] = True
    return (moves+['wait']*4)[:4]
