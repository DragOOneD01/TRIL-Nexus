"""NEXUS-014BR3: bounded contextual contrastive learning, existing encoder only.
New candidate, no automatic promotion. Teacher-authored pilot, not CEFR certification.
"""
import argparse, collections, copy, hashlib, json, math, random, re, time, zipfile
from pathlib import Path
import nexus014br2a as a
import nexus014br2d as b

SEED=143003
# word | definition A | definition B | two training contexts + held-out context per sense
LESSONS='''match|a contest between competitors|a small stick used to start a fire|The teams played a match on Saturday.|Our club won the match by two goals.|The final match ended in a draw.|She struck a match to light the candle.|He kept a match beside the lantern.|A wet match would not ignite.
ring|a circular piece of jewelry worn on a finger|a sound from a bell or telephone|She wore a ring on her finger.|He bought a gold ring for his wife.|The silver ring fit her perfectly.|I heard the ring of the doorbell.|The loud ring interrupted our conversation.|A sudden ring came from the phone.
watch|a small device worn to tell time|to look at something for a period of time|His watch showed nine o'clock.|She fastened the watch around her wrist.|The watch stopped during the night.|We watch birds in the park.|Please watch the children while I cook.|They watch the sunset from the balcony.
fan|a machine that moves air|a person who admires a team or performer|The fan cooled the hot room.|She turned on the fan near the desk.|Dust collected on the blades of the fan.|He is a fan of the local team.|A fan asked the singer for an autograph.|Every fan cheered when the striker scored.
club|an organization of people with a shared interest|a heavy stick used as a tool or weapon|She joined a chess club.|The club meets every Friday evening.|Members of the club planned a trip.|He swung a wooden club at the ball.|The guard carried a heavy club.|The golfer selected a different club.
coach|a person who trains athletes|a large bus for passengers|The coach taught the players a new drill.|Their coach planned the practice session.|The coach praised the winning team.|We travelled to the coast by coach.|The coach carried forty tourists.|Our luggage went into the coach before departure.
date|a particular day on a calendar|a sweet fruit from a palm tree|Write the date on the form.|We changed the date of the meeting.|The date is printed on the ticket.|She ate a date after lunch.|He removed the seed from the date.|The dried date tasted very sweet.
jam|a sweet spread made from fruit|a blockage preventing movement|She spread jam on her toast.|We made jam from strawberries.|The jar of jam was nearly empty.|A traffic jam delayed the bus.|The paper jam stopped the printer.|The road jam lasted an hour.
rock|a solid piece of natural stone|a style of popular music|He picked up a rock from the path.|A large rock blocked the entrance.|The climber stood on a flat rock.|The band played rock at the concert.|She listens to rock on the radio.|The festival featured a rock performance.
scale|a device for measuring weight|a small hard plate on the skin of a fish|She put the parcel on the scale.|The scale showed five kilograms.|The nurse checked the scale before weighing him.|A shiny scale fell from the fish.|Each scale protected part of its skin.|The fisherman noticed a loose scale on the trout.
stick|a thin piece of wood|to attach or adhere to a surface|The dog carried a stick in its mouth.|She used a stick to draw in the sand.|He found a dry stick under the tree.|The label will stick to the glass.|Wet leaves stick to my shoes.|These notes stick well to the wall.
wave|a moving rise of water|a gesture made with the hand|A wave broke against the shore.|The boat rose on a large wave.|A cold wave splashed over the deck.|She gave a wave as the train left.|He greeted us with a friendly wave.|A small wave from the child meant goodbye.
bridge|a structure for crossing a river or road|a card game played by four people|The bridge crosses the river.|Cars drove over the bridge.|They repaired the old stone bridge.|My grandparents play bridge on Sundays.|She learned bridge at the club.|Four friends gathered for a game of bridge.
case|a container for protecting an object|a legal matter considered by a court|She put her glasses in a case.|The instrument came in a hard case.|He opened the case to take out his camera.|The judge heard the case on Monday.|The lawyer prepared evidence for the case.|The court dismissed the case.
charge|a price or fee for a service|to put electrical energy into a battery|There is a small charge for delivery.|The hotel added a charge for breakfast.|The extra charge appeared on the bill.|I need to charge my phone.|We charge the battery overnight.|Use this cable to charge the tablet.
file|a collection of stored documents or computer data|a tool for smoothing a hard surface|She opened the file on her laptop.|He saved the file in a folder.|The clerk searched the file for the receipt.|He used a file to smooth the metal edge.|She shaped her nails with a file.|The carpenter worked the rough corner with a file.
park|a public outdoor area with grass and trees|to leave a vehicle in a particular place|The children played in the park.|We walked through the park after lunch.|The park has a pond and tall trees.|You can park beside the station.|She tried to park the car near the shop.|Please park behind the building.
pass|to move beyond or go by something|to succeed in a test|Cars pass our house every morning.|We pass the bakery on our way home.|The runners pass the fountain before turning.|She hopes to pass the driving exam.|He studied hard to pass the test.|You must answer enough questions to pass.
point|a sharp end of an object|an idea or argument being expressed|The point of the needle was sharp.|He broke the point of his pencil.|The arrow had a metal point.|She made a good point during the debate.|I understand your point about the budget.|His main point concerned safety.
right|the direction opposite to left|correct or true|Turn right at the corner.|The shop is on your right.|She raised her right hand.|Your answer is right.|He was right about the weather.|The teacher said my calculation was right.
train|a railway vehicle carrying people or goods|to teach or practice a skill|The train arrived at the station.|We took the train to the city.|The train stopped at a small village.|They train new employees every month.|We train for the race each morning.|The instructor will train the new pilots.
well|a deep hole used to obtain water|in a good or satisfactory manner|They drew water from the well.|The village has an old well.|A bucket hung above the well.|She sings very well.|He slept well last night.|The machine works well after the repair.
fair|just and treating people equally|an event with stalls and amusements|The referee made a fair decision.|Everyone deserves a fair chance.|The judge tried to be fair to both sides.|We visited the fair on Saturday.|Children rode a carousel at the fair.|Farmers sold produce at the county fair.
mean|to signify or express something|unkind or cruel|What does this word mean?|These signs mean danger.|What did you mean by that remark?|Do not be mean to your sister.|The mean boy mocked his friend.|It was mean to laugh at her mistake.
''' 
# Disjoint target words for development and fresh test; never optimized on test.
DEV='''bowl|a round container for food|to roll a ball in a sport|She filled the bowl with soup.|He placed the bowl on the table.|They bowl at the alley on Fridays.|She learned to bowl with a heavy ball.
cap|a hat with a visor|a cover that closes a container|He wore a cap to shield his eyes.|She took off her baseball cap.|The cap kept the bottle sealed.|He screwed the cap onto the tube.
chest|the front upper part of the body|a large box for storing things|His chest hurt when he coughed.|The doctor listened to her chest.|The old chest held blankets.|She lifted the lid of the wooden chest.
cream|a thick dairy product|a soft preparation applied to skin|She poured cream into the coffee.|The cake was topped with cream.|He rubbed cream onto his dry hands.|The doctor prescribed a cream for the rash.
pupil|a student in a school|the opening in the center of the eye|The pupil answered the teacher.|Each pupil brought a notebook.|The pupil widened in the dark.|The doctor examined the pupil with a lamp.
sole|the bottom of a shoe|the only one|The sole of my shoe was worn.|He repaired the leather sole.|She was the sole survivor.|He is the sole owner of the business.
''' 
EXAM='''draft|an early version of a written document|a current of cold air|She revised the first draft of her article.|The editor returned the draft with notes.|A cold draft came under the door.|The draft made the room feel chilly.
trunk|the main woody stem of a tree|the long nose of an elephant|The trunk of the oak was thick.|He carved initials into the trunk.|The elephant lifted food with its trunk.|Water sprayed from the elephant's trunk.
cricket|an insect that makes a chirping sound|a sport played with bats and wickets|A cricket chirped in the grass.|The cricket hid under a stone.|They play cricket on the school field.|She watched a cricket match on television.
pipe|a tube through which liquid or gas flows|a device used for smoking tobacco|Water leaked from the pipe.|The plumber replaced the broken pipe.|He put tobacco into his pipe.|Smoke drifted from the old man's pipe.
roll|a small round piece of bread|to turn over or move by rotating|She ate a roll with her soup.|He bought a fresh roll at the bakery.|The ball began to roll down the hill.|Please roll the carpet before moving it.
net|a mesh used to catch things|remaining after deductions|The fisherman pulled in the net.|The ball hit the back of the net.|Her net income was lower after tax.|The net profit was printed in the accounts.
pool|a place or basin filled with water|a shared collection of resources|The children swam in the pool.|Leaves floated in the pool.|The teams shared a pool of equipment.|The project used a pool of volunteer workers.
post|a vertical pole fixed into the ground|to send something by mail|The fence was attached to a post.|He tied the rope around the post.|She will post the parcel tomorrow.|Please post the letter before noon.
spot|a small mark or stain|to notice or see something|There was a dark spot on his shirt.|A red spot appeared on her skin.|Can you spot the bird in the tree?|She managed to spot the error in the report.
pitch|a field used for playing sports|the perceived highness or lowness of a sound|The players ran onto the pitch.|Rain made the football pitch muddy.|The singer changed the pitch of her voice.|The note had a very high pitch.
plain|a large flat area of land|simple and without decoration|Horses ran across the plain.|The river flowed through a wide plain.|She wore a plain white shirt.|The room had plain walls without patterns.
current|a flow of water or electricity|belonging to the present time|The river current carried the boat away.|Electric current flows through the wire.|The current manager started last month.|Please use the current version of the form.
''' 

