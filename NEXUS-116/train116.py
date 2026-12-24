"""NEXUS-116 conservative mutual parser/reverse training.

Reverse proposes study-frame paraphrases; a frozen NEXUS-115 anchor parser
accepts only semantically exact, surface-faithful, score-consistent candidates.
The accepted pairs train both active parser (reverse->parser) and active reverse
(parser->reverse). No held-out/dev/exam target is used.
"""

from collections import Counter
import os
import random
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import grads, memory_peak
from study091r4 import rng
from corpus113 import combo
from model110 import realize_semantic, reverse_loss
from model111r1 import beam_realize
from model113 import build_vocabulary, entity_vocabulary, semantic_key
from epistemic114r1 import frame_mismatch
from model116 import Factor116, evaluate_beam, parse_metrics
from train113r1 import (_attribute_floor, _batch_factor_labels, _pair_invariance,
                        _pairs_from_study, _supervised_contrastive)


VERSION = 'NEXUS-116'
STEPS = (64, 128, 256, 512, 1024)
LR = 1e-4
BATCH = 16
WARMUP = 32
PAIRS_PER_BATCH = 4
PARSE_WEIGHT = 1.0
REVERSE_WEIGHT = 1.0
CONTRASTIVE_WEIGHT = 0.15
INVARIANCE_WEIGHT = 0.25
PSEUDO_WEIGHT = 0.25
PSEUDO_EVERY = 64
PSEUDO_SAMPLE = 16
PSEUDO_BATCH = 4
PSEUDO_WIDTH = 8
FRAME_MAX = 2
GAP_MAX = 1.0
TEMPERATURE = 0.15


def _restore_record(path, core, expected, versions, version_error):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') not in versions or record.get('parent') != PARENT_SHA:
        raise ValueError(version_error)
    model = Factor116(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


def restore(path, core, expected=None):
    return _restore_record(path, core, expected, (VERSION,),
                           'Unexpected NEXUS-116 checkpoint ancestry')


def restore_source(path, core, expected=None):
    return _restore_record(path, core, expected, ('NEXUS-115',),
                           'Expected a NEXUS-115 source checkpoint')


def _predicate_floor(details):
    classes = details.get('by_predicate_class', {})
    values = [bucket['parse_exact'] / max(1, bucket['total'])
              for bucket in classes.values() if bucket.get('total')]
    return min(values) if values else 1.0


def _greedy_evaluate(model, rows, study_combos):
    details = parse_metrics(model, rows, study_combos)
    counts = dict(realize_semantic=0, novel_realize_semantic=0,
                  seen_realize_semantic=0)
    for row in rows:
        gold = dict(row)
        novel = combo(gold) not in study_combos
        tokens = realize_semantic(model, gold)
        reparsed = model.parse_factors(' '.join(tokens)) if tokens else None
        ok = bool(reparsed) and semantic_key(reparsed) == semantic_key(gold)
        counts['realize_semantic'] += int(ok)
        if novel:
            counts['novel_realize_semantic'] += int(ok)
        else:
            counts['seen_realize_semantic'] += int(ok)
    details.update(counts)
    details['realize_semantic_rate'] = counts['realize_semantic'] / max(1, details['total'])
    details['novel_realize_semantic_rate'] = counts['novel_realize_semantic'] / max(1, details['novel_total'])
    details['seen_realize_semantic_rate'] = counts['seen_realize_semantic'] / max(1, details['seen_total'])
    return details


def _save(folder, name, model, optimizer, core, args, step, curves,
          best, selection, recipe, preferred, source):
    path = folder / name
    with path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, kind='factor', stage='mutual',
            vocabulary=model.vocab,
            entity_words=sorted(model.entity_words),
            weights=model.state_dict(), optimizer=optimizer.state_dict(),
            rng=rng(core.rt.d), step=step, seed=args.seed,
            device=core.rt.d.type, curves=curves, rank=list(best),
            preferred=preferred, prior_selection=selection, recipe=recipe,
            source=source), handle)
    digest = sha(path)
    with path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    return path, digest


