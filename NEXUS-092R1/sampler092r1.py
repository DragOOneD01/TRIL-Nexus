"""Reconstruct legacy exposure and plan reproducible, token-matched windows."""

from collections import Counter, defaultdict
from itertools import accumulate
import random

from learner091r2 import stream, tokens
from train092 import sample as legacy_sample


FAMILIES = ('declaration','add','sub','two','extended','objective','context')
BUCKETS = ('deficient','replay','composition','discourse')
INITIAL = (.40,.25,.25,.10)
WINDOW = 128


def competency(row):
    ops = row['operations']
    if row.get('prior_text'):
        return 'context'
    if ops[-1]['op'] in ('initial','current'):
        return 'objective'
    if len(ops)>1:
        return 'two' if len(ops)==2 else 'extended'
    return {'init':'declaration','add':'add','sub':'sub'}[ops[0]['op']]


def costs(row):
    formal=len(stream(row['operations']))
    english=len(tokens(row['text']))
    reverse=len(tokens(row.get('reverse_text') or row['text']))
    third=len(row['operations'])==1 and row['operations'][0]['op']=='init'
    # Each source includes its direction marker. Each target includes EOS.
    return english+formal+2+(formal+1 if third else 0), formal+reverse+2+(english+1 if third else 0)


def account(counts,batch):
    for row in batch:
        source,target=costs(row)
        name=competency(row)
        counts['examples']+=1
        counts['source_tokens']+=source
        counts['target_tokens']+=target
        counts[name+'.examples']+=1
        counts[name+'.source_tokens']+=source
        counts[name+'.target_tokens']+=target
        if row.get('focus'):
            counts['contrast.'+row['focus']]+=1


def historical_exposure(data, schedule, training):
    original=data['original']
    mechanical=data['mechanical']
    singles=[r for r in original if len(r['operations'])==1]
    counts={arm:Counter() for arm in 'ABC'}
    seed=training['seed']
    for span in schedule:
        level=span['level']
        active=singles if level==1 else [r for r in mechanical if r['level']==level]
        replay=original+[r for r in mechanical if r['level']<level]
        for step in range(span['from_step'],span['to_step']+1):
            account(counts['A'],legacy_sample(original,seed,step))
            mixed=[legacy_sample(replay,seed,step)[0],legacy_sample(active,seed+19,step)[1]]
            for arm in 'BC':
                account(counts[arm],mixed)
    if any(v[k]!=training['arms'][a]['exposure'][k] for a,v in counts.items()
           for k in ('examples','target_tokens')):
        raise ValueError('Replayed NEXUS-092 sampler disagrees with saved counters')
    return {arm:dict(v) for arm,v in counts.items()}


def rate(profile,key):
    score=profile.get(key,[0,0])
    return score[0]/score[1] if score[1] else 0.


def allocation(previous, current, baseline, stagnant):
    dimensions=set(baseline)
    declines=sorted(key for key in dimensions if rate(baseline,key)-rate(current,key)>=.08)
    gains=sorted(key for key in dimensions if rate(current,key)-rate(previous,key)>=.02)
    lost=sorted(key for key in dimensions if rate(previous,key)-rate(current,key)>=.02)
    unchanged=sorted(dimensions-set(gains)-set(lost))
    components=('operation_identity','entity','attribute','quantity','termination','binding')
    prerequisite=min(components,key=lambda key:rate(current,key))
    weights=list(INITIAL)
    if declines:
        weights[0]-=.05
        weights[1]+=.05
    if stagnant>=2:
        weights[0]+=.05
        weights[2]-=.05
    return dict(weights=weights, regressed_from_start=declines, gains=gains, losses=lost,
                unchanged=unchanged, weakest_prerequisite=prerequisite, stagnant_windows=stagnant,
                possible_interference=dict(
                    acquired_held_back=declines, newly_improved=gains,
                    interpretation='Co-occurrence of retention loss and learning; inspect loss gradients and exposure.'))


class Curriculum:
    def __init__(self, rows):
        self.families=defaultdict(list)
        self.by_cost=defaultdict(list)
        self.cost={}
        for row in rows:
            family=competency(row)
            self.families[family].append(row)
            target=costs(row)[1]
            self.by_cost[target].append(row)
            self.cost[row['id']]=target
        self.missing=sorted(set(FAMILIES)-set(self.families))
        self.mixed=defaultdict(list)
        for first,left in self.by_cost.items():
            for second,right in self.by_cost.items():
                self.mixed[first+second].append((first,second,len(left)*len(right)))
        self.weights={cost:list(accumulate(item[2] for item in pairs)) for cost,pairs in self.mixed.items()}

    def window(self,seed,end,policy,current):
        rng=random.Random(seed+end)
        control_rng=random.Random(seed+end+97003)
        ranked=lambda name: 1.+3.*(1.-rate(current,name))
        floor={'declaration':'replay','add':'deficient','sub':'deficient',
               'two':'composition','extended':'composition','objective':'discourse','context':'discourse'}
        tagged=[]
        for family in FAMILIES:
            if self.families.get(family):
                tagged.append((floor[family],rng.choice(self.families[family])))
        chosen=Counter(bucket for bucket,_ in tagged)
        counts=[int(WINDOW*2*w) for w in policy['weights']]
        counts[0]+=WINDOW*2-sum(counts)
        for bucket,limit in zip(BUCKETS,counts,strict=True):
            options={
                'deficient':FAMILIES,'replay':FAMILIES,
                'composition':('two','extended','objective'),
                'discourse':('objective','context'),
            }[bucket]
            names=[name for name in options if self.families.get(name)]
            if not names:
                raise ValueError(f'No verified material for required training bucket: {bucket}')
            priorities=[]
            for name in names:
                weight=ranked(name)
                if bucket=='replay':
                    weight=1.+(rate(current,name)*2)
                    if name in policy['regressed_from_start']:
                        weight+=4
                    if name=='objective' and any(k in policy['regressed_from_start'] for k in ('objective_scope','objective_identity')):
                        weight+=4
                    if name in ('declaration','objective','two') and 'reverse' in policy['regressed_from_start']:
                        weight+=2
                    if name in ('two','extended') and 'termination' in policy['regressed_from_start']:
                        weight+=2
                    if name=='two' and any(k in policy['regressed_from_start'] for k in ('binding','entity','attribute','quantity')):
                        weight+=3
                    if name in ('declaration','add','sub','two','objective'):
                        weight+=1
                if bucket=='deficient' and policy['stagnant_windows']>=2:
                    weakest=policy['weakest_prerequisite']
                    relevant=('declaration','add','sub') if weakest=='operation_identity' else ('two','extended')
                    weight+=2*(name in relevant)
                priorities.append(weight)
            for family in rng.choices(names,weights=priorities,k=limit-chosen[bucket]):
                tagged.append((bucket,rng.choice(self.families[family])))
        rng.shuffle(tagged)
        adaptive=[]
        control=[]
        for i in range(0,len(tagged),2):
            left,right=tagged[i:i+2]
            adaptive.append([left[1],right[1]])
            target=self.cost[left[1]['id']]+self.cost[right[1]['id']]
            first,second,_=control_rng.choices(self.mixed[target],cum_weights=self.weights[target],k=1)[0]
            control.append([control_rng.choice(self.by_cost[first]),control_rng.choice(self.by_cost[second])])
        return control,adaptive,dict(buckets=dict(Counter(bucket for bucket,_ in tagged)),
                families=dict(Counter(competency(row) for _,row in tagged)),
                tagged=[(bucket,row['id']) for bucket,row in tagged],
                control_ids=[[row['id'] for row in batch] for batch in control])
