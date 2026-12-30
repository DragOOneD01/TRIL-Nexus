"""NEXUS-149C training curriculum: expanded independent general math data.

Built only from the independent NEXUS-149BR1 general math generator; excludes
all 149B hashes (including the frozen 149B exam) from training/dev. Never
accesses GSM8K train/test data.
"""

from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
# R2 fix: fixed 149BR1 modules MUST precede old 149B modules on sys.path.
for extra in (ROOT / 'NEXUS-149B', ROOT / 'NEXUS-149BR1'):
    if str(extra) not in sys.path:
        sys.path.insert(1, str(extra))
if str(ROOT / 'NEXUS-149BR1') not in sys.path[:2]:
    sys.path.insert(0, str(ROOT / 'NEXUS-149BR1'))

import curriculum149b as base
import math_runtime149b as math_rt


def build_training_data(train_count=1400, dev_count=140):
    base_data = base.build_curriculum()
    forbidden = {r['question_sha256']
                 for split in ('train', 'dev', 'exam')
                 for r in base_data[split]}

    def generate(seed, count):
        rng = random.Random(seed)
        rows = []
        attempts = 0
        while len(rows) < count:
            attempts += 1
            if attempts > count * 300:
                raise RuntimeError('cannot generate unique curriculum rows')
            row = base.GENERATORS[attempts % len(base.GENERATORS)](rng)
            if row['question_sha256'] in forbidden:
                continue
            forbidden.add(row['question_sha256'])
            rows.append(row)
        return rows

    train = generate(149101, train_count)
    dev = generate(149102, dev_count)
    exam = base_data['exam']
    all_hashes = [r['question_sha256'] for r in train + dev + exam]
    return dict(
        train=train, dev=dev, exam=exam,
        counts=dict(train=len(train), dev=len(dev), exam=len(exam)),
        hashes_unique=len(all_hashes) == len(set(all_hashes)),
        exam_from_149b=True,
        independent_of_gsm8k=True,
        excluded_149b_hashes=len({r['question_sha256']
                                 for split in ('train', 'dev', 'exam')
                                 for r in base_data[split]}))


def gold_answer(program):
    return math_rt.execute(program)['answer']
