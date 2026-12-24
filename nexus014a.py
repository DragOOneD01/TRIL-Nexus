"""TRIL Academy 014A: read-only placement, not training or certification.
Native semantic checkpoints, bounded adaptive reasoning and controlled-English core.
--reports-only explicitly disables new graph/core/parser inference; historical replay
is kept distinct from fresh authored controlled probes. No automatic promotion.
"""
import argparse, collections, hashlib, io, json, random, time, zipfile
from pathlib import Path
from types import SimpleNamespace
import torch
from torch.nn import functional as F
import nexus013dar8 as cart
import nexus013dar4 as r4
import nexus011 as r11
from nexus.checkpoint import file_hash, load, write_json
from nexus.learning import setup, device_for
r3,r2,r1,wn,r9=r4.r3,r4.r2,r4.r1,r4.wn,r4.r9
ROOT=Path(__file__).resolve().parent
SEED=140001; CLASSES=[wn.CLASSES[c] for c in wn.CODES]
# These are teacher-authored educational senses, not universal lexical assertions.
DESCRIPTIONS=(
 ('dog','a domesticated canine often kept as a companion'),('horse','a four legged equine ridden by people'),('eagle','a large bird of prey with hooked beak'),('fish','an aquatic vertebrate that breathes through gills'),
 ('chair','a piece of furniture designed for one seated individual'),('hammer','an implement with a heavy striking head and handle'),('table','a raised flat surface supported by legs for work or dining'),('bottle','a narrow necked container for liquids'),
 ('hand','the grasping extremity at the end of an arm'),('heart','the muscular organ that pumps blood'),('finger','one of the digits on the upper limb'),('lung','an organ involved in breathing air'),
 ('message','information transmitted from a sender to a recipient'),('signal','a sign used to convey information'),('request','an expression asking someone for something'),('warning','a notice of possible danger'),
 ('bread','a baked edible loaf made from flour and dough'),('cheese','a solid edible product made from milk curds'),('soup','a liquid dish usually served in a bowl'),('rice','edible grains commonly boiled for a meal'),
 ('city','a large populated urban settlement'),('village','a small settlement in the countryside'),('island','a tract of land entirely surrounded by water'),('valley','a low area between hills or mountains'),
 ('teacher','someone who instructs learners'),('doctor','a human trained to provide medical treatment'),('farmer','someone who cultivates crops for a living'),('sailor','a human who works aboard a ship'),
 ('oak','a woody organism that produces acorns'),('rose','a flowering shrub often bearing thorns'),('fern','a spore producing organism with fronds'),('moss','a small nonvascular green organism growing in mats'),
 ('kilogram','a metric unit equal to one thousand grams'),('litre','a metric unit of volume equal to one cubic decimetre'),('dozen','a count of twelve items'),('meter','a metric unit of length equal to one hundred centimetres'),
 ('water','a clear liquid composed of hydrogen and oxygen'),('iron','a metallic element with atomic number twenty six'),('oxygen','a gaseous element needed for aerobic respiration'),('salt','a crystalline chemical compound commonly dissolved in liquid'))
# Contrastive sense examples deliberately use the same ambiguous word, in different contexts.
SENSES=(('crane','a crane with feathers hunts in shallow wetlands',0,'a crane with cables lifts heavy construction loads',1),
 ('bat','a bat flies at dusk and hunts insects',0,'a bat is swung to strike a ball',1),
 ('mouse','a mouse has fur and gnaws seeds',0,'a mouse controls a pointer on a computer screen',1),
 ('mole','a mole burrows underground and eats worms',0,'a mole secretly passes information to another organization',6),
 ('seal','a seal swims and feeds on marine prey',0,'a seal is a device for stamping an official mark',1),
 ('tongue','a tongue is a muscular organ in the mouth',2,'a tongue is a language shared by speakers',3),
 ('plant','a plant grows leaves and obtains energy from sunlight',7,'a plant is a factory building where goods are manufactured',1),
 )
