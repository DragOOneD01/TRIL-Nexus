"""NEXUS-014DR2: recovery of DR1, transactional lesson checkpoints and retention-aware remediation.
Requires original 011/012R6 checkpoints and nexus014cr1.py, nexus014cr2.py,
nexus014c.py. Adds only parser lexical embedding rows; frozen cognitive core.
Synthetic educational witnesses verify role order, not general English truth.
"""
import argparse, collections, json, random, time, traceback, zipfile
from pathlib import Path
from types import SimpleNamespace
import nexus014cr1 as cr1
import nexus014cr2 as cr2
import nexus014c as c

SEED=141600
require=cr1.require
sha=cr1.sha
read=cr1.read
# Teacher-provided lexical explanations. They initialize embeddings, never
# decide role order. Aliases are restricted to the controlled lesson domains.
ALIASES={'route':'road','path':'road','connection':'road','runs':'goes','leads':'goes','lead':'go',
 'starts':'begins','finishes':'ends','origin':'source','destination':'target',
 'point':'link','directed':'forward','direction':'forward','via':'along',
 'continue':'go','proceed':'go','starting':'start','ending':'goal',
 'leave':'begin','arrive':'finish','reach':'finish','towards':'to','toward':'to',
 'never':'not','cannot':'not','between':'from','first':'start','last':'goal'}
# Only actually used words enter the model. Predicate aliases are assigned to
# the existing road-noun lexical category, not a directional label.
ROAD_NOUNS={'road','route','path','connection'}
# Each pair expresses a->b in opposite mention orders. Entire construction
# families (including lexical substitutions) belong to one split only.
# No test feedback is used to choose training examples or parameters.
BANK={
 'direction':{
 'train':[
 ('the {n} goes from {a} to {b}.','the {n} goes to {b} from {a}.'),
 ('there is a {n} from {a} to {b}.','there is a {n} to {b} from {a}.'),
 ('the {n} from {a} ends at {b}.','the {n} to {b} begins at {a}.'),
 ('a {n} begins at {a} and ends at {b}.','a {n} ends at {b} and begins at {a}.'),
 ('there is a {n} that goes from {a} to {b}.','there is a {n} that goes to {b} from {a}.'),
 ('the {n} from {a} goes to {b}.','the {n} to {b} goes from {a}.'),
 ('from {a} to {b} the {n} goes.','to {b} from {a} the {n} goes.'),
 ('the {n} goes from {a} and ends at {b}.','the {n} goes to {b} and begins at {a}.'),
 ('{a} is the source of the {n} to {b}.','{b} is the target of the {n} from {a}.'),
 ('the source of the {n} is {a} and the target is {b}.','the target of the {n} is {b} and the source is {a}.'),
 ('the {n} begins at {a} and goes to {b}.','the {n} ends at {b} and goes from {a}.'),
 ('there is a {n} from the source {a} to {b}.','there is a {n} to the target {b} from {a}.'),
 ],
 'dev':[
 ('from {a} the {n} goes to {b}.','to {b} the {n} goes from {a}.'),
 ('the {n} that goes from {a} ends at {b}.','the {n} that goes to {b} begins at {a}.'),
 ('the {n} is from {a} to {b}.','the {n} is to {b} from {a}.'),
 ],
 'exam':[
 ('a {n} from {a} ends at {b}.','a {n} to {b} begins at {a}.'),
 ('from {a} there is a {n} to {b}.','to {b} there is a {n} from {a}.'),
 ('there is a {n} that begins at {a} and ends at {b}.','there is a {n} that ends at {b} and begins at {a}.'),
 ('the start of the {n} is {a} and the goal is {b}.','the goal of the {n} is {b} and the start is {a}.'),
 ]},
 'natural_roles':{
 'train':[
 ('the {n} runs from {a} to {b}.','the {n} runs to {b} from {a}.'),
 ('the {n} leads from {a} to {b}.','the {n} leads to {b} from {a}.'),
 ('a {n} starts at {a} and finishes at {b}.','a {n} finishes at {b} and starts at {a}.'),
 ('the origin of the {n} is {a} and the destination is {b}.','the destination of the {n} is {b} and the origin is {a}.'),
 ('{a} is the origin of the {n} to {b}.','{b} is the destination of the {n} from {a}.'),
 ('the {n} from {a} leads to {b}.','the {n} to {b} leads from {a}.'),
 ('the {n} leads from the origin {a} to the destination {b}.','the {n} leads to the destination {b} from the origin {a}.'),
 ('the {n} starts at {a} and leads to {b}.','the {n} finishes at {b} and leads from {a}.'),
 ('there is a {n} that runs from {a} to {b}.','there is a {n} that runs to {b} from {a}.'),
 ('the {n} from {a} finishes at {b}.','the {n} to {b} starts at {a}.'),
 ],
 'dev':[
 ('from {a} the {n} runs to {b}.','to {b} the {n} runs from {a}.'),
 ('the {n} that leads from {a} finishes at {b}.','the {n} that leads to {b} starts at {a}.'),
 ('a {n} leads from the origin {a} to {b}.','a {n} leads to the destination {b} from {a}.'),
 ],
 'exam':[
 ('the {n} starting at {a} leads to {b}.','the {n} ending at {b} leads from {a}.'),
 ('from {a} there is a {n} that leads to {b}.','to {b} there is a {n} that leads from {a}.'),
 ('the {n} runs from {a} and finishes at {b}.','the {n} runs to {b} and starts at {a}.'),
 ('the {n} from the origin {a} leads to the destination {b}.','the {n} to the destination {b} leads from the origin {a}.'),
 ]},
 'typed_roles':{
 # These are typed-link assertions in the original 011 semantics, not ordinary
 # unrestricted supervision/supply prose. HLR verifies a directed projection;
 # relation identity is supplied by the annotated lexical lesson.
 'train':[
 ('the {n} link goes from {a} and ends at {b}.','the {n} link goes to {b} and begins at {a}.'),
 ('a {n} link begins at {a} and ends at {b}.','a {n} link ends at {b} and begins at {a}.'),
 ('there is a {n} link that goes from {a} to {b}.','there is a {n} link that goes to {b} from {a}.'),
 ('the {n} link runs from {a} to {b}.','the {n} link runs to {b} from {a}.'),
 ('the {n} link starts at {a} and finishes at {b}.','the {n} link finishes at {b} and starts at {a}.'),
 ('the origin of the {n} link is {a} and the destination is {b}.','the destination of the {n} link is {b} and the origin is {a}.'),
 ('the {n} link from {a} leads to {b}.','the {n} link to {b} leads from {a}.'),
 ('{a} is the source of the {n} link to {b}.','{b} is the target of the {n} link from {a}.'),
 ],
 'dev':[
 ('the {n} link that goes from {a} ends at {b}.','the {n} link that goes to {b} begins at {a}.'),
 ('from {a} the {n} link leads to {b}.','to {b} the {n} link leads from {a}.'),
 ],
 'exam':[
 ('a {n} link from {a} finishes at {b}.','a {n} link to {b} starts at {a}.'),
 ('there is a {n} link that starts at {a} and finishes at {b}.','there is a {n} link that finishes at {b} and starts at {a}.'),
 ('the {n} link from the origin {a} goes to the destination {b}.','the {n} link to the destination {b} goes from the origin {a}.'),
 ]}}
