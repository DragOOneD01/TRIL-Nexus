"""013B: evidence-grounded curriculum construction, no training or network.
Diagnose a frozen 011 parser and 013A graph solver independently; build a
bounded controlled-English geographic query curriculum from replayed evidence.
The planner, grammar and teacher are explicit, not learned autonomous pedagogy.
"""
import argparse, itertools, json, random, re, time, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import torch
import nexus013a as a13
import nexus011 as sem
from nexus.checkpoint import file_hash, write_json, load
from nexus.learning import setup, device_for
from nexus003 import mem, reset_mem

ROOT=Path(__file__).resolve().parent
r9=a13.r9
PARSER_PATH='NEXUS-011/factorized/selected.pt'
PARSER_SHA='88e94b4313773bf2111797452987aa937bda677a35e7eba232dcf5e5343adedd'
FAMILIES=('legacy','distance','reachability','within','unsupported')
# Each split has genuinely distinct normalized templates. The two orientations
# are explicit in labels, never inferred from the answer or country identity.
GRAMMAR={
 'legacy':{
 'diagnostic':[("start with {a}.|finish at {b}.",12)],
 'train':[("begin at {a}.|use {b} as the goal.",12),("the start is {a}.|the goal is {b}.",12)],
 'dev':[("use {a} as the start.|find the distance to {b}.",12)],
 'exam':[("find the distance to {b}.|start with {a}.",21)]},
 'distance':{
 'diagnostic':[("what is the minimum number of land borders from {a} to {b}?",12)],
 'train':[("how many borders must be crossed from {a} to {b}?",12),("to {b} from {a}, how many borders are needed?",21),("give the shortest border distance from {a} to {b}.",12),("what is the border distance to {b} starting at {a}?",21)],
 'dev':[("count the fewest border crossings from {a} to {b}.",12),("to reach {b} when leaving {a}, what is the minimum border count?",21)],
 'exam':[("starting in {a}, what is the least number of land boundaries to reach {b}?",12),("what is the smallest number of land boundaries to enter {b} when starting in {a}?",21)]},
 'reachability':{
 'diagnostic':[("can i reach {b} over land from {a}?",21)],
 'train':[("is there a land route from {a} to {b}?",12),("can {b} be reached by land starting in {a}?",21),("does a chain of borders connect {a} to {b}?",12),("to get to {b} from {a}, is a land path possible?",21)],
 'dev':[("is {b} accessible by land if i leave {a}?",21),("from {a}, is it possible to reach {b} on land?",12)],
 'exam':[("can a sequence of land boundaries take me from {a} into {b}?",12),("can i arrive in {b} without leaving land after departing {a}?",21)]},
 'within':{
 'diagnostic':[("can i go from {a} to {b} in at most {k} border crossings?",12)],
 'train':[("is {b} within {k} land borders of {a}?",21),("can {a} reach {b} with no more than {k} crossings?",12),("from {a} to {b}, are {k} borders enough?",12),("to {b} from {a}, is a limit of {k} borders sufficient?",21)],
 'dev':[("does a land path from {a} to {b} cross at most {k} borders?",12),("can i reach {b} leaving {a} with a maximum of {k} crossings?",21)],
 'exam':[("would a budget of {k} land boundaries suffice to travel from {a} into {b}?",12),("is arrival in {b} from {a} possible using {k} or fewer land boundaries?",21)]},
 'unsupported':{
 'diagnostic':[("what is the flight time from {a} to {b}?",12)],
 'train':[("what is the driving cost from {a} to {b}?",12),("which is wealthier, {a} or {b}?",12),("give the air distance between {a} and {b}.",12),("tell me the visa rules for {b} from {a}.",21)],
 'dev':[("what is the railway fare from {a} to {b}?",12),("which has a larger population, {a} or {b}?",12)],
 'exam':[("how long is a flight between {a} and {b}?",12),("what is the road length in kilometers from {a} to {b}?",12)]}}
SPLITS=('diagnostic','train','dev','exam')
SEED=138013


