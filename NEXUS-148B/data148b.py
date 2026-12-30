"""NEXUS-148B data preparation/scoring helpers (GSM8K diagnostic).

Evaluator-only gold parsing; runtime question file contains only id/question.
No test split download/open in this module.
"""

from hashlib import sha256
import json
from pathlib import Path
import re


TRAIN_URL = ('https://raw.githubusercontent.com/openai/grade-school-math/'
             'master/grade_school_math/data/train.jsonl')
EXPECTED_TRAIN_ROWS = 7473
DIAGNOSTIC_COUNT = 50
GOLD_RE = re.compile(r'####\s*(-?[\d,]+)')


def sha256_bytes(data):
    return sha256(data).hexdigest()


def parse_rows(data):
    rows = []
    for line in data.decode('utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or 'question' not in row or 'answer' not in row:
            raise ValueError('malformed GSM8K row')
        rows.append(row)
    return rows


def select_diagnostic(rows, count=DIAGNOSTIC_COUNT):
    ordered = sorted(
        rows,
        key=lambda row: (
            sha256(str(row['question']).encode('utf-8')).hexdigest(),
            str(row['question'])))
    selected = ordered[:count]
    out = []
    for idx, row in enumerate(selected):
        question = str(row['question'])
        out.append(dict(
            id=f'diag-{idx:03d}',
            question=question,
            question_sha256=sha256(question.encode('utf-8')).hexdigest(),
            gold_raw=str(row['answer'])))
    return out


def parse_gold(answer_text):
    matches = GOLD_RE.findall(str(answer_text or ''))
    if not matches:
        return None
    raw = matches[-1].replace(',', '')
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError:
            return None


def normalize_answer(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else value
    text = str(value).strip().replace(',', '')
    try:
        return int(text)
    except ValueError:
        try:
            f = float(text)
            return int(f) if f.is_integer() else f
        except ValueError:
            return None


def wilson(successes, total, z=1.96):
    if total <= 0:
        return None
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]