# Explicit annotated grammar controls. Reject means unsupported assertion for
# the positive-graph interface, NOT logical proof of the opposite assertion.
CONTROL={
 'train':[
 ('there is no {n} from {a} to {b}.','reject'),('the {n} does not go from {a} to {b}.','reject'),
 ('the {n} does not go to {b} from {a}.','reject'),('the {n} never runs from {a} to {b}.','reject'),
 ('there is no {n} that leads to {b} from {a}.','reject'),('it is not true that the {n} leads from {a} to {b}.','reject'),
 ('begin with {a}.','start'),('leave from {a}.','start'),('the starting point is {a}.','start'),
 ('arrive at {a}.','goal'),('reach {a}.','goal'),('the ending point is {a}.','goal'),
 ('proceed forward along the {n} link.','f'),('continue backward along the {n} link.','i')],
 'dev':[
 ('from {a} there is no {n} to {b}.','reject'),('the {n} from {a} does not lead to {b}.','reject'),
 ('the origin is {a}.','start'),('the destination is {a}.','goal'),
 ('proceed backward along the {n} link.','i'),('continue forward along the {n} link.','f')],
 'exam':[
 ('there is no {n} that runs from {a} to {b}.','reject'),('the {n} to {b} does not lead from {a}.','reject'),
 ('use {a} as the starting point.','start'),('use {a} as the ending point.','goal'),
 ('along the {n} link proceed forward.','f'),('along the {n} link proceed backward.','i')]}
# Disjoint held-out construction families. Road synonyms are crossed with
# syntax within a split. They are NOT claimed to be unseen vocabulary.

def patterns():
    out={}
    for lesson,splits in BANK.items():
        out[lesson]={}
        for split,pairs in splits.items():
            nouns=[('R','supervision'),('S','supply')] if lesson=='typed_roles' else ([('G','road'),('G','route'),('G','path')] if lesson=='direction' else [('G','road'),('G','route'),('G','path'),('G','connection')])
            out[lesson][split]=[(t.format(n=n,a='{a}',b='{b}'),rel+order,'cognitive') for pair in pairs for rel,n in nouns for t,order in zip(pair,('12','21'))]
    out['grammar_controls']={}
    for split,rows in CONTROL.items():
        z=[]
        for t,label in rows:
            if label in ('f','i'):
                for r,n in [('R','supervision'),('S','supply')]:z.append((t.format(n=n,a='{a}',b='{b}'),r+label,'annotated'))
            elif '{n}' in t:
                for n in ('road','route','path','connection'):z.append((t.format(n=n,a='{a}',b='{b}'),label,'annotated'))
            else:z.append((t,label,'annotated'))
        out['grammar_controls'][split]=z
    return out

def expand(lang,old,device):
    """Append IDs, preserve every old lexical row and relocate 3 syntax categories.
    Existing parser layer sizes/attention are unchanged, only embeddings grow.
    """
    import torch,re
    original=dict(lang.VOC); oldv=len(original)+2
    words={w for s in patterns().values() for rows in s.values() for t,_,_ in rows for w in re.findall(r'[a-z]+',t.replace('{a}','').replace('{b}',''))}
    extra=sorted(words-set(original));require(set(extra)<=set(ALIASES),'unmapped lesson vocabulary '+str(set(extra)-set(ALIASES)))
    lang.VOC={**original,**{w:oldv+i for i,w in enumerate(extra)}};newv=len(lang.VOC)+2
    model=lang.make_parser('factorized').to(device);src=old.state_dict();dst=model.state_dict()
    special={'lex.weight','syn.weight','syntax_map','predicate'}
    for k in dst:
        if k not in special:require(dst[k].shape==src[k].shape,'unexpected architecture change '+k);dst[k].copy_(src[k])
    dst['lex.weight'][:oldv].copy_(src['lex.weight']);dst['syn.weight'][:oldv].copy_(src['syn.weight'][:oldv]);dst['syn.weight'][newv:newv+3].copy_(src['syn.weight'][oldv:oldv+3])
    dst['predicate'][:oldv].copy_(src['predicate'])
    oldmap=src['syntax_map'];dst['syntax_map'][:oldv].copy_(oldmap+(oldmap>=oldv)*(newv-oldv))
    for w in extra:
        i=lang.VOC[w];j=original[ALIASES[w]]
        dst['lex.weight'][i].copy_(src['lex.weight'][j]);dst['syn.weight'][i].copy_(src['syn.weight'][j])
        if w in ROAD_NOUNS:dst['predicate'][i]=True;dst['syntax_map'][i]=newv+2
    model.load_state_dict(dst);model.eval()
    return model,original,extra

