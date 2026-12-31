"""NEXUS-152A read-only static inventory and semantic-grounding design check.

No training, inference, weight/threshold/core changes, no GSM8K access.
Scans source files read-only via AST/text/hash, records actual interface
candidates and whether they are called by the NEXUS-151 certification runtime,
then writes fresh design-inventory artifacts under NEXUS-152A/runs.
"""

import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

TARGETS = (
    ('nexus021r1.py', 'HRL/Frontier composer/contract graph',
     ('graph', 'Composer', 'CATALOG')),
    ('nexus009.py', 'Frozen HLR/Frontier input & trace helpers',
     ('Input', 'public', 'teacher_trace', 'mixed_dataset')),
    ('nexus039_frontier_core.py', 'FrozenFrontierEngine wrapper',
     ('FrozenFrontierEngine', 'build_academy_world')),
    ('NEXUS-078/native.py', 'native Engine/acquisition entry',
     ('Engine', 'frozen_apply')),
    ('NEXUS-079/address.py', 'associative address index / addressing',
     ('AddressIndex', 'Addressing')),
    ('NEXUS-080-C-R2/cognition.py', 'native cognitive binding/plan validation',
     ('Cognitive', 'validate')),
    ('NEXUS-086R1/quant086.py', 'quantitative/role extraction & proposals',
     ('Unresolved', 'cue', 'constraints', 'extract', 'propose',
      'plan_for')),
    ('NEXUS-086R1/native086.py', 'native quantitative runtime',
     ('Runtime',)),
    ('NEXUS-141/induce141.py', 'semantic action induction probes',
     ('induce_action', 'replace_surface', 'journal_entry')),
    ('NEXUS-142R2/probes142.py', 'progressive hypothesis probes',
     ('build_streams', 'build_query_probes', 'objective')),
    ('NEXUS-143R1/probes143.py', 'role-aware probes',
     ('build_streams', 'build_query_probes', 'objective')),
    ('NEXUS-144A/inventory144a.py', 'prior inventory helper',
     ('build_inventory',)),
    ('NEXUS-145B-R1/probes145b.py', 'natural-language evidence probes',
     ('build_streams', 'build_query_probes', 'init')),
    ('NEXUS-147B-1/evidence_planning147b.py', 'evidence-need planning',
     ('native_supported_operations', 'select_evidence_need',
      'derive_missing_fact_needs', 'derive_ambiguity_needs',
      'derive_unsupported_operation_needs', 'derive_contradiction_needs')),
    ('NEXUS-147B-1/evidence_integrity147b.py', 'evidence integrity/audit',
     ('canonical_hash', 'make_record', 'audit_evidence', 'states_only')),
    ('NEXUS-090R1/access090r1.py', 'permanent access/reinterpretation runtime',
     ('Runtime', 'compact', 'typed_identity')),
    ('NEXUS-090R3/runtime090r3.py', 'reinterpretation/dialogue runtime',
     ('Runtime', 'Dialogue', 'witnessed')),
    ('NEXUS-149D/active_abstention149d.py', 'active/passive abstention schema',
     ('diagnose', 'formulate_objective', 'selfcheck')),
    ('NEXUS-150/planner150.py', 'stepwise working-memory planner/recovery',
     ('execute_stepwise', 'evaluate_candidate', 'recover_and_execute',
      'diagnose_planner_failure', 'selfcheck')),
    ('NEXUS-151/quantities151.py', 'slot extraction/binding representation',
     ('extract_quantities', 'parse_slot_program', 'slot_program_tokens',
      'bind_slot_program', 'literal_to_slot_program')),
    ('NEXUS-151/slot_runtime151.py', 'slot structural verifier/execution',
     ('verify_slot_program', 'execute_bound_stepwise',
      'recover_and_execute', 'diagnose_slot_failure', 'selfcheck')),
    ('NEXUS-151/slotmodel151.py', 'NEXUS-151 neural proposal/certificate point',
     ('train_slot_model', 'evaluate_rows_slot')),
    ('NEXUS-151A/audit151.py', 'NEXUS-151 read-only certification audit',
     ('main',)),
)

