"""014C: restore the 011 language interface and execute frozen 012R6 reasoning.
Narrow first lesson: directed-road English using the existing 011 vocabulary.
No semantic encoder training, new parameters, network, or core modifications.
"""
import argparse, collections, hashlib, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace

# Each pair gives both directions, with a and b being the semantic source and
# destination. The second clause puts the destination first. Different syntax
# families are assigned to Train, Dev and Exam before any inference.
BANK={
 'train':[
 ('the road goes from {a} to {b}.','the road goes to {b} from {a}.'),
 ('there is a road from {a} to {b}.','there is a road to {b} from {a}.'),
 ('the road from {a} ends at {b}.','the road to {b} begins at {a}.'),
 ('from {a} to {b} the road goes.','to {b} from {a} the road goes.'),
 ('the road begins at {a} and ends at {b}.','the road ends at {b} and begins at {a}.'),
 ('the road goes from {a} and ends at {b}.','the road goes to {b} and begins at {a}.'),
 ],
 'dev':[
 ('from {a} to {b} there is a road.','to {b} from {a} there is a road.'),
 ('from {a} the road goes to {b}.','to {b} the road goes from {a}.'),
 ('the road begins at {a} and goes to {b}.','the road ends at {b} and goes from {a}.'),
 ('{a} is the source and {b} the target of the road.','{b} is the target and {a} the source of the road.'),
 ],
 'exam':[
 ('a road goes from {a} to {b}.','a road goes to {b} from {a}.'),
 ('from {a} there is a road to {b}.','to {b} there is a road from {a}.'),
 ('the road from {a} goes to {b}.','the road to {b} goes from {a}.'),
 ('the road from {a} is to {b}.','the road to {b} is from {a}.'),
 ('{a} is the source of the road to {b}.','{b} is the target of the road from {a}.'),
 ('from {a} begins the road to {b}.','at {b} ends the road from {a}.'),
 ]}
# Negative examples teach abstention, NOT a reverse edge or a new truth value.
NEG={
 'train':('there is no road from {a} to {b}.','the road does not go from {a} to {b}.','the road does not go to {b} from {a}.','it is not true that the road goes from {a} to {b}.','the road does not go from {a} and end at {b}.','there is no road to {b} from {a}.'),
 'dev':('from {a} to {b} there is no road.','to {b} from {a} there is no road.','from {a} the road does not go to {b}.','to {b} the road does not go from {a}.'),
 'exam':('from {a} there is no road to {b}.','to {b} there is no road from {a}.','it is not true that there is a road from {a} to {b}.','it is not true that there is a road to {b} from {a}.','the road from {a} does not go to {b}.','the road to {b} does not go from {a}.')}
# Replace two less natural / OOV templates without changing split membership.
BANK['exam'][3]=('a road from {a} goes to {b}.','a road to {b} goes from {a}.')
NEG['train']=tuple(x for x in NEG['train'] if 'end at' not in x)
# Fresh remediation constructions, not renamed copies of an existing clause.
BANK['train'].extend([
 ('there is a road that goes from {a} to {b}.','there is a road that goes to {b} from {a}.'),
 ('there is a road that begins at {a} and ends at {b}.','there is a road that ends at {b} and begins at {a}.'),
 ('the road that goes from {a} ends at {b}.','the road that goes to {b} begins at {a}.'),
 ('a road begins at {a} and ends at {b}.','a road ends at {b} and begins at {a}.'),
 ('{a} is the start of the road to {b}.','{b} is the goal of the road from {a}.'),
 ('the start of the road is {a} and the goal is {b}.','the goal of the road is {b} and the start is {a}.'),
 ('there is a road from the source {a} to the target {b}.','there is a road to the target {b} from the source {a}.'),
 ('a road from {a} ends at {b}.','a road to {b} begins at {a}.'),
 ('the road goes from the source {a} to {b}.','the road goes to the target {b} from {a}.'),
 ('a road goes from {a} and ends at {b}.','a road goes to {b} and begins at {a}.'),
 ])
