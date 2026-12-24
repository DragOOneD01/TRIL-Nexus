"""Owner-run matched research continuation from two pinned step-512 checkpoints."""
import argparse
from collections import Counter
import ctypes
import io
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZIP_DEFLATED, ZipFile

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path[1:1]=[str(HERE.parent/name) for name in ('NEXUS-081R3','NEXUS-081R2','NEXUS-081R1')]
from bridge081 import Cognitive, ROOT, effect, execute, file_hash, stream, witness_signal, words, write
from curriculum081 import examples, render
from translator081 import Translator, infer
from curriculum081r2 import ATOMIC, dev_rows
from curriculum081r3 import Exposure, corpus
from exam081r3 import edition
from analysis081r3 import decoding_audit, structured
from diagnostics081r2 import read
from learning081r2 import component_gradients, convergence, detailed_dev
from research_protocol import ARMS, MILESTONES, metrics, quality, regressions, qualified

VERSION = 'NEXUS-081R3-R1'
MANIFEST=read(HERE/'parent_manifest.json')
ORIGINAL=ROOT/MANIFEST['original_protocol_dir']
FEEDBACK = ('single', 'recurrent', 'verified', 'shuffled', 'no-witness')
THRESHOLDS = dict(atomic_forward=.95, atomic_reverse=.95, relational=.90, entity_copy=.95, quantity_preserved=.95,
                  equivalence=.90, cycle1=.90, cycle2=.90, native_behavior=.90)


def memory_peak():
    if sys.platform != 'win32':
        import resource
        return dict(peak_working_set_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                    (1 if sys.platform == 'darwin' else 1024))
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ('peak', 'current', 'peak_paged', 'paged',
                                                'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile')]

    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    info = Counters()
    info.size = ctypes.sizeof(info)
    query = ctypes.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    return dict(peak_working_set_bytes=info.peak if query(kernel.GetCurrentProcess(),
                ctypes.byref(info), info.size) else None)


def load_model(cognitive, checkpoint):
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)
    blob = checkpoint.read_bytes()
    import hashlib
    digest = hashlib.sha256(blob).hexdigest()
    companion = checkpoint.with_suffix('.sha256')
    if not companion.is_file() or companion.read_text(encoding='ascii').strip() != digest:
        raise ValueError(f'Checkpoint integrity unavailable or invalid for {checkpoint}')
    record = torch.load(io.BytesIO(blob), map_location='cpu', weights_only=True)
    if record['version']!=VERSION:
        raise ValueError('Final evaluation requires an R1 research checkpoint')
    model = Translator(record['vocabulary'], cognitive.engine.academy).to(cognitive.rt.d)
    model.load_state_dict(record['model'])
    return model.eval(), dict(sha256=digest, arm=record['arm'], step=record['step'])


def save_model(model,optimizer,arm,step,folder,exposure,seed):
    path = folder / f'{arm}-step-{step:04d}.pt'
    with path.open('xb') as file:
        torch.save(dict(version=VERSION, arm=arm, step=step, vocabulary=model.vocab, optimizer=optimizer.state_dict(),
                        model={k:v.detach().cpu() for k,v in model.state_dict().items()},
                        sampler=exposure.snapshot(),seed=seed,torch_rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state(model.device) if model.device.type=='cuda' else None),file)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as file:
        file.write(file_hash(path) + '\n')
    return path


def calibration(model, cognitive, rows, arm):
    from examiner081 import reverse_interpret, same
    totals = Counter()
    vectors = []
    losses = []
    for row in rows:
        source, target = words(row['text']), stream(row['graph'])
        ctx = model.context(row['text'])
        zero = model.context(None)
        if arm != 'reverse':
            proposal = model.forward_proposal(row['text'])['frames']
            totals['forward'] += same(proposal, row['graph'])
            losses.append(float(model.loss(source, target, '@fwd', ctx)))
        if arm != 'forward':
            restored = reverse_interpret(model.reverse(row['graph']).get('text'))
            totals['reverse'] += restored is not None and same(restored, row['graph'])
            # The encoder is assessed on unseen dev utterances. Reverse
            # likelihood uses a known construction over the same new bindings.
            reverse_target = words(render(row['graph'], 0))
            losses.append(float(model.loss(target, reverse_target, '@rev', zero)))
        vectors.append(F.normalize(model.representation(source, '@fwd', ctx), dim=0))
    bank = torch.stack(vectors)
    pairwise = bank @ bank.T
    mask = ~torch.eye(len(vectors), dtype=torch.bool, device=bank.device)
    return dict(total=len(rows), forward=totals['forward'], reverse=totals['reverse'],
                mean_off_diagonal_cosine=float(pairwise[mask].mean()),
                mean_dimension_std=float(bank.std(0).mean()), loss=sum(losses) / len(losses))


