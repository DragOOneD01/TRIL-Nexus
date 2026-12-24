"""BR3R1: progressive, mastery-gated education on the existing R2 encoder.
Adapted from 013DAR1's train_arm progression and 005R's bounded mastery policy.
Offline; no architecture changes; no promotion of active checkpoints.
"""
import argparse, collections, copy, hashlib, json, random, time, zipfile
from pathlib import Path
import nexus014br3 as old
import nexus014br2a as a
import nexus014br2d as b

SEED=143101
# For each sense: two alternative definitions for training, one for development;
# four independent new usage contexts for training, one for development.
# These are explicitly teacher-authored senses, not a CEFR curriculum.
EXTRA='''match|a game in which opponents try to win;an organized sporting competition;a sporting encounter between rivals|a thin splint tipped with material that ignites when struck;a little fire lighting stick with a combustible head;an implement that makes a flame by friction|The referee postponed the match because of rain.;Thousands watched the match from the stands.;The match went into extra time.;She bought a ticket for the tennis match.;The captain missed the match through injury.|The camper used a match to start the stove.;Smoke rose from the burnt match.;A box contained one remaining match.;He blew out the match before dropping it.;The match snapped as she tried to strike it.
ring|an ornamental band for a finger;a small circular item of personal adornment;jewelry shaped as a loop worn on the hand|the audible signal of a ringing device;a bell like sound that announces a call;a chime produced by a telephone or bell|The jeweler resized her ring.;A diamond glittered on the ring.;He slipped the ring into a velvet box.;She lost her ring while washing dishes.;The inscription inside the ring was tiny.|A ring at the gate woke the dog.;The first ring went unanswered.;The sharp ring announced a visitor.;The ring echoed through the empty hallway.;Two minutes later came another ring from the telephone.
watch|a portable timepiece fastened to the wrist;an instrument displaying the hour on the wearer;a wrist worn clock|to observe attentively over time;to keep something under visual observation;to look on as an event unfolds|The jeweler replaced the battery in my watch.;He checked his watch before the interview.;The strap of the watch broke.;Her watch was ten minutes slow.;A tiny scratch marked the face of the watch.|We watch the boats sail past.;They watch the dancers from the balcony.;Please watch the soup so it does not boil over.;The children watch the clouds move across the sky.;I watch the goalkeeper during practice.
fan|a device with rotating blades that circulates air;an appliance used to create a breeze;a powered air moving machine|an enthusiastic supporter of an entertainer or sports side;a devoted admirer of a public figure or group;a person who follows a performer with enthusiasm|The ceiling fan rattled above us.;The mechanic repaired the electric fan.;A fan dried the painted wall.;The fan blew papers off the table.;Unplug the fan before cleaning its blades.|A longtime fan collected every album.;The actor signed a photograph for a fan.;One fan travelled abroad to see the tournament.;As a fan of jazz she knew every recording.;The disappointed fan left the stadium early.
club|a society whose members share an activity;an association formed around a common pursuit;a group that meets for a shared hobby|a stout implement intended for striking;a solid striking stick;a heavy handheld object for delivering a blow|The photography club elected a president.;Annual membership of the club costs little.;The reading club discussed a novel.;The club arranged a swimming lesson.;The gardening club welcomed new members.|The player gripped the golf club before swinging.;He carved the club from a thick branch.;The old wooden club lay beside the shield.;The golfer wiped mud from the club.;The handle of the club was wrapped in leather.
coach|an instructor who helps a team improve its skills;a trainer responsible for athletic performance;a person who guides sports practice|a passenger vehicle designed for longer road journeys;a motor bus for groups travelling together;a large road vehicle carrying seated travellers|The coach corrected her running technique.;Our coach selected the starting players.;The coach timed every sprint.;A tennis coach demonstrated the serve.;The coach discussed tactics in the locker room.|The coach stopped at a motorway service area.;We boarded the coach outside the hotel.;The driver parked the coach near the museum.;A coach took the pupils to the zoo.;The coach had reclining seats and a luggage compartment.
date|a specified day identified by a calendar;a calendar entry locating an event in time;a numbered day of a month and year|an edible oblong fruit produced by a palm;a sugary fruit with a single hard stone;the sweet flesh of a palm fruit|The invitation gave the wrong date.;Check the expiry date on the packet.;The wedding date falls in June.;The historian could not establish the date of the battle.;A date was stamped beside the signature.|The cook chopped a date into the porridge.;A ripe date has soft sticky flesh.;The child bit into a date and found the pit.;She stuffed a date with an almond.;The date was served with figs and nuts.
jam|a fruit preserve cooked with sugar;a spreadable sweet mixture of cooked fruit;a sweet preserve for spreading on bread|an obstruction that prevents normal passage;a congestion where movement is blocked;a stuck mass that halts a flow|The baker filled the pastry with jam.;A spoonful of jam sweetened the yogurt.;The jam set as it cooled.;She gave us a pot of raspberry jam.;We sealed the homemade jam in clean jars.|A jam formed at the motorway exit.;The copier displayed a message about a jam.;A log jam prevented the timber from floating downstream.;The driver waited until the jam cleared.;A jam in the conveyor halted production.
rock|a naturally occurring hard mass of mineral matter;a lump of solid geological material;a piece of stone found in nature|a genre of music commonly featuring amplified guitars;a popular musical style performed by many guitar bands;a musical form often driven by drums and electric guitars|The geologist examined the rock under a lens.;A rock cracked the windshield.;Moss grew on the damp rock.;The hammer split the rock into fragments.;A crab sheltered beneath a rock near the tide line.|The drummer plays rock in a local band.;The station broadcasts classic rock.;The guitarist recorded a rock album.;They danced to rock all evening.;Her favorite record combines rock with blues.
scale|an instrument that determines how heavy something is;a weighing apparatus;a device giving a reading of mass|one of the overlapping protective plates on a fish;a flat piece of the outer covering of certain animals;a small plate forming part of a fish skin|The baker measured flour on the scale.;The shopkeeper placed apples on the scale.;The scale needs to be set to zero.;A digital scale measured the suitcase.;The scale registered the weight of the newborn.|The cook scraped a scale from the salmon.;A silver scale clung to the knife.;The biologist examined a scale under a microscope.;The loose scale exposed the flesh beneath.;A tiny scale stuck to his wet sleeve after cleaning the fish.
stick|a slender length of wood often from a branch;a narrow wooden rod;a small broken branch|to remain attached to something by adhesion;to cling to a surface;to adhere without falling away|She propped the plant with a stick.;He threw a stick into the stream.;A stick snapped beneath his boot.;The child used a stick to stir the mud.;The hiker leaned on a sturdy stick.|The tape will not stick to dusty metal.;The magnets stick to the refrigerator door.;The dough may stick to the pan.;Press the paper until it starts to stick.;The wet fabric will stick to the window.
wave|a moving swell on the surface of water;a travelling ridge on a body of water;a rising and falling movement of the sea|a movement of the hand to greet or signal;a hand gesture acknowledging someone;a greeting made by moving the raised hand|A wave washed sand over our feet.;The surfer waited for a wave.;A powerful wave broke the wooden pier.;The small boat rocked as a wave passed beneath it.;A wave carried the shell back into the sea.|The queen acknowledged the crowd with a wave.;His quick wave signaled that we could leave.;She returned my wave from across the street.;A friendly wave was all the encouragement I needed.;The bus driver gave the child a wave.
bridge|a built passage spanning an obstacle;a structure carrying a route over a gap;a crossing supported above a road or waterway|a partnership trick taking game with playing cards;a four player card game involving bidding and tricks;a game of cards played by two opposing partnerships|A flood damaged the bridge supports.;Cyclists crossed the new bridge.;The bridge connected two islands.;Workers painted the steel bridge.;The bridge was closed to traffic for repairs.|They played bridge after dinner.;A bridge tournament attracted experienced card players.;She bid four hearts during bridge.;My uncle explained the rules of bridge.;The four partners gathered to play bridge.
case|a protective holder or enclosure for an item;a fitted container in which something is kept;a box or cover used to carry an object safely|a dispute or accusation handled through legal proceedings;a matter brought before a judge;a legal proceeding involving a claim|The violin fitted neatly into its case.;He zipped the camera case shut.;A waterproof case protected the phone.;She left the pencil case on her desk.;The empty case was padded with foam.|The prosecutor presented the case to the jury.;The witnesses testified in the case.;The case was transferred to a higher court.;A solicitor explained the case to the client.;The judge postponed the case until more evidence arrived.
charge|an amount of money requested for a service;a sum payable in addition to or instead of a price;a fee imposed on a customer|to replenish stored electrical energy;to supply electricity to a rechargeable power source;to restore the electrical capacity of a battery|The bank removed the monthly charge.;A charge applies to late cancellation.;The receipt included a service charge.;There was no charge for the repair.;The customer disputed the extra charge on the invoice.|Plug the headphones in to charge them.;A solar panel can charge the battery.;Remember to charge the camera before leaving.;The device takes an hour to charge.;Use the wall socket to charge the electric scooter.
file|a named unit of information or organized collection of papers;a stored record that can be retrieved from a computer or cabinet;a document or collection of records kept for reference|an abrasive hand tool for removing material;a toothed instrument used to shape or smooth a surface;a rasp like implement that smooths metal or wood|He attached the file to his email.;The file contained a spreadsheet.;Save a copy of the file before editing.;The secretary retrieved the file from the cabinet.;A corrupted file would not open.|The mechanic sharpened the blade with a file.;He removed a burr using a file.;The file left fine marks on the steel.;She chose a small file for the narrow opening.;The apprentice rubbed the file along the rough edge.
park|a public green space for recreation;a landscaped area open for outdoor leisure;grounds where people can relax or play outdoors|to stop and leave a vehicle in a space;to place a vehicle at rest in a location;to leave a car standing somewhere|Families picnicked in the park.;The city planted flowers in the park.;A path ran through the park.;The park closed its gates at sunset.;Joggers gathered beside the fountain in the park.|Do not park in front of the garage.;He will park the van beside the warehouse.;Visitors may park on the lower level.;I need to park before the appointment.;She could not find anywhere to park the truck.
pass|to go past or move beyond a place;to travel by a location without stopping;to proceed beyond something along a route|to achieve the required result in an examination;to meet the standard needed to succeed in an assessment;to obtain a satisfactory result on a test|The train will pass the station without stopping.;We pass several farms along the road.;The cyclist slowed to pass the pedestrian.;Ships pass the lighthouse on their way north.;You must pass the church before turning into the lane.|She must pass the language examination to graduate.;Students who pass receive a certificate.;He did enough to pass mathematics.;You need sixty marks to pass the course.;The trainee studied all week hoping to pass the assessment.
point|the tapered extremity of an object;a narrow sharp tip;a pointed end used for piercing|the idea a speaker wishes to convey;the substance of an argument or observation;the essential claim in a discussion|The point of the compass pierced the paper.;She sharpened the point with a knife.;The point of the thorn scratched my hand.;The dart had a blunt point.;The metal point left a hole in the fabric.|His point was that the plan cost too much.;She illustrated her point with a story.;The speaker returned to the original point.;You have overlooked an important point about the schedule.;His point became clear after the explanation.
right|the side opposite left;the lateral direction on the opposite side from left;the side corresponding to the east when facing north|accurate or free from error;in agreement with the facts;correct rather than mistaken|The exit is to the right of the stairs.;Move the chair a little to the right.;The driver indicated right before turning.;The suitcase stood on the right side of the door.;The compass diagram shows east on the right.|The figures prove you were right.;Her guess turned out to be right.;Check which of the two answers is right.;The technician had the right diagnosis.;We thought he was mistaken but he was right.
train|a connected set of railway cars;a rail transport vehicle travelling along tracks;a vehicle consisting of carriages pulled or powered on rails|to develop ability through instruction and practice;to prepare someone for a task by teaching skills;to acquire or teach competence through repeated practice|The train crossed the valley on a viaduct.;A freight train carried coal.;We waited for the last train home.;The train ran through a tunnel.;The guard checked tickets aboard the train.|They train apprentices to repair engines.;Athletes train before the competition.;We train staff to handle emergencies.;The guide will train the dog to follow commands.;She wants to train as a nurse.
well|a shaft dug or drilled to reach underground water;an opening in the ground from which water is drawn;a deep water source reached through a hole|in a successful or competent way;with satisfactory performance;in a manner that achieves a good result|They lowered a rope into the well.;The old well dried up in summer.;A pump drew water from the well.;The stone wall surrounded the well.;The farmer drilled a new well near the house.|The choir performed well despite the noise.;The plants grew well in the shade.;The team worked well together.;She handled the difficult question well.;The repaired engine runs well now.
fair|impartial and equitable;consistent with justice and equal treatment;not showing unjust preference|a public gathering with stalls and entertainment;an outdoor event featuring displays or amusements;a festival where people visit booths and attractions|The committee wanted a fair selection process.;A fair price satisfied both parties.;The rules ensure a fair contest.;The employer promised fair treatment.;The mediator sought a fair settlement for everyone.|The town held a fair in the square.;The book fair attracted many readers.;A clown entertained visitors at the fair.;We bought honey from a stall at the fair.;The school fair raised money for new equipment.
mean|to convey or denote a meaning;to express a particular idea by words or signs;to signify something in communication|deliberately unkind or hurtful;cruel in the treatment of others;lacking kindness and intending to hurt|The red lights mean stop.;What does this symbol mean in the manual?;What do those initials mean on the label?;The abbreviations mean different things here.;Does the message mean the meeting is cancelled?|It was mean to exclude her from the party.;The child made a mean remark about his classmate.;Do not be mean to the new student.;Her mean joke upset the little boy.;The bully was mean to anyone who disagreed.
'''
# Additional independent-word exam, not used for any training or selection.
NEW_EXAM='''batter|a mixture of flour and liquid used in cooking|a player who strikes a ball in a game|She poured the batter into a hot pan.|The baker whisked lumps out of the batter.|The batter waited for the next pitch.|The batter hit the ball beyond the field.
beam|a long structural member supporting weight|a directed ray of light|The carpenter fitted a beam beneath the ceiling.|The roof rested on a wooden beam.|A beam from the torch pierced the darkness.|The laser produced a narrow beam.
branch|a woody limb growing from a tree|a local division of an organization|Snow weighed down the branch.|A bird landed on the branch.|The bank opened a branch in the village.|The company closed its northern branch.
clip|a device that holds things together|a short segment of recorded video|She secured the papers with a clip.|The metal clip held the badge in place.|They watched a clip from the interview.|The editor removed a short clip from the film.
crane|a long necked bird|a machine for lifting heavy objects|The crane stood among the reeds.|The crane spread its wings at dawn.|The crane hoisted the roof into place.|An operator controlled the crane from a cabin.
horn|a hard pointed growth on an animal's head|a device that produces a loud warning sound|The goat caught its horn in the fence.|The antelope had a broken horn.|The driver sounded the horn at the crossing.|The horn of the bus startled the pedestrians.
palm|the inner surface of the human hand|a tree with a crown of large leaves|She held a coin in her palm.|The hot handle burned his palm.|A tall palm shaded the beach.|The gardener watered the young palm.
page|one side of a sheet in a book|to summon someone with an electronic announcement|He folded the corner of the page.|The page contained a map of the island.|Please page the doctor on duty.|The receptionist will page the engineer.
port|a harbor where ships load and unload|an interface for connecting a device to a computer|Cargo ships entered the port at dawn.|The fishing vessel returned to port.|Connect the cable to the USB port.|The damaged port would not recognize the keyboard.
'''
# crane already appears in BR2D and 014A; keep it out of the new-target suite.

