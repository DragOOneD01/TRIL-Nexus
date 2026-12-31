"""NEXUS-153C real-language curriculum builder from approved ASDiv/MAWPS
placeholder-formatted corpus (bundled under external real-datasets).

Renders concrete natural-language questions, maps equation placeholders to
slot-program indices, verifies exact execution vs stored answers, filters
unsupported constant-literal/unsupported rows, deduplicates, excludes exposed
50 GSM8K diagnostic overlaps, and creates deterministic train/dev/sealed-eval
hash splits. No third-party questions are copied into run artifacts.
"""

from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
import random
import re

import quantities151 as q151
import slot_runtime151 as slot_runtime

RAW_RE = re.compile(r'number\d+|\d+(?:\.\d+)?|[a-z]+')
PLACEHOLDER_RE = re.compile(r'number(\d+)')
OPS = {'+': 'add', '-': 'sub', '*': 'mul', '/': 'div'}


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return sha256(_norm(text).encode('utf-8')).hexdigest()


def _format_number(raw):
    text = str(raw).strip()
    try:
        value = float(text)
    except ValueError:
        return text
    if value.is_integer():
        return str(int(value))
    return text


def _parse_equation(tokens, placeholder_slot, position=None, depth=0):
    if position is None:
        position = [0]
    if depth > 32:
        raise ValueError('equation_depth_limit')
    if position[0] >= len(tokens):
        raise ValueError('incomplete_equation')
    token = tokens[position[0]]
    position[0] += 1
    if token in OPS:
        left = _parse_equation(tokens, placeholder_slot, position, depth + 1)
        right = _parse_equation(tokens, placeholder_slot, position, depth + 1)
        return dict(op=OPS[token], a=left, b=right)
    match = re.fullmatch(r'number(\d+)', token)
    if match:
        index = int(match.group(1))
        if index not in placeholder_slot:
            raise ValueError(f'missing_placeholder:{token}')
        slot = placeholder_slot[index]
        if slot < 0 or slot >= q151.SLOT_COUNT:
            raise ValueError(f'slot_out_of_vocab:{slot}')
        return slot
    raise ValueError(f'unsupported_equation_token:{token}')


def parse_real_row(row):
    """Return canonical real-language row or dict(error=reason)."""
    question_raw = str(row.get('Question', '')).strip()
    equation_raw = str(row.get('Equation', '')).strip()
    answer_raw = str(row.get('Answer', '')).strip()
    numbers_raw = str(row.get('Numbers', '')).split()
    if not question_raw or not equation_raw or not answer_raw:
        return dict(error='missing_required_column')
    if not numbers_raw:
        return dict(error='missing_numbers')
    numbers = [_format_number(value) for value in numbers_raw]

    placeholder_slot = {}
    numeric_index = 0
    for match in RAW_RE.finditer(question_raw.casefold()):
        token = match.group(0)
        pm = re.fullmatch(r'number(\d+)', token)
        if pm:
            index = int(pm.group(1))
            if index >= len(numbers):
                return dict(error='placeholder_index_out_of_range')
            if index not in placeholder_slot:
                placeholder_slot[index] = numeric_index
            numeric_index += 1
        elif token[0].isdigit() or token in q151.NUMBER_WORDS:
            numeric_index += 1

    def replace_placeholder(match):
        index = int(match.group(1))
        if index >= len(numbers):
            return match.group(0)
        return numbers[index]

    rendered = PLACEHOLDER_RE.sub(replace_placeholder, question_raw)
    if PLACEHOLDER_RE.search(rendered):
        return dict(error='unresolved_placeholder')
    if not placeholder_slot:
        return dict(error='no_placeholders')

    extracted = q151.extract_quantities(rendered)
    if len(extracted) != numeric_index:
        return dict(error='quantity_extraction_count_mismatch')
    values_fraction = [Fraction(value) for value in extracted]
    for index, slot in placeholder_slot.items():
        if slot >= len(values_fraction):
            return dict(error='placeholder_slot_out_of_range')
        expected_value = Fraction(numbers[index])
        if values_fraction[slot] != expected_value:
            return dict(error='placeholder_value_mapping_mismatch')

    try:
        tokens = equation_raw.split()
        position = [0]
        slot_program = _parse_equation(tokens, placeholder_slot, position)
        if position[0] != len(tokens):
            return dict(error='trailing_equation_tokens')
    except ValueError as exc:
        reason = str(exc)
        prefix = reason.split(':')[0]
        return dict(error=prefix, detail=reason)

    signature = q151.slot_program_signature(slot_program)
    check = slot_runtime.verify_slot_program(
        extracted, slot_program, {signature})
    if not check['ok']:
        return dict(error='slot_verification_failed',
                    detail=';'.join(check['issues']))
    bound = q151.bind_slot_program(slot_program, extracted)
    execution = slot_runtime.execute_bound_stepwise(bound)
    if not execution['ok']:
        return dict(error='slot_execution_failed',
                    detail=';'.join(execution.get('issues') or []))
    try:
        expected_answer = Fraction(answer_raw.replace(',', ''))
    except Exception:
        try:
            expected_answer = Fraction(str(float(answer_raw)))
        except Exception:
            return dict(error='answer_parse_failed')
    actual_answer = Fraction(str(execution['answer']))
    if actual_answer != expected_answer:
        return dict(error='answer_equation_mismatch')

    return dict(
        question=rendered,
        question_sha256=sha256(rendered.encode('utf-8')).hexdigest(),
        normalized_hash=_nhash(rendered),
        slot_program=slot_program,
        slot_tokens=q151.slot_program_tokens(slot_program),
        quantities_values=[str(value) for value in extracted],
        expected_answer=str(execution['answer']),
        root_op=slot_program.get('op') if isinstance(slot_program, dict)
        else 'const',
        source_equation=equation_raw,
        source_numbers=numbers_raw)


