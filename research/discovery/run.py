"""Offline matched-population study. Run from any directory with Python 3.10+."""
import collections as co
import csv, json, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
import world
from actions import resolve
from research.common.runner import output_dir

N, AGE, ROUNDS, BLOCKS = 12, 16, 48, 200
TITLES = [x+y for x in 'Moss Pine Fern Oak Ash Rose Reed Moon Willow Birch Mist Sun'.split()
          for y in 'wood brook hill bank hollow woods field grove'.split()]
TASKS = [('fire pit','log pile'), ('lantern','bench'), ('flowers','sign'), ('tent','rug')]
WORDS = ['hearth flame coal ember', 'glow lamp light beacon', 'bloom leaf petal spring', 'rest nest sleep shelter']
ENDS = 'call song weave charm'.split()
def step(item):
    return dict(tool='feed' if item=='fuel' else 'build', thing=item)
def needs(c,t):
    if not world.lit(c,t): return [0]
    if world.fire(c,t)=='embers': return [-1 if world.logs(c) else 0]
    return [k for k,items in enumerate(TASKS[1:],1) if not set(items)<=set(c['things'])]

class Population:
    def clearings(self):
        return self.sites
    def __init__(self,seed,arm,profile):
        self.arm,self.seed,self.profile = arm,seed,profile
        rng=random.Random(seed)
        # All settlers submit a first choice before any title is revealed.
        pool=TITLES[:48 if profile=='narrow' else 96]
        proposals=[rng.choice(pool) for _ in range(N)]
        free=sorted(set(pool)-set(proposals))
        rng.shuffle(free)
        self.sites=[]
        for i,p in enumerate(proposals):
            title=p if p not in proposals[:i] else free.pop()
            self.sites.append(dict(world.unsettled(i),title=world.valid_title(title),i=i,
                                   things=['fire pit','log pile'],fed=0))
        self.proposals=proposals
        self.guesses=[]
        for i in range(N*3):
            deck=pool.copy()
            rng.shuffle(deck)
            self.guesses.append(deck)
        self.journals=[[] for _ in range(N)]
        self.catalog={}
        self.edges=set()
        self.help=set()
        self.transfers=set()
        self.survived=set()
        self.events=[]
        self.m=co.Counter()
        self.first=ROUNDS+1
        self.uses=[[] for _ in range(3)]
        self.orders=[rng.sample(range(N),N) for _ in range(ROUNDS)]
        # Same independent streams per agent-turn in every arm.
        self.streams=[[rng.getrandbits(64) for _ in range(N)] for _ in range(ROUNDS)]

    def read(self,i,j):
        a=self.people[i]
        for word,origin,visitor in self.journals[j]:
            if word: a['words'].add(word)
            if self.arm!='A':
                for place in (origin,visitor):
                    if place is not None: a['leads'].add(self.sites[place]['title'])

    def turn(self,r,i):
        rng=random.Random(self.streams[r][i])
        gen=r//AGE
        actor=gen*N+i
        a=self.people[i]
        self.read(i,i)
        if self.arm=='C': a['words'].update(self.catalog)
        event=dict(round=r+1,actor=actor,home=i)
        self.events.append(event)
        # A turn buys one lookup, one invention or one action.
        explore,helping,follow,adopt=[rng.random() for _ in range(4)]
        if explore < (.15 if self.profile=='quiet' else .30):
            seen=a['seen']
            leads=sorted(a['leads']-seen)
            if self.arm=='D':
                x,y=self.sites[i]['at']
                candidates=[s for s in self.sites if s['title'] not in seen]
                near=min(candidates,key=lambda s:abs(x-s['at'][0])+abs(y-s['at'][1]),default=None)
            if follow<.8 and leads:
                route,title='source',rng.choice(leads)
            elif self.arm=='D' and near and follow<.8:
                route,title='nearby',near['title']
            else:
                deck=self.guesses[actor]
                while deck and deck[-1] in seen|a['leads']: deck.pop()
                if not deck: event.update(move='wait'); return
                title=deck.pop()
                # A displayed suggestion is exposure even when declined.
                if self.arm=='D' and near and title==near['title']: route='nearby'
                else: route='guess'
            if self.arm=='D' and near and not (follow<.8 and leads):
                a['tips'].add(near['title'])
            if route=='guess' and title in a['tips']: route='nearby'
            found=world.World.find(self,title)
            seen.add(title)
            self.m[route]+=1
            event.update(move=route,title=title,hit=bool(found))
            if found:
                j=found['i']
                assert j!=i and j not in a['known']
                self.m[route+'_hits']+=1
                self.edges.add((i,j))
                self.first=min(self.first,r+1)
                a['known'].append(j)
                self.read(i,j)
                event.update(target=j)
            return
        t=(r+1)*120
        friends=[j for j in a['known'] if needs(self.sites[j],t)]
        j=rng.choice(friends) if friends and (helping<.35 or not needs(self.sites[i],t)) else i
        c=self.sites[j]
        tasks=needs(c,t)
        if not tasks: event.update(move='wait'); return
        self.read(i,j)
        k=rng.choice(tasks)
        event.update(target=j,task=k)
        word=origin=None
        if k==-1: items=['fuel']
        else:
            choices=sorted(w for w in a['words'] if self.catalog[w][0]==k)
            innovate = self.profile=='creative' and choices and adopt>=.8
            if choices and adopt<.9 and not innovate:
                word=rng.choice(choices)
                _,origin,born,creator=self.catalog[word]
                items=TASKS[k]
            elif innovate or (not choices and rng.random()<.55):
                word=rng.choice(WORDS[k].split())+' '+rng.choice(ENDS)
                # Same pairing can be coined independently. Preserve separate lineages.
                token=(word,actor,r)
                self.catalog[token]=(k,i,gen,actor)
                a['words'].add(token)
                self.journals[i].append((token,i,i))
                event.update(move='invent',target=i,word=token)
                return
            else:
                items=[next(x for x in TASKS[k] if x not in c['things'] or
                           (x=='fire pit' and not world.lit(c,t)) or
                           (x=='log pile' and not world.logs(c)))]
        after=resolve(c,[step(x) for x in items],t)
        assert world.Change(c,after) and not world.catches(after['things'])
        self.sites[j]=after
        self.journals[j].append((word,origin,i))
        event.update(move='act',word=word,items=items)
        if i!=j: self.help.add((actor,gen*N+j))
        if word:
            self.uses[gen].append((k,word[0],actor))
            if creator!=actor and origin!=i:
                self.transfers.add((word,actor))
                if born==0 and gen==2: self.survived.add(word)

    def run(self):
        for r,order in enumerate(self.orders):
            if r%AGE==0:
                # A seasonal storm removes furnishings. Knowledge and fires persist.
                if r and self.profile!='stable':
                    for c in self.sites:
                        c['things']=[x for x in c['things'] if x in ('fire pit','log pile')]
                self.people=[dict(known=[],words=set(),seen={s['title']},leads=set(),tips=set()) for s in self.sites]
            for i in order: self.turn(r,i)
            if r==AGE-1:
                isolated_early=N-len({x for e in self.edges for x in e})
            t=(r+1)*120
            for c in self.sites:
                self.m['lit']+=world.lit(c,t)
                self.m['ready']+=world.lit(c,t) and all(set(x)<=set(c['things']) for x in TASKS[1:])
        assert len(self.events)==N*ROUNDS
        assert self.arm!='A' or not self.m['source']
        assert self.arm=='D' or not self.m['nearby']
        def convention(gen):
            # Conditional agreement for distinct speakers using the same meaning.
            same=total=0
            for k in range(4):
                pairs=set((w,a) for task,w,a in self.uses[gen] if task==k)
                for w,a in pairs:
                    for v,b in pairs:
                        if a!=b: total+=1; same+=w==v
            return same,total
        early,late=convention(0),convention(2)
        return dict(profile=self.profile,seed=self.seed,arm=self.arm,
            guesses=self.m['guess'],hits=self.m['guess_hits'],source=self.m['source_hits'],nearby=self.m['nearby_hits'],
            convergent_pairs=sum(n*(n-1)//2 for n in co.Counter(self.proposals).values()),
            isolated_early=isolated_early,first=self.first,no_contact=int(self.first>ROUNDS),isolated=N-len({x for e in self.edges for x in e}),
            transfers=len(self.transfers),types=len({w for gen in self.uses for _,w,_ in gen}),
            uses=sum(map(len,self.uses)),reciprocal=sum((b,a) in self.help for a,b in self.help)//2,
            early_same=early[0],early_pairs=early[1],late_same=late[0],late_pairs=late[1],
            retained=len(self.survived),founders=sum(v[2]==0 for v in self.catalog.values()),
            ready=100*self.m['ready']/(N*ROUNDS),lit=100*self.m['lit']/(N*ROUNDS))

if __name__=='__main__':
    output = output_dir(ROOT)
    rows=[]
    for profile in ('base','quiet','narrow','creative','stable'):
        for seed in range(BLOCKS):
            for arm in 'ABCD':
                pop=Population(seed,arm,profile)
                rows.append(pop.run())
                if seed==0 and profile=='base':
                    (output/f'trace-{arm}.json').write_text(json.dumps(dict(proposals=pop.proposals,
                        titles=[s['title'] for s in pop.sites],events=pop.events),indent=1))
        print(profile,flush=True)
    with (output/'runs.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
