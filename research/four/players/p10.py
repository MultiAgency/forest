TITLE = 'willowhaven'
BACKUPS = ['mistbrook', 'oakglen', 'silvergrove', 'fernhill']

def choose(v, mem, rng):
    h, p, stock = v['home'], v['places'], v['stock']
    other = sorted(x for x in p if x != h)
    rng.shuffle(other)
    actions = []
    words = {}
    for x in other + [h]:
        for token, mat in p[x]['words'].items():
            words[mat] = token
    leads = [v['lead'], v['nearby']] + [p[x]['sign'] for x in other]
    new = next((x for x in leads if x and x not in p), None)
    if new:
        actions.append('find ' + new)
    sources = [x for x in other if p[x]['offer'] == p[h]['need']]
    sinks = [x for x in other if p[x]['need'] == p[h]['offer']]
    if sources:
        actions.append('bring ' + sources[0])
    elif sinks:
        actions.append('send ' + sinks[0])
    mats = sorted(stock, key=lambda m: (-stock[m], m))
    missing = [m for m in mats if m not in words]
    if missing and len(actions) <= 2:
        m = missing[0]
        w = {'seed':'sprout', 'cloth':'weave', 'timber':'carve'}[m]
        actions.append(f'teach {w} {m}')
        words[m] = w + '@' + h
    for m in mats:
        if m in words:
            actions.append(f'use {h} {words[m]}')
    if v['can_sign'] and other and not p[h]['sign']:
        actions.append('sign ' + (sinks or other)[0])
    m = mats[0]
    if m in words:
        targets = [x for x in other if m not in p[x]['stock']]
        if targets:
            actions.append(f'use {targets[0]} {words[m]}')
    if not new and v['can_hint'] and len(p) < 12:
        actions.append('hint')
    if sources and sinks:
        actions.append('send ' + sinks[0])
    for m in missing:
        if m not in words:
            actions.append(f'build {h} ' + {'seed':'flowers','cloth':'tent','timber':'bench'}[m])
    return (actions + ['wait'] * 4)[:4]