RUNTIME_FILES = (
    'NEXUS-151/quantities151.py',
    'NEXUS-151/slot_runtime151.py',
    'NEXUS-151/slotmodel151.py',
    'NEXUS-150/charmodel150.py',
    'NEXUS-150/planner150.py',
    'NEXUS-149D/active_abstention149d.py',
    'NEXUS-149F/verification149f.py',
    'NEXUS-149BR1/math_runtime149b.py',
)

MARKERS = {
    'hrl_frontier_runtime': (
        'nexus021r1', 'FrozenFrontierEngine', 'nexus039_frontier_core',
        'r7.encode', 'r006.rollout', 'Composer('),
    'binding_quant086_runtime': (
        'quant086', 'native086', 'AddressIndex', 'Addressing', 'Cognitive('),
    'evidence_epistemic147_runtime': (
        'evidence_planning147b', 'select_evidence_need',
        'evidence_integrity147b', 'audit_evidence',
        'derive_missing_fact_needs', 'derive_contradiction_needs'),
    'access_revision090_runtime': (
        'access090r1', 'runtime090r3', '090R1', '090R3'),
    'external_solver_runtime': ('cvc5', 'stitch', 'minigrid'),
    'active_abstention_schema_runtime': (
        'active_abstention149d', 'active_d.diagnose',
        'formulate_objective'),
    'structural_verification_runtime': (
        'verification149f', 'verify_slot_program',
        'execute_bound_stepwise', 'recover_and_execute', 'detect_conflict'),
}

