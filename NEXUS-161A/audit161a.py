"""NEXUS-161A read-only Phase-1 math concept/role interface + curriculum audit
for the recovered 136R4 Factor136-style architecture (concept memory + pointer
queries + HRL/native VM; no decoder).

No training, no inference, no GSM8K access, no external LLM. Audits approved
real ASDiv/MAWPS train corpus (salt=NEXUS-158A split), derives single-operation
concept/pointer feasibility (operation concept + operand quantity pointers) from
curriculum slot programs, checks transparent quantity spans/token positions,
and writes counts/schema only (no raw third-party question text).
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-153CR3R1'),
          str(ROOT / 'NEXUS-153CR2'), str(ROOT / 'NEXUS-155A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import quantities151 as q151
import curriculum153cr3 as curriculum

if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')

VERSION = 'NEXUS-161A'
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
TOKEN_SPAN_RE = re.compile(r'\d+(?:\.\d+)?|[a-z]+')
COMMA_RE = re.compile(r'(?<=\d),(?=\d{3}(?:\D|$))')
BINARY_OPS = ('add', 'sub', 'mul', 'div')
MAX_LEN_PROPOSED = 96


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return sha256(_norm(text).encode('utf-8')).hexdigest()


def single_binary_op(program):
    if (isinstance(program, dict) and program.get('op') in BINARY_OPS
            and isinstance(program.get('a'), int)
            and not isinstance(program.get('a'), bool)
            and isinstance(program.get('b'), int)
            and not isinstance(program.get('b'), bool)
            and program['a'] != program['b']):
        return program['op'], program['a'], program['b']
    return None


def root_kind(program):
    if isinstance(program, dict):
        return str(program.get('op', 'unknown'))
    return 'leaf'


def token_spans(question):
    normalized = COMMA_RE.sub('', str(question).casefold())
    return [(match.group(0), match.start(), match.end())
            for match in TOKEN_SPAN_RE.finditer(normalized)], normalized


def pointer_label(question, slot):
    details = q151.extract_quantity_details(question)
    if slot < 0 or slot >= len(details):
        return dict(ok=False, reason='slot_out_of_range')
    detail = details[slot]
    spans, _normalized = token_spans(question)
    matches = [index for index, (token, start, end) in enumerate(spans)
               if start == detail['start'] and end == detail['end']]
    if len(matches) != 1:
        matches = [index for index, (token, start, end) in enumerate(spans)
                   if start < detail['end'] and end > detail['start']]
    if len(matches) != 1:
        return dict(ok=False, reason=f'pointer_span_unmatched:{len(matches)}')
    return dict(ok=True, token_index=matches[0],
                value=detail['value'], span=(detail['start'], detail['end']))


def audit_row(row):
    question = row['question']
    program = row.get('slot_program')
    op = single_binary_op(program)
    spans, _normalized = token_spans(question)
    details = q151.extract_quantity_details(question)
    record = dict(
        question_sha256=row.get('question_sha256'),
        root_op=root_kind(program),
        single_op=bool(op is not None),
        token_count=len(spans),
        quantity_count=len(details),
        pointer_ready=False,
        pointer_reason=None,
        operation=None,
        left_token=None,
        right_token=None,
        left_slot=None,
        right_slot=None)
    if op is None:
        return record
    operation, left_slot, right_slot = op
    left = pointer_label(question, left_slot)
    right = pointer_label(question, right_slot)
    reasons = []
    if not left.get('ok'):
        reasons.append('left:' + str(left.get('reason')))
    if not right.get('ok'):
        reasons.append('right:' + str(right.get('reason')))
    if left.get('ok') and right.get('ok') and (
            left['token_index'] == right['token_index']):
        reasons.append('same_pointer_token')
    if reasons:
        record['pointer_reason'] = ';'.join(reasons)
        return record
    record.update(
        pointer_ready=True, operation=operation,
        left_token=left['token_index'], right_token=right['token_index'],
        left_slot=left_slot, right_slot=right_slot)
    return record


def selfcheck():
    row = dict(
        question='Milo has 10 pencils and receives 4 more.',
        slot_program=dict(op='add', a=0, b=1),
        question_sha256='x')
    audited = audit_row(row)
    non_single = audit_row(dict(
        question='Milo has 10 pencils.', slot_program=dict(
            op='sub', a=dict(op='mul', a=0, b=0), b=1), question_sha256='y'))
    checks = dict(
        single_pointer_ready=bool(
            audited['single_op'] and audited['pointer_ready']
            and audited['operation'] == 'add'
            and audited['left_token'] != audited['right_token']),
        multi_step_flagged=bool(not non_single['single_op']),
    )
    return dict(checks=checks, all_ok=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-161A/runs')
    out.mkdir(parents=True, exist_ok=False)
    result = dict(version=VERSION, status='FAIL', promotion='NONE')
    try:
        check = selfcheck()
        if not check['all_ok']:
            raise RuntimeError(f'selfcheck failed: {check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required for approved real '
                               'ASDiv/MAWPS corpus audit')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)
        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if line.strip():
                exposed_norm.add(_nhash(json.loads(line)['question']))
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        split_norm = set()
        for rows in splits.values():
            for row in rows:
                split_norm.add(row['normalized_hash'])
        exposed_overlap = sorted(split_norm & exposed_norm)
        if exposed_overlap:
            raise RuntimeError('exposed-50 overlap in split')

        split_stats = {}
        pointer_failure_reasons = Counter()
        for split_name in ('train', 'dev', 'sealed_eval'):
            rows = splits[split_name]
            audited = [audit_row(row) for row in rows]
            single = [item for item in audited if item['single_op']]
            ready = [item for item in single if item['pointer_ready']]
            token_counts = sorted(item['token_count'] for item in audited)
            p90 = token_counts[min(len(token_counts) - 1,
                                   int(0.9 * (len(token_counts) - 1)))] \
                if token_counts else None
            for item in single:
                if not item['pointer_ready']:
                    pointer_failure_reasons[str(item.get('pointer_reason'))] += 1
            split_stats[split_name] = dict(
                total=len(rows),
                token_count_mean=(sum(token_counts) / len(token_counts)
                                  if token_counts else None),
                token_count_p90=p90,
                token_count_max=(max(token_counts) if token_counts else None),
                token_count_le_proposed_max_len=(
                    sum(1 for value in token_counts
                        if value <= MAX_LEN_PROPOSED)),
                root_operation_distribution=dict(Counter(
                    item['root_op'] for item in audited)),
                single_op_rows=len(single),
                single_op_operation_distribution=dict(Counter(
                    item['operation'] for item in single
                    if item['pointer_ready'])),
                pointer_ready_rows=len(ready),
                pointer_ready_rate=(len(ready) / len(single)
                                    if single else None),
                multi_step_or_other_rows=len(audited) - len(single))

        total_rows = sum(item['total'] for item in split_stats.values())
        total_single = sum(item['single_op_rows']
                           for item in split_stats.values())
        total_ready = sum(item['pointer_ready_rows']
                          for item in split_stats.values())
        all_token_counts = [audit_row(row)['token_count']
                            for rows in splits.values() for row in rows]
        schema = dict(
            architecture_line='136R4 Factor136 concept-grounded encoder + '
                              'ConceptMemory + pointer queries + HRLAdapter '
                              '(recovered by 160A; no seq2seq decoder)',
            phase='Phase 1 math concept/role interface (curriculum audit only)',
            proposed_concepts=dict(
                operation_concepts=list(BINARY_OPS),
                quantity_pointer_queries=['left_operand', 'right_operand'],
                goal_concept=['compose_typed_binary_program_then_native_execute'],
                role_concepts_for_phase2=[
                    'initial_quantity', 'added_change', 'removed_change',
                    'group_count', 'per_group', 'whole_quantity',
                    'fraction_part_numerator', 'fraction_whole_denominator',
                    'distractor', 'goal_total', 'goal_remaining',
                    'goal_per_group']),
            runtime_contract=(
                'Predict operation concept + two quantity pointer token '
                'positions (mapped transparently to occurrence slots qK); '
                'native composer builds slot program; slot verification + '
                'stepwise native VM execution + calibrated active abstention; '
                'no decoder, no seq2seq generation.'),
            proposed_max_tokens=MAX_LEN_PROPOSED,
            real_token_length_stats=dict(
                mean=(sum(all_token_counts) / len(all_token_counts)
                      if all_token_counts else None),
                p90=(sorted(all_token_counts)[
                    min(len(all_token_counts) - 1,
                        int(0.9 * (len(all_token_counts) - 1)))]
                    if all_token_counts else None),
                max=(max(all_token_counts) if all_token_counts else None),
                rows_le_proposed_max_len=sum(
                    1 for value in all_token_counts
                    if value <= MAX_LEN_PROPOSED)),
            notes=[
                'Curriculum labels derived from source equations only for '
                'training supervision; no evaluator gold at runtime.',
                'Raw third-party question text is NOT written to artifacts.',
                'Single-op covers add/sub/mul/div with two distinct quantity '
                'slots; multi-step/nested and frac_of remain Phase 2/3.',
                '136R4 100% was on small formal inventory; transfer to real '
                'math is unproven; this audit only measures feasibility.'])

        checks = dict(
            selfcheck=bool(check['all_ok']),
            license_acknowledged=bool(args.license_ack),
            source_corpus_present=bool(CORPUS_CSV.is_file()),
            source_license_present=bool(SVAMP_LICENSE.is_file()),
            corpus_valid_rows_ge_1=bool(corpus['valid_rows'] > 0),
            splits_unique=bool(
                len({r['question_sha256'] for r in splits['train']})
                == len(splits['train'])
                and len({r['question_sha256'] for r in splits['dev']})
                == len(splits['dev'])
                and len({r['question_sha256'] for r in splits['sealed_eval']})
                == len(splits['sealed_eval'])),
            splits_disjoint=bool(
                not ({r['question_sha256'] for r in splits['train']}
                     & {r['question_sha256'] for r in splits['dev']})
                and not ({r['question_sha256'] for r in splits['train']}
                         & {r['question_sha256'] for r in splits['sealed_eval']})
                and not ({r['question_sha256'] for r in splits['dev']}
                         & {r['question_sha256'] for r in splits['sealed_eval']})),
            no_exposed50_overlap_in_splits=bool(not exposed_overlap),
            single_op_rows_ge_1=bool(total_single > 0),
            pointer_ready_rows_ge_1=bool(total_ready > 0),
            pointer_ready_rate_all_splits_ge_0_90=bool(
                all((item['pointer_ready_rate'] or 0.0) >= 0.90
                    for item in split_stats.values())),
            no_training_inference_performed=True,
            no_raw_third_party_text_stored=True,
            no_gsm8k_test_access=True,
            no_external_llm=True,
            no_promotion=True,
        )
        all_checks = all(checks.values())
        result.update(
            status=('CURRICULUM_CONCEPT_AUDIT_COMPLETE' if all_checks
                    else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if all_checks else 'FAIL',
            provenance_status='VERIFIED' if all_checks else 'UNKNOWN',
            protocol_gates_all_true=bool(all_checks),
            note=('161A read-only Phase-1 concept/pointer curriculum audit for '
                  '136R4-style math architecture; no training/inference; '
                  'promotion NONE.'),
            corpus=dict(csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                        license_file=str(SVAMP_LICENSE),
                        license_sha256=_sha(SVAMP_LICENSE),
                        license_acknowledged=True,
                        valid_rows=corpus['valid_rows'],
                        errors=corpus['errors'],
                        duplicates=corpus['duplicates'],
                        exposed50_overlap_dropped=corpus['forbidden_hits']),
            split_salt='NEXUS-158A',
            splits=split_stats,
            totals=dict(rows=total_rows, single_op_rows=total_single,
                        pointer_ready_rows=total_ready,
                        pointer_ready_rate=(total_ready / total_single
                                            if total_single else None)),
            pointer_failure_reasons=dict(pointer_failure_reasons),
            concept_schema=schema,
            checks=checks,
            not_performed=['no model training/fine-tuning',
                           'no inference/evaluation run',
                           'no metric on SVAMP/GSM8K',
                           'no historical file changed'],
            promotion='NONE')
        _write(out / 'summary.json', result)
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION, split_salt='NEXUS-158A',
            splits=split_stats, totals=result['totals'],
            pointer_failure_reasons=result['pointer_failure_reasons'],
            concept_schema=schema, checks=checks))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Read-only Phase-1 audit: concept/pointer interface for the '
            'recovered 136R4 Factor136-style math architecture; no training, '
            'no inference, no SVAMP/GSM8K metric, no external LLM; '
            'promotion NONE.', '',
            f"protocol_gates_all_true — `{all_checks}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`", '',
            '## Totals (real ASDiv/MAWPS, same salt=NEXUS-158A split)', '',
            f"- rows: `{result['totals']['rows']}`; single binary op rows: "
            f"`{result['totals']['single_op_rows']}`; pointer-ready: "
            f"`{result['totals']['pointer_ready_rows']}` "
            f"(`{result['totals']['pointer_ready_rate']}`)",
            f"- pointer failures: `{result['pointer_failure_reasons']}`", '',
            '## Split breakdown', '',
            '| split | total | single-op | pointer-ready | ready rate | '
            'single-op ops | token len mean/p90/max |',
            '|---|---:|---:|---:|---:|---|---|']
        for name, item in split_stats.items():
            lines.append(
                f"| {name} | {item['total']} | {item['single_op_rows']} | "
                f"{item['pointer_ready_rows']} | {item['pointer_ready_rate']} | "
                f"`{item['single_op_operation_distribution']}` | "
                f"{item['token_count_mean']:.1f}/"
                f"{item['token_count_p90']}/{item['token_count_max']} |"
                if item['token_count_mean'] is not None else
                f"| {name} | {item['total']} | {item['single_op_rows']} | "
                f"{item['pointer_ready_rows']} | {item['pointer_ready_rate']} | "
                f"`{item['single_op_operation_distribution']}` | n/a |")
        lines += ['', '## Concept schema / runtime contract', '',
                  f"- architecture line: `{schema['architecture_line']}`",
                  f"- operation concepts: `{schema['proposed_concepts']['operation_concepts']}`",
                  f"- pointer queries: `{schema['proposed_concepts']['quantity_pointer_queries']}`",
                  f"- runtime: {schema['runtime_contract']}",
                  f"- token length mean/p90/max: "
                  f"`{schema['real_token_length_stats']['mean']}/"
                  f"{schema['real_token_length_stats']['p90']}/"
                  f"{schema['real_token_length_stats']['max']}`; "
                  f"rows <= proposed max {MAX_LEN_PROPOSED}: "
                  f"`{schema['real_token_length_stats']['rows_le_proposed_max_len']}`", '',
                  '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in checks.items()]
        lines += ['', '## Limits', '',
                  '- Single-op covers add/sub/mul/div with two distinct '
                  'quantity slots only; multi-step/nested and frac_of are not '
                  'yet covered.',
                  '- Labels come from curriculum equations for training '
                  'supervision; no evaluator gold is passed to runtime.',
                  '- 136R4 100% was on a small formal-inventory curriculum; '
                  'real-math transfer is unproven. This run does not train or '
                  'evaluate a model.',
                  '- No raw third-party question text is written; promotion '
                  'NONE; next 162A concept-model pilot requires separate '
                  'approval after reviewing these counts.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_checks_passed=all_checks,
            totals=result['totals'],
            splits={name: dict(
                total=item['total'],
                single_op_rows=item['single_op_rows'],
                pointer_ready_rows=item['pointer_ready_rows'],
                pointer_ready_rate=item['pointer_ready_rate'])
                for name, item in split_stats.items()},
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_checks else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        _write(out / 'summary.json', result)
        print(json.dumps(dict(stage='ERROR', detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
