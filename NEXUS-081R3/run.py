"""Owner-run NEXUS-081R3 matched curriculum experiments."""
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
from zipfile import ZIP_DEFLATED, ZipFile

import torch
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path[1:1]=[str(HERE.parent/'NEXUS-081R2'),str(HERE.parent/'NEXUS-081R1')]
from bridge081 import Cognitive, ROOT, effect, execute, file_hash, stream, witness_signal, words, write
from curriculum081 import examples, render
from translator081 import Translator, infer
from curriculum081r2 import ATOMIC, dev_rows
from curriculum081r3 import Exposure, corpus
from exam081r3 import edition
from analysis081r3 import decoding_audit, geometry_report, optional_audit, structured
from diagnostics081r2 import read
from learning081r2 import component_gradients, convergence, detailed_dev

VERSION = 'NEXUS-081R3'
MANIFEST=read(HERE/'parent_manifest.json')
PARENT=ROOT/MANIFEST['checkpoint']
ARMS = ('control','decorrelated','progressive','continued')
MILESTONES = (128,192,256,384,512,640,768,896,1024)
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
    if record['version'] not in (VERSION,'NEXUS-081R1','NEXUS-081R2'):
        raise ValueError('Checkpoint belongs to another experimental protocol')
    if record['version'] == 'NEXUS-081R1' and (
        checkpoint.resolve() != PARENT.resolve() or digest != MANIFEST['artifacts'][MANIFEST['checkpoint']]
    ):
        raise ValueError('This protocol can restore only the pinned R1 step-128 checkpoint')
    if record['version']=='NEXUS-081R2':
        known={(ROOT/rel).resolve():MANIFEST['artifacts'][rel] for rel in MANIFEST['references'].values()}
        if known.get(checkpoint.resolve())!=digest:
            raise ValueError('Unpinned R2 reference checkpoint')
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


def selected_curve(report):
    step=int(Path(report['selected']).stem.rsplit('-',1)[1])
    return next(c for c in report['curves'] if c['step']==step)


def compare_studies(paths,folder,report):
    studies={}
    for path in paths or ():
        data=read(path)
        name=data.get('arm')
        if (name not in ARMS[:3] or name in studies or data.get('version')!=VERSION or
            data.get('status')!='CANDIDATE_PRODUCED' or data.get('actual_updates')!=384 or
            data.get('parent_checkpoint',{}).get('sha256')!=MANIFEST['artifacts'][MANIFEST['checkpoint']]):
            raise ValueError(f'Provide one completed primary summary per comparison arm: {path}')
        studies[name]=(path,data)
    if 'control' not in studies or len(studies)<2:
        raise ValueError('Compare the matched control with at least one curriculum arm')
    control=studies['control'][1]
    exposure=lambda data:{key:value for key,value in data['exposure']['counts'].items() if key.startswith('row/')}
    comparisons={}
    for name,(path,data) in studies.items():
        if (data['seed'],data['device'],data['parameters'])!=(control['seed'],control['device'],control['parameters']):
            raise ValueError('Use the same seed, device and parameter count in each matched comparison')
        checkpoints={}
        for current in data['curves']:
            step=current['step']
            if step not in MILESTONES:
                continue
            reference=next(c for c in control['curves'] if c['step']==step)
            checkpoints[step]=dict(
                forward_delta=current['forward']-reference['forward'],
                reverse_delta=current['reverse']-reference['reverse'],
                native_delta=current['detail']['metrics']['all'].get('native_behavior',[0])[0]-
                             reference['detail']['metrics']['all'].get('native_behavior',[0])[0],
                anchored_delta=current['structure']['anchored']-reference['structure']['anchored'])
        comparisons[name]=dict(source=str(path.resolve()),selected=data['selected'],
                               identical_semantic_exposure=exposure(data)==exposure(control),
                               checkpoints=checkpoints)
    write(folder/'learning_comparison.json',comparisons)
    report.update(status='MEASURED_SAVED_RUNS',comparisons=comparisons)


