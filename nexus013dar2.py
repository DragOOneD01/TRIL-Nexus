"""013D-A-R2: recursive semantic grounding with the frozen TRIL graph core.
WordNet gloss-only, linked-sense and direct-taxonomy experiments are distinct.
No test lexicographer labels in inference, no network, no original weight writes.
"""
import argparse, collections, hashlib, itertools, json, random, re, time, zipfile
from pathlib import Path
import torch
from torch.nn import functional as F
import nexus013dar1 as r1
import nexus013da as wn
import nexus009 as r9
from nexus.checkpoint import file_hash, load, save, write_json
from nexus.learning import setup, device_for
from nexus003 import reset_mem

ROOT=Path(__file__).resolve().parent
SEED=131421; K=wn.K; SPLITS=wn.CODES; MAX_NODES=16; MAX_DEPTH=7
STOP=set('a an the of for to by in on at as is are was were be been being that which who whose and or with without from into out about than such some any one two other another each either both this these those it its their his her not no very most more less typically usually especially often any kind type sort form variety group class member example something someone large small long short wide narrow young old common ordinary special particular any several many single double tropical aquatic marine domestic wild edible native annual perennial evergreen deciduous male female adult'.split())

def read_json(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def parse_taxonomy(text):
    """Public records deliberately omit lex_filenum and all category labels."""
    out={}
    for line in text.splitlines():
        if not line or line[0].isspace():continue
        h,sep,g=line.partition('|');a=h.split();n=int(a[3],16);i=4+2*n
        if not sep or a[2]!='n' or i>=len(a):raise ValueError('bad noun pointer row')
        words=tuple(sorted(set(w.lower().replace('_',' ') for w in a[4:i:2])))
        count=int(a[i]);i+=1
        if len(a)!=i+4*count:raise ValueError('bad noun pointer count')
        parents=[]
        for j in range(i,len(a),4):
            rel,dest,pos,field=a[j:j+4]
            if rel in ('@','@i') and pos=='n' and field=='0000':parents.append(dest)
        if a[0] in out:raise ValueError('duplicate synset')
        out[a[0]]=dict(words=words,gloss=g.strip().split('; "',1)[0].strip(),parents=tuple(sorted(set(parents))))
    if not out or any(p not in out for v in out.values() for p in v['parents']):raise ValueError('missing hypernym target')
    return out

def history(old,prior):
    wn.validate(old);wn.validate(prior['wordnet'])
    for l in r1.LEVELS[:3]:r1.validate_foundation({l:prior[l]})
    ban={f:{r[f] for data in (old,prior['wordnet']) for rows in data.values() for r in rows} for f in ('id','word','gloss')}
    return ban,old['train']+prior['wordnet']['train']

# Teacher-provided definitions of basic educational senses. Matching gloss cues
# is intentionally explicit, not based on WordNet's lexicographer category.
ROOT_TEACHERS=(('animal','voluntary movement',0),('artifact','man-made object',1),
 ('body part','part of an organism',2),('communication','something that is communicated',3),
 ('food','metabolized',4),('location','point or extent in space',5),
 ('person','human being',6),('plant','lacking the power of locomotion',7),
 ('quantity','how much there is',8),('unit of measurement','standard of measurement',8),
 ('substance','physical matter',9),('material','tangible substance',9))

def teacher_roots(records,excluded):
    out=[]
    for word,cue,label in ROOT_TEACHERS:
        hits=[sid for sid,r in records.items() if word in r['words'] and cue in r['gloss'].lower() and sid not in excluded]
        if len(hits)==1:out.append(dict(id=hits[0],word=word,label=label,gloss=records[hits[0]]['gloss']))
    return out

def stem_forms(w):
    out=[w]
    if w.endswith('ies') and len(w)>3:out.append(w[:-3]+'y')
    if w.endswith('es') and len(w)>3:out.append(w[:-2])
    if w.endswith('s') and len(w)>2:out.append(w[:-1])
    return tuple(dict.fromkeys(out))

class Lexicon:
    def __init__(self,records,teacher_rows,excluded):
        self.records=records;self.index=collections.defaultdict(list);self.labels={};self.words={}
        for sid,r in records.items():
            if set(r)!= {'words','gloss','parents'}:raise ValueError('public lexical schema contains private fields')
            for w in r['words']:self.index[w].append(sid)
        for r in teacher_rows:
            sid=r['id'];y=r['label']
            if sid in excluded:raise ValueError('teacher label leaks from held-out split')
            if sid not in records or not 0<=y<K:raise ValueError('invalid teacher anchor')
            if sid in self.labels and self.labels[sid]!=y:raise ValueError('conflicting anchor')
            self.labels[sid]=y
        # Educational word meanings are explicitly supplied by R1. For WordNet
        # polysemy, these are hypotheses, not labels attached to every sense.
        self.words=dict(r1.ANCHOR_MEMORY)
        for w,ids in self.index.items():
            if len(ids)==1 and ids[0] in self.labels:self.words.setdefault(w,self.labels[ids[0]])
    def candidates(self,gloss,limit=3):
        """Bounded genus hypotheses from first clause; no target ID or label."""
        tokens=r1.tokenize(gloss);context=set(tokens)-STOP;out=[]
        for i,w in enumerate(tokens[:18]):
            if w in STOP or not w.isalpha():continue
            # Longer noun phrases first; inflection normalization only on last word.
            found=[]
            for n in range(min(4,len(tokens)-i),0,-1):
                ws=tokens[i:i+n]
                if not all(t.isalpha() for t in ws):continue
                for form in stem_forms(ws[-1]):
                    phrase=' '.join(ws[:-1]+[form]);ids=self.index.get(phrase,())
                    if phrase not in self.words and not ids:continue
                    # Explicit educational sense, then context-ranked real senses.
                    if phrase in self.words:found.append(('w:'+phrase,phrase,i))
                    ranked=sorted(ids,key=lambda x:(-len((set(r1.tokenize(self.records[x]['gloss']))-STOP)&context),x))
                    found.extend(('s:'+sid,phrase,i) for sid in ranked[:2]);break
                if found:break
            for q in found:
                if q[0] not in {x[0] for x in out}:out.append(q)
                if len(out)>=limit:return out
            # Consider only the first two plausible heads; later words are often properties.
            if found and len({q[2] for q in out})>=2:break
        return out
    def expand(self,node,mode):
        if node.startswith('w:'):
            return [('c:'+str(self.words[node[2:]]),'teacher_word')]
        if not node.startswith('s:'):return []
        sid=node[2:];r=self.records[sid]
        if sid in self.labels:return [('c:'+str(self.labels[sid]),'train_anchor')]
        if mode in ('linked','taxonomy') and r['parents']:
            return [('s:'+p,'wordnet_hypernym') for p in r['parents'][:3]]
        if mode=='taxonomy':return []
        gloss=wn.mask_gloss(r['gloss'],r['words'])
        return [(n,'gloss_hypothesis:'+w) for n,w,_ in self.candidates(gloss,2) if n!=node]

def build_graph(lex,gloss,mode='gloss',sid=None,depth=MAX_DEPTH,seed=0):
    if mode not in ('shallow','gloss','linked','taxonomy'):raise ValueError('bad mode')
    if mode=='taxonomy':
        if sid not in lex.records or sid in lex.labels:raise ValueError('taxonomy target must be unseen')
        first=[('s:'+sid,'query_synset_pointer')]
    else:
        if sid is not None:raise ValueError('text arm must not receive target synset ID')
        first=[(n,'gloss_hypothesis:'+w) for n,w,_ in lex.candidates(gloss,1 if mode=='shallow' else 3)]
    # Breadth-limited graph construction is retrieval, not category inference.
    # Node order is deterministic, cap applies to all nodes, including category sinks.
    nodes=['query'];edges=[];queue=collections.deque();expanded=set();truncated=False
    def add(a,b,why,level):
        nonlocal truncated
        if a==b:return
        if b not in nodes:
            if len(nodes)>=MAX_NODES:truncated=True;return
            nodes.append(b)
            if not b.startswith('c:'):queue.append((b,level))
        if (a,b) not in {(x,y) for x,y,_ in edges}:edges.append((a,b,why))
    for n,why in first:add('query',n,why,1)
    while queue:
        n,l=queue.popleft()
        if n in expanded:continue
        expanded.add(n)
        for dest,why in lex.expand(n,mode):
            if l>=depth and not dest.startswith('c:'):truncated=True;continue
            add(n,dest,why,l+1)
    # Permute symbolic IDs independently of category and input label.
    sy=list(r9.SYMBOLS);random.Random(seed).shuffle(sy);mapping=dict(zip(nodes,sy))
    symbolic=tuple(sorted((mapping[a],mapping[b]) for a,b,_ in edges));goals={int(n[2:]):mapping[n] for n in nodes if n.startswith('c:')}
    return dict(mode=mode,nodes=nodes,relations=edges,mapping=mapping,edges=symbolic,start=mapping['query'],goals=goals,negative_goal=sy[len(nodes)] if symbolic and len(nodes)<MAX_NODES else None,truncated=truncated,consultations=len(expanded))

def probe_goals(g):
    out=dict(g['goals'])
    if g['negative_goal'] is not None:out[-1]=g['negative_goal']
    return out

def exact_distances(g):
    distances=r9.r7.teacher(g['edges'],g['start'])
    return {k:distances[r9.IDX[s]] for k,s in probe_goals(g).items()}

def resolve(dist,strict=False):
    if any(v==r9.r006.ABSTAIN for v in dist.values()) or (-1 in dist and dist[-1]!=r9.r7.UNREACH):return None
    reached={k:v for k,v in dist.items() if k>=0 and 0<v<r9.r7.UNREACH}
    if not reached:return None
    if strict:return next(iter(reached)) if len(reached)==1 else None
    near=[k for k,v in reached.items() if v==min(reached.values())]
    return near[0] if len(near)==1 else None

@torch.no_grad()
def solve_graphs(graphs,models,d,oracle=False):
    """Same public graphs for exact control and frozen learned frontier. No labels."""
    if oracle:return [exact_distances(g) for g in graphs]
    pairs=sorted({e for g in graphs for e in g['edges']});pair_vectors={}
    if pairs:
        rows=[r9.r7.Input('pair',(e,),e[0],e[1],'lexical',2,'normal') for e in pairs]
        c=r9.r7.encode(models['core'],rows,d,8)
        pair_vectors={e:c[(e,)][0] for e in pairs}
    out=[{} for g in graphs];jobs=[];indices=[]
    for i,g in enumerate(graphs):
        for k,goal in probe_goals(g).items():
            jobs.append(r9.r7.Input(str(i),g['edges'],g['start'],goal,'lexical',len(g['nodes']),'normal'));indices.append((i,k))
    for start in range(0,len(jobs),64):
        chunk=jobs[start:start+64];cache={es:torch.stack([pair_vectors[e] for e in es]) for es in {q.edges for q in chunk}}
        t=r9.r006.transitions(models['head'],chunk,cache,d,32)
        p,_,_,_=r9.r006.rollout(t,'fixed',models['controller'],r9.REF['thresholds']['learned'],15,d)
        for (i,k),v in zip(indices[start:start+64],p.tolist()):out[i][k]=v
    return out

def hybrid(direct,g,l):
    # Text-linked evidence may be wrong. Agreement preferred; raw fallback is diagnostic.
    if g is not None and g==l:return g
    if direct in (g,l):return direct
    if l is not None and g is None:return l
    if g is not None and l is None:return g
    return direct

def safe(direct,confidence,g,l,threshold,mode):
    if g is not None and g==l:return g
    if mode=='agreement':return None
    if g is not None and l is not None:return None
    if confidence>=threshold and direct in (g,l):return direct
    return None

def metrics(rows,pred):
    n=len(rows);correct=sum(p==r['label'] for r,p in zip(rows,pred));accepted=sum(p is not None for p in pred)
    return dict(n=n,correct=correct,wrong=accepted-correct,abstain=n-accepted,accuracy=correct/max(1,n),coverage=accepted/max(1,n),selective_accuracy=correct/max(1,accepted),per_class={wn.CLASSES[c]:sum(p==j for r,p in zip(rows,pred) if r['label']==j)/max(1,sum(r['label']==j for r in rows)) for j,c in enumerate(wn.CODES)})

def calibrate(rows,records):
    opts=[]
    for mode,t in [('agreement',1.01)]+[('supported',t) for t in (.5,.7,.8,.9,.95,.99)]:
        pp=[safe(q['direct'],q['confidence'],q['gloss_strict'],q['linked_strict'],t,mode) for q in records];m=metrics(rows,pp)
        opts.append(dict(mode=mode,threshold=t,metrics=m))
    # Dev-only calibration. If no qualifying policy, retain most accurate conservative option.
    eligible=[x for x in opts if x['metrics']['coverage']>=.30 and x['metrics']['selective_accuracy']>=.90]
    selected=max(eligible,key=lambda x:(x['metrics']['correct'],-x['metrics']['wrong'])) if eligible else dict(mode='abstain',threshold=1.01,metrics=metrics(rows,[None]*len(rows)))
    return selected,opts

def safe_apply(q,config,direct=None):
    if config['mode']=='abstain':return None
    return safe(q['direct'] if direct is None else direct,q['confidence'],q['gloss_strict'],q['linked_strict'],config['threshold'],config['mode'])

def direct_fit(model,data,foundation,lex,d,steps,root):
    # Train same initialized model only on fresh train, replay foundation train.
    # No test labels or checkpoint writes outside the new run.
    rng=random.Random(SEED);opt=torch.optim.AdamW(model.parameters(),lr=.001,foreach=False);hist=[];best=None
    train=r1.tensorize(data['train'],d,lex.words);dev=r1.tensorize(data['dev'],d,lex.words)
    old={l:{s:r1.tensorize(foundation[l][s],d,{}) for s in ('train','dev')} for l in r1.LEVELS[:3]}
    for step in range(1,steps+1):
        model.train();level=rng.choice(r1.LEVELS[:3]);q=old[level]['train'];a=torch.tensor([rng.randrange(len(train[-1])) for _ in range(48)],device=d);b=torch.tensor([rng.randrange(len(q[-1])) for _ in range(16)],device=d)
        x,c,e,y=[torch.cat((t[a],v[b])) for t,v in zip(train,q)];opt.zero_grad(set_to_none=True);loss=F.cross_entropy(model(x,c,e),y);loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//8) and step!=steps:continue
        m=wn.metrics(data['dev'],r1.predict(model,dev));ret={l:r1.measure(model,foundation[l]['dev'],q['dev']) for l,q in old.items()};retained=all(r1.mastered(v,l) for l,v in ret.items());score=(retained,m['correct'],min(v['accuracy'] for v in ret.values()));hist.append(dict(step=step,loss=float(loss.detach()),dev=m,retention=ret));print('direct',step,m['correct'],'/',len(data['dev']),'retained',retained,flush=True)
        if best is None or score>best[0]:best=(score,step,r1.snapshot(model))
    model.load_state_dict(best[2]);save(root/'direct_candidate.pt',dict(state=best[2],step=best[1],arm='recursive_direct_replay'));write_json(root/'training.json',hist);return model

def evaluate_graphs(rows,direct,lex,models,d,oracle,include_taxonomy=True,seed=SEED):
    modes=('shallow','gloss','linked')+(('taxonomy',) if include_taxonomy else ())
    graphs=[]
    for i,r in enumerate(rows):
        for j,mode in enumerate(modes):
            graphs.append(build_graph(lex,r['gloss'],mode,r['id'] if mode=='taxonomy' else None,1 if mode=='shallow' else MAX_DEPTH,seed+i*17+j))
    pred=solve_graphs(graphs,models,d,oracle);exact=[exact_distances(g) for g in graphs]
    records=[];correct=total=negative_correct=negative_total=0
    for i,(r,(candidate,conf)) in enumerate(zip(rows,direct)):
        q=dict(id=r['id'],direct=candidate,confidence=conf,graphs={});offset=i*len(modes)
        for j,mode in enumerate(modes):
            g=graphs[offset+j];p=pred[offset+j];e=exact[offset+j]
            correct+=sum(p[k]==v for k,v in e.items());total+=len(e)
            if -1 in e:negative_total+=1;negative_correct+=p[-1]==e[-1]
            q[mode]=resolve(p);q[mode+'_strict']=None if g['truncated'] else resolve(p,True);q[mode+'_exact']=resolve(e);q['graphs'][mode]=dict(graph=g,neural=p,exact=e)
        q['hybrid']=hybrid(candidate,q['gloss'],q['linked']);records.append(q)
    return records,dict(correct=correct,total=total,negative_correct=negative_correct,negative_total=negative_total)

def fixture():
    # Unseen names with explicit definitions and distractor-free multi-hop anchors.
    public={};rows=[];teachers=[];data={s:[] for s in ('train','dev','exam')}
    for j,c in enumerate(wn.CODES):
        anchor=r1.ANCHORS[j][0];sid=f'base-{j}';mid=f'mid-{j}';mword='zqmid'+chr(97+j)
        public[sid]=dict(words=(anchor,),gloss='an educational anchor',parents=());public[mid]=dict(words=(mword,),gloss=f'a {anchor}',parents=(sid,));teachers.append(dict(id=sid,label=j,word=anchor,gloss='an educational anchor'))
        for split,n in [('train',8),('dev',3),('exam',3)]:
            for i in range(n):
                name='zq'+split+chr(97+j)+chr(97+i);sid2=f'{split}-{j}-{i}';g=f'a {mword} in sample context {i}'
                public[sid2]=dict(words=(name,),gloss=g,parents=(mid,));data[split].append(dict(id=sid2,word=name,gloss=g+' '+split,label=j))
    return public,data,teachers

def check_hashes(root,paths):return {str(p):file_hash(p) for p in paths}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-013DAR2'));p.add_argument('--previous',type=Path,default=Path('runs/NEXUS-013DAR1'));p.add_argument('--lexical-from',type=Path,default=Path('runs/NEXUS-013DA'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--steps',type=int,default=512);p.add_argument('--wordnet',type=Path);p.add_argument('--audit-only',action='store_true');p.add_argument('--smoke',action='store_true');p.add_argument('--oracle-graphs',action='store_true');a=p.parse_args(argv);a.small=False
    if not 8<=a.steps<=4096:p.error('steps must be 8..4096')
    if a.smoke and not a.oracle_graphs:p.error('smoke requires --oracle-graphs; no trained core claim')
    d=device_for(a.device);setup(SEED,d);start=time.perf_counter();reset_mem(d)
    if a.audit_only:
        public,data,teacher=fixture();lex=Lexicon(public,teacher,set());g=build_graph(lex,data['exam'][0]['gloss']);print('AUDIT PASS',len(g['nodes']),resolve(exact_distances(g)));return
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False)
    source={};paths=[];models={};hashes={};ban={f:set() for f in ('id','word','gloss')}
    model=r1.ConceptEncoder(True).to(d)
    if a.smoke:
        public,data,teacher=fixture();foundation=r1.foundation(smoke=True);source={'kind':'synthetic_fixture'}
    else:
        oldpath=a.lexical_from/'curriculum.json';priorpath=a.previous/'curriculum.json';old=read_json(oldpath);prior=read_json(priorpath);ban,teacher=history(old,prior);foundation={l:prior[l] for l in r1.LEVELS[:3]}
        path=a.wordnet or a.lexical_from/'wordnet_source.archive';
        if path.stat().st_size>wn.LIMIT:raise ValueError('archive too large')
        blob=path.read_bytes();text,lic=wn.archive_data(blob);oldmanifest=read_json(a.lexical_from/'manifest.json');priormanifest=read_json(a.previous/'manifest.json')
        sha=wn.sha(text.encode('ascii'))
        if file_hash(oldpath)!=read_json(a.lexical_from/'summary.json')['output_hashes']['curriculum.json'] or file_hash(priorpath)!=read_json(a.previous/'summary.json')['output_hashes']['curriculum.json']:raise ValueError('curriculum integrity mismatch')
        if any(m['source']['data_sha256']!=sha for m in (oldmanifest,priormanifest)):raise ValueError('historical WordNet differs')
        rows=wn.parse_nouns(text);public=parse_taxonomy(text);data,eligible=r1.natural(rows,ban,seed=SEED);del rows,text,blob
        source=dict(kind='WordNet 3.0',data_sha256=sha,records=len(public),eligible=eligible);(root/'WORDNET-LICENSE.txt').write_bytes(lic)
        cp=a.previous/'progressive_hier/composition.pt';st=load(cp)
        if st['level']!='composition' or st['arm']!='progressive_hier' or not st['promoted']:raise ValueError('need promoted composition checkpoint')
        oldsummary=read_json(a.previous/'summary.json');expected=oldsummary['output_hashes']['progressive_hier/composition.pt']
        if file_hash(cp)!=expected:raise ValueError('composition hash mismatch')
        model.load_state_dict(st['state']);paths=[oldpath,priorpath,path,cp,a.lexical_from/'manifest.json',a.lexical_from/'summary.json',a.previous/'manifest.json',a.previous/'summary.json']
        if not a.oracle_graphs:models,hashes,_=r9.load_models(a,d);paths.extend(a.checkpoints/v for v in r9.CHECKPOINTS.values())
    before=check_hashes(root,paths)
    exclude={r['id'] for s in ('dev','exam') for r in data[s]}
    if not a.smoke:exclude|={r['id'] for dd in (old,prior['wordnet']) for s in ('dev','exam') for r in dd[s]}
    known_ids={r['id'] for r in teacher+data['train']};roots=[r for r in teacher_roots(public,exclude) if r['id'] not in known_ids];lex=Lexicon(public,teacher+data['train']+roots,exclude)
    write_json(root/'curriculum.json',data);write_json(root/'anchor_labels.json',dict(synsets=lex.labels,words=lex.words))
    original_ret={l:r1.predict(model,r1.tensorize(foundation[l]['exam'],d,{})) for l in r1.LEVELS[:3]}
    model=direct_fit(model,data,foundation,lex,d,a.steps,root)
    retention={}
    for l in r1.LEVELS[:3]:
        rr=foundation[l]['exam'];pred=r1.predict(model,r1.tensorize(rr,d,{}));retention[l]=dict(original=wn.metrics(rr,original_ret[l]),candidate=wn.metrics(rr,pred),lost=sum(o[0]==r['label'] and n[0]!=r['label'] for r,o,n in zip(rr,original_ret[l],pred)))
    dev=data['dev'];dev_records,dev_core=evaluate_graphs(dev,r1.predict(model,r1.tensorize(dev,d,lex.words)),lex,models,d,a.oracle_graphs,seed=SEED+1)
    safe_config,options=calibrate(dev,dev_records)
    # Candidate raw policies chosen from Dev only. Taxonomy-ID arm excluded.
    raw_arms=('direct','shallow','gloss','linked','hybrid');dev_metrics={arm:metrics(dev,[q[arm] for q in dev_records]) for arm in raw_arms};selected=max(('gloss','linked','hybrid'),key=lambda k:(dev_metrics[k]['correct'],-dev_metrics[k]['wrong']))
    write_json(root/'selection.json',dict(selected=selected,dev=dev_metrics,safe=safe_config,options=options,dev_core=dev_core))
    exam=data['exam'];counter=wn.swapped(exam,SEED+2);sets={'normal':exam,'counterfactual':counter};results={};records={};cores={};rng=random.Random(SEED+3)
    for name,rr in sets.items():
        pp=r1.predict(model,r1.tensorize(rr,d,lex.words));qs,core=evaluate_graphs(rr,pp,lex,models,d,a.oracle_graphs,name=='normal',SEED+4);cores[name]=core
        for q,r in zip(qs,rr):
            q['safe']=safe_apply(q,safe_config);q['label']=r['label'];q['gloss_text']=r['gloss'];q['forced']=rng.choice([k for k in range(K) if k!=q['direct']]);q['recovered']=hybrid(q['forced'],q['gloss'],q['linked']);q['safe_recovered']=safe_apply(q,safe_config,q['forced']) # adversarial label swap keeps confidence unchanged
        arms=raw_arms+('linked_exact','safe','forced','recovered','safe_recovered')+(('taxonomy','taxonomy_exact') if name=='normal' else ())
        results[name]={arm:metrics(rr,[q[arm] for q in qs]) for arm in arms};records[name]=qs
    normal=records['normal'];recover=dict(natural_wrong=sum(q['direct']!=q['label'] for q in normal),natural_corrected=sum(q['direct']!=q['label'] and q[selected]==q['label'] for q in normal),natural_lost=sum(q['direct']==q['label'] and q[selected]!=q['label'] for q in normal),forced_wrong=sum(q['forced']!=q['label'] for q in normal),forced_corrected=sum(q['forced']!=q['label'] and q['recovered']==q['label'] for q in normal),forced_safe_corrected=sum(q['forced']!=q['label'] and q['safe_recovered']==q['label'] for q in normal))
    r=results['normal'];core_total=sum(v['total'] for v in cores.values());core_correct=sum(v['correct'] for v in cores.values());criteria=dict(real_wordnet=not a.smoke,trained_core=not a.oracle_graphs,history_excluded=not a.smoke,graph_accuracy=core_total>0 and core_correct/core_total>=.99,negative_probes=all(v['negative_total']>0 and v['negative_correct']==v['negative_total'] for v in cores.values()),normal_accuracy=r[selected]['accuracy']>=.65,counterfactual_accuracy=results['counterfactual'][selected]['accuracy']>=.60,selective_accuracy=r['safe']['selective_accuracy']>=.90,selective_coverage=r['safe']['coverage']>=.30,retention=all(r1.mastered(v['candidate'],l) for l,v in retention.items()),recovery=recover['natural_corrected']>recover['natural_lost'],originals_unchanged=before==check_hashes(root,paths))
    advantage=r[selected]['accuracy']>=r['direct']['accuracy']+.03 and results['counterfactual'][selected]['accuracy']>=results['counterfactual']['direct']['accuracy'] and recover['natural_corrected']>recover['natural_lost']
    write_json(root/'exam_predictions.json',records);write_json(root/'dev_predictions.json',dev_records)
    files=[Path(__file__),ROOT/'tests/test_nexus013dar2.py',ROOT/'NEXUS-013DAR2.md',ROOT/'nexus013dar1.py',ROOT/'nexus013da.py',ROOT/'nexus009.py',ROOT/'nexus005r7.py',ROOT/'nexus006.py']
    write_json(root/'manifest.json',dict(source=source,seed=SEED,device=str(d),oracle_graphs=a.oracle_graphs,steps=a.steps,excluded={f:len(v) for f,v in ban.items()},counts={s:len(rr) for s,rr in data.items()},anchor_synsets=len(lex.labels),anchor_words=len(lex.words),teacher_roots=roots,protected=before,core_hashes=hashes,source_hashes={f.relative_to(ROOT).as_posix():file_hash(f) for f in files}))
    summary=dict(pass_all=all(criteria.values()),advantage=advantage,criteria=criteria,selected=selected,results=results,core=cores,recovery=recover,retention=retention,seconds=time.perf_counter()-start,peak_reserved_mib=torch.cuda.max_memory_reserved(d)/2**20 if d.type=='cuda' else None,output_hashes={f.relative_to(root).as_posix():file_hash(f) for f in root.rglob('*') if f.is_file()});write_json(root/'summary.json',summary)
    report=root.parent/f'NEXUS-013DAR2_report_{time.strftime("%Y%m%d_%H%M%S")}_{time.time_ns()%1000000000:09d}.zip'
    with zipfile.ZipFile(report,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(root).as_posix())
        for f in files:z.write(f,'source/'+f.relative_to(ROOT).as_posix())
    print('PASS',summary['pass_all'],'ADVANTAGE',advantage,'SELECTED',selected,'REPORT',report,flush=True)
if __name__=='__main__':main()