def parse(text,n):
    out=[]
    for line in text.strip().splitlines():
        w,d0,d1,*ss=line.split('|'); assert len(ss)==2*n
        out.append((w,[d0,d1],[ss[:n],ss[n:]]))
    return out

def make_pairs(rows,indices,prefix):
    return [b.pair(f'{prefix}:{w}:{i}',w,defs,[ss[0][i],ss[1][i]]) for w,defs,ss in rows for i in indices]

def suites():
    train=parse(LESSONS,3)
    return dict(train=make_pairs(train,[0,1],'train'),seen_new_context=make_pairs(train,[2],'seen'),dev=make_pairs(parse(DEV,2),[0,1],'dev'),fresh_words=make_pairs(parse(EXAM,2),[0,1],'fresh'),br2d=b.authored())

def validate(s,tokenize=None,limit=96):
    groups={k:{p['word'] for p in v} for k,v in s.items()}; train=groups['train'];dev=groups['dev'];fresh=groups['fresh_words'];old=groups['br2d']
    assert len(train)==24 and len(dev)==6 and len(fresh)==12 and len(old)==12
    assert train==groups['seen_new_context'] and not any(x&y for i,x in enumerate((train,dev,fresh,old)) for y in (train,dev,fresh,old)[i+1:])
    texts=[a.norm(t) for v in s.values() for p in v for t in p['examples']];assert len(texts)==len(set(texts))
    for v in s.values():
        for p in v:
            assert len(set(p['definitions']))==2 and all(b.words(t).count(p['word'])==1 for t in p['examples'])
            if tokenize: assert all(0<len(tokenize(t))<=limit for t in p['examples']+p['definitions']+[b.without_target(t,p['word']) for t in p['examples']])
    return dict(passed=True,train_words=len(train),dev_words=len(dev),fresh_words=len(fresh),historical_diagnostic_words=len(old),unique_contexts=len(texts))