def dev_diagnostics(model,cognitive,dev):
    result=calibration(model,cognitive,dev,'bidirectional')
    result['detail']=detailed_dev(model,cognitive)
    rows=dev_rows()
    result['decoding']=decoding_audit(model,rows)
    result['structure']=structured(model,cognitive,rows,
        {r['id']:r['free']['frames'] for r in result['decoding']['rows']})
    return result


def validate_seal(report):
    manifest=read(ORIGINAL/'independent_exam_manifest.json')
    digest=file_hash(ORIGINAL/'sealed_synthetic.json')
    if digest!=manifest['synthetic_sha256']:
        raise ValueError('Synthetic exam seal does not match')
    report['synthetic_seal_sha256']=digest
    report['independent_human_status']='UNAVAILABLE_NO_PRETRAINING_SEAL'


class ResearchArm:
    def __init__(self,arm,cognitive,folder,device):
        self.arm=arm
        self.cognitive=cognitive
        self.folder=folder
        self.folder.mkdir(exist_ok=False)
        parent=MANIFEST['research_parents'][arm]
        self.parent_report=read(ROOT/parent['report'])
        path=ROOT/parent['checkpoint']
        self.parent=dict(path=str(path),sha256=MANIFEST['artifacts'][parent['checkpoint']],step=512)
        state=torch.load(path,map_location='cpu',weights_only=True)
        args=self.parent_report
        if (state['version'],state['step'],state['arm'],state['seed'])!=('NEXUS-081R3',512,arm,args['seed']):
            raise ValueError('Unexpected research parent checkpoint metadata')
        if (args['status'],args['actual_updates'],args['device'],args['parent_integrity'])!=(
            'CANDIDATE_PRODUCED',384,device,'UNCHANGED'
        ) or args.get('human_seal_sha256'):
            raise ValueError('Research parents require complete, matched R3 runs without an existing human seal')
        if path.with_suffix('.sha256').read_text(encoding='ascii').strip()!=self.parent['sha256']:
            raise ValueError('Unexpected research parent integrity marker')
        self.seed=state['seed']
        self.model=Translator(state['vocabulary'],cognitive.engine.academy).to(cognitive.rt.d)
        self.model.load_state_dict(state['model'])
        self.model.eval()
        if sum(p.numel() for p in self.model.parameters())!=394030:
            raise ValueError('Translator parameter count differs from the frozen baseline')
        self.optimizer=torch.optim.AdamW(self.model.parameters(),lr=5e-4)
        self.optimizer.load_state_dict(state['optimizer'])
        if not self.optimizer.state or max(float(x['step']) for x in self.optimizer.state.values())!=384:
            raise ValueError('The restored optimizer does not match the 384-update R3 continuation')
        self.since=Exposure(corpus(arm,set(self.model.vocab),self.seed),self.seed,arm=='progressive',state['sampler'])
        if self.since.cursor!=384:
            raise ValueError('Unexpected research parent curriculum cursor')
        self.cpu_rng=state['torch_rng']
        self.cuda_rng=state['cuda_rng']
        self.dev=examples('dev',24)
        self.contexts={}
        self.diagnostics=[]
        self.losses=[]
        self.curves=[]
        self.grounded_steps=0
        self.current=512
        self.started=time.monotonic()
        self.active_seconds=0.
        self.selected=None
        self.selected_step=None

    def activate_rng(self):
        torch.set_rng_state(self.cpu_rng)
        if self.model.device.type=='cuda':
            torch.cuda.set_rng_state(self.cuda_rng,self.model.device)

    def evaluate(self,step):
        self.model.eval()
        with torch.no_grad():
            curve=dev_diagnostics(self.model,self.cognitive,self.dev)
        if step==512:
            original=next(c for c in self.parent_report['curves'] if c['step']==512)
            if metrics(curve)!=metrics(original) or abs(curve['loss']-original['loss'])>1e-4:
                raise ValueError(f'{self.arm} restored development results differ from the pinned parent')
        else:
            self.since.advance(step,curve['detail'])
        elapsed=time.monotonic()-self.started
        curve.update(step=step,sampler_stage=self.since.stage,grounded_steps=self.grounded_steps,
                     train_loss=sum(self.losses[-128:])/len(self.losses[-128:]) if self.losses else None,
                     elapsed_seconds=elapsed,actual_updates=step-512)
        path=save_model(self.model,self.optimizer,self.arm,step,self.folder,self.since,self.seed)
        curve['checkpoint']=str(path)
        curve['checkpoint_sha256']=path.with_suffix('.sha256').read_text(encoding='ascii').strip()
        drops={}
        for earlier in self.curves:
            for key,drop in regressions(earlier,curve).items():
                if key not in drops or drop['start'][0]>drops[key]['start'][0]:
                    drops[key]=dict(drop,reference_step=earlier['step'])
        curve['development_regressions']=drops
        write(self.folder/f'dev-step-{step:04d}.json',curve)
        if not self.curves or (not drops and qualified(curve,self.curves[0]) and quality(curve)>quality(self.selected)):
            self.selected=curve
            self.selected_step=step
        self.curves.append(curve)
        self.cpu_rng=torch.get_rng_state()
        if self.model.device.type=='cuda':
            self.cuda_rng=torch.cuda.get_rng_state(self.model.device)
        print(f"{self.arm} {step}: dev {curve['forward']}/{curve['reverse']} of 24",flush=True)
        return curve

    def advance(self,until,deadline):
        begin=time.monotonic()
        model,optimizer,since=self.model,self.optimizer,self.since
        contexts,diagnostics,losses=self.contexts,self.diagnostics,self.losses
        cognitive=self.cognitive
        grounded_steps=self.grounded_steps
        self.activate_rng()
        model.train()
        for step in range(self.current+1,until+1):
            if time.monotonic()>=deadline:
                raise TimeoutError('Combined research wall-clock bound reached')
            row=since.sample()
            src, tgt = words(row['text']), stream(row['graph'])
            par = words(row['paraphrase'])
            negative = words(row['distractor'])
            if row['id'] not in contexts:
                contexts[row['id']] = [model.context(row[k]).cpu() for k in ('text', 'paraphrase', 'distractor')]
            ctx, par_ctx, neg_ctx = [v.to(model.device) for v in contexts[row['id']]]
            zero = model.context(None)
            supervised=model.loss(src,tgt,'@fwd',ctx)
            losses_for_step=[supervised,model.loss(tgt,src if step%2 else par,'@rev',zero)]
            u = model.representation(src, '@fwd', ctx)
            v = model.representation(par, '@fwd', par_ctx)
            w = model.representation(negative, '@fwd', neg_ctx)
            typed = model.representation(tgt, '@rev', zero)
            near = F.cosine_similarity(u,v,dim=0)
            far = F.cosine_similarity(u,w,dim=0)
            rank=(.25+far-near).clamp_min(0)
            alignment=.25*(rank+1-F.cosine_similarity(u,typed,dim=0))
            losses_for_step.append(alignment)
            parts=component_gradients(model,alignment,supervised) if step in MILESTONES else {}
            if step % 2 == 0:
                losses_for_step.append(.2 * model.loss(src, par, '@reconstruct', ctx))
            if step % 8 == 0:
                with torch.no_grad():
                    model.eval()
                    hypothesis = model.forward_proposal(row['text'])['frames']
                    model.train()
                    # Training witnesses only. Neural proposals and a typed negative
                    # compete on native outcomes. Native outcome decides applicability.
                    witness = [f for f in row['graph'] if f[0] in ('@stock', '@edge', '@identity') and f[-1]]
                    native_gold = execute(cognitive, row['graph'], row['public'])
                    native_bad = execute(cognitive, row['negative'], row['public'])
                    grounded = any(r.get('native', {}).get('status') in ('VERIFIED', 'EXECUTED')
                                   for r in native_gold['decisions']) and effect(native_gold) != effect(native_bad)
                    signal, _ = witness_signal(cognitive, hypothesis, witness) if grounded else (None, {})
                if grounded:
                    good = model.loss(src, tgt, '@fwd', ctx, signal)
                    bad = model.loss(src, stream(row['negative']), '@fwd', ctx, signal) if all(
                        k in src or k in model.ids for k in stream(row['negative'])) else None
                    if bad is not None:
                        losses_for_step.append(.25 * (.25 + good - bad).clamp_min(0))
                    losses_for_step.append(.35 * good)
                    if row['result'] and any(d['native'].get('answer') == row['result'][0][3]
                                             for d in native_gold['decisions']):
                        result = row['result'][0]
                        target = row['text'] if row['graph'][0][0] == '@stock' else f'{result[1]} has {result[3]} {result[2]} .'
                        losses_for_step.append(.35 * model.loss(stream(row['result']), words(target), '@rev', zero))
                    grounded_steps += 1
            loss = torch.stack(losses_for_step).sum()
            if not bool(torch.isfinite(loss)):
                raise RuntimeError('Nonfinite loss in '+self.arm+f' at {step}')
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            gradient = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            if not bool(torch.isfinite(gradient)):
                raise RuntimeError('Nonfinite gradient in '+self.arm+f' at {step}')
            diagnostics.append(dict(step=step, global_l2=float(gradient), revision_l2=float(model.revision.weight.grad.norm())
                                    if model.revision.weight.grad is not None else None, **parts))
            optimizer.step()
            losses.append(float(loss.detach()))
            self.current=step
            if self.arm=='progressive' and step%64==0 and step!=until:
                model.eval()
                with torch.no_grad():
                    since.advance(step,detailed_dev(model,cognitive))
                model.train()
        self.grounded_steps=grounded_steps
        curve=self.evaluate(until)
        self.active_seconds+=time.monotonic()-begin
        return curve

    def finalize(self,complete):
        write(self.folder/'learning_curves.json',self.curves)
        write(self.folder/'gradient_diagnostics.json',self.diagnostics)
        selected=self.selected
        result=dict(version=VERSION, arm=self.arm, seed=self.seed,device=str(self.model.device),
                    status='RESEARCH_MEASURED' if complete else 'INCOMPLETE',
                    promotion='RESEARCH_ONLY',architecture_parameters=394030,parent_checkpoint=self.parent,
                    actual_updates=self.current-512,steps=[c['step'] for c in self.curves],
                    active_seconds=self.active_seconds,
                    updates_per_active_second=(self.current-512)/max(self.active_seconds,.001),
                    selected=selected['checkpoint'] if selected else None,selected_step=self.selected_step,
                    selected_sha256=selected['checkpoint_sha256'] if selected else None,
                    development_convergence=convergence(selected['detail']) if selected else None,
                    exposure=dict(counts=self.since.counts,transitions=self.since.transitions))
        write(self.folder/'summary.json',result)
        return result