def curriculum():
    s=old.suites(); old.validate(s)
    extra={}
    for line in EXTRA.strip().splitlines():
        w,*parts=line.split('|'); assert len(parts)==4 and w not in extra
        da,db,ca,cb=(p.split(';') for p in parts)
        assert len(da)==len(db)==3 and len(ca)==len(cb)==5,(w,parts)
        extra[w]=(da,db,ca,cb)
    levels={'concept':{'train':[],'dev':[]},'context':{'train':[],'dev':[]}}
    base=old.parse(old.LESSONS,3); assert set(extra)=={w for w,_,_ in base}
    for w,defs,ss in base:
        da,db,ca,cb=extra[w]; forms=[defs,[da[0],db[0]],[da[1],db[1]]]
        for i,ref in enumerate(forms):
            for j,query in enumerate(forms):
                if i!=j: levels['concept']['train'].append(b.pair(f'concept:{w}:{i}:{j}',w,ref,query,formulation=f'{w}:definition:{j}'))
        levels['concept']['dev'].append(b.pair(f'concept-dev:{w}',w,defs,[da[2],db[2]]))
        contexts=list(zip(ss[0][:2]+ca[:4],ss[1][:2]+cb[:4]))
        for j,q in enumerate(contexts):
            for i,ref in enumerate(forms):
                levels['context']['train'].append(b.pair(f'context:{w}:{j}:{i}',w,ref,q,formulation=f'{w}:context:{j}'))
        levels['context']['dev'].append(b.pair(f'context-dev:{w}',w,defs,[ca[4],cb[4]]))
    s['new_exam']=old.make_pairs([x for x in old.parse(NEW_EXAM,2) if x[0]!='crane'],[0,1],'new-exam')
    return levels,s

