"""NEXUS-169-AUDIT: read-only audit/design for harder independent R169 evals.

Read-only audit after R12R1 bounded discovery passed (`R12_BOUNDED_DISCOVERY_PASSED`,
52/52 query items; `capability_result=PARTIAL`, promotion NONE). R12 was a
controlled saturation pilot (hand-coded and selection-only baselines also
1.0; remove-one experience still 1.0), so the next planned step is a harder
independent evaluation design with a matched, separate Transformer reference.
This audit verifies the frozen R12R1/R11 Tier-4/164B/166B provenance and
inventories available artifacts/datasets read-only; it writes a bounded R169
design proposal and executes no training, inference, network or new
architecture. `promotion=NONE`.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-169-AUDIT'
R12R1_RUN = ROOT / 'NEXUS-167R12R1' / 'runs' / 'r12-discovery-r1-v1'
R12_RUN = ROOT / 'NEXUS-167R12' / 'runs' / 'r12-discovery-v1'
R11T4_RUN = ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
R11T3_RUN = ROOT / 'NEXUS-167R11T3' / 'runs' / 'tier3-semantic-v1'
AUDIT168_RUN = ROOT / 'NEXUS-168-AUDIT' / 'runs' / 'audit-v1'
REF164B_RUN = ROOT / 'NEXUS-164B' / 'runs' / 'semantic-acq-v1'
REF166B_RUN = ROOT / 'NEXUS-166B' / 'runs' / 'conceptmemory-real-v1'
DATASET_ROOT = ROOT / 'external' / 'real-datasets'
SVAMP_LICENSE = DATASET_ROOT / 'SVAMP' / 'LICENSE'
TRAIN_CSV = (
    DATASET_ROOT / 'SVAMP' / 'data' / 'mawps-asdiv-a_svamp' / 'train.csv')
GSM_Q = ROOT / 'NEXUS-148B' / 'runs' / 'gsm8k-v1' / 'questions.jsonl'
ARTIFACTS = {
    'r12r1_summary': R12R1_RUN / 'summary.json',
    'r12r1_report': R12R1_RUN / 'REPORT.md',
    'r12_failed_summary': R12_RUN / 'summary.json',
    'r11t4_summary': R11T4_RUN / 'summary.json',
    'r11t3_summary': R11T3_RUN / 'summary.json',
    'audit168_summary': AUDIT168_RUN / 'summary.json',
    'audit168_design': AUDIT168_RUN / 'DESIGN_R12_DISCOVERY.md',
    'ref164b_summary': REF164B_RUN / 'summary.json',
    'ref166b_summary': REF166B_RUN / 'summary.json',
    'svamp_license': SVAMP_LICENSE,
    'train_csv': TRAIN_CSV,
    'gsm_questions_exposed50': GSM_Q,
}
COMPONENT_FILES = [
    ('r12_hypothesis_runtime', 'NEXUS-167R12/hypothesis_runtime.py',
     'bounded discovery runtime (generator/selector/verifier)'),
    ('r12_exams', 'NEXUS-167R12/exams167r12.py',
     'R12 transfer/paraphrase/unknown-word exams'),
    ('r12_controls', 'NEXUS-167R12/controls167r12.py',
     'R12 mandatory controls and ablations'),
    ('r12r1_entry', 'NEXUS-167R12R1/run.py',
     'R12R1 dependency-path fix wrapper'),
    ('tier4_runtime', 'NEXUS-167R11T4/tier4_runtime.py',
     'frozen 3000-concept semantic runtime'),
    ('tier4_exams', 'NEXUS-167R11T4/exams167r11t4.py',
     'frozen Tier-4 semantic exams'),
    ('evidence157a', 'NEXUS-157A/evidence157a.py',
     'real-derived evidence schema/curriculum'),
    ('ref164b_entry', 'NEXUS-164B/run.py',
     'historical Transformer 164B baseline entry (read-only)'),
    ('ref166b_entry', 'NEXUS-166B/run.py',
     'historical ConceptMemory projection baseline entry (read-only)'),
    ('eval_taxonomy', 'DOCS/docs/EVALUATION_TAXONOMY.md',
     'capability/provenance taxonomy reference'),
    ('historical_archive', 'DOCS/docs/HISTORICAL_ARCHIVE.md',
     'historical index reference'),
    ('tire0011_external', 'external/tire0011-evaluation',
     'local external evaluation reference directory'),
]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _exists_and_hash(path):
    path = Path(path)
    return dict(path=str(path), exists=path.is_file(),
                sha256=_sha(path) if path.is_file() else None)


def _top_symbols(text):
    names = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(('def ', 'class ')):
            name = stripped.split()[1].split('(')[0].split(':')[0]
            if name:
                names.append(name)
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-169-AUDIT/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0)

    try:
        missing = [str(path) for path in ARTIFACTS.values()
                   if not path.is_file()]
        if missing:
            raise FileNotFoundError('; '.join(missing))
        hashes = {label: _exists_and_hash(path)
                  for label, path in ARTIFACTS.items()}
        r12 = _read(ARTIFACTS['r12r1_summary'])
        r12_failed = _read(ARTIFACTS['r12_failed_summary'])
        t4 = _read(ARTIFACTS['r11t4_summary'])
        t3 = _read(ARTIFACTS['r11t3_summary'])
        a168 = _read(ARTIFACTS['audit168_summary'])
        ref164 = _read(ARTIFACTS['ref164b_summary'])
        ref166 = _read(ARTIFACTS['ref166b_summary'])

        r12_ok = bool(
            r12.get('status') == 'R12_BOUNDED_DISCOVERY_PASSED'
            and r12.get('protocol_gates_all_true') is True
            and r12.get('capability_result') == 'PARTIAL'
            and r12.get('provenance_status') == 'VERIFIED'
            and r12.get('promotion') == 'NONE'
            and all((r12.get('stage_mastery') or {}).values()))
        r12_failed_ok = bool(
            r12_failed.get('status') == 'FAIL'
            and r12_failed.get('promotion') == 'NONE'
            and 'synth120' in str(r12_failed.get('error', '')))
        t4_ok = bool(
            t4.get('status') == 'R11_TIER4_SEMANTIC_EXPANSION_PASSED'
            and t4.get('protocol_gates_all_true') is True
            and t4.get('promotion') == 'NONE')
        a168_ok = bool(
            a168.get('status') == 'AUDIT_COMPLETE'
            and a168.get('protocol_gates_all_true') is True)
        recorded = ((r12.get('stage_parents') or {}).get('artifacts') or {})
        recorded_checked = 0
        recorded_ok = bool(recorded)
        for _label, item in recorded.items():
            path = Path(item.get('path'))
            recorded_checked += 1
            if not path.is_file() or _sha(path) != item.get('sha256'):
                recorded_ok = False
        if not recorded_ok:
            raise RuntimeError('R12R1 recorded parent artifact hash mismatch')

        components = []
        for name, rel, role in COMPONENT_FILES:
            path = ROOT / rel
            present = path.exists()
            item = dict(name=name, path=str(path), role=role,
                        present=bool(present))
            if path.is_file():
                item['sha256'] = _sha(path)
                text = path.read_text(encoding='utf-8', errors='replace')
                symbols = _top_symbols(text)
                item['symbol_count'] = len(symbols)
                item['symbols_sample'] = symbols[:10]
            elif path.is_dir():
                item['is_directory'] = True
            components.append(item)
        components_present = all(item['present'] for item in components)

        blocks = ((r12.get('exam_results') or {}).get('blocks') or {})
        block_acc = {name: block.get('accuracy')
                     for name, block in blocks.items()}
        controls = r12.get('controls') or {}
        hand = ((controls.get('hand_coded') or {}).get('results') or {})
        selection = ((controls.get('selection_only') or {}).get('results')
                     or {})
        remove_one = (((controls.get('experience_ablation') or {})
                       .get('remove_one') or {}).get('results') or {})
        role_ablation_acc = {
            role: (value.get('results') or {}).get('accuracy')
            for role, value in ((controls.get('role_ablations') or {})
                                .get('roles') or {}).items()}
        saturation = dict(
            block_accuracies=block_acc,
            all_query_blocks_perfect=bool(
                block_acc and all(value == 1.0
                                  for value in block_acc.values())),
            hand_coded_perfect=bool(
                all(value.get('accuracy') == 1.0
                    for value in hand.values()) if hand else False),
            selection_only_perfect=bool(
                all(value.get('accuracy') == 1.0
                    for value in selection.values()) if selection else False),
            remove_one_experience_perfect=bool(
                remove_one.get('accuracy') == 1.0),
            role_ablation_accuracies=role_ablation_acc,
            interpretation=('R12 is a saturated controlled pilot: all fresh '
                            'query blocks 1.0, hand-coded and selection-only '
                            'baselines 1.0, and removing one experience still '
                            '1.0. Passing protocol gates does not demonstrate '
                            'hard discovery or general semantics; harder '
                            'independent tests are required.'))
        saturated = bool(
            saturation['all_query_blocks_perfect']
            and saturation['hand_coded_perfect']
            and saturation['selection_only_perfect']
            and saturation['remove_one_experience_perfect'])

        real_sources = dict(
            svamp_license_sha256=_sha(SVAMP_LICENSE),
            train_csv_sha256=_sha(TRAIN_CSV),
            train_csv_bytes=TRAIN_CSV.stat().st_size,
            gsm_exposed50_path=str(GSM_Q),
            gsm_exposed50_present=GSM_Q.is_file(),
            note=('raw third-party question text is not copied into audit '
                  'artifacts; paths/hashes only; official GSM8K test remains '
                  'sealed if present elsewhere'))
        transformer_refs = dict(
            transformer_164b=dict(
                path=str(ARTIFACTS['ref164b_summary']),
                sha256=_sha(ARTIFACTS['ref164b_summary']),
                status=ref164.get('status'),
                capability_result=ref164.get('capability_result'),
                promotion=ref164.get('promotion'),
                dev_end2end=ref164.get('dev_end2end'),
                sealed_end2end=ref164.get('sealed_end2end')),
            transformer_166b=dict(
                path=str(ARTIFACTS['ref166b_summary']),
                sha256=_sha(ARTIFACTS['ref166b_summary']),
                status=ref166.get('status'),
                capability_result=ref166.get('capability_result'),
                promotion=ref166.get('promotion'),
                dev_end2end=ref166.get('dev_end2end'),
                sealed_end2end=ref166.get('sealed_end2end')))
        gates = dict(
            artifacts_present=True,
            r12r1_chain_verified=bool(r12_ok),
            r12_failed_preserved=bool(r12_failed_ok),
            tier4_chain_verified=bool(t4_ok),
            audit168_verified=bool(a168_ok),
            recorded_parent_hashes_ok=bool(recorded_ok),
            component_files_present=bool(components_present),
            real_dataset_sources_present=bool(
                SVAMP_LICENSE.is_file() and TRAIN_CSV.is_file()),
            transformer_references_present=bool(
                ARTIFACTS['ref164b_summary'].is_file()
                and ARTIFACTS['ref166b_summary'].is_file()),
            saturation_documented=bool(saturated),
            no_training=True,
            no_inference=True,
            no_network=True,
            no_raw_corpus_text=True,
            read_only=True,
            no_promotion=True)
        all_gates = all(gates.values())
        result.update(
            status='AUDIT_COMPLETE' if all_gates else 'AUDIT_PARTIAL',
            capability_result='INVENTORY_ONLY',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            frozen_chain=dict(
                r12r1_status=r12.get('status'),
                r12r1_capability=r12.get('capability_result'),
                r12r1_provenance=r12.get('provenance_status'),
                r12r1_recorded_parent_artifacts_checked=recorded_checked,
                r12r1_recorded_parent_hashes_ok=bool(recorded_ok),
                r12_failed_status=r12_failed.get('status'),
                r12_failed_error_preserved=bool(r12_failed_ok),
                tier4_status=t4.get('status'),
                tier3_status=t3.get('status'),
                audit168_status=a168.get('status'),
                r12r1_stage_mastery=r12.get('stage_mastery')),
            saturation=saturation,
            real_sources=real_sources,
            transformer_references=transformer_refs,
            components=components,
            artifacts=hashes,
            verdict=dict(
                r12_is_saturated_pilot=bool(saturated),
                r12_not_sufficient_for_general_semantics=True,
                harder_independent_tests_required=True,
                matched_transformer_comparison_not_yet_run=True,
                recommended_next=('owner approval of NEXUS-169 harder '
                                  'independent evaluation design in '
                                  'DESIGN_R169_HARDER_EVAL.md, then a new '
                                  'versioned implementation with sealed '
                                  'splits and matched separate Transformer '
                                  'reference')),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        design = [
            '# NEXUS-169 — harder independent evaluation design (PROPOSAL ONLY)',
            '',
            'Status: read-only audit/design after NEXUS-167R12R1. No R169 '
            'experiment implemented or executed; owner approval required; '
            '`promotion=NONE`.',
            '',
            '## Why R12 is not enough',
            '',
            '- R12R1 passed all 52 fresh query items (1.0) but was also 1.0 '
            'for the hand-coded schema and fixed-list selection-only '
            'baselines; removing one of three experiences still gave 1.0.',
            '- The generator enumerated one consistent role-position map per '
            'construction; the pilot therefore demonstrates controlled '
            'generator/selector/verifier separation and retention, not '
            'hard discovery, compositional systematicity or real semantics.',
            '- R12 is preserved as a positive protocol/retention pilot; '
            'harder tests must be pre-registered and sealed before looking '
            'at results.',
            '',
            '## Harder independent evaluation proposal (R169)',
            '',
            'All categories remain bounded and use public inputs; evaluator '
            'gold stays sealed. No external LLM/agent/solver at runtime, no '
            'network, no raw third-party question text in artifacts, no '
            'training/new architecture/dependency without separate approval.',
            '',
            '1. **Held-out compositional splits (systematicity)** — withhold '
            'specific combinations of known primitives (roles, objects, '
            'directions, nested structures) from the curriculum rather than '
            'only renaming entities; test the withheld combinations, '
            'direction reversal, nested composition and distractor '
            'structures. Report per-split exact match and abstention.',
            '2. **Ambiguity and context-sensitive sense** — one surface form '
            'with multiple candidate readings; observations/context select '
            'or underdetermine the reading. Require provisional hypotheses, '
            'active evidence gathering and safe abstention when evidence is '
            'insufficient; no parser/semantic veto over HRL access.',
            '3. **Multi-step transfer and counterfactuals** — more than one '
            'state transition, reversals, contradictions, retractions, '
            'recomputed consequences and partial observations; compare '
            'rollback/retraction and cold reload.',
            '4. **Unknown lexical/construction acquisition** — multiple '
            'unknown surface forms per session, noisy/conflicting '
            'observations, active `evidence_need` queries and reuse on unseen '
            'names/objects/quantities; separate acquisition from transfer.',
            '5. **Noise, distractors and insufficiency** — irrelevant '
            'observations, decoy events, off-by-one quantities and cases '
            'designed to require abstention/false-accept tracking.',
            '6. **Real-language independent held-out evaluation** — use the '
            'existing licensed ASDiv/MAWPS salted split and observed SVAMP '
            'regression protocol already used by 164B/166B, plus the '
            'separate exposed-50 diagnostic; keep official GSM8K test sealed '
            'and never train on SVAMP/exposed-50. Compare native frozen chain '
            'against historical Transformer 164B/166B read-only under a '
            'matched item set and clearly separate extraction vs end-to-end '
            'and synthetic vs real-language results. Matched comparison must '
            'be executed as its own arms with identical items/splits; no '
            'head-to-head claim from R12.',
            '',
            '## Mandatory baselines and controls for R169',
            '',
            '- frozen prior runtimes as baselines (R9 / Tier-4 / R12R1);',
            '- hand-coded schema and selection-only fixed-list upper '
            'baselines (reported separately, never runtime components);',
            '- random/shuffled states and language-only controls (must not '
            'invent verified meaning);',
            '- causal ablations: remove role/evidence/context/experience, '
            'lesion semantic lexicon entries, disable repair/retrieval; '
            'report selective degradation, not just one all-or-nothing score;',
            '- separate historical Transformer 164B/166B reference arms, '
            'read-only checkpoints/data provenance, no runtime dependency;',
            '- cold reload from journals/checkpoints without gold; frozen '
            'artifact SHA-256 and native retention gates.',
            '',
            '## Metrics and stop criteria (pre-registered)',
            '',
            '- report every category separately: exact/correct, wrong, '
            'abstention, false-accept, evidence_need relevance, rollback/'
            'recovery, transfer to unseen items, cold reload;',
            '- require a challenging category spread (no single saturated '
            '100% suite presented as discovery); if all categories saturate '
            'even for baselines, classify the suite as too easy and do not '
            'claim discovery;',
            '- fail honestly on any category below its pre-registered floor; '
            'keep protocol gates separate from `capability_result` '
            '(`PARTIAL`/`FAIL`), provenance `VERIFIED`/`UNKNOWN`;',
            '- sealed exam opened only after checkpoints/selection/baselines '
            'are finalized; `promotion=NONE`; human semantic audit pending.',
            '',
            '## Non-goals',
            '',
            '- No hardcoded answers/target grammar table, no hidden symbolic '
            'solver, no external LLM/agent, no uncontrolled internet, no '
            'training/new architecture/new dependency without separate owner '
            'approval, no semantic authority veto; no claim of general '
            'grammar discovery from R12 or from a selection-only harness.',
        ]

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Read-only audit/design after R12R1; '
            'no training/inference/network/raw corpus text; '
            '`capability_result=INVENTORY_ONLY`.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen chain verified', '',
            f"- R12R1 status `{r12.get('status')}`, capability "
            f"`{r12.get('capability_result')}`, provenance "
            f"`{r12.get('provenance_status')}`, recorded parent artifacts "
            f"`{recorded_checked}` ok `{recorded_ok}`",
            f"- R12 failed run preserved: `{r12_failed.get('status')}`; "
            f"Tier-4 `{t4.get('status')}`; Tier-3 `{t3.get('status')}`; "
            f"audit168 `{a168.get('status')}`", '',
            '## R12 saturation evidence (important limitation)', '',
            f"- query block accuracies `{block_acc}`",
            f"- hand-coded baseline perfect `{saturation['hand_coded_perfect']}`; "
            f"selection-only baseline perfect "
            f"`{saturation['selection_only_perfect']}`; remove-one "
            f"experience perfect "
            f"`{saturation['remove_one_experience_perfect']}`",
            f"- interpretation: {saturation['interpretation']}", '',
            '## Available real sources and Transformer references (read-only)',
            '',
            f"- SVAMP license sha256 `{real_sources['svamp_license_sha256']}`; "
            f"train.csv sha256 `{real_sources['train_csv_sha256']}` "
            f"({real_sources['train_csv_bytes']} bytes); exposed-50 path "
            f"present `{real_sources['gsm_exposed50_present']}`",
            f"- Transformer 164B reference: status `{ref164.get('status')}`, "
            f"dev e2e `{ref164.get('dev_end2end')}`, sealed e2e "
            f"`{ref164.get('sealed_end2end')}`",
            f"- Transformer 166B reference: status `{ref166.get('status')}`, "
            f"dev e2e `{ref166.get('dev_end2end')}`, sealed e2e "
            f"`{ref166.get('sealed_end2end')}`", '',
            '## Inventory (read-only)', '']
        for item in components:
            lines.append(
                f"- `{item['name']}`: present `{item['present']}`; "
                f"path `{item['path']}`; role {item['role']}; "
                f"sha256 `{item.get('sha256')}`")
        lines += [
            '', '## Verdict', '',
            '- R12R1 is a valid saturated controlled pilot with strong '
            'protocol/retention evidence, not proof of harder discovery.',
            '- R169 should be a harder independent evaluation with '
            'systematic held-out compositional splits, ambiguity/context, '
            'multi-step/counterfactual cases, unknown-word/evidence loops, '
            'noise/insufficiency, and a separate matched real-language '
            'Transformer 164B/166B comparison arm.',
            '- Proposed design is in `DESIGN_R169_HARDER_EVAL.md`; owner '
            'approval required before implementation; promotion NONE.', '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Read-only audit/design only; no R169 implementation, '
                  'training, inference, network or raw corpus text; proposal '
                  'requires owner approval; promotion NONE.']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        (out / 'DESIGN_R169_HARDER_EVAL.md').write_text(
            '\n'.join(design) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[__import__('sys').executable,
                     *(__import__('sys').argv)]))
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates, saturated=saturated,
            folder=str(out)), ensure_ascii=True), flush=True)
        return 0 if all_gates else 2
    except Exception:
        import traceback
        result.update(status='FAIL', capability_result='FAIL',
                      provenance_status='UNKNOWN',
                      error=traceback.format_exc())
        error_path = out / 'summary.json'
        if error_path.exists():
            error_path = out / 'error-summary.json'
        _write(error_path, result)
        print(json.dumps(dict(
            stage='ERROR', detail=traceback.format_exc()),
            ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
