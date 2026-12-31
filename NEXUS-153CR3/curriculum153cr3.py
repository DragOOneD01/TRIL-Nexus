"""NEXUS-153CR3 curriculum wrapper: reuses read-only 153C real-language parser
and adds a salted deterministic train/dev/sealed split so the new sealed eval
was never observed in 153C/153CR2.
"""

from hashlib import sha256
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for extra in (str(ROOT / 'NEXUS-153CR2'),):
    if extra not in sys.path:
        sys.path.insert(1, extra)

import real_curriculum153c as base  # read-only 153C/CR2 parser

# Re-export read-only parser helpers used by run.py (wrapper only adds split).
build_corpus = base.build_corpus
parse_real_row = base.parse_real_row
split_manifest = base.split_manifest


def split_rows_salted(rows, salt='NEXUS-153CR3', dev_ratio=0.10,
                      sealed_ratio=0.10):
    train, dev, sealed = [], [], []
    for row in rows:
        digest = sha256(
            f"{salt}:{row['normalized_hash']}".encode('utf-8')).hexdigest()
        bucket = int(digest[:8], 16) / float(1 << 32)
        if bucket < sealed_ratio:
            sealed.append(row)
        elif bucket < sealed_ratio + dev_ratio:
            dev.append(row)
        else:
            train.append(row)
    if not train or not dev or not sealed:
        raise RuntimeError('salted split produced empty partition')
    return dict(train=train, dev=dev, sealed_eval=sealed)


def selfcheck():
    rows = []
    for index in range(100):
        rows.append(dict(
            normalized_hash=sha256(str(index).encode()).hexdigest(),
            question_sha256=sha256(f'q{index}'.encode()).hexdigest(),
            root_op='add'))
    splits = split_rows_salted(rows)
    hashes = [set(r['question_sha256'] for r in splits[name])
              for name in ('train', 'dev', 'sealed_eval')]
    checks = dict(
        base_selfcheck=bool(base.selfcheck()['all_ok']),
        nonempty=bool(all(len(splits[name]) > 0
                          for name in ('train', 'dev', 'sealed_eval'))),
        disjoint=bool(not (hashes[0] & hashes[1])
                      and not (hashes[0] & hashes[2])
                      and not (hashes[1] & hashes[2])),
        deterministic=bool(
            split_rows_salted(rows)['sealed_eval'][0]['question_sha256']
            == splits['sealed_eval'][0]['question_sha256']),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