def snapshot(m):return {k:v.detach().cpu().clone() for k,v in m.state_dict().items()}

def pack(r1,texts,d,memory=None,labels=None):
    return r1.tensorize([dict(gloss=t,label=0 if labels is None else labels[i]) for i,t in enumerate(texts)],d,memory or {})

def vectors(model,ts):
    # Native 96D head; keep autograd during training, unlike 014A diagnostic.
    out=[];hook=model.head[2].register_forward_hook(lambda m,i,o:out.append(o))
    try: logits=model(*ts[:3])
    finally: hook.remove()
    return logits,out[0]

def score_batch(model,ts,torch):
    _,v=vectors(model,ts);v=torch.nn.functional.normalize(v,dim=-1).reshape(-1,4,96)
    return v[:,2:]@v[:,:2].transpose(1,2)

def pair_tensors(r1,pairs,d,mode='full'):
    texts=[]
    for p in pairs:
        q=p['examples'] if mode=='full' else [b.without_target(t,p['word']) for t in p['examples']] if mode=='masked' else [p['word']]*2
        texts+=p['definitions']+q
    return pack(r1,texts,d)

def eval_pairs(model,r1,pairs,d,torch,mode='full'):
    model.eval();mat={}
    with torch.no_grad():
        for i in range(0,len(pairs),16):
            chunk=pairs[i:i+16];v=score_batch(model,pair_tensors(r1,chunk,d,mode),torch).cpu().tolist()
            mat.update({p['id']:x for p,x in zip(chunk,v)})
    return b.assess(pairs,lambda p:mat[p['id']])