NEG['train']+=('there is no road that goes from {a} to {b}.','there is no road that goes to {b} from {a}.','a road does not go from {a} to {b}.','a road does not go to {b} from {a}.','it is not true that a road goes from {a} to {b}.','it is not true that a road goes to {b} from {a}.','there is no road that begins at {a} and ends at {b}.','there is no road that ends at {b} and begins at {a}.','the road does not go from the source {a} to {b}.','the road does not go to the target {b} from {a}.')
SEED=141401
THRESHOLD=.8

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def curriculum(lang):
    rng=random.Random(SEED); data={l:{} for l in ('direction','negation')}; patterns={}
    for split in ('train','dev','exam'):
        for lesson in data:
            rows=[]
            templates=[(t,'G'+str(o)) for pair in BANK[split] for t,o in zip(pair,(12,21))] if lesson=='direction' else [(t,'reject') for t in NEG[split]]
            for i,(t,label) in enumerate(templates):
                ns=lang.names(rng,split);a,b=rng.sample(ns,2);text=t.format(a=a,b=b);q=lang.Clause(text,ns,label,lesson)
                x,_=lang.encode(text,ns);require(x is not None,'OOV or invalid curriculum: '+text)
                key=tuple(x);require(key not in patterns,'duplicate normalized pattern '+text);patterns[key]=(lesson,split)
                rows.append(q)
            data[lesson][split]=rows
    return data,patterns

def unique(lang,rows):
    out={}
    for q in rows:
        x,_=lang.encode(q.text,q.roster)
        if x is None:continue
        key=tuple(x)
        if key in out:require(out[key].label==q.label,'contradictory old curriculum')
        else:out[key]=q
    return list(out.values())

def score(lang,model,rows,d):
    pred=lang.predict(model,rows,d,THRESHOLD); by=collections.defaultdict(lambda:[0,0]); details=[]
    for q,(label,confidence) in zip(rows,pred):
        by[q.label][0]+=int(label==q.label);by[q.label][1]+=1
        details.append(dict(text=q.text,expected=q.label,prediction=label,confidence=confidence,correct=label==q.label))
    return dict(total=len(rows),correct=sum(x['correct'] for x in details),wrong_accept=sum(x['prediction']!='reject' and not x['correct'] for x in details),per_label=dict(by),details=details)

def mastered(s):
    return s['total']>0 and s['correct']/s['total']>=.90 and all(c/n>=.80 for c,n in s['per_label'].values()) and s['wrong_accept']==0

def snapshot(m):return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}

def train(lang,model,data,old_train,old_dev,d,a,report):
    import torch
    from torch.nn import functional as F
    base=snapshot(model);teacher=lang.make_parser('factorized').to(d);teacher.load_state_dict(base);teacher.eval().requires_grad_(False)
    model.requires_grad_(True);rng=random.Random(SEED+1);prior=score(lang,teacher,old_dev,d);report['legacy_dev_baseline']=prior
    report['education']=[];seen=[];updates=0;last=base
    def legacy_ok(s):
        return s['correct']>=prior['correct'] and s['wrong_accept']<=prior['wrong_accept'] and all(s['per_label'][k][0]>=v[0] for k,v in prior['per_label'].items())
    for lesson in data:
        opt=torch.optim.AdamW(model.parameters(),lr=a.lr,weight_decay=.01,foreach=False);streak=0;passed=False;history=[]
        active=data[lesson]['train'];previous=[q for l in seen for q in data[l]['train']];blocksize=8 if lesson=='direction' else 4;blocks=[active[i:i+blocksize] for i in range(0,len(active),blocksize)];taught=[]
        # Dev failure determines whether to teach again, never which Dev sentence
        # enters training. Different training construction order each round.
        for round_id in range(min(a.rounds,len(blocks))+1):
            dev={l:score(lang,model,data[l]['dev'],d) for l in [*seen,lesson]};ret=score(lang,model,old_dev,d)
            ok=all(mastered(s) for s in dev.values()) and legacy_ok(ret);streak=streak+1 if ok else 0
            history.append(dict(round=round_id,updates=updates,streak=streak,dev=dev,legacy_dev=ret))
            print('LESSON',lesson,'ROUND',round_id,'DEV',[(k,v['correct'],v['total']) for k,v in dev.items()],'RETENTION',ret['correct'], '/',ret['total'],'STREAK',streak,flush=True)
            if streak>=2 or (round_id==0 and ok):passed=True;break
            if round_id==min(a.rounds,len(blocks)):break
            # One exposure to each new current pattern, no repeated current
            # examples. If the pool is exhausted, stop rather than memorize.
            # A second successful check follows fresh consolidation material.
            ordered=list(blocks[round_id]);rng.shuffle(ordered);taught.extend(ordered)
            # Replay unique previous lesson patterns and a bounded legacy sample.
            replay=list(old_train);rng.shuffle(replay);replay=replay[:max(48,len(ordered)*2)]
            chunks=[ordered[i:i+8] for i in range(0,len(ordered),8)]
            for ix,chunk in enumerate(chunks):
                old=replay[ix::len(chunks)]+previous[ix::len(chunks)]
                rows=chunk+old;ids,x=lang.tensorize(rows,d);require(len(ids)==len(rows),'invalid training encoding')
                y=torch.tensor([lang.LABELS.index(q.label) for q in rows],device=d)
                model.train();opt.zero_grad(set_to_none=True);loss=model.loss(x,y)
                if old:
                    with torch.no_grad():target=teacher(x[len(chunk):]).softmax(-1)
                    loss=loss+F.kl_div(model(x[len(chunk):]).log_softmax(-1),target,reduction='batchmean')
                require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step();updates+=1
        report['education'].append(dict(lesson=lesson,promoted=passed,history=history,unique_train_patterns=len(active),unique_exposed=len(taught)))
        if not passed:
            model.load_state_dict(last);break
        last=snapshot(model);seen.append(lesson)
    model.eval().requires_grad_(False);report['updates']=updates;report['all_lessons_mastered']=len(seen)==len(data)
    return teacher,base