def rows_for(lang,legacy):
    rng=random.Random(SEED); seen={};out={};skipped=[]
    oldkeys={tuple(lang.encode(q.text,q.roster)[0]) for q in legacy}
    for lesson,splits in patterns().items():
        out[lesson]={}
        for split,rows in splits.items():
            out[lesson][split]=[]
            for i,(t,label,kind) in enumerate(rows):
                ns=lang.names(rng,split);a,b=rng.sample(ns,2);text=t.format(a=a,b=b);key,_=lang.encode(text,ns)
                require(key is not None,'unencodable '+text);key=tuple(key)
                if key in oldkeys:skipped.append((lesson,split,text,'legacy'));continue
                require(key not in seen,'duplicate across curriculum '+text);seen[key]=(lesson,split)
                out[lesson][split].append(dict(id=f'{lesson}-{split}-{i}',text=text,roster=ns,expected=label,kind=kind))
            require(len(out[lesson][split])>=4,'insufficient '+lesson+' '+split)
    return out,skipped

def utter(lang,row,label=None):return lang.Clause(row['text'],tuple(row['roster']),label or row['expected'],row['id'])

def teacher_world(lang,row,i):
    """Generate independent simulated environment with one uncertain edge.
    Expected lesson label determines what is rendered in the simulated world,
    but is not supplied to hypothesis generation, solver or adjudication.
    """
    _,ms=lang.tokens(row['text'],row['roster']);require(len(ms)==2,'two mentions')
    rng=random.Random(SEED+700000+i);other=[x for x in lang.SYMBOLS if x not in ms];rng.shuffle(other)
    # 12/16-node asymmetric chain + fork, with no direct disputed-edge query.
    u,v=ms if row['expected'].endswith('12') else ms[::-1]
    n=10 if i%2==0 else 14;other=other[:n];path=[*other[:3],u,v,*other[3:7]];side=other[7:]
    base=set(zip(path,path[1:]));base.remove((u,v));base.update(zip(side,side[1:]));base.update(((path[1],side[0]),(side[-1],path[-2])))
    base=tuple(sorted(base));actual=tuple(sorted((*base,(u,v))));target=(path[0],path[-1]);gs=cr1.hypothesis_graphs(base,ms)
    require(gs is not None,'duplicate world');menu=cr2.query_menu(gs,[ms],target,24)
    return ms,actual,target,gs,menu

def lexical_relation(lang,row):
    # Observable, teacher-provided ontology; never infer type from gold answer.
    ts,_=lang.tokens(row['text'],row['roster']); words=set(ts)
    types=[k for k,forms in lang.PRED.items() if words & (set(forms)|(ROAD_NOUNS if k=='G' else set()))]
    require(len(types)==1,'unsupported or ambiguous relation ontology: '+row['id'])
    return types[0]

def cognitive_labels(lang,m,models,rows,parser,d,bs,offset=0):
    # One neural call per bounded group, no oracle solver in hypothesis selection.
    records=[];accepted={};
    for start in range(0,len(rows),8):
        group=rows[start:start+8];jobs=[];meta=[]
        prior=lang.predict(parser,[utter(lang,r) for r in group],d,.8)
        for j,r in enumerate(group):
            ms,actual,target,gs,menu=teacher_world(lang,r,offset+start+j)
            begin=len(jobs)
            for g in gs:
                size=len({x for e in g for x in e})
                for u,v in menu:jobs.append(m.r.r7.Input(r['id'],g,u,v,'epistemic',size,'base'))
            meta.append((r,actual,target,gs,menu,begin,prior[j]))
        pp=cr1.neural_solve(m,models,jobs,d,bs)
        for r,actual,target,gs,menu,begin,pr in meta:
            n=len(menu);pred=[tuple(pp[begin+k+j*n] for j in range(2)) for k in range(n)]
            reveal=lambda k:cr1.distance(actual,*menu[k]);initial=0 if pr[0].endswith('12') else 1 if pr[0].endswith('21') else None
            verdict=cr2.adjudicate(pred,reveal,4,2,initial);disabled=cr2.adjudicate([(-1,-1)]*n,reveal,4,2,initial)
            choice=verdict['selected'];label=None if choice is None else lexical_relation(lang,r)+('12' if choice==0 else '21')
            # Lexical domain (R/S/G) comes from observable annotated vocabulary.
            # Only role order comes from HLR. Gold is used for teacher quality control,
            # never substituted for a failed or wrong cognitive result.
            rec=dict(id=r['id'],expected=r['expected'],parser=pr,verified=label,correct=label==r['expected'],trace=verdict,disabled=disabled['selected'],menu=menu)
            records.append(rec)
            if label is not None and label==r['expected']:accepted[r['id']]=label
    return accepted,records

def evaluate(lang,model,rows,d):
    pred=lang.predict(model,[utter(lang,r) for r in rows],d,.8);by=collections.defaultdict(lambda:[0,0]);details=[]
    for r,(l,p) in zip(rows,pred):
        ok=l==r['expected'];by[r['expected']][0]+=int(ok);by[r['expected']][1]+=1;details.append(dict(id=r['id'],expected=r['expected'],predicted=l,confidence=p,correct=ok))
    return dict(total=len(rows),correct=sum(x['correct'] for x in details),wrong_accept=sum(not x['correct'] and x['predicted']!='reject' for x in details),per_label=dict(by),details=details)

def mastered(s,threshold):
    return s['total']>0 and s['correct']/s['total']>=threshold and all(a/b>=.80 for a,b in s['per_label'].values()) and all(x['predicted']=='reject' for x in s['details'] if x['expected']=='reject')

def retention(before,after):
    return after['correct']>=before['correct'] and after['wrong_accept']<=before['wrong_accept'] and all(after['per_label'][k][0]>=v[0] for k,v in before['per_label'].items())