def continuation_parent(args):
    if not args.checkpoint or len(args.checkpoint)!=1 or args.control_report is None:
        raise ValueError('Continuation requires one selected checkpoint and the matched control summary')
    checkpoint=args.checkpoint[0].resolve()
    summary=read(checkpoint.parent/'summary.json')
    control=read(args.control_report)
    if not all(q.get('version')==VERSION and q.get('status')=='CANDIDATE_PRODUCED'
               and q.get('actual_updates')==384 and q.get('device')==args.device
               and q.get('seed')==args.seed for q in (summary,control)):
        raise ValueError('Continuation requires matched and completed primary runs')
    if control['arm']!='control' or summary['arm'] not in ('decorrelated','progressive') or (
        Path(summary['selected']).resolve()!=checkpoint
    ):
        raise ValueError('Use the dev-selected B/C checkpoint and a matched A report')
    candidate,baseline=selected_curve(summary),selected_curve(control)
    if candidate['forward']<baseline['forward']+2 or candidate['reverse']<baseline['reverse'] or (
        candidate['detail']['metrics']['all'].get('native_behavior',[0])[0]<
        baseline['detail']['metrics']['all'].get('native_behavior',[0])[0]
    ):
        raise ValueError('Development improvement is insufficient for bounded continuation')
    return checkpoint,summary['arm']


def dev_diagnostics(model,cognitive,dev):
    result=calibration(model,cognitive,dev,'bidirectional')
    result['detail']=detailed_dev(model,cognitive)
    rows=dev_rows()
    result['decoding']=decoding_audit(model,rows)
    result['structure']=structured(model,cognitive,rows,
        {r['id']:r['free']['frames'] for r in result['decoding']['rows']})
    return result


def validate_seal(args,report):
    manifest=read(HERE/'independent_exam_manifest.json')
    digest=file_hash(HERE/'sealed_synthetic.json')
    if digest!=manifest['synthetic_sha256']:
        raise ValueError('Synthetic exam seal does not match')
    report['synthetic_seal_sha256']=digest
    if args.human_seal:
        seal=args.human_seal.resolve()
        if not seal.is_relative_to(HERE/'runs') or seal.name!='human_seal.json':
            raise ValueError('Use a seal-human artifact from this release')
        human=read(seal)
        provenance=read(seal.parent/'summary.json')
        if provenance.get('status')!='SEALED_HUMAN' or human.get('sha256')!=provenance.get('sha256'):
            raise ValueError('Invalid human examination seal')
        report['human_seal_sha256']=human['sha256']


