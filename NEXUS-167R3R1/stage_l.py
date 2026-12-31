"""NEXUS-167R3R1 stage_l wrapper: fixes selfcheck prediction-shape fixture.

All Stage-L logic is imported read-only from NEXUS-167R3/stage_l.py. The
delivered selfcheck compared the [variants, positions] prediction tensor
([8,5] in the fixture) against a flat [8] shape, so selfcheck failed before
training. Only selfcheck is replaced here; no training/eval logic changes.
"""

import importlib.util
from pathlib import Path

_legacy_path = (
    Path(__file__).resolve().parent.parent / 'NEXUS-167R3' / 'stage_l.py')
_spec = importlib.util.spec_from_file_location(
    '_nexus167r3_legacy_stage_l', _legacy_path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)

for _name in dir(_legacy):
    if not _name.startswith('__'):
        globals()[_name] = getattr(_legacy, _name)


def selfcheck():
    import torch
    torch.manual_seed(0)
    vocab, index = build_char_vocab()
    model = MaskedCharGRU(len(vocab), emb_dim=4, hidden=8)
    ids, live = encode_words(['apple', 'box'], index)
    logits = model(ids)
    encoded = encode_variants(['apple', 'box'], index)
    predictions = _predict_batches(model, encoded['ids'], 'cpu')
    baselines_demo = baselines(['apple', 'box'], ['apple'])
    checks = dict(
        forward_shape=bool(logits.shape == (2, 5, len(vocab))),
        live_mask=bool(int((~live).sum().item()) == 8),
        variants_count=bool(len(encoded['variants']) == 8),
        predictions_shape=bool(
            predictions.shape == (len(encoded['variants']),
                                  encoded['ids'].shape[1])),
        baselines_present=bool(
            baselines_demo['unigram']['accuracy'] is not None
            and baselines_demo['context_bigram']['accuracy'] is not None),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