def cartography(lang,model,rows,d):
    # Read-only parser token / pooled representation instrumentation. This is
    # analogous to 013DAR8, not a claim that its semantic-head hooks fit 011.
    import torch
    _,x=lang.tensorize([utter(lang,r) for r in rows],d);model.eval()
    with torch.no_grad():
        mask=x==0;h=model.net(model.syn(model.syntax_map[x])+model.pos,src_key_padding_mask=mask);h=(h*(~mask).unsqueeze(-1)).sum(1)/(~mask).sum(1,keepdim=True).clamp_min(1)
    return h.cpu().double()

def cka(a,b):
    a=a-a.mean(0);b=b-b.mean(0);den=(a.T@a).norm()*(b.T@b).norm();return float((a.T@b).square().sum()/den) if float(den)>0 else None

def score_system_rows(rows,parser_score,trace):
    """Score actual final decisions, never the gold-filtered teacher labels."""
    priors={x['id']:x for x in parser_score['details']}; cognitive={x['id']:x for x in trace}
    require(len(priors)==len(rows),'parser score alignment')
    require(set(cognitive)=={r['id'] for r in rows if r['kind']=='cognitive'},'cognitive trace alignment')
    by=collections.defaultdict(lambda:[0,0]); details=[]
    for r in rows:
        q=priors[r['id']]; t=cognitive.get(r['id']); expected=r['expected']
        require(q['expected']==expected,'parser reference alignment')
        if t is not None:
            # None = real abstention, NOT a correct answer or a fallback to gold.
            pred=t['verified']; route='HLR+Frontier+Controller'
            require(t['expected']==expected,'cognitive reference alignment')
        else:
            pred=q['predicted']; route='parser_supported_grammar'
        correct=pred==expected; by[expected][0]+=int(correct);by[expected][1]+=1
        details.append(dict(id=r['id'],expected=expected,predicted=pred,correct=correct,route=route,parser_predicted=q['predicted']))
    return dict(total=len(rows),correct=sum(x['correct'] for x in details),wrong_accept=sum(not x['correct'] and x['predicted'] not in (None,'reject') for x in details),per_label=dict(by),details=details,hlr_total=len(trace),hlr_wrong=sum(t['verified'] is not None and t['verified']!=t['expected'] for t in trace),hlr_abstentions=sum(t['verified'] is None for t in trace),hlr_disabled_selected=sum(t['disabled'] is not None for t in trace),hlr_recovered=sum(t['verified']==t['expected'] and t['parser'][0]!=t['expected'] for t in trace))

def evaluate_system(lang,m,models,model,rows,d,bs,offset):
    direct=evaluate(lang,model,rows,d)
    cognitive=[r for r in rows if r['kind']=='cognitive']
    _,trace=cognitive_labels(lang,m,models,cognitive,model,d,bs,offset) if cognitive else ({},[])
    system=score_system_rows(rows,direct,trace)
    return system,direct,trace

def system_mastered(s,threshold):
    return mastered(s,threshold) and s['hlr_wrong']==0 and s['hlr_disabled_selected']==0

def compact(s):return {k:v for k,v in s.items() if k!='details'}

def candidate_rank(system,parser):
    # Whole system first. Parser score is only a tie-breaker, not a threshold.
    return (sum(s['correct'] for s in system.values()),-sum(s['wrong_accept'] for s in system.values()),sum(s['correct'] for s in parser.values()),-sum(s['wrong_accept'] for s in parser.values()))