def research_continue(cognitive,folder,args,report):
    validate_seal(report)
    report.update(authorization='EXPLICIT_MATCHED_RESEARCH_CONTINUATION',promotion='RESEARCH_ONLY',
                  budget_per_arm=512,optimizer='Restored AdamW, Torch CPU/CUDA RNG and curriculum sampler',
                  milestones=list(MILESTONES),parameter_count=394030)
    start=time.monotonic()
    if args.device=='cuda':
        torch.cuda.reset_peak_memory_stats()
    arms={}
    paired=[]
    complete=False
    stagnant=0
    stop='budget'
    try:
        for name in ARMS:
            arms[name]=ResearchArm(name,cognitive,folder/name,args.device)
        if len({a.seed for a in arms.values()})!=1 or len({tuple(a.model.vocab) for a in arms.values()})!=1:
            raise ValueError('Research parents must use the same seed and vocabulary')
        for step in MILESTONES:
            current={}
            improved=False
            for name,arm in arms.items():
                previous=arm.selected_step
                if step==512:
                    arm.activate_rng()
                    curve=arm.evaluate(512)
                else:
                    curve=arm.advance(step,start+2400)
                current[name]=dict(metrics=metrics(curve),regressions=curve['development_regressions'],
                                   selected_step=arm.selected_step)
                improved|=arm.selected_step!=previous
            paired.append(dict(step=step,arms=current,improved=improved))
            if step==512:
                continue
            if any(row['regressions'] for row in current.values()):
                stop='substantial development regression'
                break
            stagnant=0 if improved else stagnant+1
            if stagnant>=2 and step<1024:
                stop='paired semantic stagnation'
                break
        complete=len(paired)>1
    finally:
        report['arms']={name:arm.finalize(complete) for name,arm in arms.items()}
        write(folder/'comparative_learning_curves.json',paired)
        report.update(last_matched_step=paired[-1]['step'] if paired else None,
                      paired_curves=paired,stop=stop,resources=memory_peak())
        if args.device=='cuda':
            report['resources'].update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                                       cuda_peak_reserved=torch.cuda.max_memory_reserved())
    report['status']='RESEARCH_MEASURED' if complete else 'INCOMPLETE'