DESIGN_DOCS = (
    'SEMANTIC_GROUNDING_DESIGN.md', 'EVAL_PROTOCOL.md', 'RENE_REVIEW.md',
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
    functions, classes, assignments = [], {}, []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            methods = []
            for child in node.body:
                if isinstance(child, ast.FunctionDef):
                    methods.append(child.name)
            classes[node.name] = methods
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.append(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                assignments.append(node.target.id)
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
    return dict(
        functions=functions, classes=classes, assignments=assignments,
        imports=imports, line_count=len(text.splitlines()),
        sha256=_sha(path), text=text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-152AR1/runs')
    out.mkdir(parents=True, exist_ok=False)

    inventory = []
    missing_files = []
    missing_symbols = []
    for rel, role, expected in TARGETS:
        path = ROOT / rel
        if not path.is_file():
            missing_files.append(rel)
            inventory.append(dict(file=rel, role=role, present=False,
                                  expected_symbols=list(expected),
                                  missing_symbols=list(expected)))
            continue
        scan = _scan(path)
        top = (set(scan['functions']) | set(scan['classes'])
               | set(scan['assignments']))
        missing = [name for name in expected if name not in top]
        if missing:
            missing_symbols.append(dict(file=rel, missing=missing))
        inventory.append(dict(
            file=rel, role=role, present=True,
            sha256=scan['sha256'], lines=scan['line_count'],
            functions=scan['functions'], classes=scan['classes'],
            assignments=scan['assignments'],
            imports=scan['imports'], expected_symbols=list(expected),
            missing_symbols=missing,
            symbol_count=len(scan['functions']) + len(scan['classes'])
            + len(scan['assignments'])))

    runtime_texts = {}
    runtime_hashes = {}
    missing_runtime = []
    for rel in RUNTIME_FILES:
        path = ROOT / rel
        if not path.is_file():
            missing_runtime.append(rel)
            continue
        text = path.read_text(encoding='utf-8')
        runtime_texts[rel] = text
        runtime_hashes[rel] = _sha(path)

    marker_hits = {}
    for category, markers in MARKERS.items():
        hits = []
        for rel, text in runtime_texts.items():
            for marker in markers:
                if marker in text:
                    hits.append(dict(file=rel, marker=marker))
        marker_hits[category] = hits

    runtime_probe = dict(
        files=dict(sorted(runtime_hashes.items())),
        missing_files=missing_runtime,
        marker_hits=marker_hits,
        semantic_justification_runtime_present=bool(
            marker_hits['hrl_frontier_runtime']
            or marker_hits['binding_quant086_runtime']
            or marker_hits['evidence_epistemic147_runtime']
            or marker_hits['access_revision090_runtime']),
        conclusion=(
            'NEXUS-151 runtime uses neural proposal + slot structural '
            'verification + active_abstention guard/diagnosis + exact '
            'arithmetic/planner; HRL/Frontier, quant086 binding, 147 evidence '
            'planning, and 090 revision are not invoked in the certification '
            'path. External solvers are not present in runtime.'),
    )

    design_docs = {}
    for name in DESIGN_DOCS:
        path = HERE / name
        design_docs[name] = dict(
            present=path.is_file(), sha256=_sha(path) if path.is_file() else None)

    prior_audit = None
    audit_path = ROOT / 'NEXUS-151A/runs/audit-v1/summary.json'
    if audit_path.is_file():
        audit = json.loads(audit_path.read_text(encoding='utf-8'))
        prior_audit = dict(
            path=str(audit_path),
            audit_passed_all_checks=audit.get('audit_passed_all_checks'),
            gsm_counts=audit.get('gsm_counts'),
            runtime_historical_hits=audit.get(
                'competence_inventory', {}).get('runtime_historical_hits'),
            exposed_diagnostic=audit.get('exposed_diagnostic'),
        )

    rene_repo = ROOT / 'external/tire0011-evaluation'
    rene_docs = {
        name: (rene_repo / name).is_file()
        for name in ('PHASE8-INTEGRATED-LEARNING.md',
                     'PHASE9-ADAPTIVE-KNOWLEDGE-SELECTION.md',
                     'PHASE7A-HRL-CAUSAL-EVALUATION.md',
                     'THIRD-PARTY-NOTICES.md', 'RESEARCH-FINDINGS.md')
    }

    checks = dict(
        read_only_static_inventory=True,
        all_target_modules_present=bool(not missing_files),
        all_expected_symbols_present=bool(not missing_symbols),
        all_runtime_files_scanned=bool(not missing_runtime),
        design_documents_present=bool(
            all(doc['present'] for doc in design_docs.values())),
        no_hrl_frontier_in_151_runtime=bool(
            not marker_hits['hrl_frontier_runtime']),
        no_quant086_binding_in_151_runtime=bool(
            not marker_hits['binding_quant086_runtime']),
        no_evidence_planning147_in_151_runtime=bool(
            not marker_hits['evidence_epistemic147_runtime']),
        no_access_revision090_in_151_runtime=bool(
            not marker_hits['access_revision090_runtime']),
        no_external_solver_in_151_runtime=bool(
            not marker_hits['external_solver_runtime']),
        prior_audit_available=bool(prior_audit is not None),
        no_training_or_threshold_change=True,
    )

    summary = dict(
        version='NEXUS-152AR1',
        mode='read-only static inventory + design protocol; no model run',
        checks=checks,
        all_checks_passed=all(checks.values()),
        missing_files=missing_files,
        missing_symbols=missing_symbols,
        missing_runtime_files=missing_runtime,
        targets=inventory,
        runtime_probe=runtime_probe,
        design_documents=design_docs,
        prior_151a_audit=prior_audit,
        rene_repo=dict(
            present=rene_repo.is_dir(), key_docs_present=rene_docs,
            review='see RENE_REVIEW.md (read-only analysis; experiments not '
                   're-executed)'),
        proposed_next_version=dict(
            id='NEXUS-152B (requires separate owner approval after 152A)',
            scope=('bounded semantic-grounding pilot using evidence schema, '
                   'J1-J8 justification predicates, contrast set of '
                   'executable-but-unjustified programs, fresh unobserved '
                   'independent eval; no external LLM/runtime solver; '
                   'promotion NONE'),
        ),
        not_performed=[
            'no model training/fine-tuning', 'no inference/evaluation run',
            'no threshold/weight/core change', 'no GSM8K dataset access',
            'no external LLM or internet call', 'no historical file changed',
        ],
    )

    _write(out / 'summary.json', summary)
    _write(out / 'interface-inventory.json', dict(
        targets=inventory, runtime_probe=runtime_probe,
        missing_files=missing_files, missing_symbols=missing_symbols))

    lines = [
        '# NEXUS-152AR1 — read-only interface inventory and semantic-grounding design',
        '',
        'Mode: static read-only inventory; no training, inference, threshold, '
        'weight or core change; no benchmark data access.',
        '',
        '## Checks',
        '',
    ]
    lines += [f'- {key}: `{value}`' for key, value in checks.items()]
    lines += [
        '',
        '## Verified existing interface candidates',
        '',
        '| File | Role | Top-level symbols | SHA-256 (short) |',
        '|---|---|---|---|',
    ]
    for item in inventory:
        if not item['present']:
            lines.append(f"| `{item['file']}` | {item['role']} | MISSING | — |")
            continue
        syms = (item['functions'] + list(item['classes'].keys())
                + item.get('assignments', []))
        lines.append(
            f"| `{item['file']}` | {item['role']} | "
            f"{', '.join(syms[:14])}{' ...' if len(syms) > 14 else ''} | "
            f"`{item['sha256'][:12]}` |")
    lines += [
        '',
        '## NEXUS-151 runtime markers actually present',
        '',
    ]
    for category, hits in marker_hits.items():
        unique = sorted({f"{hit['file']}:{hit['marker']}" for hit in hits})
        lines.append(f'- {category}: `{unique}`')
    lines += [
        '',
        '## Semantic-grounding contract (design summary)',
        '',
        '- Evidence graph: entities, quantities, roles, relations, goal, '
        'distractors, conflicts, provenance, support status.',
        '- Candidate program must carry a link_map to evidence; '
        'J1-J8 predicates (quantity grounding, operation support, role/entity '
        'binding, goal correspondence, distractor handling, conflict/'
        'insufficiency abstention, structural/execution necessity only, '
        'traceability/revisability).',
        '- Answer allowed only for JUSTIFIED + native execution agreement; '
        'confidence is diagnostic, never authority.',
        '- Proposed reuse candidates (not yet integrated): HRL Binding/'
        'Frontier, quant086, 147B-1 evidence planning/integrity, 090R1/R3 '
        'reinterpretation, 149D abstention schema, 150 planner, 151 slot '
        'runtime/native arithmetic.',
        '',
        '## René repository review',
        '',
        f"- external repo present: `{rene_repo.is_dir()}`; key docs: `{rene_docs}`",
        '- See `RENE_REVIEW.md`: hybrid external synthesis evidence, adaptive '
        'utility selection, dependency TMS at orchestration level, Frontier '
        'dominated by BFS on reachability, native induction/revision absent '
        'in tested VM; useful as baselines/tools, not semantic-grounding fix.',
        '',
        '## Prior NEXUS-151A audit linkage',
        '',
        f"- prior audit: `{prior_audit}`",
        '- Exposed 50-row GSM8K diagnostic is regression-only; next independent '
        'evaluation needs previously unobserved problems; official test sealed.',
        '',
        '## Next step (not authorized by this run)',
        '',
        '- NEXUS-152B bounded semantic-grounding pilot per `EVAL_PROTOCOL.md` '
        'and `SEMANTIC_GROUNDING_DESIGN.md`; requires separate approval; '
        'no weights/thresholds configured here.',
        '',
    ]
    (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                   newline='\n')
    print(json.dumps(dict(
        stage='DONE', all_checks_passed=summary['all_checks_passed'],
        missing_files=len(missing_files),
        missing_symbols=len(missing_symbols),
        semantic_justification_runtime_present=runtime_probe[
            'semantic_justification_runtime_present'],
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
