"""NEXUS-166A Phase-0 read-only audit + experiment design for Native Cognitive
Language Grounding.

No training, no inference, no weight/threshold/core changes, no GSM8K access,
no external LLM. Scans existing HRL/ConceptMemory/lexical-memory/math-runtime
interfaces and prior reports read-only; writes fresh audit/design artifacts
under NEXUS-166A/runs.
"""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

TARGETS = (
    ('NEXUS-136R3/model136.py',
     'concept-grounded Factor136 model: ConceptMemory + HRLAdapter + pointer queries',
     ('ConceptMemory', 'HRLAdapter', 'Factor136', 'tokenize',
      'build_vocabulary')),
    ('NEXUS-136R4/model136.py', '136R4 pooling-fixed Factor136 model',
     ('Factor136',)),
    ('NEXUS-136R4/run.py', '136R4 training/cold-exam runner',
     ('main', 'report', 'archive')),
    ('NEXUS-136/train136.py', '136 concept-acquisition trainer',
     ('restore', 'select_objective', '_native_evaluate')),
    ('NEXUS-136R1/corpus136.py', '136 formal-inventory corpus/concepts',
     ('CONCEPT_IDS', 'CONCEPT_INDEX', 'ACTIONS', 'ATTRIBUTES', 'OBJECTS',
      'RELATIONS')),
    ('NEXUS-144B/harness144b.py',
     'autonomous hypothesis loop: retrieval/HRL/native verify/selection/memory',
     ('retrieve_candidates', 'verify_candidates', 'select_reconcile',
      'run_hrl_loop_stage', 'save_memory_journal', 'load_memory_journal')),
    ('NEXUS-144B/probes144b.py', '144B streams/evidence/memory probes',
     ('build_streams', 'build_evidence_query_probes',
      'build_memory_seed_episodes', 'build_memory_probes')),
    ('NEXUS-145B-R1/probes145b.py', '145B semantic-category probes',
     ('build_streams', 'build_query_probes')),
    ('NEXUS-146R2/language146r2.py', '146R2 natural-phrasing evidence parser',
     ('parse_evidence', 'detect_surfaces')),
    ('NEXUS-146R2/probes146r2.py', '146R2 unseen-surface/phrasing probes',
     ('build_streams', 'build_query_probes', 'build_presentations',
      'build_epistemic_probes')),
    ('NEXUS-139/binding139.py', 'lexical alias binding/expansion',
     ('expand_text', 'load_bindings', 'save_bindings')),
    ('NEXUS-140/binding140.py', 'definition acquisition/binding',
     ('acquire_binding',)),
    ('NEXUS-143/induce143.py', 'progressive category/evidence probes',
     ('journal_entry', 'evaluate_query_probes', 'evaluate_candidate')),
    ('NEXUS-126/frontier126.py', 'frozen HRL Frontier evidence selector',
     ('FrontierEvidenceSelector',)),
    ('NEXUS-128/relational128.py', 'candidate-local relational selector',
     ('LocalRelationalSelector',)),
    ('nexus021r1.py', 'HRL contract planner/graph/composer (8 contracts)',
     ('CATALOG', 'graph', 'Composer')),
    ('nexus039_frontier_core.py', 'frozen Frontier core engine',
     ('FrozenFrontierEngine', 'build_academy_world')),
    ('NEXUS-086R1/quant086.py', 'quantitative role binding/proposals',
     ('extract', 'propose', 'plan_for')),
    ('NEXUS-151/quantities151.py', 'transparent quantities + slot programs',
     ('extract_quantities', 'parse_slot_program', 'slot_program_signature')),
    ('NEXUS-151/slot_runtime151.py', 'slot verifier + stepwise native execution',
     ('verify_slot_program', 'execute_bound_stepwise')),
    ('NEXUS-157A/evidence157a.py', 'real-derived evidence graph schema/parser',
     ('serialize_evidence', 'build_evidence_from_tokens',
      'curriculum_evidence_for_row')),
    ('NEXUS-157A/synthesis157a.py', 'native evidence-graph synthesizer (strict gap guard)',
     ('synthesize_native',)),
    ('NEXUS-162A/model162a.py', 'frozen direct concept-math baseline (4 ops/2 pointers)',
     ('FactorMath162a', 'question_tokens', 'single_op_features')),
)

