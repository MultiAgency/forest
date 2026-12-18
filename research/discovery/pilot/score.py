"""Replay the saved decisions and score exposure at the time each pair was chosen."""
import sys
from play import output_dir, ROOT, arms, homes, init, view, batch
import json, collections, itertools

def score(tag,arm):
    raw=json.loads((source/(tag+'.json')).read_text())
    assert raw['round']==12
    s=init()
    hits=attempts=0
    contacts=[]
    help=set()
    trans=set()
    words=set()
    labels=collections.defaultdict(list)
    used=collections.defaultdict(set)
    survival=set()
    named=[set() for _ in range(4)]
    for r in range(0,12,2):
        for i in (range(3) if r<8 else [3]):
            obs=view(s,i,arm)
            if 'nearby' in obs: named[i].add(obs['nearby'].lower())
            for c in obs['places'].values():
                for line in c['chronicle']:
                    if ' by ' in line: named[i].update(line.lower().split(' by ')[-1].split())
            moves=[e for e in raw['history'] if e['actor']==i and r<e['round']<=r+2]
            assert len(moves)==2
            s['pending'][str(i)]=[e['move'] for e in moves]
            for e in moves:
                op,*args=e['move'].split()
                j=e.get('target')
                if i==3:
                    if e['ok'] and op=='use' and e['origin']!=None and raw['words'][e['word']]['creator']<3:
                        survival.add(e['word'])
                    continue
                if op=='find':
                    if args[0] not in named[i] and args[0] not in [homes[k].lower() for k in s['known'][i]]:
                        attempts+=1
                        hits+=int(e['ok'])
                    if e['ok']: contacts.append((e['round'],i,j))
                if op=='teach' and args[0] not in obs['words']:
                    labels[tuple(sorted(args[1:]))].append((i,args[0]))
                if not e['ok']: continue
                if 'added' in e and j!=i: help.add((i,j))
                if op=='use':
                    words.add(e['word'])
                    used[tuple(sorted(raw['words'][e['word']]['items']))].add((i,e['word']))
                    if e['origin']!=i: trans.add((e['word'],i))
        batch(s,arm)
    assert s==raw
    ready=lambda things:len(set(things)&set('lantern bench flowers sign tent rug'.split()))
    proposals=[v.lower() for v in names[tag]]
    def agree(mapping):
        pairs=[a==b for v in mapping.values() for (i,a),(j,b) in itertools.combinations(v,2) if i!=j]
        return f'{sum(pairs)}/{len(pairs)}'
    return [arm,f'{hits}/{attempts}',sum(a==b for a,b in itertools.combinations(proposals,2)),
        min((r for r,i,j in contacts),default='none'),3-len({x for _,i,j in contacts for x in (i,j)}),
        len(trans),len(words),sum((j,i) in help for i,j in help)//2,
        agree(labels),agree(used),len(survival),sum(map(ready,s['final'])),ready(s['sites'][0]['things'])]
if __name__=='__main__':
    output = output_dir(ROOT)
    source = output if "--local" in sys.argv else ROOT
    names=json.loads((source/'names.json').read_text())
    for tag,arm in arms.items(): print(*score(tag,arm))
