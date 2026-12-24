"""Matched local Academy training, development selection, and append-only resume."""
import ast
import hashlib
import json
import math
import random
import signal
import time
import uuid
from pathlib import Path

import torch

from academy_io import ROOT,HERE,digest,read,write,jsonl,old_e,load_module
from academy_corpus import Index
from academy_curriculum import historical,relational
from academy_objectives import load_model,TeachingHeads,PARENT,forward,batch_for,relation_loss,lesson_loss,measure,masked,cached_key
from nexus071r4r1_academy_trainer import _distill_loss
from nexus021 import modelhash
from academy_lexical import examples as lexical_examples

SEED=83131


def save(path,data):
    with path.open('xb') as f:
        torch.save(data,f)


def cache_references(folder, groups, device):
    e=old_e()
    from native_bridge import native_bank,execute,binding_evidence
    brain=e.history.Cognitive(str(device))
    docs={}
    for group in groups:
        for doc in (group['base'],group['foil']):
            docs.setdefault(cached_key(doc),doc)
    queries=[]
    all_pairs=set()
    buckets={}
    for key,doc in docs.items():
        buckets.setdefault(doc['outcome']['status'],[]).append((key,doc))
    for key,doc in [entry for bucket in buckets.values() for entry in bucket[:32]]:
        edges,a,b,hops,complete=ast.literal_eval(key)
        pairs=list(map(tuple,edges))
        all_pairs.update(pairs)
        names=list('ABCDEFGHIJKLMNOP')
        candidate=dict(edges=[(names.index(x),names.index(y)) for x,y in pairs],
                       query=(names.index(a),names.index(b),hops),complete=complete)
        queries.append((key,doc,pairs,candidate))
    bank=native_bank(brain.rt,all_pairs)
    alias={letter.casefold():letter for letter in names}
    cache={}
    details={}
    for key,doc,pairs,candidate in queries:
        inputs=torch.stack([bank[edge] for edge in pairs])
        output,trace=execute(brain.rt,names,candidate,alias,inputs)
        score=binding_evidence(brain.rt,names,[(candidate,alias,0.)])[0]
        details[key]=dict(result=output,expected=doc['outcome'],native=trace,binding_support=score)
        if output==doc['outcome']:
            cache[key]=output
    if not e.history.frozen_check(brain):
        raise RuntimeError('Historical cognitive parameters changed')
    if not cache:
        raise RuntimeError('No verified structured native references')
    write(folder/'native_training_references.json',dict(verified=cache,details=details,
          controller_calls=sum(row['native']['controller_calls'] for row in details.values()),
          frontier_steps=sum(row['native']['steps'] for row in details.values())))
    del brain
    if device.type=='cuda':
        torch.cuda.empty_cache()
    return cache


class Dataset:
    def __init__(self, corpus):
        self.manifest=read(corpus/'prepared.json')
        if self.manifest['status']!='CORPUS_PREPARED':
            raise ValueError('Corpus preparation is incomplete')
        for name,sha in self.manifest['partitions_sha256'].items():
            if digest(corpus/name)!=sha:
                raise ValueError(f'Prepared corpus partition changed: {name}')
        self.hash=digest(corpus/'prepared.json')
        self.natural=Index(corpus/'study.jsonl')
        self.dev=Index(corpus/'dev.jsonl')
        self.exam=Index(corpus/'exam.jsonl')
        self.syntax=Index(corpus/'syntax.jsonl')
        self.rel=relational('study',1536)
        self.dev_rel=relational('dev',64)
        self.exam_rel=relational('exam',96)
        self.historical=historical()
        self.replay={lesson:parts['train'] for lesson,parts in self.historical.items()}

    def language_eval(self,model,heads,split,size):
        pool=self.dev if split=='dev' else self.exam
        indices=random.Random(327).sample(range(len(pool)),min(192,len(pool)))
        grammar=None
        if split=='exam':
            grammar=self.syntax.batch(range(len(self.syntax)))
        return measure(model,heads,self.dev_rel if split=='dev' else self.exam_rel,self.historical,
                       split,pool.batch(indices),grammar,batch_size=size)


def performance(metrics):
    fields=('edge_source','edge_destination','query_source','query_destination','predicate')
    axes=metrics['axes'].values()
    ratios=[]
    for field in fields:
        ratios.append(sum(a[field+'_correct'] for a in axes)/sum(a[field+'_total'] for a in axes))
    ratios.append(sum(a['argument_correct'] for a in axes)/sum(a['argument_total'] for a in axes))
    ratios.append(sum(a['contextual_same_form'] for a in axes)/sum(a['contextual_total'] for a in axes))
    ratios.append(sum(a['epistemic_correct'] for a in axes)/sum(a['epistemic_total'] for a in axes))
    return sum(ratios)/len(ratios)