SUMMARY_INPUTS = (
    ('NEXUS-136R4/runs/concept-acquisition-v1/summary.json',
     '136R4 100% cold exam all 4 arms'),
    ('NEXUS-144B/runs/loop-v1/summary.json',
     '144B frozen HRL/VM/memory/cold-reload loop diagnostic'),
    ('NEXUS-145B-R1/runs/category-v1/summary.json',
     '145B-R1 semantic category PASS'),
    ('NEXUS-146R2/runs/language-v1/summary.json',
     '146R2 unseen-surface/phrasing PASS'),
    ('NEXUS-163AR1/runs/grounding-diag-v1/summary.json',
     '163AR1 structured spec 100% vs raw-language gap'),
    ('NEXUS-164AR3/runs/cognitive-integration-v1/summary.json',
     '164A HRL arms A-D identical on frozen 162A'),
    ('NEXUS-164B/runs/semantic-acq-v1/summary.json',
     '164B silver semantic evidence extractor baseline'),
)

CHECKPOINT_FILES = (
    ('NEXUS-136R4/runs/concept-acquisition-v1/arms/direct-frozen/step-2048.pt',
     '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9'),
    ('NEXUS-162A/runs/concept-math-v1/models/factor_math162a.pt',
     '521e9c8c4d3e223731978c19ad31850c7811332728fee2b17d7a2e548780f601'),
    ('NEXUS-164B/runs/semantic-acq-v1/models/evidence164b.pt',
     'd88b840f7bad51d70dcb1b10f57a9a0aaee6e8bba6fe9f6b5bd9576fae25465f'),
)


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _scan(path):
    text = Path(path).read_text(encoding='utf-8')
    tree = ast.parse(text, filename=str(path))
    functions, classes, constants = [], {}, []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            classes[node.name] = [child.name for child in node.body
                                  if isinstance(child, ast.FunctionDef)]
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    constants.append(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            constants.append(node.target.id)
    return dict(
        functions=functions, classes=classes, constants=constants,
        sha256=_sha(path), lines=len(text.splitlines()), text=text)


def _summary(path):
    if not path.is_file():
        return dict(present=False)
    data = json.loads(path.read_text(encoding='utf-8'))
    record = dict(
        present=True, path=str(path), sha256=_sha(path),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        training_updates=data.get('training_updates'))
    if 'selections' in data and isinstance(data['selections'], dict):
        record['selections'] = {
            arm: dict(step=item.get('step'),
                      metrics=item.get('metrics'))
            for arm, item in data['selections'].items()}
    if 'comparison' in data:
        record['comparison'] = data.get('comparison')
    if 'evaluation' in data and isinstance(data['evaluation'], dict):
        record['evaluation_metrics'] = {
            split: {arm: metrics.get('exact_accuracy')
                    for arm, metrics in (value.get('metrics') or {}).items()}
            for split, value in data['evaluation'].items()}
    if 'dev_extraction' in data:
        record['dev_extraction'] = data.get('dev_extraction')
        record['sealed_extraction'] = data.get('sealed_extraction')
        record['dev_end2end'] = data.get('dev_end2end')
        record['sealed_end2end'] = data.get('sealed_end2end')
        record['svamp_end2end'] = data.get('svamp_end2end')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-166A/runs')
    out.mkdir(parents=True, exist_ok=False)

    inventory = []
    missing_files = []
    missing_symbols = []
    scans = {}
    for rel, role, expected in TARGETS:
        path = ROOT / rel
        if not path.is_file():
            missing_files.append(rel)
            inventory.append(dict(file=rel, role=role, present=False,
                                  expected_symbols=list(expected),
                                  missing_symbols=list(expected)))
            continue
        scan = _scan(path)
        scans[rel] = scan
        top = (set(scan['functions']) | set(scan['classes'])
               | set(scan['constants']))
        missing = [name for name in expected if name not in top]
        if missing:
            missing_symbols.append(dict(file=rel, missing=missing))
        inventory.append(dict(
            file=rel, role=role, present=True, sha256=scan['sha256'],
            lines=scan['lines'], functions=scan['functions'],
            classes=scan['classes'], constants=scan['constants'],
            expected_symbols=list(expected), missing_symbols=missing))

    summaries = {}
    for rel, label in SUMMARY_INPUTS:
        summaries[rel] = dict(label=label, **_summary(ROOT / rel))
    missing_summaries = [rel for rel, item in summaries.items()
                         if not item.get('present')]

    checkpoint_checks = []
    for rel, expected_sha in CHECKPOINT_FILES:
        path = ROOT / rel
        if not path.is_file():
            checkpoint_checks.append(dict(file=rel, present=False,
                                          intact=False))
            continue
        actual = _sha(path)
        checkpoint_checks.append(dict(
            file=rel, present=True, sha256=actual,
            expected_sha256=expected_sha, intact=actual == expected_sha))
    checkpoints_intact = bool(checkpoint_checks and all(
        item.get('intact') for item in checkpoint_checks))

    # Verify 8 HRL contracts explicitly.
    hrl_text = scans.get('nexus021r1.py', {}).get('text', '')
    tree = ast.parse(hrl_text) if hrl_text else None
    catalog = None
    if tree is not None:
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == 'CATALOG':
                        try:
                            catalog = ast.literal_eval(node.value)
                        except Exception:
                            catalog = None
    hrl_contracts = [row[0] for row in catalog] if isinstance(
        catalog, (list, tuple)) else []

    concept_text = scans.get('NEXUS-136R3/model136.py', {}).get('text', '')
    concept_memory_ok = bool(
        'ConceptMemory' in concept_text and 'HRLAdapter' in concept_text
        and 'TransformerEncoderLayer' in concept_text
        and 'TransformerDecoderLayer' not in concept_text)
    lexical_fields = (
        'NEXUS-139/binding139.py', 'NEXUS-140/binding140.py',
        'NEXUS-143/induce143.py')
    lexical_ok = bool(all((ROOT / rel).is_file() for rel in lexical_fields))
    math_fields = (
        'NEXUS-151/quantities151.py', 'NEXUS-151/slot_runtime151.py',
        'NEXUS-157A/synthesis157a.py')
    math_ok = bool(all((ROOT / rel).is_file() for rel in math_fields))
    design_path = HERE / 'DESIGN_166A.md'

    r136 = summaries['NEXUS-136R4/runs/concept-acquisition-v1/summary.json']
    cold_exam_ok = bool(
        r136.get('present') and r136.get('selections')
        and len(r136['selections']) == 4
        and all(
            (item.get('metrics') or {}).get('objective_exact_rate') == 1.0
            and (item.get('metrics') or {}).get('answer_correct_rate') == 1.0
            for item in r136['selections'].values()))
    r164b = summaries['NEXUS-164B/runs/semantic-acq-v1/summary.json']
    r164a = summaries['NEXUS-164AR3/runs/cognitive-integration-v1/summary.json']
    r163 = summaries['NEXUS-163AR1/runs/grounding-diag-v1/summary.json']

    checks = dict(
        read_only_static_audit=True,
        all_targets_present=bool(not missing_files),
        all_expected_symbols_present=bool(not missing_symbols),
        all_summaries_present=bool(not missing_summaries),
        checkpoints_intact=bool(checkpoints_intact),
        prior_100pct_cold_exam_verified=bool(cold_exam_ok),
        hrl_8_contracts_detected=bool(len(hrl_contracts) == 8),
        concept_memory_interfaces_present=bool(concept_memory_ok),
        lexical_memory_interfaces_present=bool(lexical_ok),
        math_native_verification_interfaces_present=bool(math_ok),
        prior_164B_semantic_baseline_present=bool(r164b.get('present')),
        prior_164A_hrl_baseline_present=bool(r164a.get('present')),
        prior_163A_structured_raw_gap_present=bool(r163.get('present')),
        design_166A_present=bool(design_path.is_file()),
        no_training_inference_performed=True,
        no_raw_third_party_text_stored=True,
        no_gsm8k_test_access=True,
        no_external_llm=True,
        no_promotion=True,
    )
    all_checks = all(checks.values())
    summary = dict(
        version='NEXUS-166A',
        mode='Phase-0 read-only native cognitive language grounding audit + design',
        checks=checks,
        all_checks_passed=bool(all_checks),
        missing_files=missing_files,
        missing_symbols=missing_symbols,
        missing_summaries=missing_summaries,
        targets=inventory,
        checkpoints=checkpoint_checks,
        hrl_contracts=hrl_contracts,
        design_document=dict(
            path=str(design_path),
            sha256=_sha(design_path) if design_path.is_file() else None),
        prior_evidence=dict(
            n136r4_cold_exam_100=bool(cold_exam_ok),
            n163ar1_structured_exact=r163.get('comparison', {}).get(
                'sealed', {}).get('structured_spec', {}).get('exact_accuracy'),
            n163ar1_raw_singleop_exact=r163.get('comparison', {}).get(
                'sealed', {}).get('raw_language_singleop', {}).get(
                    'exact_accuracy'),
            n164a_evaluation_metrics=r164a.get('evaluation_metrics'),
            n164b_dev_extraction=r164b.get('dev_extraction'),
            n164b_sealed_extraction=r164b.get('sealed_extraction'),
            n164b_dev_end2end=r164b.get('dev_end2end'),
            n164b_sealed_end2end=r164b.get('sealed_end2end'),
            n164b_svamp_end2end=r164b.get('svamp_end2end')),
        not_performed=[
            'no model training/fine-tuning',
            'no inference/evaluation run',
            'no threshold/weight/core change',
            'no GSM8K dataset access',
            'no external LLM or internet call',
            'no historical file changed',
        ],
        promotion='NONE')
    _write(out / 'summary.json', summary)
    _write(out / 'interface-inventory.json', dict(
        targets=inventory, checkpoints=checkpoint_checks,
        hrl_contracts=hrl_contracts, prior_evidence=summary['prior_evidence']))

    lines = [
        '# NEXUS-166A — Phase-0 Native Cognitive Language Grounding audit', '',
        'Read-only static audit + experiment design; no training, no inference, '
        'no weight/threshold/core change, no GSM8K access, no external LLM; '
        'promotion NONE.', '',
        '## Checks', '']
    lines += [f'- {key}: `{value}`' for key, value in checks.items()]
    lines += ['', '## Interfaces found', '',
              '| File | Role | Present | Missing symbols |',
              '|---|---|---:|---|']
    for item in inventory:
        lines.append(
            f"| `{item['file']}` | {item['role']} | {item['present']} | "
            f"{', '.join(item.get('missing_symbols') or []) or '—'} |")
    lines += ['', '## Prior evidence (verified from summaries)', '',
              f"- 136R4 cold exam 100% all 4 arms: `{cold_exam_ok}`",
              f"- 163AR1 structured spec sealed exact: "
              f"`{summary['prior_evidence']['n163ar1_structured_exact']}`; "
              f"raw single-op exact: "
              f"`{summary['prior_evidence']['n163ar1_raw_singleop_exact']}`",
              f"- 164A HRL arms exact accuracy: "
              f"`{summary['prior_evidence']['n164a_evaluation_metrics']}`",
              f"- 164B dev extraction: "
              f"`{summary['prior_evidence']['n164b_dev_extraction']}`",
              f"- 164B sealed extraction: "
              f"`{summary['prior_evidence']['n164b_sealed_extraction']}`",
              f"- 164B end-to-end dev/sealed/SVAMP: "
              f"`{summary['prior_evidence']['n164b_dev_end2end']}` / "
              f"`{summary['prior_evidence']['n164b_sealed_end2end']}` / "
              f"`{summary['prior_evidence']['n164b_svamp_end2end']}`", '',
              '## 8 HRL contracts detected', '',
              f"- `{hrl_contracts}`", '',
              '## 166A design summary', '',
              '- Hypothesis: linguistic forms become revisable associations '
              'inside TRIL cognitive space (concept prototypes, typed relations, '
              'state transformations, HRL/VM verification, memory/cold reload), '
              'not an external transformer/parser translator.',
              '- Stages 1-6: word->concept, expression->relation, sentence->state '
              'transformation, composition, unseen combinations, new meanings '
              'from verbal explanations.',
              '- Mandatory causal interventions: retract/mask/lesion lexical '
              'association or concept prototype and measure selective behavioral '
              'drop; contrast/negative/unknown/insufficient-evidence probes; '
              'native verification/abstention; retention + integrity gates.',
              '- Full design: `DESIGN_166A.md` (SHA in summary).', '',
              '## Limits', '',
              '- This is Phase-0 audit/design only (no 166A-1 experiment yet); '
              'next implementation requires separate approval. 164B/165A remain '
              'comparative baselines; no promotion; human semantic audit pending.',
              '']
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
                archive.write(path, 'source/NEXUS-166A/' + path.name)
    print(json.dumps(dict(
        stage='DONE', all_checks_passed=bool(all_checks),
        missing_files=len(missing_files),
        missing_symbols=len(missing_symbols),
        hrl_contracts=len(hrl_contracts),
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0 if all_checks else 2


if __name__ == '__main__':
    raise SystemExit(main())
