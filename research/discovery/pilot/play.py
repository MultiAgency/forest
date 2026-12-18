"""Disposable simultaneous-choice pilot. Launch from repository root."""
import sys,json,fcntl,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import world
from actions import resolve
from research.common.runner import output_dir

ROOT=Path(__file__).resolve().parent
homes=['Mosswood','Fernbrook','Oakwood']
arms=dict(dusk='A',rain='B',snow='C',wind='D')
def init():
    return dict(sites=[dict(world.unsettled(i),title=h,things=['fire pit','log pile'],fed=0) for i,h in enumerate(homes)],
        books=[[] for _ in homes],known=[[i] for i in range(3)]+[[0]],words={},pending={},history=[],round=0)
def view(s,i,arm):
    at=i%3
    seen=s['known'][i]
    visible={}
    for j in seen:
        c=s['sites'][j]
        entries=[]
        for e in s['books'][j]:
            line=e['move']
            if arm!='A':
                line+=' by '+homes[e['actor']%3]
                if e.get('origin')!=None: line+=' from '+homes[e['origin']]
            entries.append(line)
        visible[homes[j]]=dict(things=c['things'],fire=world.fire(c,s['round']*90),chronicle=entries)
    words={k:v['items'] for k,v in s['words'].items() if arm=='C' or set(v['at'])&set(seen)}
    out=dict(home=homes[at],places=visible,words=words)
    if arm=='D':
        x,y=s['sites'][at]['at']
        other=[j for j in range(3) if j not in seen]
        if other: out['nearby']=homes[min(other,key=lambda j:sum(abs(a-b) for a,b in zip((x,y),s['sites'][j]['at'])))]
    return out
def act(s,i,cmd,arm,obs):
    op,*args=cmd.lower().split()
    e=dict(actor=i,move=cmd.lower(),round=s['round']+1,ok=False)
    if op=='find':
        title=world.place_name(' '.join(args)).casefold()
        j=next((k for k,h in enumerate(homes) if h.casefold()==title),None)
        if j in s['known'][i]: return e
        e['route']='nearby' if title==obs.get('nearby','-').lower() else 'source' if any(title in line.lower().split(' by ')[-1].split() for v in obs['places'].values() for line in v['chronicle'] if ' by ' in line) else 'blind'
        if j!=None:
            s['known'][i].append(j)
            e.update(ok=True,target=j)
        return e
    if op=='teach':
        w,a,b=args
        if w in s['words'] or not {a,b}<=world.BUILT or a==b: return e
        j=i%3
        s['words'][w]=dict(items=[a,b],at=[j],creator=i)
        e.update(ok=True,target=j,word=w)
    else:
        dest,w=args
        j=i%3 if dest=='home' else [h.lower() for h in homes].index(dest)
        if j not in s['known'][i]: return e
        if op=='use':
            if w not in obs['words']: return e
            v=s['words'][w]
            items=v['items']
            e.update(origin=v['creator']%3,word=w)
        elif op=='build' and w in world.BUILT: items=[w]
        else: return e
        before=s['sites'][j]
        after=resolve(before,[dict(tool='build',thing=x) for x in items],(s['round']+1)*90)
        if not world.Change(before,after): return e
        if op=='use' and j not in v['at']: v['at'].append(j)
        s['sites'][j]=after
        e.update(ok=True,target=j,added=world.Change(before,after).added)
    s['books'][j].append(e)
    return e
def batch(s,arm):
    people=[0,1,2] if s['round']<8 else [3]
    for move in range(2):
        observations={i:view(s,i,arm) for i in people}
        for i in people:
            cmd=s['pending'][str(i)][move]
            try: e=act(s,i,cmd,arm,observations[i])
            except (KeyError,ValueError,IndexError): e=dict(move=cmd,actor=i,round=s['round']+1,ok=False)
            s['history'].append(e)
        s['round']+=1
    s['pending']={}
    if s['round']==8:
        s['final']=[c['things'] for c in s['sites']]
        s['sites'][0]['things']=['fire pit','log pile']
        s['sites'][0]['fed']=720
def main():
    tag,player,*moves=sys.argv[1:]
    i=int(player)
    path=output_dir(ROOT)/(tag+'.json')
    arm=arms[tag]
    target=None
    for _ in range(600):
        with path.open('a+') as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            f.seek(0)
            s=json.loads(f.read() or 'null') or init()
            if target==None and moves:
                assert len(moves)==2 and str(i) not in s['pending']
                assert (i<3 and s['round']<8) or (i==3 and 8<=s['round']<12)
                target=s['round']+2
                s['pending'][str(i)]=moves
                if len(s['pending'])==(3 if i<3 else 1): batch(s,arm)
                f.seek(0); f.truncate(); json.dump(s,f,indent=1)
            if target is None or s['round']>=target:
                print([(e['move'],e['ok']) for e in s['history'] if e['actor']==i][-2:])
                if s['round']!=8 or i==3: print(json.dumps(view(s,i,arm)))
                return
        time.sleep(.2)
    print('Pending. Read without moves.')
if __name__=='__main__': main()
