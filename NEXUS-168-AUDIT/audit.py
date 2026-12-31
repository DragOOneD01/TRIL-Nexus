"""NEXUS-168-AUDIT: read-only audit/design for discovery vs selection.

Read-only audit before R12 (discovery of semantic/linguistic structure /
abstraction) after the completed L/W/P/C/S/R10/R11 Tier-1..Tier-4 scaling
chain. Verifies frozen artifacts/hashes, inventories existing discovery/
abstraction/selection/evidence mechanisms read-only, and writes a bounded
R12 experiment design that separates hypothesis GENERATION from HRL/Frontier
SELECTION and native VERIFICATION, with mandatory baselines/controls and no
hand-coded target grammar. No training/inference/network/raw text/new
architecture executed; `promotion=NONE`.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-168-AUDIT'
TIER4_RUN = ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
TIER3_RUN = ROOT / 'NEXUS-167R11T3' / 'runs' / 'tier3-semantic-v1'
ARTIFACTS = {
    'tier4_summary': TIER4_RUN / 'summary.json',
    'tier4_word_teaching': TIER4_RUN / 'tier4-word-teaching.json',
    'tier4_lexicon': TIER4_RUN / 'tier4-lexicon.json',
    'tier4_public': TIER4_RUN / 'tier4-public.json',
    'tier4_scaling': TIER4_RUN / 'scaling-metrics.json',
    'tier4_metadata': TIER4_RUN / 'tier4-metadata.json',
    'tier3_summary': TIER3_RUN / 'summary.json',
}
COMPONENT_FILES = [
    ('abstraction_tasks_124', 'NEXUS-124/tasks124.py',
     'abstraction/task reference (René line)'),
    ('hrl_selector_128r1', 'NEXUS-128R1/selector128r1.py',
     'HRL candidate selection reference'),
    ('selector_inventory_128r3', 'NEXUS-128R3/inventory128r3.py',
     'selection inventory/candidate reference'),
    ('hypothesis_inventory_144b', 'NEXUS-144B/inventory144b.py',
     'autonomous hypothesis/proposal inventory'),
    ('hypothesis_probes_144b', 'NEXUS-144B/probes144b.py',
     'hypothesis/loop probes reference'),
    ('hypothesis_probes_145b', 'NEXUS-145B-R1/probes145b.py',
     'epistemic/evidence-loop probe reference'),
    ('abstraction_synthesis_156a', 'NEXUS-156A/synthesis156a.py',
     'procedural abstraction/synthesis reference'),
    ('evidence_schema_157a', 'NEXUS-157A/evidence157a.py',
     'public evidence-graph schema'),
    ('justification_152b', 'NEXUS-152B/grounding152b.py',
     'J1-J8 evidence/justification interface'),
    ('epistemic_access_090r1', 'NEXUS-090R1/access090r1.py',
     'native access/evidence authority reference'),
    ('native_gates_090r1', 'NEXUS-090R1/gates090r1.py',
     'native access gate reference'),
    ('concept_acquisition_166a', 'NEXUS-166A/audit166a.py',
     'fictitious concept acquisition reference'),
    ('concept_internalization_166a4', 'NEXUS-166A-4/run.py',
     'concept/vocabulary internalization reference'),
    ('tier4_semantic_foundation', 'NEXUS-167R11T4/tier4_runtime.py',
     'current 3000-concept semantic foundation'),
]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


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
        parser.error('--out must be a child of NEXUS-168-AUDIT/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0)
    try:
        for label, path in ARTIFACTS.items():
            if not path.is_file():
                raise FileNotFoundError(path)
        hashes = {label: dict(path=str(path), sha256=_sha(path))
                  for label, path in ARTIFACTS.items()}
        t4_summary = _read(ARTIFACTS['tier4_summary'])
        t3_summary = _read(ARTIFACTS['tier3_summary'])
        word_teaching = _read(ARTIFACTS['tier4_word_teaching'])
        t4_ok = bool(
            t4_summary.get('status')
            == 'R11_TIER4_SEMANTIC_EXPANSION_PASSED'
            and t4_summary.get('protocol_gates_all_true') is True
            and t4_summary.get('capability_result') == 'PARTIAL'
            and t4_summary.get('promotion') == 'NONE'
            and all((t4_summary.get('stage_tier4_mastery') or {}).values())
            and t3_summary.get('status')
            == 'R11_TIER3_SEMANTIC_EXPANSION_PASSED')
        recorded = ((t4_summary.get('stage_parents') or {})
                    .get('artifacts') or {})
        recorded_ok = bool(recorded)
        recorded_checked = 0
        for label, item in recorded.items():
            path = Path(item.get('path'))
            recorded_checked += 1
            if not path.is_file() or _sha(path) != item.get('sha256'):
                recorded_ok = False
        scaling = _read(ARTIFACTS['tier4_scaling'])
        components = []
        for name, rel, role in COMPONENT_FILES:
            path = ROOT / rel
            item = dict(name=name, path=str(path), role=role,
                        present=path.is_file())
            if path.is_file():
                text = path.read_text(encoding='utf-8', errors='replace')
                item['sha256'] = _sha(path)
                symbols = _top_symbols(text)
                item['symbol_count'] = len(symbols)
                item['symbols_sample'] = symbols[:12]
            components.append(item)
        components_present = bool(
            all(item['present'] for item in components))
        gates = dict(
            artifacts_present=True,
            tier4_chain_verified=bool(t4_ok),
            recorded_parent_hashes_ok=bool(recorded_ok),
            component_files_present=bool(components_present),
            tier4_synthetic_fill_zero=bool(
                word_teaching.get('synthetic_fill_words') == 0),
            tier4_grounded_3000=bool(
                (t4_summary.get('exam_metadata') or {}).get(
                    'grounded_concepts') == 3000),
            no_training=True,
            no_inference=True,
            no_network=True,
            no_raw_corpus_text=True,
            read_only=True,
            no_promotion=True,
        )
        all_gates = all(gates.values())
        result.update(
            status='AUDIT_COMPLETE' if all_gates else 'AUDIT_PARTIAL',
            capability_result='INVENTORY_ONLY',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            frozen_chain=dict(
                tier4_status=t4_summary.get('status'),
                tier4_mastery=t4_summary.get('stage_tier4_mastery'),
                tier4_metadata=t4_summary.get('exam_metadata'),
                recorded_parent_artifacts_checked=recorded_checked,
                recorded_parent_hashes_ok=bool(recorded_ok),
                scaling_summary=dict(
                    vocabulary_words=scaling.get(
                        'vocabulary_words_tier4'),
                    grounded_concepts=scaling.get(
                        'grounded_concepts_tier4'),
                    predict_latency_ms_per_item=scaling.get(
                        'tier4_latency_ms_per_item'),
                    tracemalloc_peak_bytes=scaling.get(
                        'tracemalloc_peak_bytes'),
                    vram=scaling.get('vram')),
            ),
            components=components,
            artifacts=hashes,
            verdict=dict(
                discovery_mechanisms_available_as_references=True,
                current_chain_provides_grounded_vocabulary_and_verifier=
                    True,
                no_discovery_experiment_implemented_yet=True,
                recommended_next=('owner approval of bounded R12 design '
                                  '(generator/selector/verifier separated, '
                                  'baselines/controls mandatory), then new '
                                  'versioned implementation'),
            ),
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        design = [
            '# NEXUS-168 R12 bounded discovery design (PROPOSAL ONLY)',
            '',
            'Status: read-only audit/design; no R12 experiment implemented or '
            'executed; owner approval required before implementation; '
            '`promotion=NONE`.',
            '',
            '## Core methodological warning (from owner/ChatGPT discussion)',
            '',
            '- **Discovery != selection.** If Python enumerates all target '
            'grammar/construction schemas and HRL/Frontier only picks one, '
            'that demonstrates selection + verification, not discovery of a '
            'new structure.',
            '- Therefore R12 must explicitly separate: (A) hypothesis '
            'GENERATOR (general mechanism over declared primitives, not a '
            'list of target schemas), (B) HRL/Frontier SELECTOR (ranks/'
            'selects proposals), (C) native/observable VERIFIER (accepts/'
            'rejects/retracts). Report counts/metrics for each separately.',
            '- We may declare a general primitive basis (tokens, positions, '
            'state predicates, native VM ops) but MUST NOT embed '
            '`gave -> transfer(agent,recipient,theme,quantity)` or any '
            'target construction in generator/harness.',
            '',
            '## Reusable validated components (read-only references)',
            '',
            '- 166A/166A-4: acquisition journal, conflict/retraction, '
            'ConceptMemory internalization; 166B projection pattern.',
            '- 124-128/156A: abstraction/induction task patterns, HRL '
            'Frontier selection, procedural synthesis/abstraction; 144B/145B '
            'hypothesis/evidence-loop probes; 152B/157A evidence/'
            'justification; 090R1 native access/evidence authority.',
            '- Current L/W/P/C/S/R10/R11 Tier-1..4 foundation: 3000 learned '
            'word concepts, 3000 grounded typed semantic atoms, hierarchical '
            'structures/binds/claims/reasoning/abstention; retained '
            'bit-identically.',
            '- No external LLM/teacher at runtime; no new external solver/'
            'neural training/dependency without separate owner approval.',
            '',
            '## Proposed bounded domain for R12',
            '',
            '- Grounded mini-world of simple transfer/inventory events with '
            'public observable before/after states and public sentences '
            'over learned word tokens (curriculum only; no raw third-party '
            'question text; evaluator gold sealed).',
            '- Example lesson shape (transparent curriculum, not runtime '
            'schema): three experiences `X gave Y N objects` each with '
            'public before/after entity inventories; one transfer held out '
            'with new names/objects/quantities; then a paraphrase family '
            '(`Y received N objects from X`) tested for discovered '
            'equivalence without supplying the paraphrase rule.',
            '- Unknown-word probe: sentence with unknown verb (e.g. '
            '`daxed`) + public inventories requested by TRIL via '
            'evidence_need; after observations TRIL proposes/verifies/'
            'consolidates a generalization and reuses it, or abstains.',
            '- Public evidence/observations and runtime hypotheses separated '
            'from sealed evaluator gold; no evaluator mapping used to build '
            'generator or observation queries.',
            '',
            '## Mandatory controls / baselines',
            '',
            '1. hand-coded schema baseline (shows what comes from our '
            'schema vs discovery);',
            '2. selection-only baseline (fixed Python candidate list; '
            'isolates selection vs generation);',
            '3. random/shuffled-state control (must not commit/accept);',
            '4. language-only control without observable states (must not '
            'invent verified meaning; abstain/evidence_need);',
            '5. causal ablations (remove an experience/role/evidence; '
            'measure selective degradation);',
            '6. historical Transformer baseline separate (not in native '
            'acquisition; matched independent comparison remains R169).',
            '',
            '## Metrics (separate, honest)',
            '',
            '- generator: number/coverage of general hypotheses proposed '
            'without target-schema leakage;',
            '- selector: HRL/Frontier choice quality vs all proposals;',
            '- verifier: native/observable yes/no/unknown, false commits, '
            'abstentions, evidence_need relevance/count;',
            '- transfer: new names/objects/quantities; unseen construction/'
            'paraphrase; unknown-word acquisition and reuse;',
            '- contradiction/retraction, rollback, cold reload, retention of '
            'all L/W/P/C/S/R10/R11 Tiers;',
            '- resource/scaling metrics and explicit protocol vs capability '
            'gates; `promotion=NONE`; human semantic audit pending.',
            '',
            '## Explicit non-goals',
            '',
            '- No hardcoded target grammar/semantic switchboard; no hidden '
            'solver; no external LLM/agent; no uncontrolled internet; no '
            'training/new architecture/dependency without separate approval; '
            'no claim of discovery from selection-only harness; no semantic '
            'authority veto over HRL/evidence.',
        ]

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Read-only audit/design only; no '
            'training/inference/network/raw text/new architecture; '
            '`capability_result=INVENTORY_ONLY`.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen chain', '',
            f"- Tier-4 status `{t4_summary.get('status')}`; Tier-3 status "
            f"`{t3_summary.get('status')}`; recorded parent artifacts "
            f"checked `{recorded_checked}` ok `{recorded_ok}`",
            f"- Tier-4 scaling summary `{result['frozen_chain']['scaling_summary']}`"
            f"; grounded `{result['frozen_chain']['tier4_metadata'].get('grounded_concepts')}`"
            f"; synthetic fill `{word_teaching.get('synthetic_fill_words')}`",
            '', '## Discovery/abstraction component inventory (read-only)', '']
        for item in components:
            lines.append(
                f"- `{item['name']}`: present `{item['present']}`; "
                f"path `{item['path']}`; role {item['role']}; symbols "
                f"`{item.get('symbol_count')}`; sha256 "
                f"`{item.get('sha256')}`")
        lines += [
            '', '## Verdict', '',
            '- Existing discovery/abstraction/hypothesis/selection/evidence '
            'mechanisms are separate references, not yet wired into a '
            'language-discovery experiment.',
            '- Current L/W/P/C/S/R10/R11 Tiers 1..4 provide a frozen 3000-'
            'concept foundation/verifier vocabulary; no discovery experiment '
            'implemented yet.',
            '- Proposed next: owner approval of bounded R12 design in '
            '`DESIGN_R12_DISCOVERY.md` (generator/selector/verifier '
            'separated; mandatory baselines/controls), then new versioned '
            'implementation.', '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Read-only audit/design only; no R12 implementation or '
                  'training/inference/network/raw corpus text; proposal '
                  'requires owner approval; promotion NONE.']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        (out / 'DESIGN_R12_DISCOVERY.md').write_text(
            '\n'.join(design) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[__import__('sys').executable, *(__import__('sys').argv)]))
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates,
            synthetic_fill=word_teaching.get('synthetic_fill_words'),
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
        print(json.dumps(dict(stage='ERROR',
                              detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
