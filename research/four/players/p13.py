TITLE = 'mistglen'
BACKUPS = ['willowhaven','silverglen','pinevale','mossbrook']

def choose(v, mem, rng):
    h, p, s = v['home'], v['places'], v['stock']
    a, words = [], {}
    for n in list(p) + [h]:
        for w, m in p[n]['words'].items():
            words[m] = w
    peers = [n for n in p if n != h]
    rng.shuffle(peers)
    sources = [n for n in peers if p[n]['offer'] == p[h]['need']]
    sinks = [n for n in peers if p[n]['need'] == p[h]['offer']]
    leads = [v['nearby'], v['lead']] + [p[n]['sign'] for n in peers]
    lead = next((n for n in leads if n and n not in p), None)
    if lead and (len(peers) < 3 or not sources or len(words) < 3):
        a.append('find ' + lead)
    mats = sorted(s, key=lambda m: -s[m])
    for m in mats:
        if m not in words:
            word = {'timber':'glow','cloth':'cozy','seed':'bloom'}[m]
            a.append('teach '+word+' '+m)
            words[m] = word+'@'+h
        a.append('use '+h+' '+words[m])
    if sources:
        a.append('bring '+sources[0])
    m = mats[0]
    targets = [n for n in peers if m not in p[n]['stock']]
    if targets:
        a.append('use '+targets[0]+' '+words[m])
    a.extend('send '+n for n in sinks)
    if lead:
        if 'find '+lead not in a:
            a.append('find '+lead)
        elif not targets:
            a.append('use '+lead+' '+words[m])
    if peers and v['can_sign'] and not p[h]['sign']:
        a.append('sign '+(sources or peers)[0])
    if v['can_hint']:
        a.append('hint')
    return (a+['wait']*4)[:4]