def compact(x):return {k:v for k,v in x.items() if k!='rows'}

def history_eval(model,r1,sets,d):
    return {k:[p for p,c in r1.predict(model,r1.tensorize(rows,d,mem))] for k,(rows,mem) in sets.items()}

def history_compare(sets,old,new):
    out={}
    for k,(rr,_) in sets.items():
        y=[r['label'] for r in rr];x=old[k];z=new[k];assert len(x)==len(z)==len(y)
        n=len(y);c0=sum(i==j for i,j in zip(x,y));c1=sum(i==j for i,j in zip(z,y));lost=sum(i==j and t!=j for i,j,t in zip(x,y,z));gained=sum(i!=j and t==j for i,j,t in zip(x,y,z));out[k]=dict(n=n,before=c0,after=c1,lost=lost,gained=gained,changed=sum(i!=j for i,j in zip(x,z)),delta=(c1-c0)/n)
    return out

def safe_history(x):
    # Conservative pilot: no more than 1 percentage point drop in any historical suite.
    return all(v['delta']>=-.01 for v in x.values())

def train(model,teacher,r1,s,history_train,devsets,device,torch,steps,lr):
    F=torch.nn.functional; rng=random.Random(SEED);teacher.eval();teacher.requires_grad_(False)
    # No new head or embeddings. Existing contextual and representation layers only.
    for n,p in model.named_parameters():p.requires_grad_(n.startswith(('position.','local.','context.','attn.','head.0.','head.2.')))
    params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False)
    baseline=history_eval(teacher,r1,devsets,device);d0=eval_pairs(teacher,r1,s['dev'],device,torch);best_score=(d0['pairs_both_correct'],d0['correct'],0);best=snapshot(model);best_step=0;log=[]
    for step in range(1,steps+1):
        model.train();pp=rng.sample(s['train'],min(8,len(s['train'])));ts=pair_tensors(r1,pp,device);scores=score_batch(model,ts,torch);labels=torch.tensor([0,1]*len(pp),device=device)
        contrast=F.cross_entropy(scores.reshape(-1,2)*10,labels)
        # Balanced replay across historical train only, matching original memory modes.
        loss_replay=0.
        for rr,mem in history_train.values():
            sample=rng.sample(rr,min(8,len(rr)));rt=r1.tensorize(sample,device,mem)
            with torch.no_grad():tl,tv=vectors(teacher,rt)
            ml,mv=vectors(model,rt)
            loss_replay=loss_replay+F.cross_entropy(ml,rt[-1])+2*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')*4+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
        loss=contrast+loss_replay/len(history_train);opt.zero_grad(set_to_none=True)
        if not torch.isfinite(loss):raise FloatingPointError('nonfinite loss')
        loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step()
        if step%max(1,steps//8) and step!=steps:continue
        dev=eval_pairs(model,r1,s['dev'],device,torch);hist=history_compare(devsets,baseline,history_eval(model,r1,devsets,device));safe=safe_history(hist);rank=(dev['pairs_both_correct'],dev['correct'],-step)
        if safe and rank>best_score:best_score=rank;best=snapshot(model);best_step=step
        row=dict(step=step,loss=float(loss.detach()),contrast=float(contrast.detach()),dev=compact(dev),retention=hist,retention_ok=safe,selected_step=best_step);log.append(row);print('STEP',step,'DEV',dev['correct'],'/',dev['n'],'PAIRS',dev['pairs_both_correct'],'RETENTION',safe,'SELECTED',best_step,flush=True)
    model.load_state_dict(best);model.eval();return best_step,log,sum(p.numel() for p in params)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--br2d',type=Path,default=Path('runs/NEXUS-014BR2D'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR3'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--steps',type=int,default=256);p.add_argument('--lr',type=float,default=.00015);p.add_argument('--self-test',action='store_true');args=p.parse_args()
    s=suites();checks=validate(s);print('SELF-TEST',checks,flush=True)
    if args.self_test:return
    if not 8<=args.steps<=2048 or not 0<args.lr<=.001:p.error('invalid bounded budget')
    import torch
    import nexus014a as academy
    from nexus.learning import setup,device_for
    from nexus.checkpoint import file_hash,write_json
    r1=academy.r1;validate(s,r1.tokenize,r1.TOKENS);device=device_for(args.device);setup(SEED,device,threads=2)
    root=args.run.resolve();root.mkdir(parents=True,exist_ok=False);start=time.perf_counter()
    hashes={n:a.digest(args.baseline/n) for n in a.EXPECTED};prior=json.loads((args.br2d/'summary.json').read_text(encoding='utf-8-sig'))
    if hashes!=a.EXPECTED or prior['baseline_hashes']!=hashes or prior['technical_status']!='EXECUTED':raise ValueError('baseline or BR2D mismatch')
    src1=academy.Archive(args.reports,'NEXUS-013DAR1',args.r1_report);src2=academy.Archive(args.reports,'NEXUS-013DAR2',args.r2_report)
    f=src1.obj('curriculum.json');natural=src2.obj('curriculum.json');mem=src2.obj('anchor_labels.json')['words'];teacher=academy.cart.encode_model(src2.checkpoint('direct_candidate.pt')['state'],device);digest=b.model_digest(teacher)
    if digest!=prior['model_hashes_before']['r2']:raise ValueError('R2 does not match BR2D checkpoint')
    model=copy.deepcopy(teacher);nparams=sum(p.numel() for p in model.parameters());teacher.eval();teacher.requires_grad_(False)
    # Check exact source and text separation against historical held-out rows. Drop replay rows with exact heldout gloss collisions.
    history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
    protected_text={a.norm(r['gloss']) for sp in ('dev','exam') for rr,_ in history[sp].values() for r in rr}
    protected_text|={a.norm(r['gloss']) for sp in ('dev','exam') for r in f['wordnet'][sp]}
    # Exclude exact collisions with any authored dev/exam definitions or contexts, not just target word.
    held={a.norm(t) for k,v in s.items() if k!='train' for q in v for t in q['examples']};held|={a.norm(t) for k in ('dev','fresh_words','br2d') for q in s[k] for t in q['definitions']}
    blocked=protected_text|held
    if any(a.norm(t) in blocked for q in s['train'] for t in q['examples']+q['definitions']):raise ValueError('authored training text collides with evaluation text')
    histtrain={k:([r for r in rr if a.norm(r['gloss']) not in blocked],m) for k,(rr,m) in history['train'].items()};assert all(rr for rr,_ in histtrain.values())
    history['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    records=json.loads((args.baseline/'teaching_records.json').read_text(encoding='utf-8-sig'));source,_=b.curriculum_pairs(records,300);authwords={q['word'] for v in s.values() for q in v};source=[q for q in source if q['word'] not in authwords and all(0<len(r1.tokenize(t))<=r1.TOKENS for t in q['examples']+q['definitions']+[b.without_target(t,q['word']) for t in q['examples']])];
    print('TRAIN',len(s['train'])*2,'DEV',len(s['dev'])*2,'STEPS',args.steps,'DEVICE',device,flush=True)
    baseline_exam=history_eval(teacher,r1,history['exam'],device);best,log,trainable=train(model,teacher,r1,s,histtrain,history['dev'],device,torch,args.steps,args.lr)
    final_exam=history_eval(model,r1,history['exam'],device);retention=history_compare(history['exam'],baseline_exam,final_exam)
    # All test metrics AFTER checkpoint selection. Source alignment is weak supervision only.
    results={};details={};cartography={};s['weak_source_alignment']=source
    for name,pairs in s.items():
        if not pairs:continue
        arms={};
        for tag,m in [('baseline',teacher),('candidate',model)]:
            for mode in ('full','masked','word_only'):arms[tag+'_'+mode]=eval_pairs(m,r1,pairs,device,torch,mode)
        arms['lexical_overlap']=b.assess(pairs,lambda q:[[b.overlap(t,g,q['word']) for g in q['definitions']] for t in q['examples']]);results[name]=dict(arms={k:compact(v) for k,v in arms.items()},delta=b.compare(arms['baseline_full'],arms['candidate_full']));details[name]={k:v['rows'] for k,v in arms.items()}
        if name in ('fresh_words','br2d'):
            texts=[t for q in pairs for t in q['examples']];old=academy.native_vectors(teacher,texts,device);new=academy.native_vectors(model,texts,device);cartography[name]=dict(head_cka=academy.cart.cka(old,new),baseline_rank=academy.cart.effective_rank(old),candidate_rank=academy.cart.effective_rank(new),note='native normalized head only; descriptive, not causal')
        print(name,'BASE',arms['baseline_full']['correct'],'CANDIDATE',arms['candidate_full']['correct'],'/',arms['candidate_full']['n'],flush=True)
    protected={**src1.inputs,**src2.inputs};assert all(file_hash(Path(q))==h for q,h in protected.items());assert b.model_digest(teacher)==digest;assert {n:a.digest(args.baseline/n) for n in a.EXPECTED}==hashes;assert sum(p.numel() for p in model.parameters())==nparams
    fresh=results['fresh_words']['arms'];old=fresh['baseline_full'];new=fresh['candidate_full'];criteria=dict(selected_update=best>0,fresh_accuracy_at_least_70_percent=new['accuracy']>=.70,fresh_gain_at_least_10_points=new['accuracy']-old['accuracy']>=.10,fresh_pair_gain=new['pairs_both_correct']>old['pairs_both_correct'],historical_retention=safe_history(retention),word_only_no_pair_success=fresh['candidate_word_only']['pairs_both_correct']==0)
    # Save only candidate; no changes to any original or active checkpoint. If selection failed, no redundant checkpoint.
    if best:torch.save(dict(state=snapshot(model),stage='NEXUS-014BR3',parent_sha256=digest,selected_step=best,promoted=False),root/'candidate.pt')
    write_json(root/'training.json',log);write_json(root/'retention.json',retention);write_json(root/'predictions.json',details);write_json(root/'cartography.json',cartography);write_json(root/'authored_curriculum.json',{k:v for k,v in s.items() if k!='weak_source_alignment'})
    summary=dict(stage='NEXUS-014BR3',technical_status='EXECUTED',learning_status='PILOT_SIGNAL' if all(criteria.values()) else 'NOT_DEMONSTRATED',criteria=criteria,promotion_authorized=False,selected_step=best,steps_executed=args.steps,device=str(device),seconds=time.perf_counter()-start,parameters=nparams,trainable_parameters=trainable,new_parameters=0,source_model_digest=digest,candidate_model_digest=b.model_digest(model),source_hashes=protected,baseline_hashes=hashes,results=results,retention=retention,cartography=cartography,self_test=checks,replay_counts={k:len(rr) for k,(rr,_) in histtrain.items()},limitations=['Teacher-authored small contrastive pilot; heldout target words are unseen in BR3 training, not necessarily in earlier TRIL training.','Selection uses six dev words and historical dev only. No independent certification.','Weak source alignment is not gold. No POS mastery, autonomous acquisition or online error recovery claim.','Historical tests cover foundation and direct semantic WordNet, not full HLR/Frontier/R4 pipelines. No promotion.'],output_hashes={q.name:file_hash(q) for q in root.iterdir() if q.is_file()})
    write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-014BR3_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for q in sorted(root.iterdir()):
            if q.is_file() and q.suffix!='.pt':z.write(q,q.name)
        z.write(Path(__file__),'source/nexus014br3.py')
    print('EXECUTION PASS;',summary['learning_status'],'NO PROMOTION; REPORT',report,flush=True)

if __name__=='__main__':main()