def audit(levels,s,r1=None):
    def texts(pairs,which):return {a.norm(t) for q in pairs for t in q[which]}
    train=[q for l in levels.values() for q in l['train']]
    dev=[q for l in levels.values() for q in l['dev']]
    exam=[q for k,v in s.items() if k!='train' for q in v]
    traintext=texts(train,'examples')|texts(train,'definitions')
    held=texts(dev+exam,'examples')
    assert not traintext&held,traintext&held
    assert not texts(dev,'examples')&texts(exam,'examples')
    assert len(held)==2*len(dev+exam), 'duplicate heldout query'
    assert not {p['word'] for p in train}&{p['word'] for k in ('dev','fresh_words','br2d','new_exam') for p in s[k]}
    assert not {p['word'] for p in s['new_exam']}&{p['word'] for k in ('dev','fresh_words','br2d') for p in s[k]}
    ids=[p['id'] for p in train+dev+exam];assert len(ids)==len(set(ids))
    for p in levels['context']['train']+levels['context']['dev']+s['new_exam']:
        assert all(b.words(t).count(p['word'])==1 for t in p['examples']),p
    if r1:
        assert all(0<len(r1.tokenize(t))<=r1.TOKENS for p in train+dev+exam for t in p['examples']+p['definitions'])
    return dict(train_pairs={k:len(v['train']) for k,v in levels.items()},unique_queries={k:len(texts(v['train'],'examples')) for k,v in levels.items()},lesson_dev_pairs={k:len(v['dev']) for k,v in levels.items()},exam_pairs={k:len(v) for k,v in s.items() if k!='train'},exact_query_leakage=0)

