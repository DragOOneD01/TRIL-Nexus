"""NEXUS-100R1 cold-exam adapter with top-k oracle coverage reporting."""

from pathlib import Path

import exam094 as _base
import train094 as _train094
import train100r1 as _train100r1
from corpus091r3 import load


_base.restore = _train100r1.restore
_base.parent = _train094.parent
_base.__file__ = str(Path(__file__).resolve())


def topk_coverage(model, rows, ks=(1, 4, 8, 12, 16)):
    model.eval()
    oracle = {str(k): 0 for k in ks}
    total = 0
    for row in rows:
        gold = row.get('frames')
        if gold is None:
            continue
        total += 1
        gold = [list(frame) for frame in gold]
        analysis = model.analyze(row['text'], speaker=row.get('speaker', 'user'))
        candidates = [item['frames'] for item in analysis['candidates']
                      if item['structure_valid']]
        for k in ks:
            if any(candidate == gold for candidate in candidates[:k]):
                oracle[str(k)] += 1
    return dict(total=total, oracle_at_k=oracle,
                top_k=getattr(model, 'top_k', None))


def examine(release, core, base, lexical, family, head, folder, fit_path, prepared, emit):
    result = _base.examine(release, core, base, lexical, family, head, folder,
                           fit_path, prepared, emit)
    run = load(Path(fit_path) / 'training.json')
    selected = run['selection']
    model, _ = _train100r1.restore(Path(selected['path']), core, selected['sha256'])
    model.eval()
    rows = load(Path(prepared) / 'exam.json')
    result['topk_coverage'] = topk_coverage(model, rows)
    return result
