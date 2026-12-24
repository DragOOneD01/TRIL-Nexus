"""Deterministic, verified synthetic foundation school; not general language pretraining."""
from dataclasses import dataclass,asdict
import itertools,random
from .config import digest

@dataclass(frozen=True)
class Example:
    prompt: str
    answer: str
    family: str
    fact: str

SYMBOLS='ABCDEFGHIJKLMNOP'
COPY_TRAIN=('Symbol: {a}. Copy:','Read [{a}]. Repeat:','Value={a}; output value:')
COPY_DEV='Token {a}. Copy it:'
COPY_EXAM='Given symbol {a}, return it:'
PAIR_TRAIN=('First={a}, second={b}. Which is {q}?','Items [{a}, {b}]. Return the {q} item:','Pair: {a} / {b}. Select {q}:')
PAIR_DEV='Two symbols: {a} then {b}. Output the {q} symbol:'
PAIR_EXAM='Sequence ({a},{b}); identify its {q} entry:'

def copy_rows(templates):
    return [Example(t.format(a=a),a,'copy',a) for t in templates for a in SYMBOLS]

def pair_rows(pairs,templates):
    return [Example(t.format(a=a,b=b,q=q),a if q=='first' else b,'position',a+b+':'+q)
            for t in templates for a,b in pairs for q in ('first','second')]

def build(seed=42):
    # Hold out unordered pair as well as ordered pair (split by unordered pair).
    unordered=list(itertools.combinations(SYMBOLS,2)); random.Random(seed).shuffle(unordered)
    def both(xs): return [p for a,b in xs for p in ((a,b),(b,a))]
    train,dev,exam=both(unordered[:96]),both(unordered[96:108]),both(unordered[108:])
    sets={
        'train':copy_rows(COPY_TRAIN)+pair_rows(train,PAIR_TRAIN),
        'dev_pairs':pair_rows(dev,PAIR_TRAIN[:1]),
        'dev_form':copy_rows((COPY_DEV,))+pair_rows(train[:24],(PAIR_DEV,)),
        'exam_pairs':pair_rows(exam,PAIR_TRAIN[:1]),
        'exam_form':copy_rows((COPY_EXAM,))+pair_rows(train[24:48],(PAIR_EXAM,)),
        'exam_both':pair_rows(exam,(PAIR_EXAM,)),
    }
    seen=set()
    for key,rows in sets.items():
        prompts={r.prompt for r in rows}
        if len(prompts)!=len(rows) or seen & prompts: raise RuntimeError('Prompt leakage')
        seen.update(prompts)
    return sets

def fingerprint(sets): return digest({k:[asdict(r) for r in rows] for k,rows in sets.items()})

def train_probe(sets,seed):
    """Fixed in-training diagnostic subset; deliberately not an independent exam."""
    rng=random.Random(seed+700)
    rows=sets['train']
    return rng.sample([r for r in rows if r.family=='copy'],16)+rng.sample([r for r in rows if r.family=='position'],48)