def restore(root):
    """Verify raw snapshots, parsed facts and complete scope ledger; no network."""
    m=json.loads((root/'memory.json').read_text(encoding='utf-8'))
    if m.get('schema')!=1 or set(m['sources'])!=set(a13.CATALOG):raise ValueError('two-source 013A memory required')
    known={}; hashes={}
    for s,meta in m['sources'].items():
        p=root/f'{s}.snapshot';f=root/f'{s}.facts.json';prov=json.loads((root/f'{s}.provenance.json').read_text(encoding='utf-8'))
        if p.stat().st_size>a13.LIMIT:raise ValueError('snapshot too large')
        data=p.read_bytes();h=a13.sha(data)
        if meta['url']!=a13.url(s) or prov['url']!=a13.url(s) or prov['source']!=s or prov['bytes']!=len(data) or h!=meta['snapshot_sha256'] or h!=prov['sha256'] or file_hash(f)!=meta['facts_sha256']:raise ValueError('memory hash/provenance mismatch '+s)
        parsed=a13.parse(s,data)
        if json.loads(json.dumps(parsed))!=json.loads(f.read_text(encoding='utf-8')):raise ValueError('parsed facts mismatch '+s)
        known[s]=a13.with_index(parsed);hashes[s]=h
    if {n:a13.reconcile(s,known) for n,s in a13.SCOPES.items()}!=m['scopes']:raise ValueError('ledger mismatch')
    return known,hashes


def pair_splits(seed):
    pairs=sorted({tuple(sorted(p)) for scope in a13.SCOPES.values() for p in itertools.combinations(scope,2)})
    random.Random(seed).shuffle(pairs)
    # Global pair split prevents mixed scope from repeating a pair across splits.
    return {p:'diagnostic' if i%10<1 else 'train' if i%10<6 else 'dev' if i%10<8 else 'exam' for i,p in enumerate(pairs)}


def alias_table(root):
    data=json.loads((root/'countries.snapshot').read_text(encoding='utf-8-sig'))
    needed=set(itertools.chain.from_iterable(a13.SCOPES.values()));out={}
    for r in data:
        c=r['cca2'];n=r.get('name',{}).get('common','')
        if c in needed:out[c]=n.lower() if isinstance(n,str) and re.fullmatch('[A-Za-z]+',n) else 'country'+c.lower()
    if set(out)!=needed or len(set(out.values()))!=len(out):raise ValueError('ambiguous country aliases')
    return out


def roster(scope,aliases):
    ns=[aliases[c] for c in scope];return tuple(ns+['zzunused'+chr(97+i) for i in range(16-len(ns))])


def program(family,a,b,k=None):
    if family=='unsupported':return {'op':'reject'}
    x={'op':'distance' if family=='legacy' else family,'start':a,'goal':b}
    if family=='within':x['limit']=k
    return x


def make_rows(aliases,seed=SEED):
    rng=random.Random(seed);splits=pair_splits(seed);out={s:[] for s in SPLITS}
    for scope,cs in a13.SCOPES.items():
        for a,b in itertools.combinations(cs,2):
            split=splits[tuple(sorted((a,b)))];ns=roster(cs,aliases)
            for family in FAMILIES:
                for i,(t,order) in enumerate(GRAMMAR[family][split]):
                    for x,y in ((a,b),(b,a)):
                        k=rng.randrange(1,5);text=t.format(a=aliases[x],b=aliases[y],k=k);parts=text.split('|')
                        p=program(family,x,y,k);label='reject' if family=='unsupported' else p['op']+str(order)
                        rid=f'{rng.getrandbits(128):032x}'
                        out[split].append(dict(id=rid,scope=scope,pair=tuple(sorted((x,y))),family=family,parts=parts,roster=ns,entity_codes=list(cs),template=t,label=label,program=p))
    for s in SPLITS:rng.shuffle(out[s])
    return out


def public(row):return {k:row[k] for k in ('id','scope','parts','roster','entity_codes')}