def _truth_free_equivalence(model, row):
    vector = []
    for key in ('text', 'paraphrase', 'distractor'):
        sentence = row[key]
        rep = model.representation(words(sentence), '@fwd', model.context(sentence))
        vector.append(rep)
    pos = float(F.cosine_similarity(vector[0], vector[1], dim=0))
    neg = float(F.cosine_similarity(vector[0], vector[2], dim=0))
    return dict(positive=pos, negative=neg, separated=pos > neg)


def academy_baseline(cognitive, request):
    vectors = []
    for key in ('text', 'paraphrase', 'distractor'):
        _, hidden, pad = cognitive.engine.academy.encode([request[key]])
        vectors.append(hidden[0, ~pad[0]].mean(0))
    near, far = [float(F.cosine_similarity(vectors[0], v, dim=0)) for v in vectors[1:]]
    return dict(positive=near, negative=far, separated=near > far)


@torch.no_grad()
def exam(cognitive, folder, args, report):
    from examiner081 import aggregate, public_cases, score
    rows = edition(args.cohort, args.independent)
    report['cohort']=args.cohort
    validate_seal(report)
    public = public_cases(rows)
    forward_requests = [{k: row[k] for k in ('id', 'text', 'paraphrase', 'distractor', 'public')}
                        for row in public]
    reverse_requests = {row['id']: row['graph'] for row in public}
    del public
    if not args.checkpoint:
        raise ValueError('exam requires at least one checkpoint')
    report['checkpoints'] = {}
    report['memory_ablation'] = 'No eligible 079/080-C cue supplied for the 081 pilot lexicon'
    write(folder / 'forward_public.json', forward_requests)
    traces = []
    for checkpoint in args.checkpoint:
        model, state = load_model(cognitive, checkpoint)
        model_name = f"{state['arm']}-{state['step']}"
        if model_name in report['checkpoints']:
            raise ValueError('duplicate arm and step in exam')
        report['checkpoints'][model_name] = dict(path=str(checkpoint), **state)
        settings = FEEDBACK
        witnesses = [r['public'] for r in forward_requests if r['public']]
        initial = {}
        equivalence = {}
        for setting in settings:
            print(model_name, setting, flush=True)
            for request in forward_requests:
                given = [tuple(f) for f in request['public']]
                index = next((i for i, world in enumerate(witnesses) if world == given), None)
                wrong = witnesses[(index + 1) % len(witnesses)] if index is not None else ()
                alternate = [tuple(f) for f in wrong]
                if state['arm'] == 'reverse':
                    proposal = dict(status='UNRESOLVED', initial={'frames': []}, revised={'frames': []},
                                    native=execute(cognitive, (), given))
                else:
                    proposal = infer(model, cognitive, request['text'], public=given, recurrence=setting,
                                     alternate=alternate, initial_proposal=initial.get(request['id']))
                    initial[request['id']] = proposal['initial']
                if request['id'] not in equivalence:
                    detail=_truth_free_equivalence(model,request)
                    for attr in ('paraphrase','distractor'):
                        detail[attr]=model.forward_proposal(request[attr])['frames']
                    equivalence[request['id']]=detail
                traces.append(dict(id=request['id'], arm=model_name + '/' + setting, proposal=proposal,
                                   equivalence_detail=equivalence[request['id']]))
    # Forward predictions are written before native reference inputs enter the
    # reverse path. Correct forward bindings never enter forward inference.
    write(folder / 'forward_predictions.json', traces)
    for checkpoint in args.checkpoint:
        model, state = load_model(cognitive, checkpoint)
        model_name = f"{state['arm']}-{state['step']}"
        realized = {}
        cycled = {}

        def reverse_once(frames):
            key = tuple(tuple(frame) for frame in frames)
            if key not in realized:
                realized[key] = model.reverse(frames)
            return realized[key]

        for row in traces:
            if not row['arm'].startswith(model_name + '/'):
                continue
            native_input = [tuple(f) for f in reverse_requests[row['id']]]
            active = state['arm'] != 'forward'
            reverse = reverse_once(native_input) if active else {}
            cycle_text = reverse.get('text')
            if cycle_text and state['arm'] != 'reverse' and cycle_text not in cycled:
                cycled[cycle_text] = model.forward_proposal(cycle_text)
            row.update(native_input=native_input, reverse=reverse,
                       cycle1=reverse_once(row['proposal']['revised']['frames']) if active else {},
                       cycle2=cycled.get(cycle_text, {}),
                       answer=reverse_once(row['proposal']['native']['outputs']) if active else {},
                       equivalence=row['equivalence_detail']['separated'])
    write(folder / 'translation_and_cycle_traces.json', traces)
    reference = {row['id']: row for row in rows}
    truth = {key: execute(cognitive, row['graph'], row['public']) for key, row in reference.items()}
    graded = []
    for output in traces:
        ref = reference[output['id']]
        grades = score(ref, output, truth[output['id']])
        from examiner081 import same
        x=output['proposal']['revised']['frames']
        y=output['equivalence_detail']['paraphrase']
        z=output['equivalence_detail']['distractor']
        grades['structured_equivalence']=bool(x and y and z and ('@unknown',) not in map(tuple,x)
                                             and same(x,ref['graph']) and same(x,y) and not same(x,z))
        grades['complete_communication']=(grades['forward'] and grades['verified_result'] and grades['cycle3']
                                           if grades['cycle3'] is not None else None)
        arm = report['checkpoints'][output['arm'].split('/')[0]]['arm']
        if arm == 'forward':
            for key in ('reverse','reverse_grammatical_proxy','reverse_uninterpretable',
                        'known_unsupported_additions','cycle1','cycle2','cycle3'):
                grades[key] = None
        elif arm == 'reverse':
            for key in ('preliminary','forward','entity_copy','quantity_preserved','cycle1','cycle2','cycle3',
                        'verified_result','native_behavior','corrected','degraded','unsupported_commitment','equivalence'):
                grades[key] = None
        graded.append(dict(id=ref['id'], family=ref['family'], form=ref['form'], arm=output['arm'], grades=grades))
    for request in forward_requests:
        ref = reference[request['id']]
        try:
            baseline = academy_baseline(cognitive, request)
            graded.append(dict(id=ref['id'], family=ref['family'], form=ref['form'], arm='frozen-academy',
                               grades={'equivalence': baseline['separated']}))
        except ValueError:
            continue
    report['metrics'] = aggregate(graded)
    report['status'] = 'MEASURED'
    report['human_cases'] = sum(row['id'].startswith('human-') for row in rows)
    report['restoration'] = 'Weights loaded fresh from disk with SHA companion verification'
    write(folder / 'grades.json', graded)
    write(folder / 'native_references.json', truth)
    report['gates'] = gates(report['metrics'], report['human_cases'])
    from learning081r2 import TARGETS
    atomic=('entity','quantity','item','negation','identity','negative-identity')
    if args.cohort=='synthetic':
        atomic=ATOMIC
    report['intermediate_gates']={}
    report['feedback_comparison']={}
    for model_name in report['checkpoints']:
        relevant=[g for g in graded if g['arm'].startswith(model_name+'/')]
        single={g['id']:g['grades'] for g in relevant if g['arm'].endswith('/single')}
        for condition in FEEDBACK:
            paired=[g for g in relevant if g['arm'].endswith('/'+condition)]
            report['feedback_comparison'][model_name+'/'+condition]=dict(
                cases=len(paired),wins=sum(g['grades']['forward'] and not single[g['id']]['forward'] for g in paired),
                losses=sum(not g['grades']['forward'] and single[g['id']]['forward'] for g in paired),
                measured_nonzero_signal=sum(any(row['proposal'].get('feedback',[])) for row in traces
                                            if row['arm']==model_name+'/'+condition))
        chosen=[g for g in relevant if g['arm'].endswith('/verified')]
        def count(metric,only_atomic=False):
            def applies(g):
                if not only_atomic:
                    return True
                graph=reference[g['id']]['graph']
                if args.cohort=='human':
                    return len(graph)==1 and graph[0][0] in ('@stock','@identity','@edge')
                return g['family'] in atomic
            seq=[g['grades'][metric] for g in chosen if applies(g)
                 and g['grades'][metric] is not None]
            return dict(value=sum(seq),total=len(seq))
        counts={k:count(k) for k in ('entity_copy','quantity_preserved','equivalence','native_behavior','unsupported_commitment')}
        counts['structured_equivalence']=count('structured_equivalence')
        for k in ('forward','reverse'):
            counts['atomic_'+k]=count(k,True)
        report['intermediate_gates'][model_name]={
            k:dict(**counts[k],met=counts[k]['total']>0 and counts[k]['value']/counts[k]['total']>=goal)
            for k,goal in dict(TARGETS,structured_equivalence=.85).items() if k!='equivalence'}
        report['intermediate_gates'][model_name]['historical_global_cosine']=counts['equivalence']
        report['intermediate_gates'][model_name]['unsupported_commitment']=counts['unsupported_commitment']


