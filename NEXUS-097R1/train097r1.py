"""NEXUS-097R1 parser training: user-only forward templates + reranker calibration."""

from collections import Counter
import os
from pathlib import Path
import random

import torch

from cognition094 import CALIBRATION_WIDTH, PARENT, PARENT_SHA, clean
from corpus091r3 import load, sha, write
from data092r1 import legacy_corpus
from fit091r3 import fingerprint, grads, memory_peak
from language093 import flatten, literal, tokens
from language094r1 import supervised_batch
from learner091r2 import stream as old_stream
from models095 import TranslatorC, build_vocabulary, parser_batch_loss, sequence_nll_net
from study091r4 import rng, set_rng
from train094 import parent, protected_copy, semantic_metrics
from train094r1 import balanced_row, calibrate

# Patch the fixed candidate generator before importing reranker training helpers.
import rerank096r1 as _rr
import rerank096 as _base_rerank
_base_rerank.generate_candidates = _rr.generate_candidates
from train096 import (build_training_groups as build_reranker_groups,
                      calibrate as calibrate_reranker, fit_reranker)
from rerank096 import FEATURES, Reranker, RerankerTranslator


VERSION = 'NEXUS-097R1'
STEPS = (128, 256, 512, 1024, 2048, 4096)
STUDY_BATCH = 8
REPLAY_BATCH = 2
LR = 3e-4
WARMUP = 64


def build_templates(study, replay):
    """Parser templates only from user-facing study rows and legacy replay."""
    templates = {}
    def add(target):
        key = tuple('@slot' if literal(word) else word for word in target)
        templates.setdefault(key, len(templates))
    for row in study:
        if row.get('speaker', 'user') != 'user':
            continue
        add(flatten(row['frames']))
    for row in replay:
        add(old_stream(row['operations']))
    return [list(key) for key in templates]


def make_model(core, old, study, replay, seed):
    vocabulary = build_vocabulary(old, study)
    templates = build_templates(study, replay)
    torch.manual_seed(seed)
    model = TranslatorC(vocabulary, old.academy, templates).to(core.rt.d)
    return model, templates


