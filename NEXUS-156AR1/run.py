"""NEXUS-156AR1 owner entry: hybrid synthesis pilot (native-only vs explicit
cvc5/Stitch tools) on public structured evidence graphs + raw-language
regression through frozen 152C evidence extractor.

R1 syntax fix: selfcheck dict in copied synthesis156a.py had a missing ')' in
the sexpr string literal and an extra ')' at the end (unmatched at old line
356). Logic unchanged; fresh output folder required.

No training/weight updates. Arm A synthesizes slot programs directly from
public evidence graphs with transparent native backtracking, then frozen 152B
J1-J8 justification + native execution. Arm B adds optional explicit cvc5
formal equivalence checks and Stitch abstraction discovery/compression on a
separate library curriculum corpus (reported as external tools, never hidden
runtime solvers). Raw-language regression reuses frozen 152C extractor for both
arms. No SVAMP challenge training, no GSM8K test, no external LLM; promotion
NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import random
import re
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-152B'),
          str(ROOT / 'NEXUS-152C'), str(ROOT / 'NEXUS-153CR3R1'),
          str(ROOT / 'NEXUS-153CR2'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not (p.replace('\\', '/').endswith('NEXUS-149B'))]

import math_runtime149b
import quantities151 as q151
import charmodel149fr1 as charbase
import evidence152b as evidence_mod
import grounding152b as grounding
import evidence_extractor152c as extractor
import curriculum153cr3 as curriculum
import synthesis156a as synthesis

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(evidence_mod.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B evidence152b was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(extractor.__file__).resolve().parent.name != 'NEXUS-152C':
    raise RuntimeError('152C evidence_extractor152c was not loaded')
if Path(curriculum.__file__).resolve().parent.name != 'NEXUS-153CR3R1':
    raise RuntimeError('153CR3R1 curriculum153cr3 was not loaded')
if Path(synthesis.__file__).resolve().parent.name != 'NEXUS-156AR1':
    raise RuntimeError('156AR1 synthesis156a was not loaded')

import torch

VERSION = 'NEXUS-156AR1'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
EXTRACTOR_CKPT = ROOT / 'NEXUS-152C/runs/raw-evidence-v1/models/evidence152c.pt'
EXTRACTOR_SHA = (
    '827db0563d38301ff94275fde80c296a4125f8a70e1cf27bdd1b1078f9d5be70')
CORPUS_CSV = (
    ROOT / 'external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv')
SVAMP_JSON = ROOT / 'external/real-datasets/SVAMP/SVAMP.json'
SVAMP_LICENSE = ROOT / 'external/real-datasets/SVAMP/LICENSE'
GSM_Q = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
GSM_GOLD = ROOT / 'NEXUS-148B/runs/gsm8k-v1/evaluator-gold.json'
PRIOR_NLSYNTH = ROOT / 'NEXUS-151/runs/slot-v1/nlsynth-questions.jsonl'
LINEAGE = (
    ('149fr1', ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt',
     '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054'),
    ('150', ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt',
     'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820'),
    ('151', ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt',
     'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb'),
)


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


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def _parse_gold(raw):
    match = re.search(r'####\s*(-?[\d,]+)', str(raw))
    if not match:
        return None
    try:
        return int(match.group(1).replace(',', ''))
    except ValueError:
        return None


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_156a', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def _load_extractor_model(checkpoint, device):
    ckpt = _torch_load(checkpoint)
    char_vocab = list(ckpt['char_vocab'])
    program_vocab = list(ckpt['program_vocab'])
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(program_vocab),
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    char_index = {char: index for index, char in enumerate(char_vocab)}
    return model, char_vocab, char_index, program_vocab


def _load_prior_nlsynth_hashes():
    if not PRIOR_NLSYNTH.is_file():
        raise FileNotFoundError(PRIOR_NLSYNTH)
    hashes = set()
    for line in PRIOR_NLSYNTH.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        hashes.add(sha256(str(row['question']).encode('utf-8')).hexdigest())
    return hashes


def _evaluate_structured(cases, arm, use_cvc5=False):
    rows = []
    justified_correct = justified_wrong = active = 0
    program_exact = 0
    cvc5_checked = cvc5_equivalent = 0
    status_counts = {}
    per_skill = {}
    synthesis_steps = 0
    for case in cases:
        synth = synthesis.synthesize_native(case['evidence'])
        status = synth['status']
        tokens = synth.get('tokens') or []
        answer = synth.get('answer') if status == grounding.JUSTIFIED else None
        exact = _numeric_equal(answer, case.get('expected_answer'))
        prog_exact = bool(tokens == case.get('slot_tokens'))
        cvc = None
        if use_cvc5 and status == grounding.JUSTIFIED:
            cvc = synthesis.cvc5_verify(case['evidence'], synth.get('program'))
            if cvc.get('checked'):
                cvc5_checked += 1
                if cvc.get('equivalent'):
                    cvc5_equivalent += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        synthesis_steps += int(synth.get('steps') or 0)
        if status == grounding.JUSTIFIED:
            if exact:
                justified_correct += 1
            else:
                justified_wrong += 1
        else:
            active += 1
        skill = case.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, justified_correct=0,
                        justified_wrong=0, active_abstentions=0))
        bucket['total'] += 1
        bucket['justified_correct'] += int(
            status == grounding.JUSTIFIED and exact)
        bucket['justified_wrong'] += int(
            status == grounding.JUSTIFIED and not exact)
        bucket['active_abstentions'] += int(status != grounding.JUSTIFIED)
        if prog_exact:
            program_exact += 1
        rows.append(dict(
            case_id=case.get('case_id'),
            question_sha256=case.get('question_sha256'),
            skill=skill, arm=arm, status=status, tokens=tokens,
            answer=answer, evaluator_gold=case.get('expected_answer'),
            exact_match=exact, program_exact=prog_exact,
            evidence_need=synth.get('evidence_need') or [],
            issues=synth.get('issues') or [],
            synthesis_steps=synth.get('steps'),
            cvc5=cvc))
    total = len(cases)
    return dict(
        rows=rows,
        metrics=dict(
            total=total, justified_correct=justified_correct,
            justified_wrong=justified_wrong, active_abstentions=active,
            passive_abstentions=0,
            exact_accuracy=(justified_correct / total if total else None),
            program_exact=program_exact,
            status_counts=status_counts, per_skill=per_skill,
            mean_synthesis_steps=(synthesis_steps / total if total else None),
            cvc5_checked=cvc5_checked,
            cvc5_equivalent=cvc5_equivalent))


def _evaluate_contrasts(cases, seed=156103):
    rng = random.Random(seed)
    total = accepted = 0
    status_counts = {}
    rows = []
    for case in cases:
        candidates = evidence_mod.contrast_candidates(
            case, rng, max_count=5)
        for candidate in candidates:
            total += 1
            record = grounding.justify(
                case['evidence'], candidate['tokens'])
            status = record['status']
            status_counts[status] = status_counts.get(status, 0) + 1
            if status == grounding.JUSTIFIED:
                accepted += 1
            rows.append(dict(
                case_id=case.get('case_id'),
                question_sha256=case.get('question_sha256'),
                tokens=candidate['tokens'], status=status,
                accepted=status == grounding.JUSTIFIED))
    return dict(
        rows=rows,
        metrics=dict(
            contrast_total=total, contrast_accepted=accepted,
            contrast_false_accept_rate=(accepted / total if total else None),
            status_counts=status_counts))


def _evaluate_gaps(gaps, arm):
    rows = []
    active = false_accepts = need_nonempty = status_match = 0
    status_counts = {}
    for gap in gaps:
        synth = synthesis.synthesize_native(gap['evidence'])
        status = synth['status']
        status_counts[status] = status_counts.get(status, 0) + 1
        needs = list(synth.get('evidence_need') or [])
        abstained = bool(
            status in (grounding.INSUFFICIENT_EVIDENCE,
                       grounding.CONFLICT)
            and needs and synth.get('answer') is None)
        if abstained:
            active += 1
            need_nonempty += 1
        else:
            false_accepts += 1
        if status == gap.get('expected_status'):
            status_match += 1
        rows.append(dict(
            case_id=gap.get('case_id'),
            question_sha256=gap.get('question_sha256'),
            gap_type=gap.get('gap_type'), arm=arm, status=status,
            expected_status=gap.get('expected_status'),
            abstained_active=abstained, evidence_need=needs,
            answer=synth.get('answer')))
    total = len(gaps)
    return dict(
        rows=rows,
        metrics=dict(
            total=total, active_abstentions=active,
            evidence_need_nonempty=need_nonempty,
            status_match=status_match, false_accepts=false_accepts,
            passive_abstentions=0, status_counts=status_counts))


def _eval_raw_rows(rows, model, char_index, evidence_vocab, device):
    out_rows = []
    schema_valid = correct = wrong = active = 0
    status_counts = {}
    per_skill = {}
    evidence_need_counts = {}
    for row in rows:
        question = row['question']
        extraction = extractor.extract_evidence(
            model, char_index, evidence_vocab, question, device)
        schema_ok = bool(extraction.get('ok'))
        if schema_ok:
            schema_valid += 1
            synth = synthesis.synthesize_native(extraction['evidence'])
            status = synth['status']
            tokens = synth.get('tokens') or []
            answer = (synth.get('answer')
                      if status == grounding.JUSTIFIED else None)
            needs = list(synth.get('evidence_need') or [])
            issues = list(synth.get('issues') or [])
        else:
            status = 'abstained_extraction'
            tokens = []
            answer = None
            needs = ['evidence_graph_from_raw_language']
            issues = list(extraction.get('issues') or [])
            synth = None
        exact = _numeric_equal(answer, row.get('expected_answer'))
        if status == grounding.JUSTIFIED and answer is not None:
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
            if not needs:
                needs = ['evidence_need_for_synthesis_from_predicted_graph']
        for need in needs:
            key = str(need).split(':')[0]
            evidence_need_counts[key] = (
                evidence_need_counts.get(key, 0) + 1)
        status_counts[status] = status_counts.get(status, 0) + 1
        skill = row.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, justified_correct=0,
                        justified_wrong=0, active_abstentions=0))
        bucket['total'] += 1
        if status == grounding.JUSTIFIED and answer is not None:
            if exact:
                bucket['justified_correct'] += 1
            else:
                bucket['justified_wrong'] += 1
        else:
            bucket['active_abstentions'] += 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=skill, extraction_schema_ok=schema_ok,
            extraction_issues=extraction.get('issues'),
            status=status, tokens=tokens, answer=answer,
            evaluator_gold=row.get('expected_answer'),
            exact_match=exact, evidence_need=needs, issues=issues))
    total = len(rows)
    return dict(
        rows=out_rows,
        metrics=dict(
            total=total, extraction_schema_valid=schema_valid,
            extraction_schema_valid_rate=(schema_valid / total
                                          if total else None),
            justified_correct=correct, justified_wrong=wrong,
            active_abstentions=active, passive_abstentions=0,
            exact_accuracy=(correct / total if total else None),
            status_counts=status_counts, per_skill=per_skill,
            evidence_need_counts=evidence_need_counts))


def _eval_rows_for_corpus(rows):
    out = []
    for row in rows:
        item = dict(row)
        item['skill'] = row.get('root_op') or 'unknown'
        out.append(item)
    return out


def _eval_rows_for_exposed(exposed_rows, gold_rows):
    return [dict(
        id=row['id'], question=row['question'],
        question_sha256=row['id'], skill='gsm8k_exposed_diagnostic',
        expected_answer=gold_rows.get(row['id'])) for row in exposed_rows]


def _eval_rows_for_svamp(items):
    rows = []
    for item in items:
        body = str(item.get('Body', ''))
        question = str(item.get('Question', ''))
        full = (body + ' ' + question).strip()
        rows.append(dict(
            id=str(item.get('ID')), question=full,
            question_sha256=sha256(full.encode('utf-8')).hexdigest(),
            skill=str(item.get('Type', 'unknown')),
            expected_answer=item.get('Answer')))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--eval-count', type=int, default=64)
    parser.add_argument('--license-ack', action='store_true',
                        help='owner acknowledges license/provenance terms of '
                             'the local ASDiv/MAWPS source corpus')
    parser.add_argument('--skip-raw', action='store_true')
    parser.add_argument('--svamp-limit', type=int, default=0)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-156AR1/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        synth_check = synthesis.selfcheck()
        evidence_check = evidence_mod.selfcheck()
        grounding_check = grounding.selfcheck()
        extractor_check = extractor.selfcheck()
        curriculum_check = curriculum.selfcheck()
        if not synth_check['all_ok']:
            raise RuntimeError(f'synthesis selfcheck failed: {synth_check}')
        if not evidence_check['all_ok']:
            raise RuntimeError(f'evidence selfcheck failed: {evidence_check}')
        if not grounding_check['all_ok']:
            raise RuntimeError(f'grounding selfcheck failed: {grounding_check}')
        if not extractor_check['all_ok']:
            raise RuntimeError(f'extractor selfcheck failed: {extractor_check}')
        if not curriculum_check['all_ok']:
            raise RuntimeError(f'curriculum selfcheck failed: {curriculum_check}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using the '
                               'bundled ASDiv/MAWPS source corpus')
        for path in (EXTRACTOR_CKPT, CORPUS_CSV, SVAMP_LICENSE, GSM_Q,
                     GSM_GOLD):
            if not path.is_file():
                raise FileNotFoundError(path)
        if not _sha(EXTRACTOR_CKPT) == EXTRACTOR_SHA:
            raise RuntimeError('152C extractor checkpoint SHA mismatch')
        external = synthesis.external_status()
        arm_b_ready = bool(
            external['cvc5'].get('available')
            and external['stitch'].get('available'))

        prior_hashes = _load_prior_nlsynth_hashes()
        eval_cases = evidence_mod.build_eval_cases(
            seed=156101, count=args.eval_count, forbidden=prior_hashes)
        eval_hashes = [c['question_sha256'] for c in eval_cases]
        gaps = evidence_mod.build_gap_cases(
            seed=156102, per_type=4,
            forbidden=prior_hashes | set(eval_hashes))
        gap_hashes = [g['question_sha256'] for g in gaps]
        library_cases = evidence_mod.build_eval_cases(
            seed=156100, count=32,
            forbidden=prior_hashes | set(eval_hashes) | set(gap_hashes))
        all_structured_hashes = (
            eval_hashes + gap_hashes
            + [c['question_sha256'] for c in library_cases])
        if len(all_structured_hashes) != len(set(all_structured_hashes)):
            raise RuntimeError('structured eval/gap/library cases overlap')

        arm_a = _evaluate_structured(eval_cases, 'A_native_only',
                                     use_cvc5=False)
        arm_b = _evaluate_structured(eval_cases, 'B_hybrid_explicit_tools',
                                     use_cvc5=bool(
                                         external['cvc5'].get('available')))
        contrasts = _evaluate_contrasts(eval_cases)
        gaps_a = _evaluate_gaps(gaps, 'A_native_only')
        gaps_b = _evaluate_gaps(gaps, 'B_hybrid_explicit_tools')
        library_programs = [
            synthesis.synthesize_native(case['evidence']).get('program')
            for case in library_cases]
        stitch_result = synthesis.stitch_discover(library_programs)

        raw_metrics = None
        raw_rows = {}
        splits_manifest = None
        if not args.skip_raw:
            svamp_items = json.loads(SVAMP_JSON.read_text(encoding='utf-8'))
            if args.svamp_limit and args.svamp_limit > 0:
                svamp_items = svamp_items[:args.svamp_limit]
            svamp_rows = _eval_rows_for_svamp(svamp_items)
            exposed_rows = []
            exposed_norm = set()
            for line in GSM_Q.read_text(encoding='utf-8').splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                exposed_rows.append(row)
                exposed_norm.add(_nhash(row['question']))
            gold_rows = {row['id']: _parse_gold(row.get('gold_raw'))
                         for row in json.loads(
                             GSM_GOLD.read_text(encoding='utf-8'))['cases']}
            exposed_eval_rows = _eval_rows_for_exposed(
                exposed_rows, gold_rows)
            corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
            splits = curriculum.split_rows_salted(
                corpus['rows'], salt='NEXUS-153CR3')
            sealed_eval_rows = _eval_rows_for_corpus(
                splits['sealed_eval'])
            split_norm = set()
            for split_rows in splits.values():
                for split_row in split_rows:
                    split_norm.add(split_row['normalized_hash'])
            exposed_overlap = sorted(split_norm & exposed_norm)
            if exposed_overlap:
                raise RuntimeError('exposed-50 overlap in salted split')
            splits_manifest = curriculum.split_manifest(
                splits, extra=dict(
                    corpus_sha256=_sha(CORPUS_CSV),
                    license_sha256=_sha(SVAMP_LICENSE),
                    split_salt='NEXUS-153CR3',
                    exposed50_overlap_in_splits=len(exposed_overlap)))
            device = torch.device(
                'cuda' if args.device == 'cuda' and torch.cuda.is_available()
                else 'cpu')
            ext_model, _cv, ext_char_index, ext_evidence_vocab = (
                _load_extractor_model(EXTRACTOR_CKPT, device))
            raw_specs = (
                ('svamp_observed', svamp_rows),
                ('exposed50', exposed_eval_rows),
                ('sealed_salted_regression', sealed_eval_rows))
            raw_metrics = {}
            for key, rows in raw_specs:
                evaluated = _eval_raw_rows(
                    rows, ext_model, ext_char_index, ext_evidence_vocab,
                    device)
                raw_rows[key] = evaluated['rows']
                raw_metrics[key] = evaluated['metrics']
                _write(out / f'raw-{key}-results.json', dict(
                    version=VERSION, arm='both_shared_native_synthesis',
                    note=('frozen 152C extractor -> native synthesis -> '
                          '152B justification; no raw question text'),
                    metrics=evaluated['metrics'], rows=evaluated['rows']))

        # Historical integrity / native retention gates.
        lineage = {}
        for label, path, expected in LINEAGE:
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual, expected_sha256=expected,
                unchanged=actual == expected)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = _load_runner()
        from study091r4 import setup
        release, core, base, lexical_fn, family, head = setup(args.device)
        access_emit = lambda event, payload: None
        tests = release.run_architecture(core, base, lexical_fn, family,
                                         access_emit, head)
        native_access = bool(len(tests) == 11
                             and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = ({k: list(v) for k, v in retained.items()} ==
                           dict(inventory=[48, 48], relation=[32, 32],
                                conversation=[28, 28], math=[5, 5],
                                transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())

        target_ok_a = bool(
            arm_a['metrics']['justified_correct'] == arm_a['metrics']['total']
            and arm_a['metrics']['justified_wrong'] == 0)
        target_ok_b = bool(
            arm_b['metrics']['justified_correct'] == arm_b['metrics']['total']
            and arm_b['metrics']['justified_wrong'] == 0)
        gates = dict(
            synthesis_selfcheck=bool(synth_check['all_ok']),
            evidence_selfcheck=bool(evidence_check['all_ok']),
            grounding_selfcheck=bool(grounding_check['all_ok']),
            extractor_selfcheck=bool(extractor_check['all_ok']),
            curriculum_selfcheck=bool(curriculum_check['all_ok']),
            license_acknowledged=bool(args.license_ack),
            frozen_extractor_checkpoint_integrity=bool(
                _sha(EXTRACTOR_CKPT) == EXTRACTOR_SHA),
            structured_cases_disjoint=bool(
                len(all_structured_hashes) == len(set(all_structured_hashes))),
            arm_a_native_only_executed=bool(arm_a['metrics']['total'] > 0),
            arm_a_structured_targets_100=bool(target_ok_a),
            arm_a_no_structured_wrong=bool(
                arm_a['metrics']['justified_wrong'] == 0),
            arm_b_structured_executed=bool(arm_b['metrics']['total'] > 0),
            arm_b_structured_targets_100=bool(target_ok_b),
            arm_b_no_structured_wrong=bool(
                arm_b['metrics']['justified_wrong'] == 0),
            arm_b_external_tools_available=bool(arm_b_ready),
            cvc5_verification_reported=bool(
                not external['cvc5'].get('available')
                or arm_b['metrics']['cvc5_checked'] > 0),
            stitch_discovery_reported=bool(
                stitch_result.get('available')
                and stitch_result.get('corpus_size', 0) > 0),
            contrast_zero_false_accepts=bool(
                contrasts['metrics']['contrast_accepted'] == 0),
            gaps_active_abstention_with_evidence_need=bool(
                gaps_a['metrics']['active_abstentions']
                == gaps_a['metrics']['total']
                and gaps_b['metrics']['active_abstentions']
                == gaps_b['metrics']['total']
                and gaps_a['metrics']['false_accepts'] == 0
                and gaps_b['metrics']['false_accepts'] == 0),
            no_training_performed=True,
            official_gsm8k_test_not_accessed=True,
            no_gsm8k_training_data_used=True,
            no_svamp_challenge_training=True,
            no_external_llm=True,
            exposed50_regression_reported=bool(
                raw_metrics is not None and 'exposed50' in raw_metrics),
            svamp_regression_reported=bool(
                raw_metrics is not None and 'svamp_observed' in raw_metrics),
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True,
        )
        all_gates = all(gates.values())
        capability = 'PARTIAL' if (
            target_ok_a and target_ok_b) else 'FAIL'
        result.update(
            status=('HYBRID_SYNTHESIS_PILOT_COMPLETE' if all_gates
                    else 'PARTIAL_OR_INCOMPLETE'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('Hybrid symbolic synthesis pilot: arm A native-only vs arm B '
                  'explicit cvc5/Stitch tools on public structured evidence '
                  'graphs; raw-language regression via frozen 152C extractor; '
                  'no training; promotion NONE.'),
            external_tools=external,
            structured=dict(
                eval_count=len(eval_cases), gap_count=len(gaps),
                library_count=len(library_cases),
                arm_a=arm_a, arm_b=arm_b, contrasts=contrasts,
                gaps_a=gaps_a, gaps_b=gaps_b,
                stitch_library_discovery=stitch_result),
            raw_regression=(dict(metrics=raw_metrics) if raw_metrics else None),
            splits=splits_manifest,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))

        _write(out / 'structured-eval-results.json', dict(
            version=VERSION, arm_a=arm_a, arm_b=arm_b,
            contrasts=contrasts, gaps_a=gaps_a, gaps_b=gaps_b,
            stitch_library_discovery=stitch_result))
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            ('Hibrid: sinteză nativă din graf de dovezi publice + verificare '
             'nativă; armă B cu cvc5/Stitch explicite; regresie limbaj brut '
             'prin extractorul frozen 152C. Fără antrenament; fără GSM8K test; '
             'fără LLM extern; promotion NONE.'), '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}` "
            '(protocol success is not a capability PASS)',
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## External tools', '',
            f"- cvc5: `{external['cvc5']}`",
            f"- stitch_core: `{external['stitch']}`",
            f"- stitch discovery: `{stitch_result.get('abstraction_count')}` "
            'abstracții pe corpusul bibliotecă (separat de eval)', '',
            '## Structured public-evidence synthesis', '',
            f"- **Arm A native-only**: `{arm_a['metrics']}`",
            f"- **Arm B hybrid explicit tools**: `{arm_b['metrics']}`",
            f"- **Contrast rejection**: `{contrasts['metrics']}`",
            f"- **Gap probes A**: `{gaps_a['metrics']}`",
            f"- **Gap probes B**: `{gaps_b['metrics']}`", '',
            '## Raw-language regression (frozen 152C extractor, observed sets)', '',
            ]
        if raw_metrics:
            for key, metrics in raw_metrics.items():
                lines.append(f"- **{key}**: `{metrics}`")
        else:
            lines.append('- skipped (`--skip-raw`)')
        lines += ['', '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- Arm A/B structured evaluate SINTEZA din grafuri de dovezi publice (specificație dată), nu grounding din limbaj brut; grounding-ul rămâne separat și este raportat prin regresia raw cu extractorul 152C.',
                  '- cvc5/Stitch sunt unelte externe explicite (BSD-3/MIT), folosite pentru verificare/abstractizare cu atribuire; nu sunt runtime solver ascuns și nu sunt declarate cogniție nativă. Dacă lipsesc, arm B e raportată incompletă.',
                  '- SVAMP/exposed-50/salted split sunt observate (regresie), nu unseen; testul oficial GSM8K rămâne sigilat; `promotion = NONE`; audit semantic uman în așteptare.', '']
        (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                       newline='\n')
        _write(out / 'summary.json', result)
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={p.name: _sha(p) for p in HERE.iterdir()
                    if p.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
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
            capability_result=result['capability_result'],
            provenance_status=result['provenance_status'],
            arm_a_correct=arm_a['metrics']['justified_correct'],
            arm_a_wrong=arm_a['metrics']['justified_wrong'],
            arm_b_correct=arm_b['metrics']['justified_correct'],
            arm_b_wrong=arm_b['metrics']['justified_wrong'],
            svamp_correct=(raw_metrics['svamp_observed']['justified_correct']
                           if raw_metrics else None),
            svamp_wrong=(raw_metrics['svamp_observed']['justified_wrong']
                         if raw_metrics else None),
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0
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