def build_corpus(csv_path, forbidden_hashes=(), max_rows=0):
    forbidden = set(forbidden_hashes)
    rows = []
    errors = Counter()
    duplicates = 0
    forbidden_hits = 0
    seen = set()
    with open(csv_path, 'r', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        for row in reader:
            parsed = parse_real_row(row)
            if 'error' in parsed:
                errors[parsed['error']] += 1
                continue
            nh = parsed['normalized_hash']
            if nh in forbidden:
                forbidden_hits += 1
                continue
            if nh in seen:
                duplicates += 1
                continue
            seen.add(nh)
            rows.append(parsed)
            if max_rows and len(rows) >= max_rows:
                break
    return dict(rows=rows, errors=dict(errors), duplicates=duplicates,
                forbidden_hits=forbidden_hits,
                loaded_rows=len(rows) + duplicates + forbidden_hits,
                valid_rows=len(rows))


def split_rows(rows, dev_ratio=0.10, sealed_ratio=0.10):
    train, dev, sealed = [], [], []
    for row in rows:
        digest = row['normalized_hash']
        bucket = int(digest[:8], 16) / float(1 << 32)
        if bucket < sealed_ratio:
            sealed.append(row)
        elif bucket < sealed_ratio + dev_ratio:
            dev.append(row)
        else:
            train.append(row)
    if not train or not dev or not sealed:
        raise RuntimeError('split produced empty partition')
    return dict(train=train, dev=dev, sealed_eval=sealed)


def split_manifest(splits, extra=None):
    data = {}
    for name, rows in splits.items():
        hashes = [row['question_sha256'] for row in rows]
        data[name] = dict(
            count=len(rows), hashes_unique=len(hashes) == len(set(hashes)),
            root_ops=dict(Counter(row['root_op'] for row in rows)))
    data['disjoint_train_dev'] = not (
        {r['question_sha256'] for r in splits['train']}
        & {r['question_sha256'] for r in splits['dev']})
    data['disjoint_train_sealed'] = not (
        {r['question_sha256'] for r in splits['train']}
        & {r['question_sha256'] for r in splits['sealed_eval']})
    data['disjoint_dev_sealed'] = not (
        {r['question_sha256'] for r in splits['dev']}
        & {r['question_sha256'] for r in splits['sealed_eval']})
    if extra:
        data.update(extra)
    return data


def selfcheck():
    sample = dict(
        Question='Milo has number0 pencils and receives number1 more pencils. '
                 'How many pencils does Milo have now?',
        Numbers='5 3', Equation='+ number0 number1', Answer='8.0')
    parsed = parse_real_row(sample)
    constant_row = dict(
        Question='Milo has number0 pencils and gets 0.5 more.',
        Numbers='5', Equation='+ number0 0.5', Answer='5.5')
    constant_parsed = parse_real_row(constant_row)
    mismatch_row = dict(
        Question='Milo has number0 pencils and receives number1 more pencils.',
        Numbers='5 3', Equation='+ number0 number1', Answer='99.0')
    mismatch_parsed = parse_real_row(mismatch_row)
    checks = dict(
        simple_render_and_equation_ok=bool(
            'error' not in parsed
            and parsed['question'] ==
            'Milo has 5 pencils and receives 3 more pencils. '
            'How many pencils does Milo have now?'
            and parsed['slot_tokens'] == ['add', 'q0', 'q1']
            and parsed['expected_answer'] == '8'),
        constant_literal_rejected=bool(
            'error' in constant_parsed
            and 'unsupported_equation_token' in constant_parsed['error']),
        answer_mismatch_rejected=bool(
            'error' in mismatch_parsed
            and mismatch_parsed['error'] == 'answer_equation_mismatch'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