def _restore_parser(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-097R1 checkpoint ancestry')
    model = TranslatorC(record['vocabulary'], core.engine.academy, record['templates'])
    model = model.to(core.rt.d)
    state = record.get('parser_weights', record.get('weights'))
    model.load_state_dict(state, strict=True)
    return model, record


def restore(path, core, expected=None):
    model, record = _restore_parser(path, core, expected)
    if record.get('reranker') is not None:
        reranker = Reranker(len(record.get('feature_names', FEATURES)))
        reranker.load_state_dict(record['reranker'])
        mean = record['mean'].clone().float()
        std = record['std'].clone().float()
        wrapper = RerankerTranslator(
            model, core, reranker, mean, std, record.get('top_k', 4),
            record.get('calibration_threshold'), Path(path).parent / 'verify')
        wrapper.calibration = record.get('calibration')
        wrapper.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
        return wrapper, record
    model.calibration_threshold = record.get('calibration_threshold')
    model.calibration = record.get('calibration')
    model.calibration_width = record.get('calibration_width', CALIBRATION_WIDTH)
    return model, record


def _reverse_replay_loss(model, examples):
    losses = [sequence_nll_net(model, item['source'], item['target'], '@rev',
                               item['context'], model.net) for item in examples]
    return torch.stack(losses).mean()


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
    old = parent(core)
    torch.manual_seed(args.seed)
    if core.rt.d.type == 'cuda':
        torch.cuda.reset_peak_memory_stats(core.rt.d)
    start = 0
    count = Counter()
    curves = []
    selection = None
    best = None
    if args.resume:
        model, previous = restore(args.resume, core)
        if isinstance(model, RerankerTranslator):
            model = model.base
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
        templates = previous.get('templates')
    else:
        model, templates = make_model(core, old, study, replay, args.seed)
    original = fingerprint(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    if args.resume:
        optimizer.load_state_dict(previous['optimizer'])
        set_rng(previous['rng'], core.rt.d)
    write(folder / 'baseline.json', dict(
        parent=semantic_metrics(old, dev, reverse_development, retained),
        initialized=semantic_metrics(model, dev, reverse_development, retained)))
    del old
    torch.use_deterministic_algorithms(True)
    groups = {}
    for row in study:
        groups.setdefault(row['family'], []).append(row)
    family_names = sorted(groups)
    cache = {}
    replay_cache = {}
    reverse_context = model.context(None)
    changed_at = None
    stagnant = previous['stagnant'] if args.resume else 0
    best_progress = max((point['progress'] for point in curves), default=0)
    stop = 'budget'
    for step in range(start + 1, args.updates + 1):
        model.train()
        selected_rows = []
        for slot in range(STUDY_BATCH):
            global_index = (step - 1) * STUDY_BATCH + slot
            family = family_names[global_index % len(family_names)]
            row = balanced_row(groups, family_names, args.seed, family, count)
            count[family] += 1
            selected_rows.append(row)
        parser_examples = []
        reverse_examples = []
        for row in selected_rows:
            raw = row['text']
            if row['speaker'] == 'tril':
                raw = 'TRIL: ' + raw
            x, y = tokens(raw), flatten(row['frames'])
            if raw not in cache:
                cache[raw] = model.context(raw).detach().cpu()
            context = cache[raw].to(model.device)
            if row.get('speaker', 'user') == 'user':
                parser_examples.append(dict(source=x, target=y, context=context))
            reverse_examples.append(dict(source=y, target=tokens(row['text']), direction='@rev',
                                         context=reverse_context))
        chooser = random.Random(args.seed + 555001 * step + 17)
        mixed = [chooser.choice(replay) for _ in range(REPLAY_BATCH)]
        replay_parser_examples = []
        replay_reverse_examples = []
        for row in mixed:
            if row['id'] not in replay_cache:
                replay_cache[row['id']] = model.context(row['text']).detach().cpu()
            replay_context = replay_cache[row['id']].to(model.device)
            formal = old_stream(row['operations'])
            replay_parser_examples.append(
                dict(source=tokens(row['text']), target=formal, context=replay_context))
            replay_reverse_examples.append(
                dict(source=formal, target=tokens(row['text']), direction='@rev',
                     context=reverse_context))
        optimizer.zero_grad(set_to_none=True)
        if parser_examples:
            forward = parser_batch_loss(model, parser_examples)
        else:
            forward = model.net.word.weight.new_zeros(())
        parser_replay = parser_batch_loss(model, replay_parser_examples)
        reverse = supervised_batch(model, reverse_examples).mean()
        keep = _reverse_replay_loss(model, replay_reverse_examples)
        loss = 0.35 * forward + 0.10 * parser_replay + 0.30 * reverse + 0.25 * keep
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite supervised loss at update {step}')
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        lr = LR * min(1.0, step / WARMUP) if WARMUP > 0 else LR
        for group in optimizer.param_groups:
            group['lr'] = lr
        optimizer.step()
        for row in mixed:
            count['replay.' + row['family']] += 1
        count['target_tokens'] += sum(
            len(flatten(row['frames'])) + len(tokens(row['text'])) + 2
            for row in selected_rows) + sum(
            len(tokens(row['text'])) + len(old_stream(row['operations'])) + 2
            for row in mixed)
        if step == 1 or step % 32 == 0:
            emit('TRAIN', step=step, forward=float(forward.detach()),
                 reverse=float(reverse.detach()), replay=float(keep.detach()),
                 parser_replay=float(parser_replay.detach()),
                 gradient=float(norm), learning_rate=float(lr), groups=grads(model),
                 examples=dict(count))
        if step not in STEPS:
            continue
        details = semantic_metrics(model, dev, reverse_development, retained)
        calibration = calibrate(model, dev)
        calibration_summary = {key: calibration[key] for key in
                               ('threshold', 'width', 'metrics', 'candidates', 'rows')}
        write(folder / f'calibration-{step:04}.json', calibration)
        utility = (calibration_summary['metrics']['correct_commits']
                   - 2 * calibration_summary['metrics']['false_positives'])
        rank = (details['forward'] + details['reverse'] + details['replay_exact'],
                details['forward'], details['reverse'], details['replay_exact'],
                utility, -calibration_summary['metrics']['false_positives'])
        progress = details['forward'] + details['reverse']
        if progress > best_progress:
            best_progress, stagnant = progress, 0
        else:
            stagnant += 1
        preferred = best is None or rank > best
        if preferred:
            best = rank
        if changed_at is None and fingerprint(model) != original:
            changed_at = step
        curves.append(dict(step=step, progress=progress, metrics=details,
                           calibration=calibration_summary,
                           updates_observed=changed_at is not None))
        checkpoint_path = folder / f'step-{step:04}.pt'
        with checkpoint_path.open('xb') as handle:
            torch.save(dict(
                version=VERSION, parent=PARENT_SHA, arm='C',
                vocabulary=model.vocab, templates=templates,
                weights=model.state_dict(), optimizer=optimizer.state_dict(),
                rng=rng(core.rt.d), step=step, seed=args.seed, device=core.rt.d.type,
                seal=seal, counts=dict(count), curves=curves, rank=list(best),
                preferred=preferred, prior_selection=selection, stagnant=stagnant,
                calibration_threshold=model.calibration_threshold,
                calibration=model.calibration, calibration_width=CALIBRATION_WIDTH,
                recipe=dict(arm='C', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            templates='user rows + legacy replay only',
                            corpus='NEXUS-097R1 paraphrase corpus')), handle)
        digest = sha(checkpoint_path)
        with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
            handle.write(digest + '\n')
        if preferred:
            selection = dict(step=step, path=str(checkpoint_path.resolve()), sha256=digest,
                             calibration_threshold=model.calibration_threshold,
                             calibration=calibration_summary)
        emit('DEVELOPMENT', step=step, profile=details,
             calibration=calibration_summary, preferred=preferred)
        if step >= 512 and stagnant >= 3:
            stop = 'no_forward_or_reverse_development_gain_at_three_milestones'
            emit('STOP', step=step, reason=stop)
            break
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')

    # Train the learned candidate reranker on the selected parser's study candidates.
    parser_selection = selection
    base_model, _ = _restore_parser(Path(parser_selection['path']), core,
                                   parser_selection['sha256'])
    base_model.eval()
    base_store = getattr(core, 'base_store', None)
    reranker_stats = dict(groups=0, candidates=0)
    reranker_calibration = None
    reranker = None
    mean = std = None
    if base_store is not None:
        r_groups, reranker_stats = build_reranker_groups(
            core, base_store, base_model, study, folder, emit)
        if r_groups:
            reranker, mean, std, r_loss = fit_reranker(r_groups, args.seed)
            emit('RERANK_FIT', groups=reranker_stats['groups'],
                 candidates=reranker_stats['candidates'], loss=r_loss)
            reranker_calibration = calibrate_reranker(
                core, base_store, base_model, reranker, mean, std, dev,
                folder / 'dev-verify', emit)
            write(folder / 'calibration-rerank.json', reranker_calibration)
    if reranker_calibration is None:
        reranker_calibration = dict(threshold=base_model.calibration_threshold,
                                    width=CALIBRATION_WIDTH,
                                    metrics=None, candidates=0, rows=0,
                                    source='parser_calibration_fallback')
    combined_path = folder / f'combined-step-{parser_selection["step"]:04}.pt'
    with combined_path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, arm='C',
            vocabulary=base_model.vocab, templates=base_model.templates,
            parser_weights=base_model.state_dict(),
            reranker=reranker.state_dict() if reranker is not None else None,
            mean=mean if mean is not None else None,
            std=std if std is not None else None,
            feature_names=list(FEATURES), top_k=4,
            calibration_threshold=reranker_calibration['threshold'],
            calibration={key: reranker_calibration[key] for key in
                         ('threshold', 'width', 'metrics', 'candidates', 'rows')},
            calibration_width=CALIBRATION_WIDTH, parser_selection=parser_selection,
            reranker_training=reranker_stats, curves=curves,
            seed=args.seed, device=core.rt.d.type, exam=seal['exam']['sha256'],
            training_pid=os.getpid(), recipe=dict(
                arm='C', study_batch=STUDY_BATCH, replay_batch=REPLAY_BATCH,
                lr=LR, warmup=WARMUP, templates='user rows + legacy replay only',
                corpus='NEXUS-097R1 paraphrase corpus',
                reranker='learned candidate reranker on study only')), handle)
    combined_sha = sha(combined_path)
    with combined_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(combined_sha + '\n')
    selection = dict(step=parser_selection['step'], path=str(combined_path.resolve()),
                     sha256=combined_sha,
                     calibration_threshold=reranker_calibration['threshold'],
                     calibration={key: reranker_calibration[key] for key in
                                  ('threshold', 'width', 'metrics', 'candidates', 'rows')})
    return dict(status='TRAINED_DIAGNOSTIC', teacher_calls=0, arm='C',
                steps=step, stop=stop, selection=selection,
                parser_selection=parser_selection, exposure=dict(count),
                curves=curves, first_verified_update=changed_at,
                reranker_training=reranker_stats,
                reranker_calibration=selection['calibration'],
                exam=seal['exam']['sha256'],
                recipe=dict(arm='C', study_batch=STUDY_BATCH,
                            replay_batch=REPLAY_BATCH, lr=LR, warmup=WARMUP,
                            templates='user rows + legacy replay only',
                            corpus='NEXUS-097R1 paraphrase corpus',
                            reranker='learned candidate reranker on study only'),
                training_pid=os.getpid(), peak_process_bytes=memory_peak(),
                peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                                 if core.rt.d.type == 'cuda' else None))