ALIASES=(('dog','domestic canine','horse'),('chair','seat for one','hammer'),('heart','blood pumping organ','lung'),('request','a plea for help','warning'),('bread','baked loaf','cheese'),('village','rural settlement','island'),('doctor','physician','farmer'),('oak','acorn bearing tree','fern'),('dozen','twelve items','litre'),('water','dihydrogen monoxide','iron'))
ANTONYMS=(('hot','warm','cold'),('big','large','small'),('fast','quick','slow'),('happy','joyful','sad'),('bright','luminous','dark'),('wet','damp','dry'),('easy','simple','difficult'),('begin','start','finish'),('near','close','far'),('empty','vacant','full'),('strong','powerful','weak'),('clean','unsoiled','dirty'))
TOOLS={
 'active': {'R1':'native foundational encoder and 4480-item retention exam', 'R2_R4':'native R2 direct encoder and R4 verifier initialized historically from R3, lexical memory and bounded graph evidence; compare with R1, do not auto-promote', 'R8':'actual activation hooks, CKA, effective rank, coactivation map (diagnostic only)', '009_011':'when local core is present: frozen validated HLR, Frontier, adaptive controller, recovery, exact-key episodic memory and factorized parser'},
 'available_not_run': {'REPLAY':'use only prior Train in subsequent classes; no updates in placement','ACL':'exact transaction/rollback utility only, no demonstrated learning gain','ALI':'diagnostic tool; no default adaptive training policy','012R5_R6':'epistemic investigation in future evidence tasks; no automatic transfer','013A':'bounded external acquisition; not needed in a read-only offline exam','SNI_PNGC':'candidate interventions only if bottleneck demonstrated'},
 'not_promoted': ['JEPA','NCM','ACL educational policy','ALI educational policy','Homeostasis']}

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha(b):return hashlib.sha256(b).hexdigest()
class Archive:
    """Use a complete local run preferentially; otherwise recursively discover one report.
    Ambiguous non-identical archives require an explicit path, never guess newest.
    """
    def __init__(self,root,name,explicit=None):
        root=Path(root);local=root/name
        if explicit:self.path=Path(explicit).resolve()
        elif (local/'summary.json').is_file():self.path=local.resolve()
        else:
            q=sorted(root.rglob(name+'_report_*.zip'));u={}
            for p in q:u.setdefault(file_hash(p),p)
            require(len(u)==1,f'{name}: need local run or unique report in {root}; use --{name.lower().split("-")[-1]}-report')
            self.path=next(iter(u.values())).resolve()
        require(self.path.exists(),'missing source '+str(self.path))
        self.inputs={};self.summary=json.loads(self.raw('summary.json'))
    def raw(self,n):
        if self.path.is_dir():
            p=self.path/n;b=p.read_bytes();self.inputs[str(p)]=sha(b);return b
        self.inputs[str(self.path)]=self.inputs.get(str(self.path)) or file_hash(self.path)
        with zipfile.ZipFile(self.path) as z:return z.read(n)
    def checked(self,n):
        b=self.raw(n);require(sha(b)==self.summary.get('output_hashes',{}).get(n),'source hash mismatch '+str(self.path)+' '+n);return b
    def obj(self,n):return json.loads(self.checked(n))
    def checkpoint(self,n):return torch.load(io.BytesIO(self.checked(n)),map_location='cpu',weights_only=True)

def add(rows,skill,gloss,label,group=None,**meta):
    rows.append(dict(id=f'014a:{skill}:{len(rows)}',skill=skill,gloss=gloss,label=int(label),group=group,**meta))

