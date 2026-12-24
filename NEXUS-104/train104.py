"""NEXUS-104 frozen guided-beam diagnostic: no new transformer weights."""

import os
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha, write
from guided104 import BASE_100R1_SHA, BEAM_WIDTH, GuidedTranslator104, load_base_100r1
from train094 import semantic_metrics


VERSION = 'NEXUS-104'


def fit(core, folder, prepared, args, emit):
    seal = load(prepared / 'seal.json')['partitions']
    for name in ('study', 'development', 'reverse-development'):
        if sha(prepared / f'{name}.json') != seal[name]['sha256']:
            raise ValueError(f'{name} seal mismatch')
    dev = load(prepared / 'development.json')
    reverse_development = load(prepared / 'reverse-development.json')
    from data092r1 import legacy_corpus
    corpus = legacy_corpus()
    retained = []
    for key in ('declaration', 'transition', 'composition', 'objective'):
        retained.extend([row for row in corpus['original'] if row['family'] == key][:4])
    base_model, base_info = load_base_100r1(core, args.base_fit)
    emit('BASE_100R1', **base_info)
    wrapper = GuidedTranslator104(base_model, base_info, BEAM_WIDTH)
    metrics = semantic_metrics(wrapper, dev, reverse_development, retained)
    base_metrics = semantic_metrics(base_model, dev, reverse_development, retained)
    write(folder / 'baseline.json', dict(base=base_info, base_metrics=base_metrics,
                                         guided_metrics=metrics))
    base_calibration = getattr(base_model, 'calibration', {}) or {}
    calibration_summary = dict(
        threshold=getattr(base_model, 'calibration_threshold', None),
        width=int(getattr(base_model, 'calibration_width', getattr(base_model, 'top_k', 8))),
        metrics=(base_calibration.get('metrics')
                 if isinstance(base_calibration, dict) else None),
        source='frozen_base_100r1')
    checkpoint_path = folder / 'step-0001.pt'
    with checkpoint_path.open('xb') as handle:
        torch.save(dict(
            version=VERSION, parent=PARENT_SHA, base=base_info,
            mode='frozen_guided_beam_critic', beam_width=BEAM_WIDTH,
            top_k=int(getattr(base_model, 'top_k', 8)),
            calibration_threshold=getattr(base_model, 'calibration_threshold', None),
            calibration=calibration_summary,
            calibration_width=int(getattr(base_model, 'calibration_width',
                                          getattr(base_model, 'top_k', 8))),
            seed=args.seed, device=core.rt.d.type, exam=seal['exam']['sha256'],
            training_pid=os.getpid(), metrics=metrics, base_metrics=base_metrics,
            recipe=dict(mode='frozen_guided_beam_critic',
                        base='NEXUS-100R1 factorized top-k parser frozen',
                        transformer='unchanged dim 128 x 2 layers',
                        generation='reverse beam search + parser round-trip critic',
                        beam_width=BEAM_WIDTH),
        ), handle)
    digest = sha(checkpoint_path)
    with checkpoint_path.with_suffix('.sha256').open('x', encoding='ascii') as handle:
        handle.write(digest + '\n')
    selection = dict(step=1, path=str(checkpoint_path.resolve()), sha256=digest,
                     calibration_threshold=getattr(base_model, 'calibration_threshold', None),
                     calibration=calibration_summary)
    return dict(status='FROZEN_GUIDED_DIAGNOSTIC', teacher_calls=0,
                selection=selection, base=base_info, guided_metrics=metrics,
                base_metrics=base_metrics, calibration=calibration_summary,
                exam=seal['exam']['sha256'],
                recipe=dict(mode='frozen_guided_beam_critic',
                            base='NEXUS-100R1 factorized top-k parser frozen',
                            transformer='unchanged dim 128 x 2 layers',
                            generation='reverse beam search + parser round-trip critic',
                            beam_width=BEAM_WIDTH),
                training_pid=os.getpid())


def restore(path, core, expected=None):
    digest = sha(path)
    receipt = path.with_suffix('.sha256').read_text(encoding='ascii').strip()
    if digest != receipt or (expected is not None and digest != expected):
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != VERSION or record.get('parent') != PARENT_SHA:
        raise ValueError('Unexpected NEXUS-104 checkpoint ancestry')
    base = record['base']
    if base.get('sha256') != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint differs')
    base_path = Path(base['path'])
    if sha(base_path) != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint file differs')
    from train100r1 import restore as restore_base
    base_model, _ = restore_base(base_path, core, BASE_100R1_SHA)
    base_model.eval()
    base_model.requires_grad_(False)
    wrapper = GuidedTranslator104(base_model, base, record.get('beam_width', BEAM_WIDTH))
    wrapper.calibration = record.get('calibration')
    wrapper.calibration_width = record.get('calibration_width', wrapper.top_k)
    return wrapper, record
