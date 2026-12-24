"""Owner-run NEXUS-081R1 stages. No stage is launched by importing this module."""
import argparse
from collections import Counter
import ctypes
import io
import json
import random
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import torch
from torch.nn import functional as F

from bridge081 import Cognitive, ROOT, effect, execute, file_hash, stream, witness_signal, words, write
from curriculum081 import examples, render
from translator081 import Translator, infer, vocabulary

HERE = Path(__file__).resolve().parent
VERSION = 'NEXUS-081R1'
ARMS = ('bidirectional', 'forward', 'reverse', 'no-contrast', 'no-ground', 'no-reconstruction')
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
    if record['version'] != VERSION:
        raise ValueError('Checkpoint belongs to another experimental protocol')
    model = Translator(record['vocabulary'], cognitive.engine.academy).to(cognitive.rt.d)
    model.load_state_dict(record['model'])
    return model.eval(), dict(sha256=digest, arm=record['arm'], step=record['step'])


def save_model(model, arm, step, folder):
    path = folder / f'{arm}-step-{step:04d}.pt'
    with path.open('xb') as file:
        torch.save(dict(version=VERSION, arm=arm, step=step, vocabulary=model.vocab,
                        model={k: v.detach().cpu() for k, v in model.state_dict().items()}), file)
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


def train(cognitive, folder, args, report):
    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    rows, dev = examples('train', 384), examples('dev', 24)
    model = Translator(vocabulary(rows), cognitive.engine.academy).to(cognitive.rt.d)
    optimizer = torch.optim.AdamW(model.parameters(), lr=5e-4)
    if torch.cuda.is_available() and args.device == 'cuda':
        torch.cuda.reset_peak_memory_stats()
    contexts = {}
    diagnostics, curves, losses = [], [], []
    began = time.monotonic()
    report.update(curves=curves, gradients=diagnostics, parameters=sum(p.numel() for p in model.parameters()),
                  stop='budget', selected=None)
    no_gain = 0
    best = (-1, float('-inf'))
    grounded_steps = 0
    for step in range(1, args.updates + 1):
        row = rng.choice(rows)
        src, tgt = words(row['text']), stream(row['graph'])
        par = words(row['paraphrase'])
        negative = words(row['distractor'])
        if row['id'] not in contexts:
            contexts[row['id']] = [model.context(row[k]).cpu() for k in ('text', 'paraphrase', 'distractor')]
        ctx, par_ctx, neg_ctx = [v.to(model.device) for v in contexts[row['id']]]
        zero = model.context(None)
        losses_for_step = []
        if args.arm != 'reverse':
            losses_for_step.append(model.loss(src, tgt, '@fwd', ctx))
        if args.arm != 'forward':
            losses_for_step.append(model.loss(tgt, src if step % 2 else par, '@rev', zero))
        aligned = args.arm not in ('forward', 'reverse')
        if aligned and args.arm != 'no-contrast':
            u = model.representation(src, '@fwd', ctx)
            v = model.representation(par, '@fwd', par_ctx)
            w = model.representation(negative, '@fwd', neg_ctx)
            typed = model.representation(tgt, '@rev', zero)
            near = F.cosine_similarity(u, v, dim=0)
            far = F.cosine_similarity(u, w, dim=0)
            hinge = (.25 + far - near).clamp_min(0)
            losses_for_step.append(.25 * (hinge + 1 - F.cosine_similarity(u, typed, dim=0)))
        if aligned and args.arm != 'no-reconstruction' and step % 2 == 0:
            losses_for_step.append(.2 * model.loss(src, par, '@reconstruct', ctx))
        if aligned and args.arm != 'no-ground' and step % 8 == 0:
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
                                if model.revision.weight.grad is not None else None))
        optimizer.step()
        losses.append(float(loss.detach()))
        elapsed = time.monotonic() - began
        if step == 1 or step % 64 == 0 or step == args.updates or elapsed >= 1200:
            model.eval()
            with torch.no_grad():
                dev_score = calibration(model, cognitive, dev, args.arm)
            path = save_model(model, args.arm, step, folder)
            dev_score.update(step=step, seconds=elapsed, train_loss=sum(losses[-64:]) / len(losses[-64:]),
                             actual_updates_per_second=step / max(elapsed, .001), grounded_steps=grounded_steps)
            curves.append(dev_score)
            metric = (dev_score['forward'] + dev_score['reverse'], -dev_score['loss'])
            if metric[0] > best[0]:
                no_gain = 0
            elif step >= 64:
                no_gain += 1
            if metric > best:
                best = metric
                report['selected'] = str(path)
            print(f"{args.arm} {step}/{args.updates} dev {dev_score['forward']}/{dev_score['reverse']} of {len(dev)}", flush=True)
            model.train()
            if elapsed >= 1200 or no_gain >= 3:
                report['stop'] = 'wall-clock bound' if elapsed >= 1200 else 'semantic dev plateau'
                break
    report.update(resources=memory_peak(), actual_updates=len(losses), grounded_steps=grounded_steps)
    if args.device == 'cuda':
        report['resources'].update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                                   cuda_peak_reserved=torch.cuda.max_memory_reserved())
    write(folder / 'learning_curves.json', curves)
    write(folder / 'gradient_diagnostics.json', diagnostics)
    report['status'] = 'CANDIDATE_PRODUCED' if report['selected'] else 'FAIL'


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
    from examiner081 import aggregate, edition, public_cases, score
    rows = edition(args.independent)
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
        settings = FEEDBACK if state['arm'] == 'bidirectional' else ('single',)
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
                    equivalence[request['id']] = _truth_free_equivalence(model, request)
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
    parser.add_argument('--mode', choices=('cartography', 'train', 'exam', 'r3-final', 'retention'), required=True)
    parser.add_argument('--arm', choices=ARMS, default='bidirectional')
    parser.add_argument('--updates', type=int, default=128)
    parser.add_argument('--seed', type=int, default=81091)
    parser.add_argument('--checkpoint', type=Path, action='append')
    parser.add_argument('--independent', type=Path)
    args = parser.parse_args()
    if not 1 <= args.updates <= 512:
        parser.error('--updates accepts 1–512')
    folder = HERE / 'runs' / f'{args.mode}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(version=VERSION, mode=args.mode, arm=args.arm if args.mode == 'train' else None,
                  command=[sys.executable, *sys.argv],
                  device=args.device, status='BLOCKED', promotion='PENDING')
    before = {}
    start = time.monotonic()
    try:
        # Integrity is checked before any stage creates candidate state.
        manifest = json.loads((HERE / 'parent_manifest.json').read_text(encoding='utf-8'))['artifacts']
        for path, digest in manifest.items():
            if file_hash(ROOT / path) != digest:
                raise ValueError(f'Protected dependency mismatch: {path}')
        cognitive = Cognitive(args.device)
        before = frozen_manifest(cognitive, manifest)
        report['parent_integrity'] = 'CHECKED_BEFORE'
        if args.mode == 'train':
            train(cognitive, folder, args, report)
        elif args.mode == 'exam':
            exam(cognitive, folder, args, report)
        else:
            from native_stages081 import cartography, reassess, retention
            handlers = {'cartography': cartography, 'r3-final': reassess, 'retention': retention}
            handlers[args.mode](cognitive, folder, args, report)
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
