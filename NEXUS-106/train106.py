"""NEXUS-106 training: utterance-level policy optimization with verifiable rewards."""

from collections import Counter
import math
import os
import random
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, tokens
from language094r1 import supervised_batch
from learner091r2 import stream as old_stream
from models095 import sequence_nll_net
from study091r4 import rng, set_rng
from train094 import semantic_metrics as base_semantic_metrics
from train094r1 import balanced_row
from worker106 import (BASE_100R1_SHA, PRIOR_105_SHA, Hybrid106, Reverse106,
                       load_base_100r1, make_worker)
from policy106 import TEMPERATURE, sample_sequence, sequence_logprob, verifiable_reward


VERSION = 'NEXUS-106'
STEPS = (128, 256, 512, 1024, 2048, 4096)
STUDY_BATCH = 4
REPLAY_BATCH = 2
LR = 2e-4
WARMUP = 32
POLICY_WEIGHT = 0.30
SUPERVISED_WEIGHT = 0.55
REPLAY_WEIGHT = 0.15


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-106 checkpoint ancestry')
    base = record['base']
    if base.get('sha256') != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint differs')
    base_path = Path(base['path'])
    if sha(base_path) != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint file differs')
    from train100r1 import restore as restore_base
    base_parser, _ = restore_base(base_path, core, BASE_100R1_SHA)
    base_parser.eval()
    base_parser.requires_grad_(False)
    reverse_model = Reverse106(record['vocabulary'], core.engine.academy).to(core.rt.d)
    reverse_model.load_state_dict(record['reverse_weights'], strict=True)
    reverse_model.eval()
    wrapper = Hybrid106(base_parser, reverse_model, base)
    wrapper.calibration = record.get('calibration')
    wrapper.calibration_width = record.get('calibration_width', wrapper.top_k)
    return wrapper, record


def _reverse_replay_loss(model, examples):
    losses = [sequence_nll_net(model, item['source'], item['target'], '@rev',
                               item['context'], model.net) for item in examples]
    return torch.stack(losses).mean()


def _reverse_nll_mean(wrapper, rows):
    values = []
    for row in rows:
        value = wrapper.reverse_nll(row['frames'], row['text'], speaker='tril')
        if isinstance(value, (int, float)) and math.isfinite(float(value)):
            values.append(float(value))
    return (sum(values) / len(values)) if values else None


