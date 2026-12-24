"""BR2D: frozen TRIL native semantic readout for contextual definition matching.
Offline diagnostic only. No POS prediction, new parameters, training or promotion.
"""
import argparse, collections, hashlib, itertools, json, random, re, time, zipfile
from pathlib import Path
import nexus014br2a as a

SEED=142004
# Authored diagnostic contrasts, not a held-out certification corpus.
CONTRASTS=[
 ('bat','a nocturnal flying mammal','a wooden implement used to hit a ball','A bat fluttered out of the cave at dusk.','He gripped the bat and hit the ball.'),
 ('crane','a long-necked bird that lives near water','a machine for lifting heavy objects','The crane caught a fish in the marsh.','The crane lifted the steel beam above the building.'),
 ('mouse','a small rodent with a long tail','a device that moves a computer pointer','The mouse hid beneath the cupboard and ate seeds.','She clicked the mouse to open the file.'),
 ('seal','a marine mammal with flippers','an official mark stamped on a document','The seal dove into the sea to catch fish.','The clerk pressed the seal onto the certificate.'),
 ('plant','a living organism that grows roots and leaves','a factory where goods are produced','The plant needs sunlight and water to grow.','Workers assemble engines at the plant.'),
 ('bank','land beside a river','an institution that holds and lends money','They sat on the bank watching the river flow.','He deposited his wages at the bank.'),
 ('bark','the outer covering of a tree','a sharp sound made by a dog','The bark peeled off the old trunk.','The loud bark woke the sleeping child.'),
 ('spring','a season between winter and summer','a coiled piece of metal that returns to shape','Flowers appeared in spring after the snow melted.','The spring compressed under the weight.'),
 ('glass','a hard transparent material','a container used for drinking','The broken window left pieces of glass on the floor.','He filled his glass with milk.'),
 ('letter','a written message sent to someone','a symbol in an alphabet','She posted the letter to her brother.','The first letter in the word is capitalized.'),
 ('book','a written work made of pages','to reserve something in advance','He read the book before bed.','We need to book a room for tonight.'),
 ('light','visible illumination','not heavy in weight','The light from the lamp filled the room.','The bag is light enough for a child to carry.'),
]

def pair(id,word,defs,examples,**meta):
    return dict(id=id,word=word,definitions=list(defs),examples=list(examples),**meta)

def authored():
    return [pair('authored:'+w,w,(d0,d1),(s0,s1)) for w,d0,d1,s0,s1 in CONTRASTS]

def curriculum_pairs(records,limit):
    groups=collections.defaultdict(list)
    for rs in records.values():
        for r in rs:
            if r['kind'] not in ('vocabulary','confused'): continue
            d=r['data']; w=a.norm(d.get('word','')); g=d.get('meaning','').strip(); s=d.get('example','').strip()
            if not w or not a.TOKEN.fullmatch(w) or not g or not s: continue
            if sum(a.norm(m.group())==w for m in a.TOKEN.finditer(s))!=1: continue
            groups[w].append((r,g,s,a.pos_family(d.get('part_of_speech',''))))
    candidates=[]
    for w,rs in sorted(groups.items()):
        # One pair per word, deterministic and without reference to model results.
        opts=[]
        for (r,g,s,p),(q,h,t,u) in itertools.combinations(sorted(rs,key=lambda x:x[0]['id']),2):
            if 'A1' not in (r['level'],q['level']) or a.norm(g)==a.norm(h) or a.norm(s)==a.norm(t): continue
            # Distinct text does not guarantee distinct senses. Keep this explicit.
            if set(words(g))==set(words(h)): continue
            opts.append(pair('source:'+w,w,(g,h),(s,t),record_ids=[r['id'],q['id']],levels=[r['level'],q['level']],pos=[p,u]))
        if opts:
            candidates.append(sorted(opts,key=lambda x: x['record_ids'])[0])
    rng=random.Random(SEED);rng.shuffle(candidates)
    return candidates[:limit],len(candidates)

def words(s): return [a.norm(m.group()) for m in a.TOKEN.finditer(s)]
def without_target(s,w): return ' '.join(x for x in words(s) if x!=w)
def overlap(s,g,w):
    x=set(words(s))-{w};y=set(words(g))-{w};return len(x&y)/max(1,len(x|y))