def probes(seed=SEED):
    rows=[];rng=random.Random(seed)
    for c,ws in enumerate(r1.ANCHORS):
        for w in ws:add(rows,'lexical_category',w,c,word=w)
    for w,g in DESCRIPTIONS:
        require(w in r1.ANCHOR_MEMORY,'bad teaching sense');add(rows,'property_gloss',g,r1.ANCHOR_MEMORY[w],word=w)
    # Use three different categories and new combinations of three entities.
    # Historical single words/pairs may overlap; this is a controlled placement,
    # not a claim of unseen lexical inventory or blind independent exam.
    for c in range(len(CLASSES)):
        for j in range(4):
            b=(c+3+j)%10;d=(c+7+j)%10
            a,x,z=[rng.choice(r1.ANCHORS[k]) for k in (c,b,d)]
            for left,right,k in ((a,x,c),(x,a,b)):
                group=f'{c}:{j}'
                add(rows,'relation_focus',f'among the {z} and the {right}, attend to the {left} alone',k,group)
                add(rows,'negation_scope',f'the selected item is neither the {z} nor the {right}; it is the {left}',k,group)
                add(rows,'composition_focus',f'the {left} that is beside the {right} and behind the {z} is the target',k,group)
    for w,a,y,b,z in SENSES:
        add(rows,'context_sense_category',a,y,w,word=w);add(rows,'context_sense_category',b,z,w,word=w)
    # A name is supplied within the sentence, not inserted into long-term memory.
    for j,(w,g) in enumerate(DESCRIPTIONS):
        name='novel'+chr(97+j//26)+chr(97+j%26)
        add(rows,'nonce_context_category',f'{name} means {g}. identify the category of {name}',r1.ANCHOR_MEMORY[w],word=name)
    require(len({r['gloss'] for r in rows})==len(rows),'duplicate probe text')
    return rows

def score(rows,p):
    require(len(rows)==len(p),'prediction count mismatch');stats={}
    for skill in sorted({r['skill'] for r in rows}):
        z=[(r,y) for r,y in zip(rows,p) if r['skill']==skill];by=collections.defaultdict(list);groups=collections.defaultdict(list)
        for r,y in z:
            ok=r['label']==y;by[r['label']].append(ok)
            if r['group'] is not None:groups[r['group']].append(ok)
        n=len(z);k=sum(r['label']==y for r,y in z);pc={CLASSES[c]:dict(n=len(v),correct=sum(v),accuracy=sum(v)/len(v)) for c,v in sorted(by.items())}
        stats[skill]=dict(n=n,correct=k,accuracy=k/n,macro=sum(v['accuracy'] for v in pc.values())/len(pc),per_class=pc,groups=len(groups),groups_all_correct=sum(all(v) for v in groups.values()),group_accuracy=sum(all(v) for v in groups.values())/len(groups) if groups else None)
    return stats

@torch.no_grad()
def native_vectors(model,texts,d):
    # Parameter-free diagnostic: native semantic head activation, not a trained identity decoder.
    t=r1.tensorize([dict(gloss=s,label=0) for s in texts],d,{})
    out=[];hook=model.head[2].register_forward_hook(lambda m,i,o:out.append(o.detach().cpu()))
    try:
        model.eval()
        for start in range(0,len(texts),64):model(*(v[start:start+64] for v in t[:3]))
    finally:hook.remove()
    return F.normalize(torch.cat(out),dim=-1)

def identity_probe(model,d):
    queries=[(w,g) for w,g in DESCRIPTIONS]+[(w,g) for w,g,_ in ALIASES]
    words=[w for ws in r1.ANCHORS for w in ws];v=native_vectors(model,words+[g for _,g in queries],d);rows=[]
    for i,(w,g) in enumerate(queries):
        cand=list(r1.ANCHORS[r1.ANCHOR_MEMORY[w]]);ids=[words.index(x) for x in cand];s=v[ids]@v[len(words)+i];order=s.argsort(descending=True).tolist();rows.append(dict(word=w,description=g,candidates=cand,rank=order.index(cand.index(w))+1,prediction=cand[order[0]],similarities=s.tolist()))
    return dict(n=len(rows),top1=sum(r['rank']==1 for r in rows),top3=sum(r['rank']<=3 for r in rows),chance=1/8,rows=rows)

def association_probe(model,d):
    # A similarity ranking tests this particular representation/readout, not logical entailment.
    rows=[];triples=ALIASES+ANTONYMS;v=native_vectors(model,[s for t in triples for s in t],d)
    for i,(a,b,c) in enumerate(triples):
        x,y,z=v[i*3:i*3+3];p=float(x@y);q=float(x@z);rows.append(dict(anchor=a,positive=b,contrast=c,kind='alias' if i<len(ALIASES) else 'synonym_vs_antonym',positive_similarity=p,contrast_similarity=q,correct=p>q))
    return dict(n=len(rows),correct=sum(r['correct'] for r in rows),rows=rows)

def retention(model,f,d):
    out={};pred=[]
    for l in r1.LEVELS[:3]:
        rows=f[l]['exam'];p=[x for x,_ in r1.predict(model,r1.tensorize(rows,d,{}))];y=[r['label'] for r in rows];out[l]=dict(n=len(rows),correct=sum(a==b for a,b in zip(y,p)));pred+=p
    return out,pred

def activation_map(e,v,base,rows,records,memory,d):
    pack=cart.pack_records(rows,records,memory,d);z=cart.forward(e,v,pack,d,capture=True);b=cart.forward(base,v,pack,d,capture=True);y=[r['label'] for r in rows];p=z['pred'];maps={}
    for k in cart.LAYERS:
        a=z['summ'][k];maps[k]=dict(cka=cart.cka(b['summ'][k],a),effective_rank=cart.effective_rank(a),candidate_communities=cart.communities(a,y,p,k))
    return z['pred'],maps

def class_plan(stats,ids,assoc,ret,parser,core,full):
    # Readiness is descriptive, not promotion: missing task outputs are explicitly marked.
    def eval_skill(name):
        q=stats.get(name)
        if not q:return 'NOT_TESTED'
        return 'MEETS_PROBE' if q['accuracy']>=.90 and q['macro']>=.90 and min(v['accuracy'] for v in q['per_class'].values())>=.80 and (q['group_accuracy'] is None or q['group_accuracy']>=.90) else 'BELOW_TARGET'
    def grade(i,name,measured,missing):
        return dict(number=i,name=name,probes=measured,missing=missing,status='NOT_TESTED' if not measured else 'BELOW_TARGET' if 'BELOW_TARGET' in measured.values() else 'PARTIAL' if missing or any(v!='MEETS_PROBE' for v in measured.values()) else 'MEETS_PLACEMENT_PROBES',promotion_authorized=False)
    def threshold(k,n):return 'MEETS_PROBE' if n and k/n>=.90 else 'BELOW_TARGET'
    return [grade(0,'Placement and retention',{'foundation':'MEETS_PROBE' if all(q['correct']==q['n'] for q in ret.values()) else 'BELOW_TARGET'},[]),
       grade(1,'Lexical Grounding',{'lexical_category':eval_skill('lexical_category'),'same_class_identity_readout':threshold(ids['top1'],ids['n'])},['explicit concept identity and sense output, independent generalization exam']),
       grade(2,'Conceptual Properties',{'property_gloss':eval_skill('property_gloss')},['explicit property binding, property truth/falsehood']),
       grade(3,'Semantic Association',{'native_similarity':threshold(assoc['correct'],assoc['n'])},['explicit synonym/antonym/relatedness relation output']),
       grade(4,'Relational Understanding',{'relation_focus':eval_skill('relation_focus'),**({'controlled_relational_pipeline':threshold(core['joint_correct'],core['n'])} if core else {})},['unrestricted functional/spatial/part-whole relations']+([] if core else ['local cognitive pipeline not executed'])),
       grade(5,'Grammatical Grounding',{'controlled_parser':threshold(parser['correct'],parser['n'])} if parser else {},['open vocabulary and general grammar']+([] if parser else ['local 011 parser not executed'])),
       grade(6,'Contextual Understanding',{'negation_scope':eval_skill('negation_scope'),'context_sense_category':eval_skill('context_sense_category')},['same-category word sense discrimination, complex negation scope']),
       grade(7,'Compositional Language',{'composition_focus':eval_skill('composition_focus')},['general proposition-level composition']),
       grade(8,'Autonomous Vocabulary Acquisition',{'nonce_context_category':eval_skill('nonce_context_category')},['persistent learning of a new identity and transfer; no training in 014A']),
       grade(9,'Reading Comprehension',{},['fresh independent natural texts and question answering; historical WordNet replay is diagnostic only']),
       grade(10,'Language Generation',{},['no validated natural language decoder'])]

def controlled_pipeline(a,d,models):
    cp=a.checkpoints/'NEXUS-011/factorized/selected.pt';tr=cp.parent/'training.json';manifest=cp.parent.parent/'manifest.json'
    t=json.loads(tr.read_text());require(t['sha256']==file_hash(cp),'011 parser hash mismatch');st=load(cp);require(st['architecture']=='factorized' and st['vocab']==r11.VOC and tuple(st['labels'])==r11.LABELS,'011 parser schema mismatch');p=r11.FactorizedParser().to(d);p.load_state_dict(st['model']);p.eval()
    clauses=r11.examples(a.seed+100,'exam',260)+r11.unsupported_probes(a.seed+101);pred=r11.predict(p,clauses,d,.8);scores=r11.score(clauses,pred);parser=dict(n=scores['all']['total'],correct=scores['all']['correct'],details=scores,rows=[dict(text=r.text,roster=r.roster,expected=r.label,prediction=y,confidence=c) for r,(y,c) in zip(clauses,pred)])
    # Recreate prior 011 graphs to exclude them, as well as validated 009/010 history.
    ban=r11.history();h=json.loads(manifest.read_text());used=set(ban)
    for i in range(2):_,used=r9.mixed_dataset(h['seed']+1000+i*1000003,h['groups'],used)
    rows,_=r9.mixed_dataset(a.seed+102,1,used);s,detail=r11.pipeline(models,{'factorized':p},rows,a.seed+103,d,16)
    chosen=[v for k,v in s.items() if k.startswith(('seen/factorized/','combo/factorized/'))];core=dict(n=sum(v['total'] for v in chosen),joint_correct=sum(v['joint_correct'] for v in chosen),wrong=sum(v['wrong'] for v in chosen),details=s,rows=detail)
    return parser,core,{str(q):file_hash(q) for q in (cp,tr,manifest)}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014A'));p.add_argument('--checkpoints',type=Path,default=Path('runs'));p.add_argument('--reports',type=Path);p.add_argument('--device',choices=('auto','cpu','cuda'),default='cpu');p.add_argument('--seed',type=int,default=SEED);p.add_argument('--reports-only',action='store_true');p.add_argument('--audit-only',action='store_true');p.add_argument('--wordnet',type=Path)
    for key in ('013da','013dar1','013dar2','013dar3','013dar4'):p.add_argument('--'+key+'-report',type=Path)
    a=p.parse_args(argv);a.small=False;d=device_for(a.device);setup(a.seed,d,threads=2);start=time.perf_counter();rows=probes(a.seed)
    if a.audit_only:
        e=r1.ConceptEncoder(True).to(d);b=identity_probe(e,d);require(b['n']==len(DESCRIPTIONS)+len(ALIASES),'identity audit');print('AUDIT PASS',len(rows),'controlled placement probes; native representation readout');return
    root=a.run.resolve();root.mkdir(parents=True,exist_ok=False);source_root=a.reports or a.checkpoints
    def src(name):return Archive(source_root,'NEXUS-'+name.upper(),getattr(a,name+'_report'))
    s1,s2,s4=[src(n) for n in ('013dar1','013dar2','013dar4')]
    f=s1.obj('curriculum.json');base=cart.encode_model(s1.checkpoint('progressive_hier/composition.pt')['state'],d);direct=cart.encode_model(s2.checkpoint('direct_candidate.pt')['state'],d);anc=s2.obj('anchor_labels.json');memory=anc['words'];vs=s4.checkpoint('investigation_verifier.pt');v=cart.verify_model(vs['model'],d);before=cart.model_digest(direct,v);before_base=cart.model_digest(base,v)
    ret,rp=retention(base,f,d);ret2,rp2=retention(direct,f,d);require(sum(q['n'] for q in ret.values())==4480,'expected complete historical foundation exam')
    texts=[r['gloss'] for r in rows];pp={k:r3.probabilities(e,texts,m,d) for k,e,m in [('r1_no_memory',base,{}),('r2_no_memory',direct,{}),('r2_with_memory',direct,memory)]};pred={k:[r3.top(q) for q in z] for k,z in pp.items()};results={k:score(rows,z) for k,z in pred.items()}
    identity={k:identity_probe(e,d) for k,e in [('r1',base),('r2',direct)]};assoc={k:association_probe(e,d) for k,e in [('r1',base),('r2',direct)]}
    # Historical cached graph evidence is used ONLY with its original texts.
    hist=s4.obj('curriculum.json')['exam'];old=s4.obj('normal_predictions.json');require(old['ids']==[r['id'] for r in hist] and old['labels']==[r['label'] for r in hist],'historical identity mismatch');hp,hmap=activation_map(direct,v,base,hist,old['fixed_records'],memory,d);require(hp==[r['fixed16'] for r in old['outputs']],'historical fixed16 parity failed');hist_result=dict(n=len(hist),correct=sum(y==r['label'] for y,r in zip(hp,hist)),parity=len(hist),historical_only=True,rows=[dict(id=r['id'],label=r['label'],prediction=y) for r,y in zip(hist,hp)])
    print('HISTORICAL PARITY',len(hist),'FOUNDATION',ret,flush=True)
    arcs=[s1,s2,s4];protected={};graph=None;parser=None;core=None;freshmap=None
    if not a.reports_only:
        s0,s3=src('013da'),src('013dar3');arcs.extend((s0,s3));old0=s0.obj('curriculum.json');d2=s2.obj('curriculum.json');d3=s3.obj('curriculum.json');m2=s2.obj('manifest.json');wp=a.wordnet or a.checkpoints/'NEXUS-013DA/wordnet_source.archive';protected[str(wp)]=file_hash(wp);require(wp.stat().st_size<=wn.LIMIT,'oversized WordNet');text,_=wn.archive_data(wp.read_bytes());digest=wn.sha(text.encode('ascii'));require(all(s.obj('manifest.json')['source']['data_sha256']==digest for s in arcs),'WordNet mismatch');public=r2.parse_taxonomy(text);del text
        oldsets=(old0,f['wordnet'],d2,d3);excluded={r['id'] for dd in oldsets for split in ('dev','exam') for r in dd[split]};known=old0['train']+f['wordnet']['train']+d2['train']+m2['teacher_roots'];oldlex=r2.Lexicon(public,known,excluded);require(oldlex.labels==anc['synsets'] and oldlex.words==memory,'R2 teacher memory mismatch');lex=r2.Lexicon(public,known+d3['train'],excluded);require(len(lex.labels)==s4.obj('manifest.json')['expanded_anchors'],'R4 teacher memory mismatch')
        models,hashes,_=r9.load_models(a,d);protected.update({str(a.checkpoints/path):hashes[k] for k,path in r9.CHECKPOINTS.items()});clean=[{'gloss':r['gloss']} for r in rows];records,outputs,gstats=r4.adaptive(clean,lex,models,d,False,direct,base,memory,v,vs['stop'],vs['safe'],a.seed);pred['r4_adaptive']=[q['pred'] for q in outputs];results['r4_adaptive']=score(rows,pred['r4_adaptive']);actual,freshmap=activation_map(direct,v,base,rows,records,memory,d);require(actual==pred['r4_adaptive'],'adaptive prefix replay mismatch');graph=dict(stats=gstats,outputs=outputs,records=records,actual_neural=True,recovery=cart.delta([r['label'] for r in rows],pred['r2_with_memory'],pred['r4_adaptive']),selective=dict(accepted=sum(q['safe'] is not None and q['safe']>=0 for q in outputs),correct=sum(q['safe']==r['label'] for q,r in zip(outputs,rows))))
        # Execute validated 011 parser + exact episode memory + learned recovery and adaptive core.
        parser,core,paths=controlled_pipeline(a,d,models);protected.update(paths)
    # Exact overlap audit for available historical curriculum. Not a claim of disjoint concepts.
    past=set()
    def visit(o):
        if isinstance(o,dict):
            if isinstance(o.get('gloss'),str):past.add(o['gloss'])
            for v0 in o.values():visit(v0)
        elif isinstance(o,list):
            for v0 in o:visit(v0)
    for z in arcs:visit(z.obj('curriculum.json'))
    overlap=[r['id'] for r in rows if r['gloss'] in past]
    primary='r1_no_memory';plan=class_plan(results[primary],identity['r1'],assoc['r1'],ret,parser,core,not a.reports_only)
    # R1 primary for native identity probe; R2/R4 is diagnostic comparator. No silent promotion.
    first=next((x['number'] for x in plan if x['status']!='MEETS_PLACEMENT_PROBES'),None)
    for z in arcs:protected.update(z.inputs)
    require(before==cart.model_digest(direct,v) and before_base==cart.model_digest(base,v),'model changed');require(all(file_hash(Path(q))==h for q,h in protected.items()),'source modified')
    write_json(root/'placement_predictions.json',dict(rows=rows,probabilities=pp,predictions=pred,exact_text_overlap_with_loaded_curricula=overlap));write_json(root/'identity_association.json',dict(identity=identity,association=assoc));write_json(root/'cartography.json',dict(historical=hmap,fresh=freshmap));write_json(root/'class_plan.json',plan);write_json(root/'historical_retention.json',dict(r1=ret,r2=ret2,r2_lost=sum(a==r['label'] and b!=r['label'] for a,b,r in zip(rp,rp2,[r for l in r1.LEVELS[:3] for r in f[l]['exam']])),historical_wordnet=hist_result));
    if graph:write_json(root/'graph_evidence.json',graph)
    if parser:write_json(root/'controlled_parser.json',parser);write_json(root/'controlled_cognitive_pipeline.json',core)
    manifest=dict(seed=a.seed,device=str(d),mode='reports_only' if a.reports_only else 'local_real_core',protected=protected,technologies=TOOLS,source_hashes={n:file_hash(ROOT/n) for n in ('nexus014a.py','nexus013dar8.py','nexus013dar4.py','nexus013dar3.py','nexus013dar2.py','nexus013dar1.py','nexus011.py','nexus009.py','nexus010.py')},notes=['controlled authored probes use previously taught vocabulary; no claim of independent unseen-concept benchmark','R1 without teacher memory is the predeclared primary for placement; R2 and R4 are comparators, not promoted','no training or model selection on this placement','class 9 requires a genuinely new natural corpus','no model certification or promotion','historical exact-text overlap audit covers only the loaded curricula, not every prior experimental set'])
    write_json(root/'manifest.json',manifest);summary=dict(execution_pass=True,promotion_authorized=False,primary=primary,first_class_to_investigate=first,classes=plan,results=results,identity={k:{x:y for x,y in q.items() if x!='rows'} for k,q in identity.items()},association={k:{x:y for x,y in q.items() if x!='rows'} for k,q in assoc.items()},retention=ret,retention_r2=ret2,historical_wordnet={k:v for k,v in hist_result.items() if k!='rows'},graph_stats=graph['stats'] if graph else None,graph_recovery=graph['recovery'] if graph else None,graph_selective=graph['selective'] if graph else None,parser={k:v for k,v in parser.items() if k!='rows'} if parser else None,core={k:v for k,v in core.items() if k!='rows'} if core else None,seconds=time.perf_counter()-start,output_hashes={q.name:file_hash(q) for q in root.iterdir() if q.is_file()})
    write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-014A_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for q in sorted(root.iterdir()):z.write(q,q.name)
        for n in ('nexus014a.py','tests/test_nexus014a.py','NEXUS-014A.md'):z.write(ROOT/n,'source/'+n)
    print('EXECUTION PASS; NO PROMOTION; FIRST CLASS',first,'REPORT',report,flush=True)
if __name__=='__main__':main()
