"""Training-only authoring and exposure scheduling for 081R3."""
from collections import Counter, defaultdict
import random

from bridge081 import FIELDS, stream, words
from curriculum081 import examples, render

TIERS = (
    ('entity','quantity','item','negation'),
    ('direction','negative-edge','identity','negative-identity'),
    ('multiple','multiple-3'),
    ('query-with-observation','explicit-uncertainty'),
)
TIER = {family:i+1 for i,families in enumerate(TIERS) for family in families}


def allowed(graph):
    if any(f[0]=='@stock' and not f[-1] for f in graph):
        return (0,1)  # Form 2 requires 'do', outside the immutable vocabulary.
    if graph[0][0]=='@unknown':
        return (0,2)  # Form 1 requires unseen reverse-output words.
    return (0,1,2)


def corpus(arm, vocabulary, seed):
    rows=examples('train',384)
    policy=random.Random(seed+810300)
    # Shuffle within each compatible family group, then balance forms within that group.
    groups=defaultdict(list)
    for i,row in enumerate(rows):
        if row['family']=='multiple' and (i//12)%2==0:
            stock,edge=row['graph']
            duplicate=('@stock',edge[3],stock[2],stock[3],True)
            row.update(graph=[stock,duplicate],negative=[stock,(*duplicate[:-1],False)])
        groups[row['family'],allowed(row['graph'])].append(row)
    variants={}
    for (_,forms),group in groups.items():
        allocation=[forms[i%len(forms)] for i in range(len(group))]
        policy.shuffle(allocation)
        for row,anchor in zip(group,allocation):
            partner=policy.choice([i for i in forms if i!=anchor])
            variants[row['id']]=(anchor,partner)
    for i,row in enumerate(rows):
        anchor,partner=(i%3,(i+1)%3) if arm=='control' else variants[row['id']]
        graph=row['graph']
        row.update(text=render(graph,anchor),paraphrase=render(graph,partner),
                   distractor=render(row['negative'],anchor),form=anchor,partner_form=partner,
                   tier=TIER[row['family']])
        b=words(row['text']); p=words(row['paraphrase']); target=stream(graph)
        for source,label in ((b,target),(target,b),(target,p),(b,p)):
            missing=set(label)-set(source)-vocabulary
            if missing:
                raise ValueError(f"{row['id']} needs out-of-vocabulary targets {sorted(missing)}")
    return rows


class Exposure:
    """Shared 384-index draw for A/B; C reorders it subject to held-out tier gates."""
    def __init__(self, rows, seed, progressive, state=None):
        self.rows=rows
        self.progressive=progressive
        self.rng=random.Random(seed)
        self.replay=random.Random(seed+810301)
        for _ in range(128):
            self.rng.randrange(len(rows))
        self.draw=[self.rng.randrange(len(rows)) for _ in range(384)]
        self.pending={i:[j for j in self.draw if rows[j]['tier']==i] for i in range(1,5)}
        self.cursor=0
        self.stage=1 if progressive else 4
        self.counts=Counter()
        self.transitions=[]
        if state is not None:
            self.rng.setstate(state['rng'])
            self.replay.setstate(state['replay'])
            self.pending={tier:list(items) for tier,items in state['pending'].items()}
            self.cursor=state['cursor']
            self.stage=state['stage']
            self.counts=Counter(state['counts'])
            self.transitions=list(state['transitions'])

    def snapshot(self):
        return dict(rng=self.rng.getstate(),replay=self.replay.getstate(),
                    pending={tier:list(items) for tier,items in self.pending.items()},
                    cursor=self.cursor,stage=self.stage,counts=dict(self.counts),transitions=list(self.transitions))

    def advance(self, step, detail):
        if not self.progressive or self.stage>=4:
            return
        metrics=detail['metrics']
        def score(key):
            totals=[metrics[family][key] for family in TIERS[self.stage-1]]
            return sum(x[0] for x in totals),sum(x[1] for x in totals)
        direct,reverse=score('forward'),score('reverse')
        # A fixed semantic development gate on the unchanged R2 holdout.
        passes=all(4*correct>=3*total for correct,total in (direct,reverse))
        self.transitions.append(dict(step=step,stage=self.stage,forward=direct,reverse=reverse,advanced=passes))
        self.stage+=int(passes)

    def sample(self):
        if not self.progressive:
            idx=self.draw[self.cursor] if self.cursor<len(self.draw) else self.rng.randrange(len(self.rows))
        else:
            eligible=[tier for tier in range(1,self.stage+1) if self.pending[tier]]
            earlier=[tier for tier in eligible if tier<self.stage]
            if earlier and self.replay.random()<.25:
                tier=self.replay.choice(earlier)
            else:
                tier=max(eligible) if eligible else None
            if tier is None:
                idx=self.replay.choice([i for i,row in enumerate(self.rows) if row['tier']<=self.stage])
                self.counts['replay_after_queue']+=1
            else:
                idx=self.pending[tier].pop(0)
        self.cursor+=1
        row=self.rows[idx]
        self.counts['tier/'+str(row['tier'])]+=1
        self.counts['row/'+row['id']]+=1
        return row