def decision(scores):
    if abs(scores[0]-scores[1])<=1e-6:return None
    return int(scores[1]>scores[0])
def assess(pairs,score):
    out=[]
    for p in pairs:
        mat=score(p)
        for i,row in enumerate(mat):
            if len(row)!=2 or not all(__import__('math').isfinite(x) for x in row):raise ValueError('invalid scores')
            out.append(dict(pair=p['id'],query=i,expected=i,pred=decision(row),scores=list(row)))
    n=len(out); k=sum(r['pred']==r['expected'] for r in out); abstain=sum(r['pred'] is None for r in out)
    return dict(n=n,correct=k,wrong=n-k-abstain,abstain=abstain,accuracy=k/n if n else None,pairs=len(pairs),pairs_both_correct=sum(all(r['pred']==r['expected'] for r in out[i:i+2]) for i in range(0,n,2)),rows=out)

def compare(base,other):
    if [(r['pair'],r['query']) for r in base['rows']]!=[(r['pair'],r['query']) for r in other['rows']]:raise ValueError('unaligned rows')
    b=[r['pred']==r['expected'] for r in base['rows']];c=[r['pred']==r['expected'] for r in other['rows']]
    return dict(gained=sum(not x and y for x,y in zip(b,c)),lost=sum(x and not y for x,y in zip(b,c)),net=sum(c)-sum(b),changed=sum(x['pred']!=y['pred'] for x,y in zip(base['rows'],other['rows'])))

def self_test():
    def r(id,g,s,pos='noun',level='A1'):
        return dict(id=id,kind='vocabulary',level=level,data=dict(word='book',meaning=g,example=s,part_of_speech=pos))
    ps,n=curriculum_pairs({'x':[r('1','written pages','I read a book'),r('2','reserve a room','I book a room','verb','A2')]},10)
    p=authored(); z=assess(p,lambda q:[[1.,0.],[0.,1.]]);t=assess(p,lambda q:[[0.,0.],[0.,0.]])
    checks=[n==1,ps[0]['record_ids']==['1','2'],len(p)==12,len({q['id'] for q in p})==12,decision([0,0]) is None,decision([0,1])==1,decision([1,0])==0,z['correct']==24,z['pairs_both_correct']==12,t['abstain']==24,compare(t,z)['gained']==24,compare(z,t)['lost']==24,without_target('The BOOK is new.','book')=='the is new',overlap('a cat','a cat','cat')==1,assess([],lambda q:[])['accuracy'] is None]
    for i,c in enumerate(checks,1):
        if not c:raise AssertionError(f'fixture {i}')
    return dict(passed=len(checks),total=len(checks))