def retained(metrics,baseline,tolerance=.05):
    return {name:{k:dict(baseline=base[k],current=metrics['historical'][name][k],
                         passed=metrics['historical'][name][k]>=base[k]-tolerance)
                  for k in ('unseen_rel_f1','unseen_coref_f1','unseen_tok_acc')}
            for name,base in baseline['historical'].items()}


def keep_retention(retention):
    return all(r['passed'] for lesson in retention.values() for r in lesson.values())


def resume_state(folder):
    states=sorted(folder.glob('step-*.pt'))
    if not states:
        raise ValueError('No resumable optimizer checkpoint found')
    # A kill may leave a .part file; only completed snapshots are discovered.
    return torch.load(states[-1],map_location='cpu',weights_only=True)


def run_arm(folder,dataset,device,method,updates,batch,eval_every,cache,baseline,initial=None,resume=False,patience=0):
    folder.mkdir(parents=True,exist_ok=resume)
    if (folder/'summary.json').exists():
        raise ValueError('Training already completed at this path')
    torch.manual_seed(SEED)
    previous=resume_state(folder) if resume else None
    source=previous or initial
    model=load_model(device,source['academy'] if source else None)
    initial_academy_hash=previous['initial_academy_hash'] if previous else modelhash(model)
    teacher=load_model(device).eval().requires_grad_(False)
    heads=TeachingHeads(model.width).to(device)
    if source:
        heads.load_state_dict(source['heads'])
    params=[p for p in list(model.parameters())+list(heads.parameters()) if p.requires_grad]
    opt=torch.optim.AdamW(params,lr=2e-4,weight_decay=.01,foreach=False)
    schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=updates,eta_min=2e-5)
    config=dict(arm=method,budget=updates,batch=batch,interval=eval_every,corpus_sha256=dataset.hash,
                patience=patience,reference_cache_sha256=hashlib.sha256(json.dumps(cache,sort_keys=True).encode()).hexdigest())
    done,best,best_score,tokens=0,None,-math.inf,0
    counts=dict(verified_examples=0,feedback_attempted=0,feedback_corrections=0,priority_replays=0)
    unique=set()
    waiting=0
    focus=None
    recent=[]
    if previous:
        if previous['config']!=config:
            raise ValueError('Resume configuration differs')
        opt.load_state_dict(previous['optimizer'])
        schedule.load_state_dict(previous['scheduler'])
        done,best,best_score,tokens,counts=(previous[k] for k in ('step','best','best_score','tokens','feedback'))
        unique=set(previous['unique'])
        waiting,focus,recent=(previous[k] for k in ('waiting','focus','recent'))
        torch.set_rng_state(previous['torch_rng'])
        if device.type=='cuda':
            torch.cuda.set_rng_state(previous['cuda_rng'],device=device)
    interrupted=False
    def stop(_signal,_frame):
        nonlocal interrupted
        interrupted=True
    prior=signal.signal(signal.SIGINT,stop)
    started=time.perf_counter()
    if device.type=='cuda':
        torch.cuda.reset_peak_memory_stats(device)
    completed=done
    stop_reason='budget'
    try:
        for step in range(done+1,updates+1):
            # Step-keyed draws guarantee identical exposure across the pilot arms.
            rng=random.Random(SEED+step*104729)
            torch.manual_seed(SEED+step*31)
            model.train();heads.train()
            opt.zero_grad(set_to_none=True)
            offsets=rng.sample(range(len(dataset.natural)),batch)
            natural=dataset.natural.batch(offsets)
            lexical=lexical_examples('study')
            extra=(step-1)%len(lexical)
            natural.append(lexical[extra])
            stage=min(2,(step-1)*3//updates)
            simple={'source','destination','direction'}
            pool=[g for g in dataset.rel if stage==2 or g['axis']!='insufficient'
                  and (stage==1 or g['axis'] in simple)]
            structured=rng.sample(pool,max(1,batch//3))
            if patience and focus:
                options=[g for g in pool if g['axis']==focus and g['id'] not in recent]
                if options:
                    replacement=rng.choice(options)
                    if replacement['id'] not in {g['id'] for g in structured[1:]}:
                        structured[0]=replacement
                        counts['priority_replays']+=1
            lesson_names=list(dataset.replay)
            replay=[rng.choice(dataset.replay[lesson_names[(step+i)%len(lesson_names)]]) for i in range(batch)]
            b=batch_for(model,replay)
            out,_=forward(model,b,words=b['w'].masked_fill((torch.rand(b['w'].shape,device=device)<.35)&~b['pm'],1),
                          corrupt=.20)
            with torch.no_grad():
                prior_out,_=forward(teacher,b)
            long_term=relation_loss(out,b)+.45*_distill_loss(out,prior_out,b)
            natural_loss,_,_,_=masked(model,natural,rng)
            teaching,feedback=lesson_loss(model,heads,structured,method=='experimental',cache)
            loss=teaching+.85*long_term+.12*natural_loss
            if not torch.isfinite(loss).item():
                raise FloatingPointError(f'Nonfinite Academy objective at step {step}')
            loss.backward()
            grad=torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
            opt.step();schedule.step()
            completed=step
            tokens+=sum(len(x['tokens']) for x in natural)+sum(len(x['toks']) for x in replay)
            tokens+=sum(len(g[k]['toks']) for g in structured for k in ('base','paraphrase','foil'))
            unique.update(f'natural:{i}' for i in offsets)
            unique.add(f'lexical:{extra}')
            for row in replay:
                unique.add('historical:'+hashlib.sha256(' '.join(row['toks']).encode()).hexdigest())
            unique.update(f'{g["id"]}/{form}' for g in structured for form in ('base','paraphrase','foil'))
            axes=feedback.pop('feedback_axes')
            focus=axes[0] if axes else None
            recent=[g['id'] for g in structured]
            for key,qty in feedback.items():
                counts[key]+=qty
            assess=step==updates or step%eval_every==0
            if assess:
                metric=dataset.language_eval(model,heads,'dev',batch)
                retention=retained(metric,baseline)
                score=performance(metric)
                if keep_retention(retention) and score>best_score+(.002 if patience else 0):
                    best,best_score=f'step-{step:06}.pt',score
                    waiting=0
                else:
                    waiting+=1
                write(folder/f'dev-{step:06}.json',dict(step=step,score=score,retention=retention,metrics=metric,
                      loss=float(loss.detach()),gradient_norm=float(grad),feedback=counts,
                      natural_documents=len(offsets),trainable_parameters=sum(p.numel() for p in params)))
                print(method,step,updates,'dev',round(score,4),'retained',keep_retention(retention),flush=True)
            if assess or interrupted or step%64==0:
                path=folder/f'step-{step:06}.pt'
                part=path.with_suffix(f'.{uuid.uuid4().hex}.part')
                save(part,dict(step=step,academy=model.state_dict(),heads=heads.state_dict(),config=config,
                               optimizer=opt.state_dict(),scheduler=schedule.state_dict(),torch_rng=torch.get_rng_state(),
                               cuda_rng=torch.cuda.get_rng_state(device) if device.type=='cuda' else None,
                               best=best,best_score=best_score,tokens=tokens,feedback=counts,unique=sorted(unique),
                               waiting=waiting,focus=focus,recent=recent,initial_academy_hash=initial_academy_hash))
                part.rename(path)
            if interrupted:
                print('Paused after completed update',step,flush=True)
                return None
            if patience and assess and waiting>=patience:
                stop_reason='development_stagnation_or_retention'
                break
    finally:
        signal.signal(signal.SIGINT,prior)
    elapsed=time.perf_counter()-started
    final_academy_hash=modelhash(model)
    if final_academy_hash==initial_academy_hash:
        raise RuntimeError('No Academy weights changed during the scheduled updates')
    selected_sha=digest(folder/best) if best is not None else None
    result=dict(method=method,status='TRAINING_COMPLETE' if best else 'RETENTION_GATE_FAILED',
                selected=best,selected_sha256=selected_sha,best_dev=best_score if best else None,optimizer_updates=completed,
                tokens=tokens,unique_examples=len(unique),trainable_parameters=sum(p.numel() for p in params),feedback=counts,
                this_session_seconds=elapsed,this_session_updates=completed-done,stop_reason=stop_reason,
                updates_per_second=(completed-done)/max(elapsed,1e-9),
                last_saved=f'step-{completed:06}.pt',
                academy_weights_updated=True,initial_academy_hash=initial_academy_hash,
                final_academy_hash=final_academy_hash,
                corpus_sha256=dataset.hash,
                peak_vram=torch.cuda.max_memory_allocated(device) if device.type=='cuda' else 0)
    result.update(load_module('academy_training_resources',ROOT/'NEXUS-077/reproduce.py').resource_peak())
    write(folder/'summary.json',result)
    return result
