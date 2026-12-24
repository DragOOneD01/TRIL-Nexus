"""Bounded optimizer, held-out development and resumable 081 checkpoints."""

import hashlib
import json
import random

import torch

from learner091r2 import Learner, initialize, loss, transferable
from lessons091r2 import lesson


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_model(path, core):
    if path.with_suffix('.sha256').read_text(encoding='ascii').strip() != digest(path):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != 'NEXUS-091R2':
        raise ValueError('Expected a NEXUS-091R2 checkpoint')
    model = Learner(record['vocabulary'], core.engine.academy).to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    return model, record


def save(folder, model, optimizer, dataset_sha, step):
    path = folder / f'learner-step-{step:04}.pt'
    with path.open('xb') as stream:
        torch.save(dict(version='NEXUS-091R2', step=step, vocabulary=model.vocab, dataset=dataset_sha,
                        weights=model.state_dict(), optimizer=optimizer.state_dict(),
                        torch_rng=torch.get_rng_state(),
                        cuda_rng=torch.cuda.get_rng_state(model.device) if model.device.type == 'cuda' else None),
                   stream)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as stream:
        stream.write(digest(path) + '\n')
    return path


@torch.no_grad()
def measure(model, core, base, partition, count):
    model.eval()
    rows = []
    for i in range(count):
        row = lesson(partition, i)
        expected = row['operations']
        proposed = model.propose(row['seed'])
        trial = core.try_native(proposed, row['background'], True)
        native_trace = core.explore([trial]) if trial.get('plan') else None
        native = trial.get('native', {})
        reply = model.realize(expected)
        reverse, _ = core.interpret(reply, base, row['background'], statement=True) if reply else ({}, [])
        rows.append(dict(id=row['id'], family=row['family'], source=row['seed'], operations=proposed,
                         expected=expected, semantic_exact=proposed == expected, native=native,
                         native_trace=native_trace, joint=proposed == expected and native.get('status') == 'EXECUTED',
                         reverse=reply, reverse_exact=reverse.get('operations') == expected
                         and reverse.get('status') == 'EXECUTED'))
    return dict(total=count, forward=sum(r['semantic_exact'] for r in rows),
                joint=sum(r['joint'] for r in rows), reverse=sum(r['reverse_exact'] for r in rows), rows=rows)


def fit(folder, corpus, seal, source, source_sha, core, base, updates, resume, emit):
    if digest(corpus) != seal:
        raise ValueError('The verified dataset differs from its seal')
    rows = json.loads(corpus.read_bytes())
    if not rows or any(not transferable(row) or row.get('certificate', {}).get('status') != 'EXECUTED'
                       for row in rows):
        raise ValueError('Dataset contains unsupported or uncertified examples')
    torch.manual_seed(91129)
    torch.use_deterministic_algorithms(True)
    if resume:
        model, state = read_model(resume, core)
        if state['dataset'] != seal or state['step'] >= updates:
            raise ValueError('Resume requires the same dataset and a larger cumulative update budget')
        start = state['step']
    else:
        model = initialize(rows, source, source_sha, core.engine.academy, core.rt.d)
        start, state = 0, None
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    if state:
        optimizer.load_state_dict(state['optimizer'])
        torch.set_rng_state(state['torch_rng'])
        if model.device.type == 'cuda':
            if state['cuda_rng'] is None:
                raise ValueError('Deterministic CUDA resume requires a CUDA checkpoint')
            torch.cuda.set_rng_state(state['cuda_rng'], model.device)
        elif state['cuda_rng'] is not None:
            raise ValueError('Deterministic resume requires the original device type')
    if model.device.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(model.device)
    baseline = measure(model, core, base, 'dev', 32)
    selected = save(folder, model, optimizer, seal, start)
    best = (baseline['forward'] + baseline['reverse'], baseline['joint'])
    emit('DEVELOPMENT', step=start, **{k: baseline[k] for k in ('forward', 'reverse', 'joint', 'total')})
    cache = {}
    observations = []
    for step in range(start+1, updates+1):
        generator = random.Random(1991+step)
        model.train()
        optimizer.zero_grad(set_to_none=True)
        accumulated = 0.
        for _ in range(2):
            row = rows[generator.randrange(len(rows))]
            if row['id'] not in cache:
                cache[row['id']] = model.context(row['text']).detach().cpu()
            error = loss(model, row, cache[row['id']].to(model.device)) / 2
            if not torch.isfinite(error):
                raise RuntimeError(f'Nonfinite loss at update {step}')
            error.backward()
            accumulated += float(error.detach())
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        optimizer.step()
        emit('TRAIN', step=step, total=updates, loss=round(accumulated, 6))
        if step % 64 == 0 or step == updates:
            readout = measure(model, core, base, 'dev', 32)
            path = save(folder, model, optimizer, seal, step)
            score = (readout['forward']+readout['reverse'], readout['joint'])
            if score > best:
                selected, best = path, score
            emit('DEVELOPMENT', step=step, **{k: readout[k] for k in ('forward', 'reverse', 'joint', 'total')})
            observations.append(dict(step=step, **readout))
    return dict(status='FIT_MEASURED' if selected.name != f'learner-step-{start:04}.pt' else 'NO_HELD_OUT_GAIN',
                selected=selected.name, selected_sha256=digest(selected), baseline=baseline, curves=observations,
                dataset=seal, peak_cuda_bytes=(torch.cuda.max_memory_allocated(model.device)
                    if model.device.type == 'cuda' else None), learning_updates=updates-start)