def gates(metrics, human_cases):
    families_atomic = ('entity','quantity','item','negation','identity','negative-identity')
    families_relational = ('direction','negative-edge','multiple','multiple-3')
    results = {}
    for key in metrics:
        if not key.endswith('/verified/all'):
            continue
        arm = key.removesuffix('/all')
        def rate(metric, families=('all',)):
            records = [metrics.get(f'{arm}/{family}', {}).get(metric, {}) for family in families]
            n = sum(r.get('total', 0) for r in records)
            return sum(r.get('value', 0) for r in records) / n if n else None
        actual = dict(atomic_forward=rate('forward', families_atomic), atomic_reverse=rate('reverse', families_atomic),
                      relational=rate('forward', families_relational), entity_copy=rate('entity_copy'),
                      quantity_preserved=rate('quantity_preserved'), equivalence=rate('equivalence'),
                      cycle1=rate('cycle1'), cycle2=rate('cycle2'), native_behavior=rate('native_behavior'))
        results[arm] = dict(scores=actual, criteria={k: actual[k] is not None and actual[k] >= v for k,v in THRESHOLDS.items()},
                            unsupported_commitments=metrics[key].get('unsupported_commitment', {}).get('value'),
                            independent_human_cases=human_cases, expanded_exam='DEFERRED', promotion='PENDING')
    return results