def train_school(lang,m,models,model,teacher,data,old_train,old_dev,d,a,report):
    import torch
    import torch.nn.functional as F
    rng=random.Random(SEED+1);base=c.snapshot(model);oldbase=c.score(lang,teacher,old_dev,d);completed=[];replay=[];updates=0;report['education']=[];report['lesson_checkpoints']=[]
    probes=[r for ss in data.values() for r in ss['dev']];initial_h=cartography(lang,model,probes,d)
    lesson_ids={l:i for i,l in enumerate(data)}
    for li,(lesson,splits) in enumerate(data.items()):
        rr=dict(lesson=lesson,history=[],teacher_trace=[],promoted=False);report['education'].append(rr)
        tr=splits['train'];new=[r for r in tr if r['kind']=='cognitive'];labels={r['id']:r['expected'] for r in tr if r['kind']=='annotated'}
        if new:
            accepted,trace=cognitive_labels(lang,m,models,new,model,d,a.eval_batch,li*10000);labels.update(accepted);rr['teacher_trace']=trace
            retry=[r for r in new if r['id'] not in accepted]
            if retry:
                more,second=cognitive_labels(lang,m,models,retry,model,d,a.eval_batch,li*10000+5000);accepted.update(more);labels.update(more);trace.extend(second)
            rr['teacher_correct']=len(accepted);rr['teacher_total']=len(new);rr['teacher_wrong']=sum(x['verified'] is not None and not x['correct'] for x in trace)
            print('TEACHER',lesson,len(accepted),'/',len(new),'wrong',rr['teacher_wrong'],flush=True)
            if len(accepted)/len(new)<.85:
                rr['stop']='insufficient reliable cognitive teaching';break
        pool=[utter(lang,r,labels[r['id']]) for r in tr if r['id'] in labels]
        if not pool:rr['stop']='no valid lessons';break
        rr['unique_patterns']=len(pool);rr['exposures']=0;streak=0;last_state=c.snapshot(model);best=None;best_rank=None;best_epoch=None;best_trace=None;last_improvement=0
        safe_state=c.snapshot(model);safe_rank=None;current_lr=a.lr;rejected_steps=0;best_updates=updates
        opt=torch.optim.AdamW(model.parameters(),lr=current_lr,weight_decay=.01,foreach=False)
        for epoch in range(a.epochs+1):
            system={};direct={};traces={}
            # Live neural inference, not a replay of previous report metrics.
            for l in [*completed,lesson]:
                system[l],direct[l],traces[l]=evaluate_system(lang,m,models,model,data[l]['dev'],d,a.eval_batch,500000+lesson_ids[l]*10000)
            ret=c.score(lang,model,old_dev,d);ret_ok=retention(oldbase,ret)
            ok=all(system_mastered(s,a.mastery) for s in system.values()) and ret_ok
            streak=streak+1 if ok else 0
            rank=candidate_rank(system,direct)
            if ok and (best is None or rank>best_rank):
                best=c.snapshot(model);best_rank=rank;best_epoch=epoch;best_trace=traces;last_improvement=epoch;best_updates=updates
            prior_ok=all(system_mastered(system[l],a.mastery) for l in completed)
            safe=ret_ok and prior_ok
            if safe and (safe_rank is None or rank>=safe_rank):
                safe_state=c.snapshot(model);safe_rank=rank
            rr['history'].append(dict(epoch=epoch,updates=updates,learning_rate=current_lr,safe=safe,system_dev={l:compact(s) for l,s in system.items()},parser_dev={l:compact(s) for l,s in direct.items()},retention=ret['correct'],retention_ok=ret_ok,streak=streak,eligible=ok,rank=list(rank)))
            print('LESSON',lesson,'EPOCH',epoch,'SYSTEM',[(l,s['correct'],s['total']) for l,s in system.items()],'PARSER',[(l,s['correct'],s['total']) for l,s in direct.items()],'RET',ret['correct'],'/',ret['total'],'STREAK',streak,flush=True)
            if epoch==a.epochs:break
            # Always allow at least one real learning epoch, even if the system
            # already knows the lesson. Never train indefinitely for parser-only mastery.
            if best is not None and epoch>=1 and (streak>=2 or epoch-last_improvement>=a.patience):break
            # Reject an unsafe epoch immediately; never train further from it.
            if not safe:
                model.load_state_dict(safe_state);rejected_steps+=1
                current_lr=max(a.lr/64,current_lr*.5)
                opt=torch.optim.AdamW(model.parameters(),lr=current_lr,weight_decay=.01,foreach=False)
            # Keep original training on relational lessons. Remediate grammar
            # from training mistakes only, with replay and a smaller trust step.
            current=list(pool);rng.shuffle(current)
            pred=lang.predict(model,current,d,.8)
            wrong=[q for p,q in zip(pred,current) if p[0]!=q.label]
            current=[q for _,q in sorted(zip([p[0]==q.label for p,q in zip(pred,current)],current),key=lambda x:x[0])]
            if lesson=='grammar_controls':
                if wrong:
                    # A balanced sample of remaining constructions prevents
                    # learning just the currently mistaken class.
                    rest=[q for q in current if q not in wrong];current=wrong+rest[:max(8,len(wrong))]
                if epoch==0:
                    current_lr=min(current_lr,a.lr/4)
                    opt=torch.optim.AdamW(model.parameters(),lr=current_lr,weight_decay=.01,foreach=False)
            rr['history'][-1].update(training_examples=len(current),training_errors=len(wrong),rejected_epochs=rejected_steps,next_lr=current_lr)
            model.train();model.requires_grad_(True)
            for i in range(0,len(current),a.batch):
                chunk=current[i:i+a.batch];old=rng.sample(old_train,min(len(chunk)*(3 if lesson=='grammar_controls' else 1),len(old_train)));prior=rng.sample(replay,min(len(chunk) if lesson=='grammar_controls' else len(chunk)//2,len(replay)));rows=chunk+prior+old
                ids,x=lang.tensorize(rows,d);require(len(ids)==len(rows),'training encoding');y=torch.tensor([lang.LABELS.index(q.label) for q in rows],device=d)
                opt.zero_grad(set_to_none=True);n=len(chunk)+len(prior);loss=model.loss(x[:n],y[:n]);oldx=x[n:]
                with torch.no_grad():dist=teacher(oldx).softmax(-1)
                loss=loss+(1.5 if lesson=='grammar_controls' else .5)*model.loss(oldx,y[n:])+(1.5 if lesson=='grammar_controls' else .5)*F.kl_div(model(oldx).log_softmax(-1),dist,reduction='batchmean')
                require(bool(torch.isfinite(loss)),'nonfinite loss');loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step();updates+=1;rr['exposures']+=len(chunk)
        if best is None:
            model.load_state_dict(last_state);rr['stop']='system mastery not demonstrated';break
        # Restore best eligible weights and re-run actual system decisions.
        model.load_state_dict(best);rr['selected_epoch']=best_epoch;rr['selected_trace']=best_trace
        recheck={};recheck_trace={}
        for l in [*completed,lesson]:
            recheck[l],_,recheck_trace[l]=evaluate_system(lang,m,models,model,data[l]['dev'],d,a.eval_batch,500000+lesson_ids[l]*10000)
        rr['selected_recheck']={l:compact(s) for l,s in recheck.items()};rr['selected_recheck_trace']=recheck_trace
        if not all(system_mastered(s,a.mastery) for s in recheck.values()) or not retention(oldbase,c.score(lang,model,old_dev,d)):
            model.load_state_dict(last_state);rr['stop']='selected system failed recheck';break
        rr['promoted']=True;completed.append(lesson);replay.extend(pool);rr['parser_cka_from_start']=cka(initial_h,cartography(lang,model,probes,d))
        rr['mastery_basis']='preexisting_system_mastery' if best_epoch==0 else 'validation_selected_after_training'
        rr['selected_at_attempted_update']=best_updates
        # Save only after live recheck, independent of later lessons/exam.
        from nexus.checkpoint import save
        require(all(sha(Path(p))==h for p,h in report['protected_before'].items()),'protected state changed before lesson save')
        target=a.run/('lesson_'+lesson+'.pt')
        orig={k:v for k,v in lang.VOC.items() if k not in report['vocabulary']['new_words']}
        save(target,dict(model=c.snapshot(model),vocab=dict(lang.VOC),labels=lang.LABELS,architecture='factorized',parent_sha256=report['protected_before'][str(a.checkpoints/'NEXUS-011/factorized/selected.pt')],original_vocab=orig,lexical_aliases=report['vocabulary']['new_words'],promotion_policy='system_validation_mastery',completed=list(completed),full_exam_pass=False))
        rr['checkpoint_sha256']=sha(target);report['lesson_checkpoints'].append(dict(lesson=lesson,path=str(target),sha256=rr['checkpoint_sha256'],completed=list(completed),selected_epoch=best_epoch,mastery_basis=rr['mastery_basis']))
        print('PROMOTED',lesson,'selected epoch',best_epoch,'system',[(l,s['correct'],s['total']) for l,s in recheck.items()],flush=True)
    model.eval().requires_grad_(False);report['updates']=updates;report['completed']=completed;report['legacy_dev_baseline']=oldbase;report['latest_validation_checkpoint']=report['lesson_checkpoints'][-1] if report['lesson_checkpoints'] else None
    return base

def parse_joint(lang,parser,pub,d,cap):
    """CR2 routing with extended lexical domain; no reference graph or indices."""
    ns=pub['roster'];texts=pub['sentences'];labels=lang.predict(parser,[lang.Utterance(s,ns) for s in texts],d,.8);known=cr2.known_shapes(lang)
    base=[];slots=[];natural=[];endpoints={};all_edges=[];direct_ok=True
    for text,(label,confidence) in zip(texts,labels):
        ts,ms=lang.tokens(text,ns)
        if len(ms)==1 and label in ('start','goal'):
            if label in endpoints:return None,labels
            endpoints[label]=ms[0];continue
        if len(ms)!=2 or ms[0]==ms[1] or lang.encode(text,ns)[0] is None:return None,labels
        edge=cr1.edge_for(ms,label)
        if edge is None:direct_ok=False
        else:all_edges.append(edge)
        if ts in known and edge is not None:base.append(edge);continue
        if set(ts)&{'not','no','never'} or not set(ts)&(ROAD_NOUNS|set(lang.PRED['G'])) or set(ts)&(set(lang.PRED['R'])|set(lang.PRED['S'])):return None,labels
        slots.append(ms);natural.append(cr1.LABELS.index(label) if label in cr1.LABELS else None)
    if set(endpoints)!={'start','goal'} or endpoints['start']==endpoints['goal'] or not 1<=len(slots)<=cap or len(set(base))!=len(base):return None,labels
    gs=cr2.joint_graphs(base,slots)
    if gs is None:return None,labels
    bits=list(__import__('itertools').product((0,1),repeat=len(slots)));initial=bits.index(tuple(natural)) if None not in natural else None
    direct=tuple(sorted(all_edges)) if direct_ok and len(set(all_edges))==len(all_edges) else None
    return dict(graphs=gs,slots=slots,target=(endpoints['start'],endpoints['goal']),initial=initial,direct=direct),labels

def document_exam(lang,m,models,parser,data,d,bs,count=24):
    """Fresh CR2-style documents with 1–3 new clauses. Known clause labels are
    parsed, not supplied. Exam templates are chosen before model inference."""
    rng=random.Random(SEED+131313);templates=[(t,l) for lesson in ('direction','natural_roles') for t,l,_ in patterns()[lesson]['exam']];records=[]
    for i in range(count):
        actual,target=cr2.fresh_graph(lang.SYMBOLS,1000+i);k=1+i%3;eligible=[e for e in actual if e[::-1] not in actual];chosen=set(rng.sample(eligible,k));ns=lang.names(rng,'stress');nm=dict(zip(lang.SYMBOLS,ns));sent=[];edges=list(actual);rng.shuffle(edges)
        for u,v in edges:
            if (u,v) in chosen:
                t,_=templates[(i*7+len(sent))%len(templates)];sent.append(t.format(a=nm[u],b=nm[v]))
            else:sent.append(lang.fact_text('G',nm[u],nm[v],rng,'exam','seen')[0])
        sent.extend((lang.QSTART[0].format(a=nm[target[0]]),lang.QGOAL[0].format(a=nm[target[1]])))
        pub=dict(id=f'014DR1-document-{i}',roster=ns,sentences=sent);candidate,labels=parse_joint(lang,parser,pub,d,3);r=dict(id=pub['id'],slots=k,public=pub,parser_labels=labels,parser_exact=False,hybrid_exact=False,hybrid_wrong=False,target_correct=False,target_wrong=False,disabled_selected=False);records.append(r)
        if candidate is None:r['blocked']=True;continue
        gs=candidate['graphs'];t=candidate['target'];menu=cr2.query_menu(gs,candidate['slots'],t,24);jobs=[]
        for g in gs:
            size=len({x for e in g for x in e})
            for u,v in [t,*menu]:jobs.append(m.r.r7.Input(pub['id'],g,u,v,'epistemic',size,'base'))
        pp=cr1.neural_solve(m,models,jobs,d,bs);stride=len(menu)+1;preds=[tuple(pp[j*stride+k+1] for j in range(len(gs))) for k in range(len(menu))];tp=[pp[j*stride] for j in range(len(gs))];reveal=lambda q:cr1.distance(actual,*menu[q]);v=cr2.adjudicate(preds,reveal,4,len(gs),candidate['initial']);disabled=cr2.adjudicate([(-1,)*len(gs)]*len(menu),reveal,4,len(gs),candidate['initial']);idx=v['selected'];gold=next((j for j,g in enumerate(gs) if g==actual and t==target),None);answer=tp[idx] if idx is not None else -1;expected=cr1.distance(actual,*target)
        r.update(parser_exact=candidate['direct']==actual and t==target,hybrid_exact=idx is not None and idx==gold,hybrid_wrong=idx is not None and idx!=gold,target_correct=idx is not None and idx==gold and answer==expected,target_wrong=answer not in (-1,expected),disabled_selected=disabled['selected'] is not None,gold=gold,trace=v,answer=answer,expected=expected)
    return dict(total=len(records),**{key:sum(r[key] for r in records) for key in ('parser_exact','hybrid_exact','hybrid_wrong','target_correct','target_wrong','disabled_selected')},records=records)

def execute(a,report):
    import torch
    import nexus011 as lang
    import nexus012r6 as m
    from nexus.learning import setup,device_for
    from nexus.checkpoint import load,save
    root=Path(__file__).resolve().parent;d=device_for(a.device);setup(SEED,d)
    old=a.checkpoints/'NEXUS-012R6';manifest=read(old/'manifest.json');history=read(old/'summary.json')
    require(history.get('pass_all') and not manifest.get('small') and not manifest.get('oracle_worlds'),'production 012R6 required')
    protected={root/k:h for k,h in manifest['sources'].items()};paths={'core':'NEXUS-007/replay/selected.pt','head':'NEXUS-005R7/frontier_deep/selected.pt','controller':'NEXUS-006/controller.pt','verifier':'NEXUS-008/verifier.pt','evidence':'NEXUS-012R3/candidate.pt'}
    protected.update({a.checkpoints/n:manifest['checkpoints'][k] for k,n in paths.items()});protected.update({old/n:history['output_hashes'][n] for n in ('manifest.json','premise_verifier.pt','calibration.json','exam_1.jsonl','exam_2.jsonl')})
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';protected[cp]=read(cp.parent/'training.json')['sha256'];report['protected_before']={str(p):sha(p) for p in protected};require(all(report['protected_before'][str(p)]==h for p,h in protected.items()),'hash mismatch')
    state=load(cp);require(state['vocab']==lang.VOC and tuple(state['labels'])==lang.LABELS and state['architecture']=='factorized','011 parser contract')
    teacher=lang.make_parser('factorized').to(d);teacher.load_state_dict(state['model']);teacher.eval().requires_grad_(False)
    old_train,old_dev,old_exam=c.old_rows(lang);model,original_vocab,extra=expand(lang,teacher,d)
    report['vocabulary']=dict(original=len(original_vocab),extended=len(lang.VOC),new_words={w:ALIASES[w] for w in extra});report['parameters']=dict(original=sum(p.numel() for p in teacher.parameters()),extended=sum(p.numel() for p in model.parameters()))
    _,x=lang.tensorize(old_train+old_dev+old_exam,d)
    with torch.no_grad():delta=float((teacher(x)-model(x)).abs().max())
    require(delta<1e-5,'original logits changed by extension');report['initial_legacy_logit_delta']=delta
    data,skipped=rows_for(lang,old_train+old_dev+old_exam);report['curriculum_counts']={l:{s:len(r) for s,r in ss.items()} for l,ss in data.items()};report['legacy_overlaps_excluded']=skipped
    report['curriculum']=data;print('CURRICULUM',report['curriculum_counts'],'VOCAB',report['vocabulary'],flush=True)
    models,_,_=m.r.r9.load_models(SimpleNamespace(small=False,audit_only=False,checkpoints=a.checkpoints),d)
    for v in models.values():v.eval().requires_grad_(False)
    probes=[r for ss in data.values() for r in ss['dev']];initial_h=cartography(lang,model,probes,d)
    baseline={l:evaluate(lang,model,ss['exam'],d) for l,ss in data.items()};legacy_baseline=c.score(lang,teacher,old_exam,d)
    base=train_school(lang,m,models,model,teacher,data,old_train,old_dev,d,a,report)
    final={l:evaluate(lang,model,ss['exam'],d) for l,ss in data.items()};legacy_final=c.score(lang,model,old_exam,d)
    report['exam']=dict(initial=baseline,final=final,legacy_initial=legacy_baseline,legacy_final=legacy_final);report['cartography']=dict(parser_pooled_linear_cka=cka(initial_h,cartography(lang,model,probes,d)),probe_count=len(probes))
    # Exam decisions from live HLR inference. Parser-only results remain diagnostic.
    sys_exam={};exam_traces={};direct_exam={}
    for li,(l,ss) in enumerate(data.items()):
        sys_exam[l],direct_exam[l],exam_traces[l]=evaluate_system(lang,m,models,model,ss['exam'],d,a.eval_batch,90000+li*10000)
    report['system_exam']=sys_exam;report['system_exam_traces']=exam_traces
    trace=[t for ts in exam_traces.values() for t in ts]
    report['cognitive_exam']=dict(total=len(trace),verified_correct=sum(t['verified']==t['expected'] for t in trace),wrong=sum(t['verified'] is not None and t['verified']!=t['expected'] for t in trace),disabled_selected=sum(t['disabled'] is not None for t in trace),recovered=sum(t['verified']==t['expected'] and t['parser'][0]!=t['expected'] for t in trace),trace=trace)
    report['document_exam']=document_exam(lang,m,models,model,data,d,a.eval_batch,a.documents);doc=report['document_exam']
    print('DOCUMENT EXAM',{k:v for k,v in doc.items() if k!='records'},flush=True)
    integrity=all(sha(p)==h for p,h in protected.items());gates=dict(all_lessons=len(report['completed'])==len(data),system_exam=all(system_mastered(s,a.mastery) for s in sys_exam.values()),legacy_retention=retention(legacy_baseline,legacy_final),document_exam=doc['hybrid_exact']>=a.mastery*doc['total'] and doc['target_correct']>=a.mastery*doc['total'] and doc['hybrid_wrong']==doc['target_wrong']==doc['disabled_selected']==0,integrity=integrity);report['gates']=gates
    report['parser_only_exam_diagnostic']={l:mastered(s,a.mastery) for l,s in final.items()}
    for l,s in sys_exam.items():print('EXAM',l,'SYSTEM',s['correct'],'/',s['total'],'PARSER',final[l]['correct'],'/',final[l]['total'],flush=True)
    if all(gates.values()):
        save(a.run/'selected.pt',dict(model=c.snapshot(model),vocab=lang.VOC,labels=lang.LABELS,architecture='factorized',parent_sha256=protected[cp],original_vocab=original_vocab,lexical_aliases={w:ALIASES[w] for w in extra},promotion_policy='system_mastery'));report['status']='PASS';report['global_promotion']=True;report['candidate_sha256']=sha(a.run/'selected.pt')
    else:
        # train_school already restores the last accepted lesson on failure.
        # Preserve these validation checkpoints, but never label them full-exam passed.
        report['status']='PARTIAL_VALIDATION_PROGRESS' if report['completed'] and integrity else 'NOT_PROMOTED'
        report['rollback']=False;report['global_promotion']=False
        report['latest_validation_checkpoint']=report['lesson_checkpoints'][-1] if report['lesson_checkpoints'] else None
    print('GATES',gates,flush=True)

def load_candidate(path,device):
    """Load a promoted extended parser in a fresh process. Original 011 loader
    intentionally rejects expanded vocabulary; core contracts do not change."""
    import nexus011 as lang
    from nexus.checkpoint import load
    state=load(path);require(state['original_vocab']==lang.VOC,'base vocabulary mismatch');lang.VOC=state['vocab'];model=lang.make_parser('factorized').to(device);model.load_state_dict(state['model']);return model.eval().requires_grad_(False)

def self_test():
    rows=[dict(id='x',expected='G12',kind='cognitive'),dict(id='y',expected='G21',kind='cognitive'),dict(id='z',expected='reject',kind='annotated')]
    direct=dict(details=[dict(id='x',expected='G12',predicted='G21'),dict(id='y',expected='G21',predicted='reject'),dict(id='z',expected='reject',predicted='reject')]);trace=[dict(id='x',expected='G12',verified='G12',parser=('G21',.99),disabled=None),dict(id='y',expected='G21',verified='G21',parser=('reject',.5),disabled=None)]
    good=score_system_rows(rows,direct,trace);require(good['correct']==3 and good['hlr_recovered']==2 and system_mastered(good,.9),'system passes despite parser errors')
    bad=[dict(t) for t in trace];bad[0]['verified']='G21';s=score_system_rows(rows,direct,bad);require(s['correct']==2 and s['hlr_wrong']==1 and not system_mastered(s,.9),'wrong HLR output not hidden by teacher filtering')
    bad[0]['verified']=None;s=score_system_rows(rows,direct,bad);require(s['hlr_abstentions']==1 and s['correct']==2 and not system_mastered(s,.9),'abstention not counted as success')
    bad=[dict(t) for t in trace];bad[0]['disabled']=0;require(not system_mastered(score_system_rows(rows,direct,bad),.9),'disabled control gate')
    d2=dict(details=[dict(q) for q in direct['details']]);d2['details'][2]['predicted']='start';require(not system_mastered(score_system_rows(rows,d2,trace),.9),'grammar route not bypassed')
    require(candidate_rank({'l':good},{'l':{'correct':0,'wrong_accept':3}})>candidate_rank({'l':s},{'l':{'correct':3,'wrong_accept':0}}),'system first ranking')
    return {'passed':6,'total':6}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-test',action='store_true');p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014DR2'));p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--epochs',type=int,default=12);p.add_argument('--patience',type=int,default=5);p.add_argument('--batch',type=int,default=16);p.add_argument('--eval-batch',type=int,default=16);p.add_argument('--lr',type=float,default=.001);p.add_argument('--mastery',type=float,default=.9);p.add_argument('--documents',type=int,default=24);a=p.parse_args()
    tests=self_test();print('SELF-TEST',tests,flush=True)
    if a.self_test:return
    if not(2<=a.epochs<=40 and 2<=a.patience<=a.epochs and 4<=a.batch<=64 and 1<=a.eval_batch<=64 and 0<a.lr<=.002 and .85<=a.mastery<=1 and 6<=a.documents<=48):p.error('invalid bounded configuration')
    a.run.mkdir(parents=True,exist_ok=False);t=time.perf_counter();report=dict(stage='NEXUS-014DR2',status='BLOCKED',scope=__doc__,config={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},core_updates=0,self_tests=tests,limitations=['Controlled English, not full A1. Fixed roster and supported relation ontology.','Lexical aliases and relation ontology are teacher supplied, not autonomously inferred. HLR verifies directional role bindings in simulated graph worlds. Grammar controls are answered by the parser because HLR has no grammar contract.','Negations are rejected by the positive-graph interface, not interpreted as logical negative premises.','Held-out exact normalized strings and template pairs within this script; related syntactic forms and some constructions were examined in previous experiments.','No complete 012R6 regression rerun; source/checkpoint hashes protected. Parser-only cartography, not full core instrumentation.','Recovery stage only: no BR1 lessons or CEFR exam. Simulated witness world is constructed from reference relation, so exam is a conditional inference test, not independent linguistic mastery.','Validation-selected lesson checkpoints are not full exam certification. A failed lesson does not delete earlier checkpoints.'])
    try:execute(a,report)
    except Exception as e:report.update(error=str(e),traceback=traceback.format_exc());print(report['traceback'],flush=True)
    finally:
        if 'protected_before' in report:
            report['protected_after']={p:sha(Path(p)) if Path(p).is_file() else None for p in report['protected_before']};report['protected_unchanged']=report['protected_before']==report['protected_after']
            if not report['protected_unchanged']:report['status']='INTEGRITY_FAILURE'
        report['seconds']=time.perf_counter()-t;dst=a.run/'summary.json';dst.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8');archive=a.run.parent/f'NEXUS-014DR2_report_{time.time_ns()}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:z.write(dst,'summary.json');z.write(Path(__file__),'source/'+Path(__file__).name)
        print(report['status'],'REPORT',archive,flush=True)
if __name__=='__main__':main()