def old_rows(lang):
    # Original 011 generator, with normalized duplicates removed, not thousands
    # of renamed copies. Reuse its original split/construction policy.
    return (unique(lang,lang.examples(141302,'train',8192)),unique(lang,lang.examples(141303,'dev',1040)),unique(lang,lang.examples(141304,'exam',2080)))

def case_from(r,c):
    def records(xs):return tuple(r.Record(card=r.Card(**x['card']),claim=x['claim']) for x in xs)
    return r.Case(id=c['id'],family=c['family'],initial=records(c['initial']),reserve=records(c['reserve']),truth=c['truth'],latent=tuple(tuple(x) for x in c['latent']))

def graph_from(g):return dict(g,worlds=[tuple(tuple(e) for e in w) for w in g['worlds']],edges=[tuple(e) for e in g['edges']],disputed=[tuple(e) for e in g['disputed']])

def render(lang,g,seed):
    rng=random.Random(seed);ns=lang.names(rng,'exam');nm=dict(zip(lang.SYMBOLS,ns));sent=[]
    # Boundary between certain and disputed propositions is external evidence
    # metadata. It does NOT identify which disputed facts are true.
    for a,b in list(g['edges'])+list(g['disputed']):
        t=rng.choice(rng.choice(BANK['exam']));sent.append(t.format(a=nm[a],b=nm[b]))
    sent.extend((rng.choice(lang.QSTART).format(a=nm[g['start']]),rng.choice(lang.QGOAL).format(a=nm[g['goal']])))
    return ns,tuple(sent),len(g['edges'])

def compile_graph(lang,ns,sent,ncertain,labels):
    if len(labels)!=len(sent) or len(sent)!=ncertain+5:return None
    edges=[];start=goal=None
    for i,(text,label) in enumerate(zip(sent,labels)):
        _,ms=lang.tokens(text,ns)
        if i<len(sent)-2:
            if label not in ('G12','G21') or len(ms)!=2 or ms[0]==ms[1]:return None
            edges.append(tuple(ms if label=='G12' else ms[::-1]))
        else:
            if len(ms)!=1 or label not in ('start','goal'):return None
            if label=='start':
                if start is not None:return None
                start=ms[0]
            else:
                if goal is not None:return None
                goal=ms[0]
    if start is None or goal is None or start==goal or len(set(edges))!=len(edges):return None
    base,disputed=edges[:ncertain],edges[ncertain:];worlds=[tuple(sorted(set(base)|{e for j,e in enumerate(disputed) if mask>>j&1})) for mask in range(8)]
    return dict(edges=sorted(base),disputed=disputed,worlds=worlds,start=start,goal=goal,nodes=sorted(set(x for e in edges for x in e)|{start,goal}))

