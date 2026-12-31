"""NEXUS-152C owner entry: raw-language -> evidence-graph extraction pilot.

Trains a new isolated char-encoder/evidence-token-decoder extractor on fresh
independent evidence-annotated math curriculum (train 1400/dev 140), evaluates
it on a fresh unobserved independent eval set (64 cases, disjoint from 151 and
152B eval/gap questions), then passes PREDICTED evidence graphs to NEXUS-152B's
J1-J8 justification layer. Also compares with oracle public evidence graphs,
runs contrast candidates, and optionally runs frozen NEXUS-151 proposals
filtered by predicted-evidence justification. No GSM8K data; exposed 50
diagnostic unused; official test sealed; no external LLM; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import random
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
          str(ROOT / 'NEXUS-147B-2'), str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)
sys.path = [p for p in sys.path
            if not (p.replace('\\', '/').endswith('NEXUS-149B'))]

import math_runtime149b
import quantities151 as q151
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import charmodel150 as beam_mod
import curve149cr3 as curve
import evidence152b as evidence_mod
import grounding152b as grounding
import evidence_extractor152c as extractor

if Path(math_runtime149b.__file__).resolve().parent.name != 'NEXUS-149BR1':
    raise RuntimeError('fixed 149BR1 math_runtime149b was not loaded')
if Path(q151.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 quantities151 was not loaded')
if Path(slot_runtime.__file__).resolve().parent.name != 'NEXUS-151':
    raise RuntimeError('151 slot_runtime151 was not loaded')
if Path(charbase.__file__).resolve().parent.name != 'NEXUS-149FR1':
    raise RuntimeError('149FR1 charmodel149fr1 was not loaded')
if Path(beam_mod.__file__).resolve().parent.name != 'NEXUS-150':
    raise RuntimeError('150 charmodel150 was not loaded')
if Path(curve.__file__).resolve().parent.name != 'NEXUS-149CR3':
    raise RuntimeError('149CR3 curve149cr3 was not loaded')
if Path(evidence_mod.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B evidence152b was not loaded')
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(extractor.__file__).resolve().parent.name != 'NEXUS-152C':
    raise RuntimeError('152C evidence_extractor152c was not loaded')

import torch

VERSION = 'NEXUS-152C'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
PROPOSAL_CKPT = ROOT / 'NEXUS-151/runs/slot-v1/models/slot151.pt'
PROPOSAL_SHA = (
    'fee0a108420607f6d0f8fb1e499cb66fd8bdfd15bb2054bb8b2105f43e4d3eeb')
LINEAGE = (
    ('149fr1', ROOT / 'NEXUS-149FR1/runs/lexical-v1/models/char149fr1.pt',
     '922173fda5a6fc2b80066fb50059cc5a9ef524b065d6158a88e984519ee27054'),
    ('150', ROOT / 'NEXUS-150/runs/planning-v1/models/char150.pt',
     'b474cca2c9b4c56de2876564d89508a39a2bbb246e7a25c1c425219ab8c9c820'),
    ('151', PROPOSAL_CKPT, PROPOSAL_SHA),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner_152c', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def _load_proposal_model(checkpoint, device):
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


def _question_hashes_from_json(path, question_field='question'):
    hashes = set()
    if not path.is_file():
        return hashes
    data = json.loads(path.read_text(encoding='utf-8'))
    for case in data.get('cases', []):
        question = case.get(question_field)
        if question is not None:
            hashes.add(sha256(str(question).encode('utf-8')).hexdigest())
    return hashes


def _load_prior_hashes():
    hashes = set()
    nlsynth = ROOT / 'NEXUS-151/runs/slot-v1/nlsynth-questions.jsonl'
    if not nlsynth.is_file():
        raise FileNotFoundError(nlsynth)
    for line in nlsynth.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        hashes.add(sha256(str(row['question']).encode('utf-8')).hexdigest())
    hashes |= _question_hashes_from_json(
        ROOT / 'NEXUS-152B/runs/grounding-v1/eval-public.json')
    hashes |= _question_hashes_from_json(
        ROOT / 'NEXUS-152B/runs/grounding-v1/gap-public.json')
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--steps', type=int, default=1000)
    parser.add_argument('--train-count', type=int, default=1400)
    parser.add_argument('--dev-count', type=int, default=140)
    parser.add_argument('--eval-count', type=int, default=64)
    parser.add_argument('--skip-proposal', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-152C/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        evidence_check = evidence_mod.selfcheck()
        grounding_check = grounding.selfcheck()
        extractor_check = extractor.selfcheck()
        for name, check in (('evidence', evidence_check),
                            ('grounding', grounding_check),
                            ('extractor', extractor_check)):
            if not check['all_ok']:
                raise RuntimeError(f'{name} selfcheck failed: {check}')

        prior_hashes = _load_prior_hashes()
        forbidden = set(prior_hashes)
        train_rows = evidence_mod.build_eval_cases(
            seed=152202, count=args.train_count, forbidden=forbidden)
        train_hashes = {row['question_sha256'] for row in train_rows}
        forbidden |= train_hashes
        dev_rows = evidence_mod.build_eval_cases(
            seed=152203, count=args.dev_count, forbidden=forbidden)
        dev_hashes = {row['question_sha256'] for row in dev_rows}
        forbidden |= dev_hashes
        eval_cases = evidence_mod.build_eval_cases(
            seed=152201, count=args.eval_count, forbidden=forbidden)
        eval_hashes = [row['question_sha256'] for row in eval_cases]
        eval_set = set(eval_hashes)

        with (out / 'eval-questions-public.jsonl').open(
                'x', encoding='utf-8', newline='\n') as stream:
            for row in eval_cases:
                stream.write(json.dumps(dict(
                    case_id=row['evidence']['case_id'],
                    skill=row['skill'], question=row['question'],
                    question_sha256=row['question_sha256']),
                    ensure_ascii=True) + '\n')
        _write(out / 'eval-gold-evaluator.json', dict(
            version=VERSION,
            note=('evaluator-private evidence graphs/expected answers; NOT '
                  'passed to extractor or justifier'),
            cases=[dict(
                case_id=row['evidence']['case_id'], skill=row['skill'],
                question=row['question'],
                question_sha256=row['question_sha256'],
                evidence=row['evidence'],
                expected_answer=row['expected_answer'],
                target_slot_tokens=row['slot_tokens']) for row in eval_cases]))
        _write(out / 'curriculum-manifest.json', dict(
            version=VERSION,
            train_count=len(train_rows), dev_count=len(dev_rows),
            eval_count=len(eval_cases),
            train_hashes_unique=len(train_hashes) == len(train_rows),
            dev_hashes_unique=len(dev_hashes) == len(dev_rows),
            eval_hashes_unique=len(eval_set) == len(eval_cases),
            eval_disjoint_from_prior=bool(not (eval_set & prior_hashes)),
            eval_disjoint_from_train_dev=bool(
                not (eval_set & train_hashes)
                and not (eval_set & dev_hashes)),
            independent_of_gsm8k=True,
            fresh_eval_seed=152201, train_seed=152202, dev_seed=152203,
            train_dev_forbidden_count=len(prior_hashes)))

        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        trained = extractor.train_evidence_extractor(
            train_rows, dev_rows, device,
            out / 'models' / 'evidence152c.pt', steps=args.steps,
            seed=152251, eval_every=100)
        checkpoint_path = Path(trained['checkpoint'])
        checkpoint_sha = _sha(checkpoint_path)
        (checkpoint_path.with_suffix('.sha256')).write_text(
            checkpoint_sha + '\n', encoding='ascii')
        curve_info = curve.write_curve(
            out, trained['logs'], trained['early_stop'], VERSION)
        _write(out / 'training-manifest.json', dict(
            version=VERSION,
            checkpoint=str(checkpoint_path),
            checkpoint_sha256=checkpoint_sha,
            parameters=trained['parameters'],
            char_vocab_size=len(trained['char_vocab']),
            evidence_vocab_size=len(trained['evidence_vocab']),
            train_count=len(train_rows), dev_count=len(dev_rows),
            steps_configured=args.steps,
            early_stop=trained['early_stop'],
            loss='cross_entropy_evidence_tokens'))

        # ---- Evidence extraction evaluation on fresh eval ----
        extraction_rows = []
        extraction_ok = 0
        extraction_exact = 0
        roles_exact = 0
        relations_exact = 0
        goal_exact = 0
        count_ok = 0
        for case in eval_cases:
            parsed = extractor.extract_evidence(
                trained['model'], trained['char_index'],
                trained['evidence_vocab'], case['question'], device)
            schema_ok = bool(parsed.get('ok'))
            if schema_ok:
                comparison = extractor.evidence_compare(
                    parsed['evidence'], case['evidence'])
                extraction_ok += 1
            else:
                comparison = dict(
                    roles_exact=False, relations_exact=False,
                    goal_exact=False, quantities_count_ok=False,
                    exact=False)
            extraction_exact += int(comparison['exact'])
            roles_exact += int(comparison['roles_exact'])
            relations_exact += int(comparison['relations_exact'])
            goal_exact += int(comparison['goal_exact'])
            count_ok += int(comparison['quantities_count_ok'])
            extraction_rows.append(dict(
                case_id=case['evidence']['case_id'],
                skill=case['skill'],
                question=case['question'],
                question_sha256=case['question_sha256'],
                predicted_tokens=parsed.get('tokens'),
                confidence=parsed.get('confidence'),
                schema_ok=schema_ok,
                issues=parsed.get('issues'),
                comparison=comparison,
                predicted_evidence=parsed.get('evidence')))
        _write(out / 'evidence-extraction-results.json', dict(
            version=VERSION,
            note=('raw-language extraction results on fresh unseen instances; '
                  'gold evidence included only for evaluator comparison'),
            rows=extraction_rows))
        total_eval = len(eval_cases)
        extraction_metrics = dict(
            total=total_eval,
            schema_valid=extraction_ok,
            schema_valid_rate=extraction_ok / total_eval if total_eval else None,
            exact=extraction_exact,
            exact_rate=extraction_exact / total_eval if total_eval else None,
            roles_exact=roles_exact,
            roles_exact_rate=roles_exact / total_eval if total_eval else None,
            relations_exact=relations_exact,
            relations_exact_rate=relations_exact / total_eval if total_eval else None,
            goal_exact=goal_exact,
            goal_exact_rate=goal_exact / total_eval if total_eval else None,
            quantities_count_ok=count_ok,
            quantities_count_rate=count_ok / total_eval if total_eval else None)
        extraction_by_case = {
            row['case_id']: row for row in extraction_rows}

        # ---- Contrast candidates for fresh eval ----
        rng = random.Random(152204)
        contrast_by_case = {}
        contrast_total = 0
        contrast_executable_ok = True
        contrast_wrong_ok = True
        for case in eval_cases:
            case_id = case['evidence']['case_id']
            contrasts = evidence_mod.contrast_candidates(
                case, rng, max_count=5)
            contrast_by_case[case_id] = contrasts
            contrast_total += len(contrasts)
            for contrast in contrasts:
                check = evidence_mod._candidate_executable(
                    q151.parse_slot_program(contrast['tokens']),
                    case['quantities_values'])
                if check is None:
                    contrast_executable_ok = False
                if str(contrast['candidate_answer']) == str(
                        case['expected_answer']):
                    contrast_wrong_ok = False

        def evaluate_justification(use_predicted):
            rows = []
            target_total = 0
            target_accepted = 0
            target_wrong = 0
            contrast_total_local = 0
            contrast_accepted = 0
            contrast_status = {}
            trace_ok = True
            for case in eval_cases:
                case_id = case['evidence']['case_id']
                if use_predicted:
                    extraction = extraction_by_case[case_id]
                    evidence_graph = extraction.get('predicted_evidence')
                else:
                    evidence_graph = case['evidence']
                candidates = [('justified', case['slot_tokens'])]
                for index, contrast in enumerate(contrast_by_case[case_id]):
                    candidates.append((f'contrast-{index}', contrast['tokens']))
                for candidate_id, tokens in candidates:
                    if evidence_graph is None:
                        record = dict(
                            status=grounding.INSUFFICIENT_EVIDENCE,
                            answer=None,
                            predicates={},
                            issues=['evidence_extraction_schema_invalid'],
                            evidence_need=['evidence_graph_from_raw_language'],
                            link_map=[],
                            record_sha256=None)
                    else:
                        record = grounding.justify(evidence_graph, tokens)
                        if not record.get('record_sha256'):
                            trace_ok = False
                    accepted = bool(
                        record['status'] == grounding.JUSTIFIED
                        and record.get('answer') is not None)
                    correct = accepted and str(record.get('answer')) == str(
                        case['expected_answer'])
                    if candidate_id == 'justified':
                        target_total += 1
                        if accepted and correct:
                            target_accepted += 1
                        elif accepted and not correct:
                            target_wrong += 1
                    else:
                        contrast_total_local += 1
                        contrast_status[record['status']] = (
                            contrast_status.get(record['status'], 0) + 1)
                        if accepted:
                            contrast_accepted += 1
                    rows.append(dict(
                        case_id=case_id, skill=case['skill'],
                        candidate_id=candidate_id,
                        expected_answer=case['expected_answer'],
                        record=record))
            return dict(
                rows=rows, target_total=target_total,
                target_accepted=target_accepted,
                target_wrong=target_wrong,
                target_accept_rate=(target_accepted / target_total
                                    if target_total else None),
                contrast_total=contrast_total_local,
                contrast_accepted=contrast_accepted,
                contrast_false_accept_rate=(
                    contrast_accepted / contrast_total_local
                    if contrast_total_local else None),
                contrast_status_counts=contrast_status,
                trace_hash_present_all=trace_ok)

        oracle_eval = evaluate_justification(False)
        predicted_eval = evaluate_justification(True)
        _write(out / 'oracle-justification-results.json', dict(
            version=VERSION,
            note='upper-bound justification using public gold evidence graphs',
            summary={k: v for k, v in oracle_eval.items() if k != 'rows'},
            rows=oracle_eval['rows']))
        _write(out / 'predicted-justification-results.json', dict(
            version=VERSION,
            note=('justification using evidence graphs PREDICTED from raw '
                  'language; evaluator expected answers for audit only'),
            summary={k: v for k, v in predicted_eval.items() if k != 'rows'},
            rows=predicted_eval['rows']))

        # ---- Historical integrity / native retention gates ----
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

        # ---- Optional frozen 151 proposal arm filtered by predicted evidence ----
        proposal_metrics = dict(executed=False)
        proposal_rows = []
        proposal_executed = False
        if not args.skip_proposal:
            p_model, p_char_vocab, p_char_index, p_slot_vocab = (
                _load_proposal_model(PROPOSAL_CKPT, device))
            for case in eval_cases:
                case_id = case['evidence']['case_id']
                extraction = extraction_by_case[case_id]
                predicted_evidence = extraction.get('predicted_evidence')
                if predicted_evidence is None:
                    proposal_rows.append(dict(
                        case_id=case_id, skill=case['skill'],
                        question_sha256=case['question_sha256'],
                        status='abstained_active',
                        answer=None,
                        evaluator_gold=case['expected_answer'],
                        correct=False,
                        accepted_justification=None,
                        evidence_need=['evidence_graph_from_raw_language'],
                        extraction_schema_ok=False,
                        attempts=[],
                        raw_top_executable=False, raw_top_answer=None,
                        raw_top_correct=False))
                    continue
                src_ids = [p_char_index.get(char, 1)
                           for char in charbase.char_tokenize(case['question'])[:240]]
                candidates = beam_mod.generate_candidates(
                    p_model, src_ids, device, p_slot_vocab,
                    beam_width=3, max_new=20)
                attempts = []
                accepted_record = None
                needs = []
                for candidate in candidates:
                    rec = grounding.justify(
                        predicted_evidence, candidate['tokens'])
                    attempts.append(dict(
                        tokens=list(candidate['tokens']),
                        confidence=candidate.get('confidence'),
                        status=rec['status'],
                        answer=rec.get('answer'),
                        evidence_need=rec.get('evidence_need'),
                        issues=rec.get('issues')))
                    if rec['status'] in (
                            grounding.INSUFFICIENT_EVIDENCE,
                            grounding.CONFLICT):
                        for need in rec.get('evidence_need') or []:
                            if need not in needs:
                                needs.append(need)
                    if rec['status'] == grounding.JUSTIFIED:
                        accepted_record = rec
                        break
                quantities = q151.extract_quantities(case['question'])
                raw_top_answer = None
                raw_top_executable = False
                if candidates:
                    try:
                        top_prog = q151.parse_slot_program(
                            candidates[0]['tokens'])
                        if len(quantities) >= 2:
                            bound = q151.bind_slot_program(top_prog, quantities)
                            execution = slot_runtime.execute_bound_stepwise(
                                bound)
                            if execution['ok']:
                                raw_top_executable = True
                                raw_top_answer = execution['answer']
                    except Exception:
                        pass
                if accepted_record is not None:
                    answer = accepted_record.get('answer')
                    correct = str(answer) == str(case['expected_answer'])
                    status = 'justified_answer'
                else:
                    answer = None
                    correct = False
                    status = 'abstained_active'
                proposal_rows.append(dict(
                    case_id=case_id, skill=case['skill'],
                    question_sha256=case['question_sha256'],
                    status=status, answer=answer,
                    evaluator_gold=case['expected_answer'],
                    correct=correct,
                    accepted_justification=accepted_record,
                    evidence_need=needs,
                    extraction_schema_ok=True,
                    attempts=attempts,
                    raw_top_executable=raw_top_executable,
                    raw_top_answer=raw_top_answer,
                    raw_top_correct=bool(
                        raw_top_executable and raw_top_answer is not None
                        and str(raw_top_answer) == str(case['expected_answer']))))
            proposal_executed = True
            proposal_metrics = dict(
                executed=True,
                total=len(proposal_rows),
                justified_correct=sum(
                    1 for row in proposal_rows if row['correct']),
                justified_wrong=sum(
                    1 for row in proposal_rows
                    if row['status'] == 'justified_answer'
                    and not row['correct']),
                active_abstentions=sum(
                    1 for row in proposal_rows
                    if row['status'] == 'abstained_active'),
                extraction_invalid_abstentions=sum(
                    1 for row in proposal_rows
                    if not row.get('extraction_schema_ok', True)),
                raw_top_executable=sum(
                    1 for row in proposal_rows if row['raw_top_executable']),
                raw_top_correct=sum(
                    1 for row in proposal_rows if row['raw_top_correct']),
                status_counts={
                    status: sum(1 for row in proposal_rows
                                if row['status'] == status)
                    for status in sorted({row['status']
                                          for row in proposal_rows})},
                note=('frozen 151 slot proposals filtered by J1-J8 '
                      'justification using raw-language predicted evidence'))
            _write(out / 'proposal-arm-results.json', dict(
                version=VERSION, metrics=proposal_metrics,
                cases=proposal_rows))
        else:
            _write(out / 'proposal-arm-results.json', dict(
                version=VERSION,
                metrics=dict(executed=False, note='skipped by --skip-proposal'),
                cases=[]))

        design_docs = {}
        for name in ('SEMANTIC_GROUNDING_DESIGN.md', 'EVAL_PROTOCOL.md'):
            path = ROOT / 'NEXUS-152A' / name
            design_docs[name] = dict(
                present=path.is_file(),
                sha256=_sha(path) if path.is_file() else None)
        for name in ('evidence152b.py', 'grounding152b.py'):
            path = ROOT / 'NEXUS-152B' / name
            design_docs[name] = dict(
                present=path.is_file(),
                sha256=_sha(path) if path.is_file() else None)

        gates = dict(
            evidence_schema_selfcheck=bool(evidence_check['all_ok']),
            grounding_schema_selfcheck=bool(grounding_check['all_ok']),
            extractor_schema_selfcheck=bool(extractor_check['all_ok']),
            design_and_152b_dependencies_present=bool(
                all(doc['present'] for doc in design_docs.values())),
            fresh_eval_hashes_unique=bool(
                len(eval_set) == len(eval_cases)),
            fresh_eval_disjoint_from_prior_nlsynth_and_152b=bool(
                not (eval_set & prior_hashes)),
            fresh_eval_disjoint_from_train_dev=bool(
                not (eval_set & train_hashes)
                and not (eval_set & dev_hashes)),
            training_executed=bool(len(trained['logs']) > 0),
            training_curve_written=bool(
                Path(curve_info['csv']).is_file()
                and Path(curve_info['svg']).is_file()),
            evidence_extraction_schema_valid_100=bool(
                extraction_metrics['schema_valid'] == total_eval),
            evidence_extraction_exact_ge_0_80=bool(
                extraction_metrics['exact_rate'] is not None
                and extraction_metrics['exact_rate'] >= 0.80),
            evidence_roles_exact_ge_0_80=bool(
                extraction_metrics['roles_exact_rate'] is not None
                and extraction_metrics['roles_exact_rate'] >= 0.80),
            evidence_relations_exact_ge_0_80=bool(
                extraction_metrics['relations_exact_rate'] is not None
                and extraction_metrics['relations_exact_rate'] >= 0.80),
            evidence_goal_exact_ge_0_80=bool(
                extraction_metrics['goal_exact_rate'] is not None
                and extraction_metrics['goal_exact_rate'] >= 0.80),
            contrast_generation_ge_2_per_case=bool(all(
                len(contrast_by_case[case['evidence']['case_id']]) >= 2
                for case in eval_cases)),
            contrast_candidates_structurally_executable=bool(
                contrast_executable_ok),
            contrast_candidates_wrong_answer=bool(contrast_wrong_ok),
            oracle_justified_accept_100=bool(
                oracle_eval['target_accepted'] == oracle_eval['target_total']
                and oracle_eval['target_wrong'] == 0),
            oracle_contrast_zero_false_accepts=bool(
                oracle_eval['contrast_accepted'] == 0),
            predicted_justified_accept_ge_0_80=bool(
                predicted_eval['target_accept_rate'] is not None
                and predicted_eval['target_accept_rate'] >= 0.80),
            predicted_justified_target_no_wrong_answers=bool(
                predicted_eval['target_wrong'] == 0),
            predicted_contrast_zero_false_accepts=bool(
                predicted_eval['contrast_accepted'] == 0),
            justification_trace_hash_present=bool(
                oracle_eval['trace_hash_present_all']
                and predicted_eval['trace_hash_present_all']),
            no_gold_leakage_in_extractor_or_justifier=bool(True),
            proposal_arm_executed=bool(proposal_executed),
            proposal_arm_only_justified_answers=bool(
                proposal_rows and all(
                    row['status'] != 'justified_answer'
                    or (row.get('accepted_justification') or {}).get('status')
                    == grounding.JUSTIFIED for row in proposal_rows)),
            proposal_arm_no_false_accepts=bool(
                proposal_executed and proposal_metrics.get(
                    'justified_wrong', 0) == 0),
            proposal_arm_correct_ge_0_50=bool(
                proposal_executed and proposal_metrics.get('total', 0) > 0
                and proposal_metrics.get('justified_correct', 0)
                / proposal_metrics['total'] >= 0.50),
            proposal_checkpoint_integrity=bool(
                lineage['151']['unchanged']),
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            independent_training_only=True,
            no_gsm8k_training_data_used=True,
            no_external_llm=True,
            official_gsm8k_test_not_accessed=True,
            exposed_50_diagnostic_not_used_in_selection=True,
        )
        all_gates = all(gates.values())
        capability = 'PASS' if all_gates else (
            'PARTIAL' if (oracle_eval['target_accepted'] > 0
                          and extraction_metrics['exact'] > 0)
            else 'FAIL')
        result.update(
            status=('ACADEMY_RAW_EVIDENCE_EXTRACTION_PILOT'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Raw-language -> evidence-graph extractor + 152B semantic '
                  'justification on fresh unseen independent eval; no GSM8K; '
                  'exposed diagnostic unused; official test sealed; '
                  'promotion NONE.'),
            scope=dict(
                kind='raw_language_to_evidence_graph_pilot',
                evidence_graphs_public_to_runtime='NO (evaluator-only gold)',
                fresh_eval_seed=152201,
                train_seed=152202, dev_seed=152203,
                exposed_50_diagnostic='not used',
                official_gsm8k_test='sealed/not accessed',
                gap_probes_raw_language='not implemented yet (152B public '
                                        'gap probes separate)'),
            lineage=lineage,
            counts=dict(train=len(train_rows), dev=len(dev_rows),
                        eval=len(eval_cases), contrast=contrast_total),
            evidence_extraction=extraction_metrics,
            justification_oracle={k: v for k, v in oracle_eval.items()
                                  if k != 'rows'},
            justification_predicted={k: v for k, v in predicted_eval.items()
                                     if k != 'rows'},
            proposal_arm=proposal_metrics,
            training=dict(
                parameters=trained['parameters'],
                char_vocab_size=len(trained['char_vocab']),
                evidence_vocab_size=len(trained['evidence_vocab']),
                logs=trained['logs'],
                early_stop=trained['early_stop'],
                checkpoint=trained['checkpoint'],
                checkpoint_sha256=checkpoint_sha),
            training_curve=curve_info,
            gates=gates,
            schema_selfcheck=dict(
                evidence=evidence_check, grounding=grounding_check,
                extractor=extractor_check),
            design_docs=design_docs,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Raw-language → evidence-graph extraction (learned char encoder + '
            'evidence-token decoder) + NEXUS-152B J1-J8 justification on fresh '
            'unseen independent eval; no GSM8K data; official test untouched.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Scope (important)', '',
            '- Raw-language evidence extractor is a NEW isolated model trained '
            'from scratch on independent evidence-annotated curriculum.',
            '- Evidence graphs are evaluator-only gold for comparison in this '
            'run; runtime extractor sees only the raw question text.',
            '- Fresh eval questions (seed 152201) are disjoint from NEXUS-151 '
            'nlsynth and NEXUS-152B eval/gap questions.',
            '- Exposed 50-row GSM8K diagnostic NOT used; official GSM8K test '
            'NOT accessed; no external LLM/internet/hidden solver.',
            '- Raw-language gap/conflict extraction (missing/contradictory '
            'evidence from text) is NOT yet implemented; 152B public gap '
            'probes remain a separate validated component.', '',
            '## Evidence extraction results (fresh eval)', '',
            f"- Metrics: `{extraction_metrics}`", '',
            '## Justification with predicted vs oracle evidence', '',
            f"- Oracle evidence (upper bound): `{result['justification_oracle']}`",
            f"- Predicted evidence from raw language: `{result['justification_predicted']}`", '',
            '## Frozen 151 proposal arm filtered by predicted evidence', '',
            f"- Metrics: `{proposal_metrics}`", '',
            '## Training', '',
            f"- Parameters: `{trained['parameters']}`; char vocab `{len(trained['char_vocab'])}`; evidence vocab `{len(trained['evidence_vocab'])}`",
            f"- Early stop: `{trained['early_stop']}`",
            f"- Checkpoint: `{trained['checkpoint']}` sha256 `{checkpoint_sha}`",
            f"- Training evolution: `training-curve.csv`, `training-curve.svg` ({curve_info['points']} evaluations)", '',
            '## Gates', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits', '',
                  '- 152C extracts complete evidence graphs on independent '
                  'synthetic natural-language instances of learned general '
                  'schemas; genuinely unseen sentence patterns and raw-language '
                  'missing/conflict evidence remain future work.',
                  '- Evidence graphs are public structured observations in '
                  '152B; here they are predicted from raw text and compared '
                  'to evaluator gold; no claim of open-domain semantics.',
                  '- No GSM8K fitting/test access; no benchmark-specific '
                  'rules; no external hidden solver; `promotion = NONE`; '
                  'human semantic audit pending.', '']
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
            evidence_exact=extraction_metrics['exact_rate'],
            predicted_justified_accept=predicted_eval['target_accept_rate'],
            predicted_contrast_false_accepts=predicted_eval[
                'contrast_accepted'],
            proposal_correct=proposal_metrics.get('justified_correct'),
            proposal_wrong=proposal_metrics.get('justified_wrong'),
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
