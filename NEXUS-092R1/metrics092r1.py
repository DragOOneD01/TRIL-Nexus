"""Position-wise measurements and development-only selection and replay signals."""

from collections import Counter, defaultdict
from copy import deepcopy

from corpus091r3 import load, write
from data092r1 import OLD_PREP
from learner091r2 import transferable
from train092 import measured


ALIASES={'owner':'entity','recipient':'entity','item':'object','attribute':'attribute','quantity':'quantity'}
GOALS=('initial','current')


def profile(report):
    results=defaultdict(lambda:[0,0])
    confusion=Counter()
    def tally(key,pass_):
        results[key][0]+=int(pass_)
        results[key][1]+=1
    for row in report['cases']:
        expected=row['expected']
        got=row['predicted']
        name=row['family']
        if name=='transition':
            tally(expected[0]['op'],got==expected)
        tally(name,got==expected)
        tally('termination',row['terminated'] and len(row['free'])==len(row['gold']))
        tally('reverse',row['reverse_exact'])
        tally('forced_sequence',row['forced']==[*row['gold'],'@end'])
        for i,op in enumerate(expected):
            proposal=got[i] if i<len(got) else {}
            tally('operation_identity',proposal.get('op')==op['op'])
            confusion[(i+1,op['op'],proposal.get('op','missing'))]+=1
            for field,key in ALIASES.items():
                if field in op:
                    tally(key,proposal.get(field)==op[field])
            if op['op'] in GOALS:
                goals=[g for g in got if g['op'] in GOALS]
                tally('objective_identity',any(g['op']==op['op'] for g in goals))
                tally('objective_scope',op in goals)
        for i,(role,w,_ordinal) in enumerate(row['ordered']):
            tag='forced_operation' if role=='op' else 'forced_argument'
            tally(tag,row['forced'][i]==w)
    if report['dimensions']['two'].get('two_total'):
        total=report['dimensions']['two']['two_total']
        results['binding']=[report['dimensions']['two']['binding_exact'],total]
    return dict(results),[dict(position=i,expected=a,predicted=b,count=n)
                          for (i,a,b),n in sorted(confusion.items())]


def measure(model,core,base,rows):
    report=measured(model,core,base,rows)
    report['profile'],report['operation_by_position']=profile(report)
    return report


def lexical_controls(model,core,base,folder):
    rows=[row for row in load(OLD_PREP/'exam.json') if row['family']=='declaration']
    counters={}
    probes={}
    for grammar in ('stock','possession'):
        for lexical in ('unseen','familiar'):
            group=[]
            for i, row in enumerate(rows):
                native=deepcopy(row['operations'][0])
                if lexical=='familiar':
                    native['owner']=('mavira','tivaro','lerina')[i%3]
                    native['item']=('books','pears','cups','tools','boxes','apples')[i%6]
                text=(f"{native['owner'].capitalize()} keeps {native['quantity']} {native['attribute']} {native['item']} in stock."
                      if grammar=='stock' else
                      f"{native['owner'].capitalize()} owns {native['quantity']} {native['attribute']} {native['item']}.")
                cue=dict(row, text=text, seed=text, id=f'audit-{grammar}-{lexical}-{i:02}',operations=[native])
                if not transferable(cue):
                    raise ValueError(f'Legacy diagnostic target is uncopyable: {cue}')
                group.append(cue)
            key=grammar+'_'+lexical
            report=measure(model,core,base,group)
            counters[key]=report['profile']
            probes[key]=report
    write(folder/'declaration-factorial.json',dict(
          scope='092 cold declarations and controlled variants. Diagnostic only; never used in sampling or selection.',
          compared=counters, details=probes))


def selection_key(report,baseline):
    def rate(k, values):
        a,b=values.get(k,(0,0))
        return a/b if b else 0.
    metrics=report['profile']
    protected=('declaration','transition','objective_scope','termination','reverse')
    damage=sum(max(0.,rate(k,baseline)-rate(k,metrics)-.08) for k in protected)
    success=sum(rate(k,metrics) for k in ('two','extended','context','binding','objective_scope'))
    return (round(success-2*damage,6),-round(damage,6),report['total']['exact'])