def old_parse(model,rows,d):
    # The existing 011 compiler has start and goal clauses, not full geographic
    # question intents. Use its actual outputs; no new parsing heuristic.
    flat=[sem.Utterance(p,tuple(r['roster'])) for r in rows for p in r['parts']]
    preds=sem.predict(model,flat,d,.8);offset=0;out=[]
    for r in rows:
        slots={};valid=True;details=[]
        for text,(role,conf) in zip(r['parts'],preds[offset:offset+len(r['parts'])]):
            _,ms=sem.tokens(text,tuple(r['roster']));details.append(dict(role=role,confidence=conf))
            if role not in ('start','goal') or len(ms)!=1 or role in slots:valid=False;continue
            j=r9.IDX[ms[0]]
            if j>=len(r['entity_codes']):valid=False;continue
            slots[role]=r['entity_codes'][j]
        offset+=len(r['parts'])
        result=dict(op='distance',**slots) if valid and set(slots)=={'start','goal'} and slots['start']!=slots['goal'] else {'op':'reject'}
        out.append((result,details))
    return out


def teacher_worlds(known):
    result={}
    for scope,cs in a13.SCOPES.items():
        mapping=dict(zip(cs,r9.SYMBOLS));lo,hi=a13.bounds(a13.reconcile(cs,known),mapping)
        result[scope]=(mapping,lo,hi)
    return result


def distance_pair(worlds,scope,a,b):
    m,lo,hi=worlds[scope];return tuple(r9.r7.teacher(es,m[a])[r9.IDX[m[b]]] for es in (lo,hi))


def answer(op,ds,limit=None):
    if op=='reject':return {'status':'unsupported'}
    if a13.ABSTAIN in ds:return {'status':'unknown'}
    if op=='distance':v=ds
    elif op=='reachability':v=tuple(x!=a13.UNREACH for x in ds)
    elif op=='within':
        if not isinstance(limit,int) or not 1<=limit<=4:raise ValueError('invalid limit')
        v=tuple(x!=a13.UNREACH and x<=limit for x in ds)
    else:raise ValueError('unknown op')
    if v[0]!=v[1]:return {'status':'unknown'}
    return {'status':'supported','value':'unreachable' if op=='distance' and v[0]==a13.UNREACH else v[0]}


def grounding(row,worlds):
    p=row['program']
    if p['op']=='reject':return {'status':'unsupported'}
    ds=distance_pair(worlds,row['scope'],p['start'],p['goal']);return answer(p['op'],ds,p.get('limit'))


def select_curriculum(diag,core_accuracy):
    stats={f:dict(total=0,correct=0,rejected=0,wrong_accept=0) for f in FAMILIES}
    for r in diag:
        s=stats[r['family']];s['total']+=1;s['correct']+=r['prediction']==r['program'];s['rejected']+=r['prediction']['op']=='reject';s['wrong_accept']+=r['prediction']['op']!='reject' and r['prediction']!=r['program']
    lessons=[]
    for f,s in stats.items():
        if not s['total']:raise ValueError('empty diagnostic family')
        score=s['correct']/s['total'];kind='repair' if score<.95 or s['wrong_accept'] else 'retention'
        lessons.append(dict(family=f,kind=kind,accuracy=score,priority=(1-score)*100+10*s['wrong_accept']/s['total'],target=.95,reason='measured parser gap' if kind=='repair' else 'preserve measured competency'))
    lessons.sort(key=lambda x:(x['kind']!='repair',-x['priority'],x['family']))
    return dict(lessons=lessons,diagnostic_statistics=stats,core_accuracy=core_accuracy,action='prepare_semantic_candidate' if core_accuracy>=.99 else 'diagnose_core_before_training',promotion_authorized=False,weight_updates=0)


def validate_splits(rows):
    seen_pair={};seen_template={};ids=set()
    for split,rr in rows.items():
        if not rr or {r['family'] for r in rr}!=set(FAMILIES):raise ValueError('incomplete split')
        for r in rr:
            if r['id'] in ids:raise ValueError('duplicate id')
            ids.add(r['id']);p=r['program']; pair=tuple(r['pair']);t=r['template']
            if seen_pair.setdefault(pair,split)!=split or seen_template.setdefault(t,split)!=split:raise ValueError('split leakage')
            if r['label']!='reject':
                p=r['program']; names=dict(zip(r['entity_codes'],r['roster'])); a,b=names[p['start']],names[p['goal']]; mentions=[w for w in re.findall('[a-z]+',' '.join(r['parts'])) if w in r['roster']]
                if mentions!=([a,b] if r['label'].endswith('12') else [b,a]):raise ValueError('ambiguous entity mentions or template orientation')
            if 'program' in public(r) or 'label' in public(r) or 'family' in public(r) or 'pair' in public(r):raise ValueError('public label leak')
    return True