def _pseudo_generate(active, anchor, rows, width):
    accepted = []
    rejected = Counter()
    for row in rows:
        candidates = beam_realize(active, row, width=width)
        if not candidates:
            rejected['no_candidates'] += 1
            continue
        top_score = candidates[0]['score']
        chosen = None
        for candidate in candidates:
            text = candidate['text']
            if not text or text == row['text']:
                rejected['same_as_gold'] += 1
                continue
            pred = anchor.parse_factors(text) if text else None
            exact = bool(pred) and semantic_key(pred) == semantic_key(row)
            if not exact:
                rejected['anchor_not_exact'] += 1
                continue
            mismatch = frame_mismatch(row['text'], text, row)
            if mismatch > FRAME_MAX:
                rejected['frame_mismatch'] += 1
                continue
            gap = top_score - candidate['score']
            if gap > GAP_MAX:
                rejected['score_gap'] += 1
                continue
            chosen = dict(row, text=text)
            break
        if chosen is not None:
            accepted.append(chosen)
        else:
            rejected['no_accepted_candidate'] += 1
    return accepted, dict(rejected)


def fit(core, folder, prepared, source_fit_dir, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    study = load(prepared / 'study.json')
    dev = load(prepared / 'development.json')
    study_combos = sorted({combo(row) for row in study})
    pair_list = _pairs_from_study(study)
    entity_words = entity_vocabulary(study)
    source_fit_dir = Path(source_fit_dir).resolve()
    source_run = load(source_fit_dir / 'training.json')
    source_parse = source_run['selection_parse']
    source_reverse = source_run['selection_reverse']
    active, _ = restore_source(Path(source_reverse['path']), core,
                               source_reverse['sha256'])
    anchor, _ = restore_source(Path(source_parse['path']), core,
                               source_parse['sha256'])
    active.entity_words = set(entity_words)
    anchor.entity_words = set(entity_words)
    for parameter in anchor.parameters():
        parameter.requires_grad_(False)
    anchor.eval()
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    torch.use_deterministic_algorithms(True)
    optimizer = torch.optim.AdamW(active.parameters(), lr=LR)
    chooser = random.Random(args.seed + 116001)
    pseudo_chooser = random.Random(args.seed + 116002)
    pseudo_buffer = []
    pseudo_history = []
    curves, selection, best = [], None, None
    count = Counter()
    recipe = dict(
        stage='mutual', source_version='NEXUS-115',
        dim=128, layers=2, batch=BATCH, lr=LR, warmup=WARMUP,
        pairs_per_batch=PAIRS_PER_BATCH,
        parse_weight=PARSE_WEIGHT, reverse_weight=REVERSE_WEIGHT,
        contrastive_weight=CONTRASTIVE_WEIGHT,
        invariance_weight=INVARIANCE_WEIGHT,
        pseudo_weight=PSEUDO_WEIGHT, pseudo_every=PSEUDO_EVERY,
        pseudo_width=PSEUDO_WIDTH, frame_max=FRAME_MAX, gap_max=GAP_MAX,
        mechanism=('reverse proposes study-frame paraphrases; frozen NEXUS-115 anchor '
                   'parser accepts faithful near-top candidates; active parser and reverse '
                   'both learn from accepted pairs; no dev/exam target usage'))
    for step in range(1, args.updates + 1):
        if step == 1 or step % PSEUDO_EVERY == 0:
            sample = [pseudo_chooser.choice(study) for _ in range(PSEUDO_SAMPLE)]
            active.eval()
            pseudo_buffer, rejected = _pseudo_generate(
                active, anchor, sample, width=min(args.beam, PSEUDO_WIDTH))
            active.train()
            pseudo_history.append(dict(
                step=step, sampled=len(sample), accepted=len(pseudo_buffer),
                rejected=rejected, texts=[row['text'] for row in pseudo_buffer]))
            emit('PSEUDO_BUFFER', step=step, sampled=len(sample),
                 accepted=len(pseudo_buffer), rejected=rejected)
        active.train()
        sampled_pairs = [chooser.choice(pair_list) for _ in range(PAIRS_PER_BATCH)]
        pair_rows = [row for pair in sampled_pairs for row in pair]
        regular_rows = [chooser.choice(study) for _ in range(BATCH - len(pair_rows))]
        batch = pair_rows + regular_rows
        parts_list = [active.forward_parts(row) for row in batch]
        forward = torch.stack([parts['loss'] for parts in parts_list]).mean()
        reverse = torch.stack([reverse_loss(active, row) for row in batch]).mean()
        reps_by_row = [parts['reps'] for parts in parts_list]
        labels = _batch_factor_labels(batch, core.rt.d)
        factor_losses = []
        for factor_index in range(len(labels)):
            factor_reps = torch.stack([reps[factor_index] for reps in reps_by_row])
            factor_losses.append(_supervised_contrastive(
                factor_reps, labels[factor_index]))
        contrastive = torch.stack(factor_losses).mean()
        invariance = _pair_invariance(reps_by_row, PAIRS_PER_BATCH)
        loss = (PARSE_WEIGHT * forward + REVERSE_WEIGHT * reverse
                + CONTRASTIVE_WEIGHT * contrastive
                + INVARIANCE_WEIGHT * invariance)
        pseudo_parse = forward.new_zeros(())
        pseudo_reverse = forward.new_zeros(())
        if pseudo_buffer:
            pseudo_batch = [pseudo_chooser.choice(pseudo_buffer)
                            for _ in range(PSEUDO_BATCH)]
            pseudo_parts = [active.forward_parts(row) for row in pseudo_batch]
            pseudo_parse = torch.stack([parts['loss'] for parts in pseudo_parts]).mean()
            pseudo_reverse = torch.stack([reverse_loss(active, row)
                                          for row in pseudo_batch]).mean()
            loss = loss + PSEUDO_WEIGHT * (pseudo_parse + pseudo_reverse)
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite mutual loss at update {step}')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(active.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP)
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        count['examples'] += len(batch)
        if step == 1 or step % 32 == 0:
            emit('TRAIN_MUTUAL', step=step,
                 parse=float(forward.detach()), reverse=float(reverse.detach()),
                 contrastive=float(contrastive.detach()),
                 invariance=float(invariance.detach()),
                 pseudo_parse=float(pseudo_parse.detach()),
                 pseudo_reverse=float(pseudo_reverse.detach()),
                 pseudo_buffer=len(pseudo_buffer), total=float(loss.detach()),
                 gradient=float(norm), learning_rate=float(lr),
                 groups=grads(active), exposure=dict(count))
        if step not in STEPS:
            continue
        details = _greedy_evaluate(active, dev, study_combos)
        worst_factor = min(details['intent_rate'], details['relation_rate'],
                           details['structure_rate'], details['polarity_rate'])
        rank = (details['parse_exact_rate'],
                details['novel_parse_exact_rate'],
                details['constraints_exact_rate'],
                _predicate_floor(details),
                _attribute_floor(details),
                worst_factor,
                details['arguments_rate'],
                details['realize_semantic_rate'],
                details['novel_realize_semantic_rate'],
                step)
        preferred = best is None or rank > best
        if preferred:
            best = rank
        curves.append(dict(step=step, metrics=details))
        checkpoint_path = folder / f'mutual-step-{step:04d}.pt'
        path, digest = _save(folder, checkpoint_path.name, active, optimizer, core,
                             args, step, curves, best, selection, recipe, preferred,
                             dict(source_fit_dir=str(source_fit_dir),
                                  source_parse=source_parse,
                                  source_reverse=source_reverse))
        if preferred:
            selection = dict(step=step, path=str(path.resolve()), sha256=digest,
                             kind='factor', stage='mutual', metrics=details)
        emit('DEVELOPMENT_MUTUAL', step=step, metrics=details,
             preferred=preferred)
    if selection is None:
        raise RuntimeError('No mutual checkpoint was selected')
    selected = restore(Path(selection['path']), core, selection['sha256'])[0]
    dev_beam = evaluate_beam(selected, selected, dev, study_combos,
                             width=args.beam)
    write(folder / 'dev-beam.json', dev_beam)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='TRAINED_DIAGNOSTIC', teacher_calls=0,
        steps_per_stage=args.updates, source_fit_dir=str(source_fit_dir),
        source_parse=source_parse, source_reverse=source_reverse,
        selection=selection,
        study_combos=[list(item) for item in study_combos],
        curves=curves, pseudo_history=pseudo_history,
        exposure=dict(mutual=dict(count)),
        exam=seal['exam']['sha256'],
        study_rows=len(study), pair_count=len(pair_list),
        entity_words=entity_words, dev_beam=dev_beam,
        recipe=recipe,
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))
