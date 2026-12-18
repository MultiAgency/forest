TITLE = 'willowbrook'
BACKUPS = ['fernglen', 'oakvale', 'mosshaven', 'mistgrove']

def choose(v, mem, rng):
    h, places = v['home'], v['places']
    others = sorted(p for p in places if p != h)
    rng.shuffle(others)
    home = places[h]
    words = {}
    for p in others + [h]:
        for token, mat in places[p]['words'].items():
            words[mat] = token
    moves = []
    items = {'timber':'bench', 'cloth':'tent', 'seed':'flowers'}
    stock = sorted(v['stock'], key=lambda m: -v['stock'][m])
    for m in stock:
        if m not in words and m not in mem:
            moves.append('teach '+items[m]+'et '+m)
            words[m] = items[m]+'et@'+h
            mem[m] = True
        if m in words:
            moves.append('use '+h+' '+words[m])
        else:
            moves.append('build '+h+' '+items[m])
    leads = [v['lead'], v['nearby']] + [places[p]['sign'] for p in others]
    leads = [p for p in leads if p and p not in places]
    if leads and (len(others) < 3 or rng.random() < .35):
        moves.append('find '+leads.pop(0))
    m = stock[0]
    targets = [p for p in others if m not in places[p]['stock']]
    if targets and m in words:
        moves.append('use '+targets[0]+' '+words[m])
    aid = ['send '+p for p in others if places[p]['need'] == home['offer']]
    aid += ['bring '+p for p in others if places[p]['offer'] == home['need']]
    rng.shuffle(aid)
    if v['can_sign'] and others and not home['sign']:
        moves.append('sign '+others[0])
    moves += aid[:1]
    if leads:
        moves.append('find '+leads[0])
    if v['can_hint']:
        moves.append('hint')
    return (moves + aid[1:] + ['wait']*4)[:4]
