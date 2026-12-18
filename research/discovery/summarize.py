"""Generate paired forest-level estimates and validate the matched runs."""
import csv, math, statistics as st
import sys
from run import ROOT, output_dir

output = output_dir(ROOT)
source = output if "--local" in sys.argv else ROOT
with (source/'runs.csv').open() as f:
    data=list(csv.DictReader(f))
def mean(x): return st.mean(x)
def fmt(x): return f'{x:.2f}'
def estimate(x,y):
    d=[b-a for a,b in zip(x,y)]
    m=mean(d)
    e=1.96*st.stdev(d)/math.sqrt(len(d))
    return f'{m:+.2f} [{m-e:+.2f}, {m+e:+.2f}]'
lines=['# Matched population results','',
       'Each row shows means per forest or pooled percentages (marked †). Differences use paired seeds with approximate 95% Monte Carlo intervals. See [protocol and limitations](README.md).','']
for p in ('base','quiet','narrow','creative','stable'):
    groups=[[r for r in data if r['profile']==p and r['arm']==a] for a in 'ABCD']
    for g in groups:
        assert [int(r['seed']) for r in g]==list(range(200))
        for r in g:
            assert float(r['hits'])<=float(r['guesses'])
            assert float(r['retained'])<=float(r['founders'])
            assert float(r['ready'])<=float(r['lit'])<=100
    def vals(k): return [[float(r[k]) for r in g] for g in groups]
    assert all(v==vals('convergent_pairs')[0] for v in vals('convergent_pairs'))
    assert vals('first')[0]==vals('first')[1]
    lines+=['## '+p.capitalize(),'','| Metric | A | B | C | D | B − A | C − B | D − B |',
            '|---|---:|---:|---:|---:|---:|---:|---:|']
    for k,label in [('guesses','Blind attempts'),('hits','Successful guesses'),('hits/guesses','Guess success %'),
                    ('source','Source lookups'),('nearby','Nearby lookups'),('convergent_pairs','Independent title pairs'),
                    ('first','First contact round'),('no_contact','Censored runs (fraction)'),('isolated_early','Isolated at 16'),
                    ('isolated','Isolated at 48'),('transfers','Transmissions'),('types','Distinct forms'),('uses','Construction uses'),
                    ('reciprocal','Reciprocal pairs'),('early_same/early_pairs','Early agreement %'),
                    ('late_same/late_pairs','Late agreement %'),('founders','Founder inventions'),('retained','Surviving inventions'),
                    ('retained/founders','Survival %'),('ready','Task completion %'),('lit','Lit %')]:
        if '/' in k:
            x,y=k.split('/')
            cells=[fmt(100*sum(v)/sum(w)) for v,w in zip(vals(x),vals(y))]+['']*3
            label+=' †'
        else:
            a,b,c,d=vals(k)
            cells=[fmt(mean(x)) for x in (a,b,c,d)]+[estimate(a,b),estimate(b,c),estimate(b,d)]
        lines.append('| '+' | '.join([label]+cells)+' |')
    lines+=['']
(output/'results.md').write_text('\n'.join(lines))