def parser_load(path,d,diagnostic):
    model=sem.make_parser('factorized').to(d)
    if not diagnostic:
        if file_hash(path)!=PARSER_SHA:raise ValueError('011 parser checkpoint mismatch')
        cp=load(path)
        if cp['vocab']!=sem.VOC or tuple(cp['labels'])!=sem.LABELS or cp['architecture']!='factorized':raise ValueError('parser schema mismatch')
        model.load_state_dict(cp['model'])
    return model.requires_grad_(False).eval()


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',type=Path,default=Path('runs/NEXUS-013B'));ap.add_argument('--replay-from',type=Path,default=Path('runs/NEXUS-013A'));ap.add_argument('--checkpoints',type=Path,default=Path('runs'));ap.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');ap.add_argument('--eval-batch',type=int,default=8);ap.add_argument('--audit-only',action='store_true');ap.add_argument('--diagnostic-oracle',action='store_true',help='exact solver and random parser; never production PASS');args=ap.parse_args(argv);args.small=False
    if args.eval_batch<1:ap.error('invalid batch')
    if args.diagnostic_oracle and args.audit_only:ap.error('choose one diagnostic mode')
    d=device_for(args.device);setup(SEED,d);start=time.perf_counter();reset_mem(d);hashes={};models=None
    if args.audit_only:
        rows=make_rows({c:'country'+c.lower() for c in set(itertools.chain.from_iterable(a13.SCOPES.values()))});assert validate_splits(rows);parser=parser_load(None,d,True);assert len(old_parse(parser,[public(r) for r in rows['diagnostic'][:8]],d))==8;print('AUDIT PASS',flush=True);return
    known,source_hashes=restore(args.replay_from);aliases=alias_table(args.replay_from);rows=make_rows(aliases);validate_splits(rows)
    if not args.diagnostic_oracle:models,hashes,_=r9.load_models(args,d)
    parser_path=args.checkpoints/PARSER_PATH;parser=parser_load(parser_path,d,args.diagnostic_oracle)
    if not args.diagnostic_oracle:hashes['semantic']=file_hash(parser_path)
    knowledge_gaps={n:dict(total=len(l),unknown=sum(x['state']=='unknown' for x in l),conflicts=sum(x['conflict'] for x in l)) for n,scope in a13.SCOPES.items() for l in [a13.reconcile(scope,known)]}
    legacy=sem.examples(SEED+1701,'exam',260);legacy_pred=sem.predict(parser,legacy,d,.8);legacy_score=sem.score(legacy,legacy_pred)['all']
    worlds=teacher_worlds(known);p0=old_parse(parser,[public(r) for r in rows['diagnostic']],d)
    diag=[dict(r,prediction=p,parser_details=det,grounding=grounding(r,worlds)) for r,(p,det) in zip(rows['diagnostic'],p0)]
    # Test the graph core on diagnostic pairs only, no curriculum answers exposed.
    pairs=sorted({(r['scope'],*r['pair']) for r in rows['diagnostic']});jobs=[];gold=[]
    for scope,a,b in pairs:
        m,lo,hi=worlds[scope];gold.extend(distance_pair(worlds,scope,a,b))
        for edges in (lo,hi):jobs.append(r9.r7.Input(scope,edges,m[a],m[b],'curriculum_diagnostic',len(m),'base'))
    pred=a13.solve(models,jobs,d,args.eval_batch,args.diagnostic_oracle)
    if len(pred)!=len(gold):raise RuntimeError('incomplete core diagnostic')
    acc=sum(x==y for x,y in zip(pred,gold))/len(gold);plan=select_curriculum(diag,acc);plan['legacy_semantic_diagnostic']=legacy_score;plan['knowledge_gaps']=knowledge_gaps;plan['knowledge_action']='seek_independent_evidence_before_factual_training' if any(s['unknown'] for s in knowledge_gaps.values()) else 'no_unresolved_pairs_in_current_scopes'
    if not args.diagnostic_oracle and legacy_score['correct']<.98*legacy_score['total']:plan['action']='diagnose_legacy_before_training'
    # Preserve unsupported-intent rejection and legacy competence as controls.
    selected={x['family'] for x in plan['lessons'] if x['kind']=='repair'}|{'legacy','unsupported'}
    root=args.run;root.mkdir(parents=True,exist_ok=False)
    r9.jsonl(root/'legacy_semantic_diagnostic.jsonl',[dict(text=r.text,roster=r.roster,expected=r.label,prediction=p,confidence=c) for r,(p,c) in zip(legacy,legacy_pred)]);r9.jsonl(root/'diagnostic.jsonl',diag);r9.jsonl(root/'core_diagnostic.jsonl',[dict(scope=j.group,edges=j.edges,start=j.start,goal=j.goal,prediction=p,expected=g) for j,p,g in zip(jobs,pred,gold)])
    write_json(root/'curriculum.json',dict(plan,selected=sorted(selected),source_hashes=source_hashes,aliases=aliases,policy='No training; lesson selection uses diagnostic split only. Explicit grammar and deterministic planner.'))
    stats={}
    for split in ('train','dev','exam'):
        rr=[r for r in rows[split] if split!='train' or r['family'] in selected];inputs=[public(r) for r in rr];labels=[dict(id=r['id'],label=r['label'],program=r['program'],family=r['family'],grounding=grounding(r,worlds)) for r in rr]
        # For unknown evidence, the semantic program is still teachable; never fabricate the answer.
        r9.jsonl(root/f'{split}_inputs.jsonl',inputs);r9.jsonl(root/f'{split}_labels.jsonl',labels)
        stats[split]=dict(count=len(rr),families=dict(Counter(r['family'] for r in rr)),grounding=dict(Counter(x['grounding']['status'] for x in labels)),distinct_pairs=len({tuple(r['pair']) for r in rr}),templates=len({r['template'] for r in rr}))
    known2,h2=restore(args.replay_from)
    for k,h in hashes.items():
        path=parser_path if k=='semantic' else args.checkpoints/r9.CHECKPOINTS[k]
        if file_hash(path)!=h:raise RuntimeError('checkpoint changed '+k)
    checks=dict(memory_unchanged=h2==source_hashes,core_accuracy=acc>=.99,legacy_semantics=legacy_score['correct']>=.98*legacy_score['total'],split_isolation=True,all_families_covered=all(set(stats[s]['families'])==set(FAMILIES) for s in ('dev','exam')),no_training=True,checkpoints_unchanged=True,diagnosed_gap=any(x['kind']=='repair' for x in plan['lessons']),grounded_examples=stats['train']['grounding'].get('supported',0)>0)
    sources={f.relative_to(ROOT).as_posix():file_hash(f) for f in itertools.chain(ROOT.glob('*.py'),ROOT.glob('*.json'),(ROOT/'nexus').rglob('*.py'),(ROOT/'tests').rglob('*.py')) if f.is_file()}
    write_json(root/'manifest.json',dict(seed=SEED,device=str(d),checkpoints=hashes,source_hashes=sources,memory_hashes=source_hashes,diagnostic_oracle=args.diagnostic_oracle,network_requests=0))
    summary=dict(pass_all=not args.diagnostic_oracle and len(hashes)==5 and all(checks.values()),technical_pass=all(v for k,v in checks.items() if not(args.diagnostic_oracle and k=='legacy_semantics')),checks=checks,plan=plan,datasets=stats,diagnostic_count=len(diag),core_predictions=len(pred),seconds=time.perf_counter()-start,memory=mem(d),output_hashes={f.name:file_hash(f) for f in root.iterdir() if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'{root.name}_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.iterdir()):
            if f.is_file():z.write(f,f.name)
        for k in sources:z.write(ROOT/k,'source/'+k)
    print('PLAN',json.dumps(plan),'DATASETS',stats,'CHECKS',checks,'REPORT',report,'PASS',summary['pass_all'],flush=True)
if __name__=='__main__':main()
