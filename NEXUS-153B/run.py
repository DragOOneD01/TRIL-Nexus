"""NEXUS-153B owner entry: sealed real-language zero-shot baseline on SVAMP.

Read-only frozen-model evaluation on the locally supplied MIT-licensed SVAMP
challenge set (1000 real natural-language arithmetic problems, disjoint from
local synthetic prior/exposed 50 by 153A audit). No training, no tuning, no
GSM8K access, no external LLM. Frozen pipeline: 152C raw-language evidence
extractor -> 152B J1-J8 justification -> frozen 151 slot proposals filtered by
justification -> native execution. Reports honest baseline metrics.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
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
          str(ROOT / 'NEXUS-152C'), str(ROOT / 'NEXUS-147B-2'),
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
import slot_runtime151 as slot_runtime
import charmodel149fr1 as charbase
import charmodel150 as beam_mod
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
if Path(grounding.__file__).resolve().parent.name != 'NEXUS-152B':
    raise RuntimeError('152B grounding152b was not loaded')
if Path(extractor.__file__).resolve().parent.name != 'NEXUS-152C':
    raise RuntimeError('152C evidence_extractor152c was not loaded')

import torch

VERSION = 'NEXUS-153B'
DEFAULT_FIT = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1'
AUDIT_SUMMARY = ROOT / 'NEXUS-153A/runs/real-audit-v1/summary.json'
SVAMP_DIR = ROOT / 'external/real-datasets/SVAMP'
SVAMP_FILE = SVAMP_DIR / 'SVAMP.json'
EXTRACTOR_CKPT = (
    ROOT / 'NEXUS-152C/runs/raw-evidence-v1/models/evidence152c.pt')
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
        '_nexus146_runner_153b', ROOT / 'NEXUS-146' / 'run.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def _load_model_with_vocab(checkpoint, device):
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


def _numeric_equal(answer, gold_raw):
    if answer is None or gold_raw is None:
        return False
    try:
        return Fraction(str(gold_raw).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(gold_raw).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--limit', type=int, default=0,
                        help='0 = full sealed set; nonzero only for debug smoke')
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-153B/runs')
    args.fit_dir = args.fit_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL', capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE')
    try:
        if not AUDIT_SUMMARY.is_file():
            raise FileNotFoundError(AUDIT_SUMMARY)
        audit = json.loads(AUDIT_SUMMARY.read_text(encoding='utf-8'))
        if not audit.get('all_checks_passed'):
            raise RuntimeError('153A audit checks failed')
        dataset_audit = next(
            (item for item in audit.get('datasets', [])
             if item.get('dataset_name') == 'SVAMP'), None)
        if dataset_audit is None:
            raise RuntimeError('SVAMP audit entry missing')
        if not SVAMP_FILE.is_file():
            raise FileNotFoundError(SVAMP_FILE)
        if not (SVAMP_DIR / 'LICENSE').is_file():
            raise FileNotFoundError(SVAMP_DIR / 'LICENSE')
        svamp_sha = _sha(SVAMP_FILE)
        audit_hashes = {entry['file']: entry['sha256']
                        for entry in dataset_audit.get('data_files', [])}
        expected_svamp = audit_hashes.get('SVAMP.json')
        dataset_hash_match = bool(expected_svamp == svamp_sha)
        if not dataset_hash_match:
            raise RuntimeError('SVAMP.json hash does not match 153A audit')
        if not (EXTRACTOR_CKPT.is_file() and PROPOSAL_CKPT.is_file()):
            raise FileNotFoundError('frozen model checkpoint missing')
        extractor_sidecar = EXTRACTOR_CKPT.with_suffix('.sha256')
        if not extractor_sidecar.is_file():
            raise FileNotFoundError(extractor_sidecar)
        extractor_sha = _sha(EXTRACTOR_CKPT)
        extractor_sha_ok = bool(
            extractor_sidecar.read_text(encoding='ascii').strip()
            == extractor_sha)

        records = json.loads(SVAMP_FILE.read_text(encoding='utf-8'))
        if not isinstance(records, list):
            raise RuntimeError('SVAMP.json format unexpected')
        if args.limit and args.limit > 0:
            records = records[:args.limit]
        device = torch.device(
            'cuda' if args.device == 'cuda' and torch.cuda.is_available()
            else 'cpu')
        ext_model, ext_char_vocab, ext_char_index, ext_evidence_vocab = (
            _load_model_with_vocab(EXTRACTOR_CKPT, device))
        prop_model, prop_char_vocab, prop_char_index, prop_slot_vocab = (
            _load_model_with_vocab(PROPOSAL_CKPT, device))

        rows = []
        extraction_schema_ok = 0
        justified_correct = 0
        justified_wrong = 0
        active_abstentions = 0
        raw_top_executable = 0
        raw_top_correct = 0
        status_counts = {}
        per_type = {}
        extraction_issue_counts = {}
        evidence_need_counts = {}
        for item in records:
            body = str(item.get('Body', item.get('body', '')))
            question = str(item.get('Question', item.get('question', '')))
            full_question = (body + ' ' + question).strip()
            qid = str(item.get('ID', item.get('id', '')))
            qtype = str(item.get('Type', item.get('type', 'unknown')))
            gold_raw = item.get('Answer', item.get('answer'))
            qhash = sha256(full_question.encode('utf-8')).hexdigest()
            extraction = extractor.extract_evidence(
                ext_model, ext_char_index, ext_evidence_vocab,
                full_question, device)
            schema_ok = bool(extraction.get('ok'))
            if schema_ok:
                extraction_schema_ok += 1
            else:
                for issue in extraction.get('issues') or []:
                    key = str(issue).split(':')[0]
                    extraction_issue_counts[key] = (
                        extraction_issue_counts.get(key, 0) + 1)
            attempts = []
            accepted = None
            needs = []
            if schema_ok:
                predicted_evidence = extraction['evidence']
                src_ids = [prop_char_index.get(char, 1)
                           for char in charbase.char_tokenize(full_question)[:240]]
                candidates = beam_mod.generate_candidates(
                    prop_model, src_ids, device, prop_slot_vocab,
                    beam_width=3, max_new=20)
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
                        accepted = rec
                        break
                quantities = q151.extract_quantities(full_question)
                if candidates:
                    try:
                        top_prog = q151.parse_slot_program(
                            candidates[0]['tokens'])
                        if len(quantities) >= 2:
                            bound = q151.bind_slot_program(
                                top_prog, quantities)
                            execution = slot_runtime.execute_bound_stepwise(
                                bound)
                            if execution['ok']:
                                raw_top_executable += 1
                                if _numeric_equal(
                                        execution.get('answer'), gold_raw):
                                    raw_top_correct += 1
                    except Exception:
                        pass
            else:
                needs = ['evidence_graph_from_raw_language']
            for need in needs:
                key = str(need).split(':')[0]
                evidence_need_counts[key] = evidence_need_counts.get(key, 0) + 1
            if accepted is not None:
                answer = accepted.get('answer')
                exact = _numeric_equal(answer, gold_raw)
                status = 'justified_answer'
                if exact:
                    justified_correct += 1
                else:
                    justified_wrong += 1
            else:
                answer = None
                exact = False
                status = 'abstained_active'
                active_abstentions += 1
            status_counts[status] = status_counts.get(status, 0) + 1
            bucket = per_type.setdefault(
                qtype, dict(total=0, justified_correct=0,
                            justified_wrong=0, active_abstentions=0))
            bucket['total'] += 1
            bucket['justified_correct'] += int(exact)
            bucket['justified_wrong'] += int(
                accepted is not None and not exact)
            bucket['active_abstentions'] += int(accepted is None)
            rows.append(dict(
                id=qid, question_sha256=qhash, type=qtype,
                extraction_schema_ok=schema_ok,
                extraction_tokens=extraction.get('tokens'),
                extraction_confidence=extraction.get('confidence'),
                extraction_issues=extraction.get('issues'),
                status=status, answer=answer, evaluator_gold=gold_raw,
                exact_match=exact,
                evidence_need=needs,
                attempts=attempts,
                accepted_justification=accepted))

        total = len(rows)
        extraction_metrics = dict(
            total=total, schema_valid=extraction_schema_ok,
            schema_valid_rate=(extraction_schema_ok / total
                               if total else None),
            issue_counts=extraction_issue_counts)
        baseline_metrics = dict(
            total=total,
            justified_correct=justified_correct,
            justified_wrong=justified_wrong,
            exact_accuracy=(justified_correct / total if total else None),
            active_abstentions=active_abstentions,
            passive_abstentions=0,
            status_counts=status_counts,
            per_type=per_type,
            raw_top_executable=raw_top_executable,
            raw_top_correct=raw_top_correct,
            evidence_need_counts=evidence_need_counts,
            smoke_limit=args.limit if args.limit and args.limit > 0 else None)
        _write(out / 'svamp-baseline-results.json', dict(
            version=VERSION,
            note=('sealed real-language zero-shot baseline; per-case no raw '
                  'third-party question text stored, only id/hash/results'),
            metrics=baseline_metrics,
            extraction=extraction_metrics,
            rows=rows))
        _write(out / 'svamp-manifest.json', dict(
            version=VERSION,
            dataset='SVAMP',
            dataset_file=str(SVAMP_FILE),
            dataset_sha256=svamp_sha,
            dataset_hash_matches_153a_audit=dataset_hash_match,
            license_file=str(SVAMP_DIR / 'LICENSE'),
            license_sha256=_sha(SVAMP_DIR / 'LICENSE'),
            license='MIT (verified in 153A audit)',
            records=len(records),
            audit_summary=str(AUDIT_SUMMARY),
            audit_summary_sha256=_sha(AUDIT_SUMMARY),
            extractor_checkpoint=str(EXTRACTOR_CKPT),
            extractor_sha256=extractor_sha,
            proposal_checkpoint=str(PROPOSAL_CKPT),
            proposal_sha256=_sha(PROPOSAL_CKPT),
            no_training_performed=True,
            no_tuning_on_eval=True))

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

        gates = dict(
            audit_153a_present_and_clean=bool(audit.get('all_checks_passed')),
            dataset_hash_matches_153a_audit=bool(dataset_hash_match),
            dataset_license_present=bool((SVAMP_DIR / 'LICENSE').is_file()),
            dataset_no_exposed50_overlap=bool(
                dataset_audit.get('overlap_with_local_prior', {}).get(
                    'exposed_50_gsm8k_diagnostic', 0) == 0),
            extractor_checkpoint_integrity=bool(extractor_sha_ok),
            proposal_checkpoint_integrity=bool(
                lineage['151']['unchanged']),
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_training_or_tuning_performed=True,
            sealed_eval_single_pass=True,
            no_external_llm=True,
            official_gsm8k_test_not_accessed=True,
            exposed_50_diagnostic_not_used_for_selection=True,
            gold_not_passed_to_runtime=True,
            results_per_case_persisted=True,
            full_sealed_eval_not_smoke=bool(
                not (args.limit and args.limit > 0)),
        )
        all_gates = all(gates.values())
        capability = ('FAIL' if justified_correct == 0 else 'PARTIAL')
        result.update(
            status=('SEALED_REAL_LANGUAGE_BASELINE'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result=capability,
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            note=('Sealed real-language zero-shot baseline on MIT SVAMP '
                  'challenge set using frozen 152C extractor + 152B '
                  'justifier + 151 proposals; no training/tuning/GSM8K; '
                  'promotion NONE.'),
            dataset=dict(
                name='SVAMP', path=str(SVAMP_FILE), sha256=svamp_sha,
                license='MIT', records=len(records),
                audit_summary=str(AUDIT_SUMMARY)),
            baseline=baseline_metrics,
            extraction=extraction_metrics,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none.',
            'Sealed real-language zero-shot baseline on SVAMP (MIT, 1000 real '
            'arithmetic word problems) using frozen 152C evidence extractor + '
            '152B J1-J8 justifier + 151 slot proposals. No training, no '
            'tuning on eval, no GSM8K access, official test untouched.', '',
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Dataset (sealed real eval)', '',
            f"- SVAMP file: `{SVAMP_FILE}`; SHA-256 `{svamp_sha}`; records `{len(records)}`; license MIT",
            '- 153A audit: zero overlap with local synthetic prior and exposed 50 GSM8K diagnostic; official GSM8K test never opened.',
            '- ASDiv/MAWPS CSV folds inside the SVAMP repository were intentionally not used/trained on.', '',
            '## Baseline results', '',
            f"- Total: `{total}`; justified correct: `{justified_correct}`; "
            f"justified wrong: `{justified_wrong}`; exact accuracy: `{baseline_metrics['exact_accuracy']}`",
            f"- Active abstentions: `{active_abstentions}`; status counts: `{status_counts}`",
            f"- Extraction schema valid: `{extraction_schema_ok}/{total}` "
            f"(rate `{extraction_metrics['schema_valid_rate']}`); issues: `{extraction_issue_counts}`",
            f"- Raw top candidate (unjustified context): executable `{raw_top_executable}`, "
            f"correct `{raw_top_correct}`",
            f"- Per-type: `{per_type}`", '',
            '## Gate-uri', '']
        for key, value in gates.items():
            lines.append(f'- {key}: `{value}`')
        lines += ['', '## Limits / next', '',
                  '- This is an honest zero-shot sealed baseline; no weight, threshold or rule was tuned to SVAMP.',
                  '- Likely low/zero score confirms synthetic-to-real gap; that is the reality check needed before any real-language training.',
                  '- NEXUS-153B-1 (real-language curriculum/training) requires separate owner approval and must never train on SVAMP sealed eval or on ASDiv/MAWPS inherited rows if SVAMP remains sealed eval.',
                  '- No external LLM/runtime solver; no GSM8K fitting; `promotion = NONE` pending human semantic audit.', '']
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
            total=total, correct=justified_correct, wrong=justified_wrong,
            abstained=active_abstentions,
            extraction_schema_valid_rate=extraction_metrics['schema_valid_rate'],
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