def pipeline(lang,m,models,ev,net,parser,originals,d,a):
    # Run actual 012R6 graph solver and premise controller, not an oracle. Gold
    # structures used solely for rendering/scoring and controlled injected priors.
    import torch
    result=[];jobs=[];active=[];cases=[]
    for i,row in enumerate(originals):
        g=graph_from(row['graph']);ns,sent,n=render(lang,g,SEED+500+i)
        pr=lang.predict(parser,[lang.Utterance(s,ns) for s in sent],d,THRESHOLD)
        pg=compile_graph(lang,ns,sent,n,[p[0] for p in pr]);exact=pg is not None and all(pg[k]==g[k] for k in ('edges','disputed','worlds','start','goal'))
        rec=dict(id=row['id'],roster=ns,sentences=sent,predictions=pr,accepted=pg is not None,parse_exact=exact,compiled=pg,expected=row['expected'],historical={mode:arms['hybrid']['4'] for mode,arms in row['arms'].items()},outcomes={})
        result.append(rec)
        if pg is None:continue
        pg['id']=g['id'];jobs.append(pg)
        for w in row['witnesses']:jobs.append(dict(pg,start=w['pair'][0],goal=w['pair'][1]))
        active.append((row,rec,pg));cases.extend(case_from(m.r,c) for c in row['evidence'])
    if jobs:
        with torch.no_grad():
            pp,_=m.p.solve(models,jobs,d,a.eval_batch,False);pri=m.p.public_scores(ev,cases,d)
            for i,(old,rec,pg) in enumerate(active):
                off=i*(m.W+1)*8;pred=pp[off:off+8];wp=[pp[off+8*(j+1):off+8*(j+2)] for j in range(m.W)]
                # Natural mode only needs public evidence. The test harness uses
                # historical truth/gold only to construct the same forced wrong prior.
                orig=graph_from(old['graph']);row=dict(old,graph=orig,neural=[v['neural'][0] for v in pri[3*i:3*i+3]],bayes=[v['bayes'][0] for v in pri[3*i:3*i+3]],preds=pred,witness_predictions=wp)
                rec['world_predictions']=pred;rec['witness_predictions']=wp
                for mode,x in (('natural',row),('injected',m.inject(row))):
                    if x is not None:rec['outcomes'][mode]=m.trajectory(x,'hybrid',net,d,4,1.01)
    stats={}
    for mode in ('natural','injected'):
        rr=[r for r in result if mode in r['historical']];correct=wrong=abstain=match=recovery=0
        for r in rr:
            x=r['outcomes'].get(mode);v=m.ABSTAIN if x is None else x['prediction'];h=r['historical'][mode]
            correct+=v==r['expected'];wrong+=v not in (m.ABSTAIN,r['expected']);abstain+=v==m.ABSTAIN
            match+=x is not None and all(x[k]==h[k] for k in ('prediction','queries','initial_world','initial_answer'))
            recovery+=x is not None and x['initial_answer'] not in (m.ABSTAIN,r['expected']) and v==r['expected']
        stats[mode]=dict(total=len(rr),correct=correct,wrong=wrong,abstain=abstain,decision_match=match,wrong_to_right=recovery)
    return dict(total=len(result),accepted=sum(r['accepted'] for r in result),parse_exact=sum(r['parse_exact'] for r in result),wrong_parse_accepted=sum(r['accepted'] and not r['parse_exact'] for r in result),modes=stats,records=result)