class Stream:
    """Exhaust diverse variants before reuse; prioritize failed word families at next cycle."""
    def __init__(self,rows,seed,cap=12):
        self.rows=list(rows);self.rng=random.Random(seed);self.cap=cap;self.count=collections.Counter();self.formcount=collections.Counter();self.pending=[]
    def draw(self,n,weak=()):
        out=[];weak=set(weak)
        while len(out)<n:
            if not self.pending:
                self.pending=[p for p in self.rows if self.count[p['id']]<self.cap and self.formcount[p['formulation']]<self.cap]
                self.rng.shuffle(self.pending);self.pending.sort(key=lambda p:p['word'] not in weak)
            if not self.pending:break
            p=self.pending.pop(0)
            if self.formcount[p['formulation']]>=self.cap:continue
            self.count[p['id']]+=1;self.formcount[p['formulation']]+=1;out.append(p)
        return out

def mastery(m):return m['accuracy']>=.90 and m['pairs_both_correct']/m['pairs']>=.80

def safe_history(x):
    # Compare against original R2, not the immediately preceding candidate.
    return old.safe_history(x)

def weak_words(m,pairs):
    by={p['id']:p['word'] for p in pairs};return {by[r['pair']] for r in m['rows'] if r['pred']!=r['expected']}

def learn(model,teacher,r1,levels,s,histtrain,histdev,device,torch,steps,every,lr):
    F=torch.nn.functional; rng=random.Random(SEED);teacher.eval();teacher.requires_grad_(False)
    for n,p in model.named_parameters():p.requires_grad_(n.startswith(('position.','local.','context.','attn.','head.0.','head.2.')))
    params=[p for p in model.parameters() if p.requires_grad];basehist=old.history_eval(teacher,r1,histdev,device)
    log=[];progress=[];seen=[];updates=0;accepted=old.snapshot(model);accepted_step=0
    for level,ds in levels.items():
        opt=torch.optim.AdamW(params,lr=lr,weight_decay=.001,foreach=False)
        stream=Stream(ds['train'],SEED+len(seen)); replay=Stream(levels[seen[-1]]['train'],SEED+100) if seen else None
        streak=0;passed=False;reason='budget_exhausted';losses=[];exposures=collections.Counter();formcounts=collections.Counter()
        pre=old.eval_pairs(model,r1,ds['dev'],device,torch);weak=weak_words(pre,ds['dev']);
        train_probe=list({p['formulation']:p for p in ds['train']}.values());
        print('PLACEMENT',level,pre['correct'],'/',pre['n'],flush=True)
        for step in range(1,steps+1):
            pp=stream.draw(6 if replay else 8,weak)
            if not pp:reason='diversity_budget_exhausted';break
            prev=replay.draw(2) if replay else []
            allpairs=pp+prev;model.train();scores=old.score_batch(model,old.pair_tensors(r1,allpairs,device),torch)
            labels=torch.tensor([0,1]*len(allpairs),device=device);contrast=F.cross_entropy(scores.reshape(-1,2)*10,labels)
            # Keep historical replay and teacher distillation exactly as BR3, isolating educational policy.
            loss_replay=0.
            for rr,mem in histtrain.values():
                sample=rng.sample(rr,min(8,len(rr)));rt=r1.tensorize(sample,device,mem)
                with torch.no_grad():tl,tv=old.vectors(teacher,rt)
                ml,mv=old.vectors(model,rt)
                loss_replay+=F.cross_entropy(ml,rt[-1])+2*F.kl_div(F.log_softmax(ml/2,dim=-1),F.softmax(tl/2,dim=-1),reduction='batchmean')*4+.5*(1-F.cosine_similarity(mv,tv,dim=-1).mean())
            loss=contrast+loss_replay/len(histtrain);opt.zero_grad(set_to_none=True)
            if not torch.isfinite(loss):raise FloatingPointError('nonfinite loss')
            loss.backward();torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True);opt.step();updates+=1
            losses.append(float(loss.detach()));exposures.update(p['id'] for p in allpairs);formcounts.update(p['formulation'] for p in allpairs)
            if step%every and step!=steps and len(pp)==(6 if replay else 8) and any(stream.formcount[p['formulation']]<stream.cap and stream.count[p['id']]<stream.cap for p in stream.rows):continue
            assessments={l:old.eval_pairs(model,r1,levels[l]['dev'],device,torch) for l in [*seen,level]}
            transfer=old.eval_pairs(model,r1,s['dev'],device,torch) if level=='context' else None
            hist=old.history_compare(histdev,basehist,old.history_eval(model,r1,histdev,device));safe=safe_history(hist)
            ok=safe and all(mastery(m) for m in assessments.values()) and (transfer is None or mastery(transfer))
            streak=streak+1 if ok else 0;weak=weak_words(assessments[level],ds['dev'])
            train_metric=old.eval_pairs(model,r1,train_probe,device,torch)
            row=dict(level=level,step=step,updates=updates,train_probe=old.compact(train_metric),mean_loss=sum(losses)/len(losses),dev={k:old.compact(v) for k,v in assessments.items()},transfer_dev=old.compact(transfer) if transfer else None,retention=hist,retention_ok=safe,streak=streak,weak_words=sorted(weak),unique_pair_variants=len(exposures),unique_formulations=len(formcounts),lesson_exposures=sum(exposures.values()));log.append(row);losses=[]
            print('LESSON',level,'STEP',step,'DEV',assessments[level]['correct'],'/',assessments[level]['n'],'TRANSFER',None if transfer is None else (transfer['correct'],transfer['n']),'RETAINED',safe,'STREAK',streak,flush=True)
            if streak>=2:
                accepted=old.snapshot(model);accepted_step=updates;passed=True;reason='mastery_two_consecutive';break
        progress.append(dict(level=level,baseline_dev=old.compact(pre),mastered=passed,reason=reason,updates=updates,unique_pair_variants=len(exposures),unique_formulations=len(formcounts),exposures=sum(exposures.values()),max_variant_exposures=max(exposures.values(),default=0),max_formulation_exposures=max(formcounts.values(),default=0),last_dev=log[-1] if log and log[-1]['level']==level else None))
        # Never pass a blocked lesson or retain a merely memorized candidate.
        model.load_state_dict(accepted)
        if not passed:break
        seen.append(level)
    model.eval();return accepted_step,updates,log,progress,sum(p.numel() for p in params)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,default=Path('runs/NEXUS-014BR1'));p.add_argument('--br2d',type=Path,default=Path('runs/NEXUS-014BR2D'));p.add_argument('--run',type=Path,default=Path('runs/NEXUS-014BR3R1'));p.add_argument('--reports',type=Path,default=Path('runs'));p.add_argument('--r1-report',type=Path);p.add_argument('--r2-report',type=Path);p.add_argument('--device',choices=('cpu','cuda','auto'),default='cpu');p.add_argument('--steps-per-lesson',type=int,default=256);p.add_argument('--eval-every',type=int,default=32);p.add_argument('--lr',type=float,default=.00015);p.add_argument('--self-test',action='store_true');args=p.parse_args()
    levels,s=curriculum();checks=audit(levels,s);print('CURRICULUM',checks,flush=True)
    if args.self_test:
        rows=levels['concept']['train'];stream=Stream(rows,SEED,4);one=stream.draw(len(rows));two=stream.draw(len(rows),{'match'});assert len({q['id'] for q in one})==len(rows)==len({q['id'] for q in two});assert not stream.draw(1);assert two[0]['word']=='match';assert max(stream.formcount.values())==4;assert mastery(dict(accuracy=.9,pairs_both_correct=8,pairs=10));assert not mastery(dict(accuracy=.89,pairs_both_correct=9,pairs=10));print('SELF-TEST PASS: curriculum isolation, exposure cap, adaptive priority, mastery');return
    if not 16<=args.steps_per_lesson<=768 or not 1<=args.eval_every<=args.steps_per_lesson//2 or not 0<args.lr<=.001:p.error('invalid bounded budget')
    import torch
    import nexus014a as academy
    from nexus.learning import setup,device_for
    from nexus.checkpoint import file_hash,write_json
    r1=academy.r1;audit(levels,s,r1);device=device_for(args.device);setup(SEED,device,threads=2);start=time.perf_counter()
    hashes={n:a.digest(args.baseline/n) for n in a.EXPECTED};prior=json.loads((args.br2d/'summary.json').read_text(encoding='utf-8-sig'))
    if hashes!=a.EXPECTED or prior['baseline_hashes']!=hashes or prior['technical_status']!='EXECUTED':raise ValueError('baseline or BR2D mismatch')
    src1=academy.Archive(args.reports,'NEXUS-013DAR1',args.r1_report);src2=academy.Archive(args.reports,'NEXUS-013DAR2',args.r2_report)
    f=src1.obj('curriculum.json');natural=src2.obj('curriculum.json');mem=src2.obj('anchor_labels.json')['words'];teacher=academy.cart.encode_model(src2.checkpoint('direct_candidate.pt')['state'],device);digest=b.model_digest(teacher)
    if digest!=prior['model_hashes_before']['r2']:raise ValueError('R2 does not match BR2D checkpoint')
    model=copy.deepcopy(teacher);nparams=sum(p.numel() for p in model.parameters());teacher.eval();teacher.requires_grad_(False)
    history={sp:{l:(f[l][sp],{}) for l in r1.LEVELS[:3]}|{'r2_wordnet_memory':(natural[sp],mem),'r2_wordnet_no_memory':(natural[sp],{})} for sp in ('train','dev','exam')}
    history['exam']['r1_wordnet_no_memory']=(f['wordnet']['exam'],{})
    protected_text={a.norm(r['gloss']) for sp in ('dev','exam') for rr,_ in history[sp].values() for r in rr}|{a.norm(r['gloss']) for r in f['wordnet']['dev']}
    held={a.norm(t) for k,v in s.items() if k!='train' for q in v for t in q['examples']}|{a.norm(t) for k in ('dev','fresh_words','br2d','new_exam') for q in s[k] for t in q['definitions']}|{a.norm(t) for ds in levels.values() for q in ds['dev'] for t in q['examples']}
    blocked=protected_text|held
    if any(a.norm(t) in blocked for ds in levels.values() for q in ds['train'] for t in q['examples']+q['definitions']):raise ValueError('authored training text collides with evaluation text')
    histtrain={k:([r for r in rr if a.norm(r['gloss']) not in blocked],m) for k,(rr,m) in history['train'].items()};assert all(rr for rr,_ in histtrain.values())
    root=args.run.resolve();root.mkdir(parents=True,exist_ok=False)
    baseline_exam=old.history_eval(teacher,r1,history['exam'],device)
    selected,updates,log,progress,trainable=learn(model,teacher,r1,levels,s,histtrain,history['dev'],device,torch,args.steps_per_lesson,args.eval_every,args.lr)
    retention=old.history_compare(history['exam'],baseline_exam,old.history_eval(model,r1,history['exam'],device));results={};details={};cartography={}
    # Examination is strictly after selection, never used for optimization or remediation.
    for name,pairs in s.items():
        arms={}
        for tag,m in [('baseline',teacher),('candidate',model)]:
            for mode in ('full','masked','word_only'):arms[tag+'_'+mode]=old.eval_pairs(m,r1,pairs,device,torch,mode)
        arms['lexical_overlap']=b.assess(pairs,lambda q:[[b.overlap(t,g,q['word']) for g in q['definitions']] for t in q['examples']]);results[name]=dict(arms={k:old.compact(v) for k,v in arms.items()},delta=b.compare(arms['baseline_full'],arms['candidate_full']));details[name]={k:v['rows'] for k,v in arms.items()}
        if name in ('fresh_words','new_exam','br2d'):
            texts=[t for q in pairs for t in q['examples']];x=academy.native_vectors(teacher,texts,device);y=academy.native_vectors(model,texts,device);cartography[name]=dict(head_cka=academy.cart.cka(x,y),baseline_rank=academy.cart.effective_rank(x),candidate_rank=academy.cart.effective_rank(y),note='descriptive, not causal')
        print('EXAM',name,arms['baseline_full']['correct'],'->',arms['candidate_full']['correct'],'/',arms['candidate_full']['n'],flush=True)
    protected={**src1.inputs,**src2.inputs};assert all(file_hash(Path(q))==h for q,h in protected.items());assert b.model_digest(teacher)==digest;assert {n:a.digest(args.baseline/n) for n in a.EXPECTED}==hashes;assert sum(p.numel() for p in model.parameters())==nparams
    criteria=dict(all_lessons_mastered=len(progress)==len(levels) and all(q['mastered'] for q in progress),historical_retention=safe_history(retention),seen_context_mastery=mastery(results['seen_new_context']['arms']['candidate_full']),fresh_word_mastery=mastery(results['fresh_words']['arms']['candidate_full']),new_exam_mastery=mastery(results['new_exam']['arms']['candidate_full']))
    evaluated_digest=b.model_digest(model)
    if all(criteria.values()):torch.save(dict(state=old.snapshot(model),stage='NEXUS-014BR3R1',parent_sha256=digest,selected_step=selected,promoted=False),root/'candidate.pt')
    else:
        # Preserve metrics for a mastered intermediate lesson, but never export a failed candidate.
        model.load_state_dict(teacher.state_dict())
    for name,obj in [('training',log),('progress',progress),('retention',retention),('predictions',details),('cartography',cartography),('authored_curriculum',{'lessons':levels,'comparison':s})]:write_json(root/(name+'.json'),obj)
    summary=dict(stage='NEXUS-014BR3R1',technical_status='EXECUTED',learning_status='MASTERY_SIGNAL' if all(criteria.values()) else 'BLOCKED',criteria=criteria,promotion_authorized=False,selected_step=selected,updates=updates,progress=progress,parameters=nparams,trainable_parameters=trainable,new_parameters=0,source_model_digest=digest,evaluated_model_digest=evaluated_digest,final_model_digest=b.model_digest(model),source_hashes=protected,baseline_hashes=hashes,results=results,retention=retention,cartography=cartography,curriculum_audit=checks,seconds=time.perf_counter()-start,device=str(device),limitations=['013DAR1 mastery policy adapted to contrastive readout; not verbatim R15A trainer.','Existing full-sentence representation retained to isolate change in educational policy and material.','Teacher-authored diversity, not independently validated A1 certification. Historical BR3 exams reused as diagnostics; new exam words are new to this pilot, not necessarily prior TRIL training.','No full HLR/Frontier/R4 retention assessment. No automatic promotion.'],output_hashes={q.name:file_hash(q) for q in root.iterdir() if q.is_file()})
    write_json(root/'summary.json',summary);report=root.parent/f'NEXUS-014BR3R1_report_{time.time_ns()}.zip'
    with zipfile.ZipFile(report,'x',zipfile.ZIP_DEFLATED) as z:
        for q in sorted(root.iterdir()):
            if q.is_file() and q.suffix!='.pt':z.write(q,q.name)
        z.write(Path(__file__),'source/nexus014br3r1.py')
    print('EXECUTION PASS;',summary['learning_status'],'NO PROMOTION; REPORT',report,flush=True)

if __name__=='__main__':main()