def frozen_manifest(cognitive, baseline):
    dynamic = {str(Path(path)): value for path, value in cognitive.rt.paths.items()}
    return {**{str(ROOT / path): value for path, value in baseline.items()}, **dynamic}


def selected_research_checkpoints(path,device):
    source=path.resolve()
    if not source.is_relative_to(HERE/'runs') or source.name!='summary.json':
        raise ValueError('Use the summary.json from a completed paired research run')
    historical=read(source)
    if (historical['version'],historical['mode'],historical['status'],historical['promotion'],historical['device'])!=(
        VERSION,'research-continue','RESEARCH_MEASURED','RESEARCH_ONLY',device
    ) or historical.get('parent_integrity')!='UNCHANGED':
        raise ValueError('Paired run did not finish with verified historical integrity')
    matched=historical['last_matched_step']
    if matched not in MILESTONES[1:]:
        raise ValueError('The pair has no comparable research checkpoint after step 512')
    checkpoints=[]
    for arm in ARMS:
        candidate=historical['arms'][arm]
        child=source.parent/arm
        checkpoint=Path(candidate['selected']).resolve()
        if (candidate['actual_updates']!=matched-512 or checkpoint.parent!=child or
            candidate['selected_step'] not in MILESTONES or candidate['selected_step']>matched or
            candidate['status']!='RESEARCH_MEASURED' or candidate['promotion']!='RESEARCH_ONLY' or
            candidate['selected_sha256']!=file_hash(checkpoint)):
            raise ValueError(f'Invalid development selection for {arm}')
        checkpoints.append(checkpoint)
    return historical,checkpoints