def model_digest(model):
    h=hashlib.sha256()
    for k,t in model.state_dict().items():h.update(k.encode());h.update(t.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()

def neural(model,pairs,device,native,torch,mode):
    texts=[]
    for p in pairs:
        qs=p['examples'] if mode=='full' else [without_target(s,p['word']) for s in p['examples']] if mode=='masked' else [p['word']]*2
        texts+=p['definitions']+qs
    if not texts:return assess([],lambda p:[])
    # Native 014A readout, batched to bound working memory.
    v=torch.cat([native(model,texts[i:i+64],device) for i in range(0,len(texts),64)])
    scores={p['id']:(v[i*4+2:i*4+4]@v[i*4:i*4+2].T).tolist() for i,p in enumerate(pairs)}
    return assess(pairs,lambda p:scores[p['id']])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--br2c',type=Path,default=Path('runs/NEXUS-014BR2C'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR2D'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--limit',type=int,default=150);p.add_argument('--self-test',action='store_true');args=p.parse_args()
    tests=self_test();print('SELF-TEST',tests,flush=True)
    if args.self_test:return
    if not 1<=args.limit<=300:raise ValueError('limit must be 1..300')
    hashes={n:a.digest(args.baseline/n) for n in a.EXPECTED};prior=json.loads((args.br2c/'summary.json').read_text(encoding='utf-8-sig'))
    if hashes!=a.EXPECTED or prior['baseline_hashes']!=hashes or prior['technical_status']!='TRIAGE_COMPLETED':raise ValueError('baseline/BR2C mismatch')
    import torch
    import nexus014a as academy
    from nexus.learning import setup,device_for
    device=device_for(args.device);setup(SEED,device,threads=2)
    src1=academy.Archive(args.reports,'NEXUS-013DAR1',args.r1_report);src2=academy.Archive(args.reports,'NEXUS-013DAR2',args.r2_report)
    models={'r1':academy.cart.encode_model(src1.checkpoint('progressive_hier/composition.pt')['state'],device),'r2':academy.cart.encode_model(src2.checkpoint('direct_candidate.pt')['state'],device)}
    before={k:model_digest(m) for k,m in models.items()}
    for m in models.values():m.requires_grad_(False);m.eval()
    records=json.loads((args.baseline/'teaching_records.json').read_text(encoding='utf-8-sig'));source,eligible=curriculum_pairs(records,args.limit)
    # No truncation or fabricated inputs for oversized native encoder requests.
    def valid(q):return all(0<len(academy.r1.tokenize(s))<=academy.r1.TOKENS for s in q['definitions']+q['examples']+[without_target(s,q['word']) for s in q['examples']])
    excluded=[q['id'] for q in source if not valid(q)];source=[q for q in source if valid(q)]
    suites={'authored':authored(),'curriculum_source_alignment':source};results={};details={}
    for name,pairs in suites.items():
        out={'lexical_overlap':assess(pairs,lambda q:[[overlap(s,g,q['word']) for g in q['definitions']] for s in q['examples']])}
        for k,m in models.items():
            for mode in ('full','masked','word_only'):
                out[k+'_'+mode]=neural(m,pairs,device,academy.native_vectors,torch,mode)
            # Same score rows, opposite query contexts: counterfactual, not a new inference.
            full=out[k+'_full'];mat={q['id']:[r['scores'] for r in full['rows'] if r['pair']==q['id']][::-1] for q in pairs}
            out[k+'_swapped_context']=assess(pairs,lambda q:mat[q['id']])
        results[name]={'arms':{k:{x:y for x,y in z.items() if x!='rows'} for k,z in out.items()},'comparisons':{k:compare(out['lexical_overlap'],z) for k,z in out.items() if k!='lexical_overlap'},'context_effect':{k:compare(out[k+'_word_only'],out[k+'_full']) for k in models}}
        # Real source sentences/definitions remain local; share only IDs and scores.
        details[name]={'pairs':pairs,'arms':out};print(name,results[name],flush=True)
    after={k:model_digest(m) for k,m in models.items()}
    if after!=before or hashes!={n:a.digest(args.baseline/n) for n in a.EXPECTED}:raise ValueError('frozen state changed')
    # Archive/raw files read by 014A have tracked SHA-256 values.
    inputs={**src1.inputs,**src2.inputs}
    if any(a.digest(Path(path))!=digest for path,digest in inputs.items()):raise ValueError('checkpoint source changed')
    summary=dict(stage='NEXUS-014BR2D',technical_status='EXECUTED',self_test=tests,device=str(device),baseline_hashes=hashes,checkpoint_source_hashes=inputs,model_hashes_before=before,model_hashes_after=after,eligible_source_words=eligible,source_pairs_tested=len(source),excluded_oversized_or_empty_mask=excluded,results=results,neural_inference_performed=True,training_performed=False,acquisition_performed=False,mastery_inferred=False,cognitive_integration='NATIVE_SEMANTIC_READOUT_DIAGNOSTIC',limitations=['R1/R2 native head similarity is not a POS or sense decoder.','Authored contrasts are diagnostic, not independently held-out; overlap with historical data not excluded.','Source alignment is weak supervision, not verified contextual gold; distinct definitions can overlap in meaning.','No automatic curriculum updates or recovery claim.','Word-only and swapped context controls probe sensitivity, not causal localization.'])
    args.run.mkdir(parents=True,exist_ok=False);a.write(args.run/'summary.json',summary);a.write(args.run/'details_local.json',details)
    share={k:{'pairs':[{x:y for x,y in q.items() if x not in ('definitions','examples')} for q in z['pairs']],'arms':z['arms']} for k,z in details.items()};a.write(args.run/'diagnostic_scores.json',share)
    report=args.run.parent/f'{args.run.name}_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','diagnostic_scores.json'):z.write(args.run/n,n)
        z.write(Path(__file__),'source/nexus014br2d.py')
    print('REPORT',report,flush=True)
if __name__=='__main__':main()
