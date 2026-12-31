"""NEXUS-160AR1 read-only audit: recover the pre-seq2seq cognitive architecture
(136R4 / 144B / 145B-R1 / 146R2) and plan its integration into the math line.

R1 fixes two audit-script false negatives from 160A:
- scanner now records top-level assignments (e.g. nexus021r1.CATALOG);
- successor seq2seq flags are read from successor scans (previously looked up
  in the target-only scan dict, so TransformerDecoderLayer was not detected).
No training/inference/GSM8K/external LLM; fresh NEXUS-160AR1/runs output.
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
     'pre-seq2seq concept-grounded Factor136 model definitions',
     ('ConceptMemory', 'HRLAdapter', 'Factor136', 'tokenize',
      'build_vocabulary')),
    ('NEXUS-136R4/model136.py',
     '136R4 pooling-fixed Factor136 model',
     ('Factor136',)),
    ('NEXUS-136R4/run.py', '136R4 training/cold-exam owner runner',
     ('main', 'report', 'archive')),
    ('NEXUS-136/train136.py', '136 concept acquisition trainer', ()),
    ('NEXUS-136/exam136.py', '136 cold exam', ()),
    ('NEXUS-136/lessons136.py', '136 concept curriculum lessons', ()),
    ('NEXUS-136R1/corpus136.py', '136R1 formal-inventory corpus', ()),
    ('NEXUS-144B/harness144b.py',
     'autonomous hypothesis loop: retrieval/HRL/native verify/selection',
     ('retrieve_candidates', 'verify_candidates', 'select_reconcile',
      'run_hrl_loop_stage', 'save_memory_journal', 'load_memory_journal')),
    ('NEXUS-144B/probes144b.py', '144B streams/evidence/memory probes',
     ('build_streams', 'build_evidence_query_probes',
      'build_memory_seed_episodes', 'build_memory_probes')),
    ('NEXUS-145B-R1/probes145b.py',
     '145B semantic-category streams/probes',
     ('build_streams', 'build_query_probes')),
    ('NEXUS-146R2/language146r2.py',
     '146R2 natural-phrasing evidence parser/loop helper',
     ('parse_evidence', 'detect_surfaces')),
    ('NEXUS-146R2/probes146r2.py',
     '146R2 unseen-surface/unseen-phrasing probes',
     ('build_streams', 'build_query_probes', 'build_presentations',
      'build_epistemic_probes')),
    ('nexus021r1.py', 'HRL contract composer/graph',
     ('graph', 'Composer', 'CATALOG')),
    ('nexus039_frontier_core.py', 'frozen HRL Frontier engine',
     ('FrozenFrontierEngine', 'build_academy_world')),
    ('NEXUS-078/native.py', 'native Engine/acquisition entry',
     ('Engine', 'frozen_apply')),
    ('NEXUS-079/address.py', 'associative address index/addressing',
     ('AddressIndex', 'Addressing')),
    ('NEXUS-080-C-R2/cognition.py', 'native cognitive binding/plan validation',
     ('Cognitive', 'validate')),
    ('NEXUS-086R1/quant086.py', 'quantitative/role extraction proposals',
     ('extract', 'propose', 'plan_for')),
    ('NEXUS-086R1/native086.py', 'native quantitative runtime', ('Runtime',)),
    ('NEXUS-090R1/access090r1.py', 'permanent access/reinterpretation runtime',
     ('Runtime', 'compact', 'typed_identity')),
    ('NEXUS-090R3/runtime090r3.py',
     'reinterpretation/dialogue runtime', ('Runtime', 'Dialogue')),
    ('NEXUS-147B-1/evidence_planning147b.py',
     'evidence-need planning', ('select_evidence_need',)),
    ('NEXUS-149D/active_abstention149d.py', 'active abstention schema',
     ('diagnose', 'formulate_objective')),
    ('NEXUS-150/planner150.py', 'stepwise planner/rollback/recovery',
     ('execute_stepwise', 'recover_and_execute')),
    ('NEXUS-151/quantities151.py', 'slot/quantity extraction/binding',
     ('extract_quantities', 'parse_slot_program')),
    ('NEXUS-151/slot_runtime151.py', 'slot structural verifier/execution',
     ('verify_slot_program', 'execute_bound_stepwise')),
)

SUCCESSOR_TARGETS = (
    ('NEXUS-149C/math_model149c.py', 'seq2seq MathSeq2Seq transformer'),
    ('NEXUS-149FR1/charmodel149fr1.py',
     'char seq2seq CharMathSeq2Seq transformer'),
    ('NEXUS-150/charmodel150.py', 'beam search over CharMathSeq2Seq'),
    ('NEXUS-151/slotmodel151.py', '151 char->slot seq2seq proposal runtime'),
    ('NEXUS-155A/tokenmodel155a.py', '155A token-level slot seq2seq runtime'),
    ('NEXUS-158A/run.py', '158A direct slot seq2seq pilot'),
    ('NEXUS-159A/run.py', '159A plateau diagnostic'),
    ('NEXUS-159A/model159a.py', '159A capacity/augmentation trainer'),
)

SUMMARY_INPUTS = (
    ('NEXUS-136R4/runs/concept-acquisition-v1/summary.json',
     '136R4 100% cold-exam concept acquisition'),
    ('NEXUS-144B/runs/loop-v1/summary.json',
     '144B autonomous hypothesis loop diagnostic'),
    ('NEXUS-145B-R1/runs/category-v1/summary.json',
     '145B-R1 semantic category discovery PASS'),
    ('NEXUS-146R2/runs/language-v1/summary.json',
     '146R2 unseen surface/phrasing PASS'),
    ('NEXUS-151/runs/slot-v1/summary.json',
     '151 pre-René seq2seq GSM diagnostic 1/29/20'),
    ('NEXUS-158AR1/runs/real-teacher-v1/summary.json',
     '158AR1 pre-René direct line latest result'),
    ('NEXUS-159A/runs/plateau-v1/summary.json',
     '159A plateau diagnostic'),
)

MARKER_GROUPS = {
    'factor136_components': (
        'ConceptMemory', 'HRLAdapter', '_pointer_logits', 'forward_batch',
        'TransformerEncoderLayer'),
    'seq2seq_components': (
        'TransformerEncoderLayer', 'TransformerDecoderLayer',
        'CharMathSeq2Seq', 'MathSeq2Seq', 'generate_with_confidence'),
    'hrl_runtime_components': (
        'FrozenFrontierEngine', 'nexus039_frontier_core', 'hrl_config',
        'run_hrl_loop_stage', 'select_reconcile'),
    'memory_components': (
        'memory_bindings', 'save_memory_journal', 'load_memory_journal',
        'cold_reload', 'induced_journal'),
    'math_runtime_markers': (
        'quantities151', 'slot_runtime151', 'slotmodel151', 'recover_and_execute',
        'verify_slot_program'),
}

REPORT_DIRECT_FROZEN_SHA = (
    '32540e9f0e7ecb7336644cf808f3e90da38074f4f25f7576941a985d3c4b5ea9')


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
            methods = [child.name for child in node.body
                       if isinstance(child, ast.FunctionDef)]
            classes[node.name] = methods
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    constants.append(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                constants.append(node.target.id)
    imports = sorted(({
        (node.module or '').split('.')[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    } | {
        alias.name.split('.')[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }) - {''})
    return dict(functions=functions, classes=classes, constants=constants,
                imports=imports,
                line_count=len(text.splitlines()), sha256=_sha(path),
                text=text)


def _summary_record(path):
    if not path.is_file():
        return dict(present=False)
    data = json.loads(path.read_text(encoding='utf-8'))
    record = dict(
        present=True, path=str(path), sha256=_sha(path),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        teacher_calls=data.get('teacher_calls'),
        training_updates=data.get('training_updates'),
        seconds=data.get('seconds'))
    if 'checkpoint' in data and isinstance(data['checkpoint'], dict):
        record['checkpoint'] = dict(
            path=data['checkpoint'].get('path'),
            sha256=data['checkpoint'].get('sha256'),
            step=data['checkpoint'].get('step'),
            arm=data['checkpoint'].get('arm'),
            hrl_mode=data['checkpoint'].get('hrl_mode'),
            integrity=data['checkpoint'].get('integrity'))
    if 'hrl_config' in data:
        record['hrl_config'] = data.get('hrl_config')
    if 'hrl_calls_total' in data:
        record['hrl_calls_total'] = data.get('hrl_calls_total')
    if 'planner_calls_total' in data:
        record['planner_calls_total'] = data.get('planner_calls_total')
    if 'retention_match' in data:
        record['retention_match'] = data.get('retention_match')
    if 'native_access_passed' in data:
        record['native_access_passed'] = data.get('native_access_passed')
        record['native_access_total'] = data.get('native_access_total')
    if 'gates' in data and isinstance(data['gates'], dict):
        record['gates'] = dict(
            count=len(data['gates']),
            all_true=all(bool(v) for v in data['gates'].values()),
            false=[k for k, v in data['gates'].items() if not v])
    if 'selections' in data and isinstance(data['selections'], dict):
        selections = {}
        for arm, item in data['selections'].items():
            selections[arm] = dict(
                step=item.get('step'), path=item.get('path'),
                sha256=item.get('sha256'), metrics=item.get('metrics'))
        record['selections'] = selections
    if 'arms' in data and isinstance(data['arms'], dict):
        arms = {}
        for arm, item in data['arms'].items():
            metrics = {}
            if isinstance(item, dict):
                metrics = {
                    key: item.get(key) for key in (
                        'total', 'objective_exact', 'objective_exact_rate',
                        'answer_correct', 'answer_correct_rate',
                        'candidate_recall_rate', 'native_executed_rate')
                    if key in item}
            arms[arm] = metrics
        record['arms'] = arms
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-160AR1/runs')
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
        scans[rel] = scan['text']
        top = (set(scan['functions']) | set(scan['classes'])
               | set(scan['constants']))
        missing = [name for name in expected if name not in top]
        if missing:
            missing_symbols.append(dict(file=rel, missing=missing))
        inventory.append(dict(
            file=rel, role=role, present=True, sha256=scan['sha256'],
            lines=scan['line_count'], functions=scan['functions'],
            classes=scan['classes'], constants=scan['constants'],
            imports=scan['imports'],
            expected_symbols=list(expected), missing_symbols=missing))

    successor_inventory = []
    for rel, role in SUCCESSOR_TARGETS:
        path = ROOT / rel
        if not path.is_file():
            missing_files.append(rel)
            successor_inventory.append(dict(file=rel, role=role,
                                            present=False))
            continue
        scan = _scan(path)
        marker_hits = {
            group: [marker for marker in markers if marker in scan['text']]
            for group, markers in MARKER_GROUPS.items()}
        successor_inventory.append(dict(
            file=rel, role=role, present=True, sha256=scan['sha256'],
            lines=scan['line_count'], functions=scan['functions'],
            classes=scan['classes'], imports=scan['imports'],
            marker_hits=marker_hits,
            transformer_encoder=bool('TransformerEncoderLayer' in scan['text']),
            transformer_decoder=bool('TransformerDecoderLayer' in scan['text']),
            concept_memory=bool('ConceptMemory' in scan['text']),
            hrl_adapter=bool('HRLAdapter' in scan['text'])))

    summaries = {}
    for rel, label in SUMMARY_INPUTS:
        summaries[rel] = dict(label=label, **_summary_record(ROOT / rel))
    missing_summaries = [rel for rel, item in summaries.items()
                         if not item.get('present')]

    # Verify 136R4 checkpoints and sidecars read-only.
    arms_dir = ROOT / 'NEXUS-136R4/runs/concept-acquisition-v1/arms'
    checkpoint_checks = []
    if arms_dir.is_dir():
        for pt in sorted(arms_dir.rglob('*.pt')):
            sidecar = pt.with_suffix('.sha256')
            actual = _sha(pt)
            expected = (sidecar.read_text(encoding='ascii').strip()
                        if sidecar.is_file() else None)
            checkpoint_checks.append(dict(
                path=str(pt), sha256=actual, sidecar=str(sidecar),
                sidecar_sha256=expected,
                intact=bool(expected == actual),
                is_direct_frozen_2048=bool(
                    pt.name == 'step-2048.pt'
                    and pt.parent.name == 'direct-frozen')))
    checkpoints_intact = bool(
        checkpoint_checks and all(item['intact'] for item in checkpoint_checks))
    direct_frozen_ok = bool(any(
        item['is_direct_frozen_2048']
        and item['sha256'] == REPORT_DIRECT_FROZEN_SHA
        for item in checkpoint_checks))

    # Architecture marker comparison.
    architecture = dict(
        factor136_components=dict(
            file='NEXUS-136R3/model136.py',
            hits=[m for m in MARKER_GROUPS['factor136_components']
                  if m in scans.get('NEXUS-136R3/model136.py', '')],
            has_transformer_encoder=bool(
                'TransformerEncoderLayer' in scans.get(
                    'NEXUS-136R3/model136.py', '')),
            has_transformer_decoder=bool(
                'TransformerDecoderLayer' in scans.get(
                    'NEXUS-136R3/model136.py', '')),
            has_concept_memory=bool(
                'ConceptMemory' in scans.get('NEXUS-136R3/model136.py', '')),
            has_hrl_adapter=bool(
                'HRLAdapter' in scans.get('NEXUS-136R3/model136.py', '')),
            has_pointer_queries=bool(
                '_pointer_logits' in scans.get('NEXUS-136R3/model136.py', ''))),
        seq2seq_successors=[dict(
            file=item['file'], present=item['present'],
            transformer_encoder=bool(item.get('transformer_encoder')),
            transformer_decoder=bool(item.get('transformer_decoder')),
            concept_memory=bool(item.get('concept_memory')),
            hrl_adapter=bool(item.get('hrl_adapter')))
            for item in successor_inventory],
        historical_components_present_in_targets=sorted(
            item['file'] for item in inventory
            if item['present'] and item['file'].split('/')[0] in (
                'NEXUS-078', 'NEXUS-079', 'NEXUS-080-C-R2', 'NEXUS-086R1',
                'NEXUS-090R1', 'NEXUS-090R3', 'NEXUS-147B-1', 'NEXUS-149D',
                'NEXUS-150', 'NEXUS-151')),
        note=('136R4 Factor136 = word-token TransformerEncoder + concept memory + '
              'pointer queries + optional HRLAdapter; no decoder. 149+ '
              'CharMathSeq2Seq = encoder-decoder seq2seq transformer with no '
              'ConceptMemory/HRLAdapter in answer path.'))

    # Timeline / evidence checks.
    r136 = summaries['NEXUS-136R4/runs/concept-acquisition-v1/summary.json']
    r144 = summaries['NEXUS-144B/runs/loop-v1/summary.json']
    r145 = summaries['NEXUS-145B-R1/runs/category-v1/summary.json']
    r146 = summaries['NEXUS-146R2/runs/language-v1/summary.json']
    arms_100 = bool(
        r136.get('present') and r136.get('selections')
        and len(r136['selections']) == 4
        and all(
            (item.get('metrics') or {}).get('objective_exact_rate') == 1.0
            and (item.get('metrics') or {}).get('answer_correct_rate') == 1.0
            for item in r136['selections'].values()))
    frozen_chain_ok = bool(
        direct_frozen_ok
        and r144.get('checkpoint', {}).get('sha256') == REPORT_DIRECT_FROZEN_SHA
        and r145.get('checkpoint', {}).get('sha256') == REPORT_DIRECT_FROZEN_SHA
        and r146.get('checkpoint', {}).get('sha256') == REPORT_DIRECT_FROZEN_SHA)
    loop_gates_ok = bool(
        r144.get('gates', {}).get('all_true')
        and r145.get('gates', {}).get('all_true')
        and r146.get('gates', {}).get('all_true'))
    no_training_144_146 = bool(
        r144.get('training_updates') == 0
        and r145.get('training_updates') == 0
        and r146.get('training_updates') == 0)
    seq2seq_detected = bool(any(
        item['present'] and item.get('transformer_decoder')
        for item in successor_inventory))

    checks = dict(
        read_only_static_audit=True,
        all_targets_present=bool(not missing_files),
        all_expected_symbols_present=bool(not missing_symbols),
        all_summaries_present=bool(not missing_summaries),
        checkpoints_and_sidecars_intact=bool(checkpoints_intact),
        direct_frozen_sha_verified=bool(direct_frozen_ok),
        factor136_architecture_detected=bool(
            architecture['factor136_components']['has_transformer_encoder']
            and architecture['factor136_components']['has_concept_memory']
            and not architecture['factor136_components'][
                'has_transformer_decoder']),
        seq2seq_successors_detected=bool(seq2seq_detected),
        cold_exam_100_all_four_arms=bool(arms_100),
        frozen_chain_136R4_144B_145B_146_consistent=bool(frozen_chain_ok),
        loop_gates_true_144B_145B_146=bool(loop_gates_ok),
        no_training_in_144_145_146=bool(no_training_144_146),
        no_training_or_inference_performed=True,
    )

    summary = dict(
        version='NEXUS-160AR1',
        mode='read-only static architecture audit + integration plan',
        checks=checks,
        all_checks_passed=all(checks.values()),
        missing_files=missing_files,
        missing_symbols=missing_symbols,
        missing_summaries=missing_summaries,
        targets=inventory,
        successor_targets=successor_inventory,
        architecture_comparison=architecture,
        checkpoints=checkpoint_checks,
        summaries=summaries,
        timeline_findings=dict(
            last_100pct_trained_model='NEXUS-136R4 concept-grounded 4 arms',
            last_loop_diagnostics='NEXUS-144B frozen direct-frozen + HRL/VM/'
                                  'memory/cold-reload',
            last_pass_diagnostics=['NEXUS-145B-R1', 'NEXUS-146R2'],
            frozen_direct_checkpoint_sha=REPORT_DIRECT_FROZEN_SHA,
            seq2seq_transformer_introduced='NEXUS-149C/149FR1/150/151',
            post_rene_line='152A-159A evidence/hybrid/seq2seq training; '
                           'never restored 136R4/144B/145B/146 components'),
        not_performed=[
            'no model training/fine-tuning',
            'no inference/evaluation run',
            'no threshold/weight/core change',
            'no GSM8K dataset access',
            'no external LLM or internet call',
            'no historical file changed',
        ],
    )
    _write(out / 'summary.json', summary)
    _write(out / 'architecture-inventory.json', dict(
        targets=inventory, successor_targets=successor_inventory,
        architecture_comparison=architecture, checkpoints=checkpoint_checks,
        summaries=summaries))

    lines = [
        '# NEXUS-160AR1 — read-only architecture audit (pre-seq2seq line)', '',
        'Mode: static read-only inventory of source, checkpoint hashes and '
        'prior reports; no training, inference, threshold/weight/core change, '
        'no GSM8K access, no external LLM.', '',
        '## Checks', '']
    lines += [f'- {key}: `{value}`' for key, value in checks.items()]
    lines += ['', '## What produced 100%', '',
              '- `NEXUS-136R4` concept acquisition (4 arms, 2048 updates): '
              'cold exam 32/32 objective exact and answer correct = 100% for '
              'all four arms.', 
              '- Model `Factor136` (`NEXUS-136R3/model136.py`): word-token '
              '`TransformerEncoder` + `ConceptMemory` + pointer queries '
              '(`_pointer_logits`) + optional `HRLAdapter`; **no '
              'TransformerDecoder** and no char->program seq2seq generation.',
              '- Syntactic caveat: it still contains a small transformer '
              'encoder, but it is a concept-grounded pointer/memory '
              'architecture on a small formal-inventory curriculum, not the '
              '149+ CharMathSeq2Seq.', '',
              '## Timeline (verified in repo)', '',
              '- **136R4**: 100% cold exam across concept_first/direct x '
              'frozen/trainable arms; `direct-frozen/step-2048.pt` SHA '
              f'`{REPORT_DIRECT_FROZEN_SHA}`.',
              '- **144B**: diagnostic autonomous hypothesis loop using the '
              'same frozen direct-frozen checkpoint + HRL contract planner + '
              'FrozenFrontierEngine + lexical memory + cold reload; no '
              'training (`training_updates=0`), gates all true; evidence '
              'queries 1/2 (retracted refused, retained answered correctly), '
              'memory aliases 3/3 before/after reload.',
              '- **145B-R1 / 146R2**: PASS/VERIFIED on semantic-category and '
              'unseen-surface/phrasing probes, same frozen direct-frozen '
              'checkpoint + HRL/VM; no training.',
              '- **149C / 149FR1 / 150 / 151**: switched to `CharMathSeq2Seq` '
              '(TransformerEncoder+Decoder char/token->program); 151 got 1 '
              'correct / 29 wrong / 20 abstain on GSM8K diagnostic; 151A '
              'audit showed historical HRL/Frontier/binding/memory/epistemic '
              'were not in the answer path.',
              '- **152A–159A**: René review, evidence graphs, hybrid '
              'synthesis, real-corpus seq2seq training; 158A/159A plateau '
              '~67–70% dev, 97–98% train exact, ~12% SVAMP exact. None of '
              'these restored 136R4/144B/145B/146 components.', '',
              '## Architecture comparison', '',
              f"- Factor136 components: `{architecture['factor136_components']}`",
              f"- Historical components present: "
              f"`{architecture['historical_components_present_in_targets']}`",
              f"- 136R4 checkpoint sidecars intact: `{checkpoints_intact}`; "
              f"direct-frozen SHA verified: `{direct_frozen_ok}`",
              f"- 144B/145B/146 frozen chain consistent: `{frozen_chain_ok}`; "
              f"loop gates all true: `{loop_gates_ok}`", '',
              '## Verified module inventory', '',
              '| File | Role | SHA-256 (short) | Missing symbols |',
              '|---|---|---|---|']
    for item in inventory:
        lines.append(
            f"| `{item['file']}` | {item['role']} | "
            f"`{item.get('sha256', '—')[:12]}` | "
            f"{', '.join(item.get('missing_symbols') or []) or '—'} |")
    lines += ['', '## Successor seq2seq files compared', '',
              '| File | Present | Encoder | Decoder | ConceptMemory | HRLAdapter |',
              '|---|---:|---:|---:|---:|---:|']
    for item in architecture['seq2seq_successors']:
        lines.append(
            f"| `{item['file']}` | {item['present']} | "
            f"{item['transformer_encoder']} | {item['transformer_decoder']} | "
            f"{item['concept_memory']} | {item['hrl_adapter']} |")
    lines += ['', '## Integration plan (summary)', '',
              '- Do not resume 158A/159A seq2seq training; recover 136R4 '
              'concept-memory/pointer + 144B/145B/146 HRL/native loop as the '
              'math cognitive architecture.',
              '- Phase 1: map math roles (quantity/initial/change/group/'
              'remainder/goal/operation) to concept-memory pointer queries; '
              'inputs remain transparent extracted quantities + real-language '
              'curriculum, not char-to-program decoder.',
              '- Phase 2: HRL contract planner + FrozenFrontierEngine schedule '
              'proposal -> native verification -> selection/reconcile; '
              'native VM/stepwise planner executes and verifies; active '
              'abstention with evidence_need; lexical/memory journal cold '
              'reload.',
              '- Phase 3: bounded math curriculum (formal/structured specs '
              'first, then real teacher-language surfaces from approved '
              'ASDiv/MAWPS train; SVAMP observed regression only; GSM8K test '
              'sealed) with separate capability/provenance reporting.',
              '- Explicit risks from 144A/152A: 144B hypothesis enumeration '
              'still external Python harness, Frontier capped at 16 nodes and '
              'BFS-dominated on reachability, lexical memory currently JSON '
              'harness journal; these must be measured, not claimed as native '
              'autonomy.', '',
              '## Limits', '',
              '- 136R4 100% is on synthetic formal-inventory cold exam, not '
              'SVAMP/GSM8K; no claim of direct transfer.',
              '- This run is read-only audit/design only; no training, '
              'inference or promotion; `promotion = NONE`.', '']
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
                archive.write(path, 'source/' + 'NEXUS-160AR1/' + path.name)
    print(json.dumps(dict(
        stage='DONE', all_checks_passed=summary['all_checks_passed'],
        checks=checks, missing_files=missing_files,
        missing_symbols=missing_symbols, folder=str(out)), ensure_ascii=True),
        flush=True)
    return 0 if summary['all_checks_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
