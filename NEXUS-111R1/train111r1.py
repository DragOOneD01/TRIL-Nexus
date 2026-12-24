"""NEXUS-111R1 training adapter and checkpoint recovery for NEXUS-111 runs."""

import json
import os
from pathlib import Path

import torch

import train111 as _base
import model111r1 as _model
from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from fit091r3 import memory_peak


VERSION = 'NEXUS-111R1'
_base.VERSION = VERSION
_base.evaluate_beam = _model.evaluate_beam


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') not in (VERSION, 'NEXUS-111'):
        raise ValueError('Unexpected NEXUS-111R1 checkpoint ancestry')
    if record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-111R1 checkpoint parent')
    model = _base.Factor111(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    return model, record


_base.restore = restore


def _selection_from_diagnostics(source, stage, stem, entries):
    chosen = None
    for record in entries:
        if record.get('stage') == stage and record.get('preferred'):
            chosen = record
    if chosen is None:
        raise ValueError(f'No preferred {stage} checkpoint in source diagnostics')
    step = int(chosen['step'])
    path = (source / f'{stem}-step-{step:04d}.pt').resolve()
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint receipt mismatch: {path}')
    return dict(
        step=step, path=str(path), sha256=digest, kind='factor', stage=stage,
        metrics=chosen['metrics'])


def recover(core, folder, source, args, emit):
    """Evaluate existing NEXUS-111 checkpoints with the fixed beam decoder."""
    source = Path(source).resolve()
    diagnostics_path = source / 'diagnostics.jsonl'
    if not diagnostics_path.is_file():
        raise ValueError(f'Missing source diagnostics: {diagnostics_path}')
    entries = []
    for line in diagnostics_path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            entries.append(json.loads(line))
    selection_parse = _selection_from_diagnostics(
        source, 'DEVELOPMENT_PARSE', 'parse', entries)
    selection_reverse = _selection_from_diagnostics(
        source, 'DEVELOPMENT_REVERSE', 'reverse', entries)
    seal = load(source / 'prepared' / 'seal.json')
    study_combos = seal['study_combos']
    study_set = {tuple(item) for item in study_combos}
    active, _ = restore(Path(selection_reverse['path']), core,
                        selection_reverse['sha256'])
    teacher, _ = restore(Path(selection_parse['path']), core,
                         selection_parse['sha256'])
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    teacher.eval()
    dev = load(source / 'prepared' / 'development.json')
    dev_beam = _model.evaluate_beam(active, teacher, dev, study_set,
                                    width=args.beam)
    write(folder / 'dev-beam.json', dev_beam)
    if not core.unchanged():
        raise ValueError('Frozen historical cognition changed')
    return dict(
        status='RECOVERED_DIAGNOSTIC', teacher_calls=0,
        steps_per_stage=selection_reverse['step'],
        selection_parse=selection_parse,
        selection_reverse=selection_reverse,
        study_combos=study_combos,
        exam=seal['partitions']['exam']['sha256'],
        study_rows=seal['partitions']['study']['cases'],
        pair_count=seal.get('pair_count'),
        dev_beam=dev_beam,
        recovered_from=str(source),
        recipe=dict(
            model='recovered NEXUS-111 staged model + fixed NEXUS-111R1 beam',
            fresh_dev_exam='source NEXUS-111 sealed prep; exam not opened in failed run',
            beam_width=args.beam,
            parser_verifier='frozen Stage-A NEXUS-111 parser; exact reparse preferred, then reverse score',
            held_out='negative containment which_container combination'),
        training_pid=os.getpid(), peak_process_bytes=memory_peak(),
        peak_cuda_bytes=(torch.cuda.max_memory_allocated(core.rt.d)
                         if core.rt.d.type == 'cuda' else None))


fit = _base.fit