def final_evaluation(cognitive,folder,args,report):
    from native_stages081 import retention
    research,checkpoints=selected_research_checkpoints(args.research_report,args.device)
    validate_seal(report)
    report.update(research_report=str(args.research_report.resolve()),
                  last_matched_step=research['last_matched_step'],
                  selected_checkpoints=[str(path) for path in checkpoints],cohorts={})
    for cohort in ('historical','synthetic'):
        destination=folder/cohort
        destination.mkdir(exist_ok=False)
        measured=dict(version=VERSION,promotion='RESEARCH_ONLY')
        exam(cognitive,destination,SimpleNamespace(cohort=cohort,independent=None,checkpoint=checkpoints),measured)
        write(destination/'summary.json',measured)
        report['cohorts'][cohort]=dict(cases=len(edition(cohort)),feedback=measured['feedback_comparison'],
                                       gates=measured['intermediate_gates'])
    destination=folder/'native-retention'
    destination.mkdir(exist_ok=False)
    native=dict(version=VERSION,promotion='RESEARCH_ONLY')
    retention(cognitive,destination,args,native)
    write(destination/'summary.json',native)
    report['retention']=native
    report['status']='RESEARCH_EVALUATED'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device',choices=('cuda',),default='cuda',
                        help='Both pinned parents use the CUDA RNG stream')
    parser.add_argument('--mode',choices=('research-continue','final'),required=True)
    parser.add_argument('--research-report',type=Path)
    args=parser.parse_args()
    if (args.mode=='final')!=(args.research_report is not None):
        parser.error('--research-report is required in final mode only')
    folder = HERE / 'runs' / f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(version=VERSION, mode=args.mode,
                  command=[sys.executable, *sys.argv],
                  device=args.device, status='BLOCKED',promotion='RESEARCH_ONLY')
    before = {}
    start = time.monotonic()
    try:
        # Integrity is checked before any stage creates candidate state.
        manifest = MANIFEST['artifacts']
        for path, digest in manifest.items():
            if file_hash(ROOT / path) != digest:
                raise ValueError(f'Protected dependency mismatch: {path}')
        before = {str(ROOT/path):digest for path,digest in manifest.items()}
        cognitive=Cognitive(args.device)
        before=frozen_manifest(cognitive,manifest)
        if args.mode=='research-continue':
            research_continue(cognitive,folder,args,report)
        else:
            final_evaluation(cognitive,folder,args,report)
        if cognitive is not None:
            engine = cognitive.engine
            model_changes = {name: engine.hash_model(model) != cognitive.rt.before[name]
                             for name, model in cognitive.rt.allmodels.items()}
            additional_changed = engine.extra_before != [engine.hash_model(m) for m in (engine.academy.model, engine.verifier)]
            report['parent_weights'] = dict(changed=model_changes, academy_or_epistemic_changed=additional_changed)
            if any(model_changes.values()) or additional_changed:
                report['status'] = 'BLOCKED'
    except Exception as exc:
        report.update(status='BLOCKED', error=str(exc), traceback=traceback.format_exc())
        print(report['traceback'], file=sys.stderr)
    finally:
        if before:
            changed = [path for path, digest in before.items()
                       if not Path(path).is_file() or file_hash(Path(path)) != digest]
            write(folder / 'integrity.json', dict(before=before, changed=changed))
            report['parent_integrity'] = 'FAIL' if changed else 'UNCHANGED'
            if changed:
                report['status'] = 'BLOCKED'
        report['elapsed_seconds'] = time.monotonic() - start
        write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for file in sorted(HERE.iterdir()):
                if file.is_file() and file.suffix in ('.md', '.json', '.py'):
                    archive.write(file, f'source/{file.name}')
            for file in sorted(folder.rglob('*')):
                if file.is_file() and file.name!='report.zip':
                    archive.write(file,'run/'+file.relative_to(folder).as_posix())
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


if __name__ == '__main__':
    sys.exit(main())