def train(cognitive, folder, args, report):
    validate_seal(args,report)
    extending=args.arm=='continued'
    if args.checkpoint and not extending:
        raise ValueError('Primary arms always restore the immutable step-128 checkpoint')
    path,policy=continuation_parent(args) if extending else (PARENT,args.arm)
    torch.manual_seed(args.seed)
    model,parent=load_model(cognitive,path)
    if sum(p.numel() for p in model.parameters())!=394030:
        raise ValueError('Translator parameter count differs from the frozen baseline')
    origin=parent['step']
    until=args.until or (1024 if extending else 512)
    if (extending and not origin<until<=1024) or (not extending and until!=512):
        raise ValueError('Primary arms require step 512; continuation must advance up to step 1024')
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4)
    state=torch.load(path,map_location='cpu',weights_only=True) if extending else None
    if state is not None:
        original=read(path.parent/'summary.json')
        if original.get('human_seal_sha256')!=report.get('human_seal_sha256'):
            raise ValueError('Continuation must keep the original candidate human seal')
        optimizer.load_state_dict(state['optimizer'])
        torch.set_rng_state(state['torch_rng'])
        if model.device.type=='cuda':
            torch.cuda.set_rng_state(state['cuda_rng'],model.device)
        report['control_report']=str(args.control_report.resolve())
    since=Exposure(corpus(policy,set(model.vocab),args.seed),args.seed,policy=='progressive',
                   None if state is None else state['sampler'])
    dev=examples('dev',24)
    if torch.cuda.is_available() and args.device == 'cuda':
        torch.cuda.reset_peak_memory_stats()
    contexts = {}
    diagnostics, curves, losses = [], [], []
    began = time.monotonic()
    report.update(curves=curves, gradients=diagnostics, parameters=sum(p.numel() for p in model.parameters()),
                  stop='budget',selected=None,parent_checkpoint=parent,requested_cumulative_step=until,
                  policy=policy,seed=args.seed,
                  optimizer=('Restored AdamW and RNG state' if extending else 'New AdamW, lr 5e-4; R1 has no optimizer or RNG state'))
    no_gain = 0
    grounded_steps = 0
    with torch.no_grad():
        restored=dev_diagnostics(model,cognitive,dev)
    historical_train=json.loads((PARENT.parent/'summary.json').read_bytes())
    old_dev=next(c for c in historical_train['curves'] if c['step']==128)
    if not extending:
        report['restore_comparison']={key:dict(observed=restored[key],historical=old_dev[key])
                                      for key in ('forward','reverse','total','loss')}
    restored.update(step=origin,train_loss=None,grounded_steps=0,sampler_stage=since.stage)
    curves.append(restored)
    baseline_path=save_model(model,optimizer,args.arm,origin,folder,since,args.seed)
    report['selected']=str(baseline_path)
    best=(restored['forward']+restored['reverse'],-restored['loss'])
    plateau_loss=None
    print(f"Restored {origin} dev {restored['forward']}/{restored['reverse']} of 24",flush=True)
    model.train()
    for step in range(origin+1,until+1):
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
        parts=component_gradients(model,alignment,supervised) if step==129 or step in MILESTONES else {}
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
            report['stop'] = 'nonfinite loss'
            break
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        gradient = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        if not bool(torch.isfinite(gradient)):
            report['stop'] = 'nonfinite gradient'
            break
        diagnostics.append(dict(step=step, global_l2=float(gradient), revision_l2=float(model.revision.weight.grad.norm())
                                if model.revision.weight.grad is not None else None, **parts))
        optimizer.step()
        losses.append(float(loss.detach()))
        elapsed = time.monotonic() - began
        if step in MILESTONES or step==until or elapsed>=1200 or (policy=='progressive' and step%64==0):
            model.eval()
            with torch.no_grad():
                dev_score=dev_diagnostics(model,cognitive,dev)
            since.advance(step,dev_score['detail'])
            path=save_model(model,optimizer,args.arm,step,folder,since,args.seed)
            dev_score.update(step=step, seconds=elapsed, train_loss=sum(losses[-64:]) / len(losses[-64:]),
                             actual_updates_per_second=(step-origin)/max(elapsed,.001),grounded_steps=grounded_steps,
                             sampler_stage=since.stage)
            curves.append(dev_score)
            metric = (dev_score['forward'] + dev_score['reverse'], -dev_score['loss'])
            if metric[0] > best[0]:
                no_gain = 0
            elif extending or (plateau_loss is not None and dev_score['train_loss']<plateau_loss):
                no_gain += 1
            else:
                no_gain=0
            plateau_loss=dev_score['train_loss']
            if metric > best and (step in MILESTONES or step==until):
                best = metric
                report['selected'] = str(path)
            print(f"{args.arm} {step}/{until} dev {dev_score['forward']}/{dev_score['reverse']} of {len(dev)}",flush=True)
            model.train()
            if elapsed>=1200 or (extending and no_gain>=2 and step<until):
                report['stop'] = 'wall-clock bound' if elapsed >= 1200 else 'semantic dev plateau'
                break
    report.update(resources=memory_peak(),actual_updates=len(losses),grounded_steps=grounded_steps,
                  exposure=dict(counts=since.counts,transitions=since.transitions))
    if args.device == 'cuda':
        report['resources'].update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                                   cuda_peak_reserved=torch.cuda.max_memory_reserved())
    write(folder / 'learning_curves.json', curves)
    write(folder / 'gradient_diagnostics.json', diagnostics)
    selected_step=int(Path(report['selected']).stem.rsplit('-',1)[1])
    selected_dev=next(c['detail'] for c in curves if c['step']==selected_step)
    report['development_convergence']=convergence(selected_dev)
    eligible=report['stop'] in ('budget','semantic dev plateau') and bool(losses)
    structure=next(c['structure'] for c in curves if c['step']==selected_step)
    report['structured_development']={k:v for k,v in structure.items() if k!='rows'}
    report['development_convergence']['structured_discrimination']=(
        structure['anchored_total']>0 and structure['anchored']/structure['anchored_total']>=.85)
    report['status']='CANDIDATE_PRODUCED' if eligible else 'INCOMPLETE'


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
    validate_seal(args,report)
    if args.cohort!='historical':
        for checkpoint in args.checkpoint:
            path=checkpoint.resolve()
            if not path.is_relative_to(HERE/'runs') or not (path.parent/'summary.json').is_file():
                raise ValueError('A final cohort requires a local R2 checkpoint chosen on development data')
            selection=json.loads((path.parent/'summary.json').read_bytes())
            if selection.get('status')!='CANDIDATE_PRODUCED' or Path(selection['selected']).resolve()!=path:
                raise ValueError('Final cohort accepts only the development-selected checkpoint')
            if args.cohort=='human' and selection.get('human_seal_sha256')!=file_hash(args.independent):
                raise ValueError('Human JSONL needed to be sealed before candidate training')
    if args.independent is not None:
        report['independent_sha256']=file_hash(args.independent)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--mode',choices=('audit','geometry','train','compare','exam','seal-human','retention'),required=True)
    parser.add_argument('--arm', choices=ARMS, default='control')
    parser.add_argument('--until',type=int,choices=MILESTONES[1:])
    parser.add_argument('--seed',type=int,default=81091)
    parser.add_argument('--human-seal',type=Path)
    parser.add_argument('--study-report',type=Path,action='append')
    parser.add_argument('--control-report',type=Path)
    parser.add_argument('--checkpoint', type=Path, action='append')
    parser.add_argument('--cohort',choices=('historical','synthetic','human'),default='historical')
    parser.add_argument('--independent', type=Path)
    args = parser.parse_args()
    if args.mode=='seal-human' and args.independent is None:
        parser.error('--independent JSONL is required for seal-human')
    if args.mode=='exam' and not args.checkpoint:
        parser.error('--checkpoint is required in exam mode')
    if args.mode=='exam' and (args.cohort=='human')!=(args.independent is not None):
        parser.error('--independent is required only for the human cohort')
    folder = HERE / 'runs' / f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(version=VERSION, mode=args.mode, arm=args.arm if args.mode == 'train' else None,
                  command=[sys.executable, *sys.argv],
                  device=args.device, status='BLOCKED', promotion='PENDING')
    before = {}
    start = time.monotonic()
    try:
        # Integrity is checked before any stage creates candidate state.
        manifest = MANIFEST['artifacts']
        for path, digest in manifest.items():
            if file_hash(ROOT / path) != digest:
                raise ValueError(f'Protected dependency mismatch: {path}')
        before = {str(ROOT/path):digest for path,digest in manifest.items()}
        cognitive=None if args.mode in ('audit','seal-human','compare') else Cognitive(args.device)
        if cognitive is not None:
            before = frozen_manifest(cognitive, manifest)
        if args.mode=='audit':
            state=torch.load(PARENT,map_location='cpu',weights_only=True)
            evidence=optional_audit(set(state['vocabulary']),args.seed)
            write(folder/'curriculum_correlations.json',evidence)
            report.update(status='MEASURED_CURRICULUM',seed=args.seed,
                          construction={k:v['family_construction'] for k,v in evidence.items()})
        elif args.mode=='seal-human':
            rows=edition('human',args.independent)
            report.update(status='SEALED_HUMAN',cases=len(rows),sha256=file_hash(args.independent))
            write(folder/'human_seal.json',dict(sha256=report['sha256'],cases=len(rows)))
        elif args.mode=='compare':
            compare_studies(args.study_report,folder,report)
        elif args.mode=='geometry':
            states=args.checkpoint or [PARENT,*[ROOT/path for path in MANIFEST['references'].values()]]
            results={}
            for path in states:
                model,identity=load_model(cognitive,path)
                key=identity['arm']+'-'+str(identity['step'])
                if key in results:
                    raise ValueError('Duplicate arm and step in geometry inputs')
                geometry=geometry_report(model,cognitive)
                write(folder/f'geometry-{key}.json',geometry)
                results[key]=dict(weights=identity,pooling=geometry['pooling_spectrum'],by_axis=geometry['by_axis'],
                                  forced_prefix=geometry['forced_prefix_pointers'],
                                  autoregression=geometry['autoregression']['totals'],
                                  structured={k:v for k,v in geometry['structured'].items() if k!='rows'})
            report.update(status='MEASURED',comparisons=results)
        elif args.mode == 'train':
            train(cognitive, folder, args, report)
        elif args.mode == 'exam':
            exam(cognitive, folder, args, report)
        else:
            from native_stages081 import retention
            retention(cognitive, folder, args, report)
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
            for file in sorted(folder.iterdir()):
                if file.is_file() and file.name != 'report.zip':
                    archive.write(file, f'run/{file.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


if __name__ == '__main__':
    sys.exit(main())