def _evaluate(wrapper, dev, reverse_development, retained):
    details = base_semantic_metrics(wrapper, dev, reverse_development, retained)
    details['reverse_nll_mean'] = _reverse_nll_mean(wrapper, reverse_development)
    return details


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development', 'reverse-development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    data = legacy_corpus()
    replay = [*data['original'], *data['mechanical']]
    retained = []
    for key in ('declaration', 'transition', 'composition', 'objective'):
        retained.extend([row for row in data['original'] if row['family'] == key][:4])
    reverse_development = load(prepared / 'reverse-development.json')
    base_parser, base_info = load_base_100r1(core, args.base_fit)
    emit('BASE_100R1', **base_info)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    start = 0
    count = Counter()
    curves = []
    selection = None
    best = None
    prior_info = {}
    if args.resume:
        wrapper, previous = restore(args.resume, core)
        base_parser = wrapper.base_parser
        base_info = wrapper.base_info or base_info
        model = wrapper.reverse_model
        prior_info = previous.get('prior') or {}
        if (previous['seal'], previous['seed'], previous['device']) != (
                seal, args.seed, core.rt.d.type):
            raise ValueError('Resume configuration differs')
        start = previous['step']
        if args.updates <= start:
            raise ValueError('Resume budget must extend the saved step')
        count = Counter(previous['counts'])
        curves = previous['curves']
        best = tuple(previous['rank']) if previous.get('rank') is not None else None
        selection = previous.get('prior_selection')
        if previous.get('preferred'):
            selection = dict(path=str(args.resume), sha256=sha(args.resume), step=start,
                             calibration_threshold=previous.get('calibration_threshold'),
                             calibration=previous.get('calibration'))
    else:
        model, prior_info = make_worker(base_parser, core, study, replay, args.seed,
                                        getattr(args, 'prior_fit', None))
        emit('POLICY_WORKER', **prior_info)
        wrapper = Hybrid106(base_parser, model, base_info)
    original = fingerprint(model)
    base_original = fingerprint(base_parser)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'], core.rt.d)
    write(folder / 'baseline.json', dict(
        base_parser=base_semantic_metrics(base_parser, dev, reverse_development, retained),
        initialized=_evaluate(wrapper, dev, reverse_development, retained),
        prior=prior_info))
    torch.use_deterministic_algorithms(True)
    base_calibration = getattr(base_parser, 'calibration', {}) or {}
    base_metrics = (base_calibration.get('metrics')
                    if isinstance(base_calibration, dict) else None)
    calibration_summary = dict(
        threshold=getattr(base_parser, 'calibration_threshold', None),
        width=int(getattr(base_parser, 'calibration_width', getattr(base_parser, 'top_k', 8))),
        metrics=base_metrics, source='frozen_base_100r1')
    utility = 0
    if isinstance(base_metrics, dict):
        utility = (int(base_metrics.get('correct_commits', 0))
                   - 2 * int(base_metrics.get('false_positives', 0)))
    groups = {}
    for row in study:
        groups.setdefault(row['family'], []).append(row)
    family_names = sorted(groups)
    changed_at = None
    stagnant = previous['stagnant'] if args.resume else 0
    stop = 'budget'
    for step in range(start + 1, args.updates + 1):
        model.train()
        torch.manual_seed(args.seed + 1000003 * step + 97)
        selected_rows = []
        for slot in range(STUDY_BATCH):
            global_index = (step - 1) * STUDY_BATCH + slot
            family = family_names[global_index % len(family_names)]
            row = balanced_row(groups, family_names, args.seed, family, count)
            count[family] += 1
            selected_rows.append(row)
        supervised_examples = []
        for row in selected_rows:
            formal = flatten(row['frames'])
            supervised_examples.append(dict(
                source=formal, target=tokens(row['text']), direction='@rev',
                context=model.plan_context(formal)))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        replay_reverse_examples = []
        for row in mixed:
            formal = old_stream(row['operations'])
            replay_reverse_examples.append(dict(
                source=formal, target=tokens(row['text']), direction='@rev',
                context=model.plan_context(formal)))
        model.eval()
        rollouts = []
        with torch.no_grad():
            for row in selected_rows:
                ids, text = sample_sequence(model, row['frames'], TEMPERATURE)
                reward = verifiable_reward(base_parser, row['frames'], text)
                rollouts.append((row['frames'], ids, text, reward))
        model.train()
        policy_terms = []
        logprobs = []
        rewards = [item[3] for item in rollouts]
        baseline = sum(rewards) / max(1, len(rewards))
        for frames, ids, text, reward in rollouts:
            if not ids:
                continue
            logp = sequence_logprob(model, flatten(frames), ids)
            if logp is None or not torch.isfinite(logp):
                continue
            policy_terms.append(-logp * (reward - baseline))
            logprobs.append(logp)
        optimizer.zero_grad(set_to_none=True)
        supervised = supervised_batch(model, supervised_examples).mean()
        keep = _reverse_replay_loss(model, replay_reverse_examples)
        if policy_terms:
            policy_loss = torch.stack(policy_terms).mean()
        else:
            policy_loss = model.net.word.weight.new_zeros(())
        loss = (SUPERVISED_WEIGHT * supervised + REPLAY_WEIGHT * keep
                + POLICY_WEIGHT * policy_loss)
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite policy loss at update {step}')
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP) if WARMUP > 0 else LR
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        for row in mixed:
            count['replay.' + row['family']] += 1
        count['rollouts'] += len(rollouts)
        count['target_tokens'] += sum(
            len(tokens(row['text'])) + len(flatten(row['frames'])) + 2
            for row in selected_rows) + sum(
            len(tokens(row['text'])) + len(old_stream(row['operations'])) + 2
            for row in mixed)
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, supervised=float(supervised.detach()),
                 replay=float(keep.detach()),
                 policy=float(policy_loss.detach()),
                 reward_mean=float(sum(rewards) / max(1, len(rewards))),
                 reward_exact=float(sum(1 for r in rewards if r >= 1.0) / max(1, len(rewards))),
                 gradient=float(norm), learning_rate=float(lr),
                 groups=grads(model), examples=dict(count))
        if step not in STEPS:
            continue
        details = _evaluate(wrapper, dev, reverse_development, retained)
        nll = details.get('reverse_nll_mean')
        rank = (details['reverse'],
                -(float(nll) if nll is not None else 1e9),
                details['forward'], details['replay_exact'],
                utility, -int(base_metrics.get('false_positives', 0))
                if isinstance(base_metrics, dict) else 0)
        if details['reverse'] > (curves[-1]['progress'] if curves else -1):
            stagnant = 0
        else:
            stagnant += 1
        preferred = best is None or rank > best
        if preferred:
            best = rank
        if changed_at is None and fingerprint(model) != original:
            changed_at = step
        curves.append(dict(step=step, progress=details['reverse'], metrics=details,
                           calibration=calibration_summary,
                           updates_observed=changed_at is not None))
        checkpoint_path = folder / f'step-{step:04d}.pt'
        with checkpoint_path.open('xb') as handle:
            torch.save(dict(
                version=VERSION, parent=PARENT_SHA, arm='verifiable-utterance-policy',
                base=base_info, prior=prior_info,
                vocabulary=model.vocab, reverse_weights=model.state_dict(),
                optimizer=optimizer.state_dict(), rng=rng(core.rt.d),
                step=step, seed=args.seed, device=core.rt.d.type, seal=seal,
                counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=getattr(base_parser, 'calibration_threshold', None),
                calibration=calibration_summary,
                calibration_width=int(getattr(base_parser, 'calibration_width',
                                               getattr(base_parser, 'top_k', 8))),
                top_k=int(getattr(base_parser, 'top_k', 8)),
                recipe=dict(arm='verifiable-utterance-policy',
                            study_batch=STUDY_BATCH, replay_batch=REPLAY_BATCH,
                            lr=LR, warmup=WARMUP, temperature=TEMPERATURE,
                            policy_weight=POLICY_WEIGHT,
                            supervised_weight=SUPERVISED_WEIGHT,
                            replay_weight=REPLAY_WEIGHT,
                            base='NEXUS-100R1 parser frozen',
                            worker='128x2 plan-context realizer',
                            reward='parser round-trip frame coverage + exact verification',
                            corpus='NEXUS-105 expanded response corpus')),
                handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=getattr(base_parser,
                                                           'calibration_threshold', None),
                             calibration=calibration_summary)
        emit('DEVELOPMENT', step=step, profile=details,
             calibration=calibration_summary, preferred=preferred,
             reverse_nll_mean=details.get('reverse_nll_mean'))
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    if fingerprint(base_parser) != base_original:
        raise ValueError('Frozen NEXUS-100R1 base parser changed during training')
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0,
                arm='verifiable-utterance-policy', steps=step, stop=stop,
                selection=selection, exposure=dict(count), curves=curves,
                first_verified_update=changed_at, exam=seal['exam']['sha256'],
                base=base_info, prior=prior_info,
                recipe=dict(arm='verifiable-utterance-policy',
                            study_batch=STUDY_BATCH, replay_batch=REPLAY_BATCH,
                            lr=LR, warmup=WARMUP, temperature=TEMPERATURE,
                            policy_weight=POLICY_WEIGHT,
                            supervised_weight=SUPERVISED_WEIGHT,
                            replay_weight=REPLAY_WEIGHT,
                            base='NEXUS-100R1 parser frozen',
                            worker='128x2 plan-context realizer',
                            reward='parser round-trip frame coverage + exact verification',
                            corpus='NEXUS-105 expanded response corpus'),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