def execute(a,report):
    import torch
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load,save
    root=Path(__file__).resolve().parent;d=device_for(a.device);setup(SEED,d)
    old=a.checkpoints/'NEXUS-012R6';manifest=read(old/'manifest.json');history=read(old/'summary.json')
    require(not manifest.get('small') and not manifest.get('oracle_worlds') and history.get('pass_all'),'012R6 must be validated production')
    protected={root/k:h for k,h in manifest['sources'].items()}
    paths={'core':'NEXUS-007/replay/selected.pt','head':'NEXUS-005R7/frontier_deep/selected.pt','controller':'NEXUS-006/controller.pt','verifier':'NEXUS-008/verifier.pt','evidence':'NEXUS-012R3/candidate.pt'}
    protected.update({a.checkpoints/n:manifest['checkpoints'][k] for k,n in paths.items()})
    protected.update({old/n:history['output_hashes'][n] for n in ('manifest.json','premise_verifier.pt','calibration.json','exam_1.jsonl','exam_2.jsonl')})
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';protected[cp]=read(cp.parent/'training.json')['sha256']
    report['protected_before']={str(p):sha(p) for p in protected};require(all(report['protected_before'][str(p)]==h for p,h in protected.items()),'Historical source or checkpoint hash mismatch')
    report['_protected_paths']=[str(p) for p in protected]
    state=load(cp);require(state['vocab']==lang.VOC and tuple(state['labels'])==lang.LABELS and state['architecture']=='factorized','011 parser contract mismatch')
    model=lang.make_parser('factorized').to(d);model.load_state_dict(state['model']);model.eval()
    data,patterns=curriculum(lang);old_train,old_dev,old_exam=old_rows(lang)
    for q in old_train+old_dev+old_exam:
        x,_=lang.encode(q.text,q.roster);require(tuple(x) not in patterns,'new pattern overlaps original curriculum')
    report['curriculum']={l:{s:[dict(text=q.text,label=q.label,roster=q.roster) for q in rr] for s,rr in splits.items()} for l,splits in data.items()}
    report['legacy_unique_patterns']=[len(x) for x in (old_train,old_dev,old_exam)];report['new_unique_patterns']=len(patterns)
    report['parser_parameters']=sum(p.numel() for p in model.parameters());report['new_parameters']=0
    teacher,base=train(lang,model,data,old_train,old_dev,d,a,report)
    # Exam is not consulted during teaching. Failure means no promoted file.
    report['exam']={name:{**{l:score(lang,parser,splits['exam'],d) for l,splits in data.items()},'legacy':score(lang,parser,old_exam,d)} for name,parser in [('original',teacher),('candidate',model)]}
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    ev=m.r.EvidenceNet().to(d);ev.load_state_dict(load(a.checkpoints/paths['evidence'])['model']);ev.eval().requires_grad_(False)
    net=m.PremiseVerifier().to(d);net.load_state_dict(load(old/'premise_verifier.pt')['model']);net.eval().requires_grad_(False)
    originals=[]
    for ix in (1,2):
        rows=[json.loads(line) for line in (old/f'exam_{ix}.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()];originals.extend(rows[:a.cases])
    require(len(originals)==2*a.cases,'Not enough historical cases')
    report['pipeline']={}
    for name,parser in [('original',teacher),('candidate',model)]:
        report['pipeline'][name]=pipeline(lang,m,models,ev,net,parser,originals,d,a);p=report['pipeline'][name];print('PIPELINE',name,p['parse_exact'],'/',p['total'],p['modes'],flush=True)
    b=report['exam']['original']['legacy'];c=report['exam']['candidate']['legacy'];p=report['pipeline']['candidate']
    report['gates']=dict(mastery=report['all_lessons_mastered'],exam=all(mastered(report['exam']['candidate'][l]) for l in data),legacy_retention=c['correct']>=b['correct'] and c['wrong_accept']<=b['wrong_accept'] and all(c['per_label'][k][0]>=v[0] for k,v in b['per_label'].items()),pipeline_exact=p['parse_exact']==p['total'],historical_decisions=all(s['decision_match']==s['total'] for s in p['modes'].values()),no_new_wrong=all(s['wrong']<=sum(r['historical'][mode]['prediction'] not in (m.ABSTAIN,r['expected']) for r in p['records'] if mode in r['historical']) for mode,s in p['modes'].items()),integrity=all(sha(path)==h for path,h in protected.items()))
    if all(report['gates'].values()):
        save(a.run/'selected.pt',dict(model=snapshot(model),vocab=lang.VOC,labels=lang.LABELS,architecture='factorized',parent_sha256=protected[cp]));report['status']='PASS';report['candidate_sha256']=sha(a.run/'selected.pt')
    else:
        model.load_state_dict(base);report['status']='NOT_PROMOTED';report['rollback']=True

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014C'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--rounds',type=int,default=8);p.add_argument('--lr',type=float,default=.00015);p.add_argument('--cases',type=int,default=8);p.add_argument('--eval-batch',type=int,default=16);a=p.parse_args()
    if not 2<=a.rounds<=32 or not 1<=a.cases<=32 or not 0<a.lr<=.002 or a.eval_batch<1:p.error('invalid bounded configuration')
    a.run.mkdir(parents=True,exist_ok=False);report=dict(stage='NEXUS-014C',status='BLOCKED',config=vars(a)|{'run':str(a.run),'checkpoints':str(a.checkpoints)},scope='Existing 011 vocabulary, directed road English, explicit entity roster and evidence metadata; historical 012R6 graphs with unseen language constructions; not general English or novel graph generalization.',core_training=False);t=time.perf_counter()
    try:execute(a,report)
    except Exception as e:report['error']=str(e);report['traceback']=traceback.format_exc();print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(Path(p)) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report.pop('_protected_paths',None);report['seconds']=time.perf_counter()-t
        dst=a.run/'summary.json';dst.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');archive=a.run.parent/f'NEXUS-014C_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:z.write(dst,'summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',archive,flush=True)

if __name__=='__main__':main()
