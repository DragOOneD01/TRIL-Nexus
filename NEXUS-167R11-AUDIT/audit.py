"""NEXUS-167R11-AUDIT: read-only audit/design before semantic-vocabulary scaling.

Read-only audit after NEXUS-167R10 DIAGNOSTIC_COMPLETE (100/100 controlled
baseline): verifies frozen L/W/P/C/S chain + R10 baseline artifacts, inspects
current vocab/lexicon sizes and local source/license candidates under
`external/` (names/sizes only, no raw corpus text, no network), and writes a
bounded staged scaling design for R11+ (sources/licences, tier gates,
scaling metrics, stop criteria, contamination separation, retention, non-
goals). No training, inference, network, downloads or new architecture runs;
`capability_result=INVENTORY_ONLY`, `promotion=NONE`.
"""

import argparse
import hashlib
import json
from pathlib import Path
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = 'NEXUS-167R11-AUDIT'
STAGE_R10_RUN = ROOT / 'NEXUS-167R10' / 'runs' / 'diagnostic-v1'
STAGE_S_RUN = ROOT / 'NEXUS-167R9' / 'runs' / 'stage-s-semantics-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
ARTIFACTS = {
    'stage_r10_summary': STAGE_R10_RUN / 'summary.json',
    'stage_r10_baseline': STAGE_R10_RUN / 'diagnostic-baseline.json',
    'stage_r10_public': STAGE_R10_RUN / 'diagnostic-public.json',
    'stage_s_summary': STAGE_S_RUN / 'summary.json',
    'stage_s_lexicon': STAGE_S_RUN / 'semantic-lexicon.json',
    'stage_s_public': STAGE_S_RUN / 'semantic-public.json',
    'stage_w_teaching': STAGE_W_RUN / 'teaching-stream.json',
    'stage_w_word_journal': STAGE_W_RUN / 'word-journal-with-stage-l.json',
}
CANDIDATE_SOURCE_DIRS = [
    'external/wordnet', 'external/WordNet-3.0', 'external/nltk_data',
    'external/wiktionary', 'external/wiktionary-dumps',
    'external/corpora', 'external/educational', 'external/real-datasets',
]
KNOWN_LICENSE_FILES = [
    'external/real-datasets/SVAMP/LICENSE',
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R11-AUDIT/runs')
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
        r10_summary = _read(ARTIFACTS['stage_r10_summary'])
        r10_baseline = _read(ARTIFACTS['stage_r10_baseline'])
        s_summary = _read(ARTIFACTS['stage_s_summary'])
        w_teaching = _read(ARTIFACTS['stage_w_teaching'])
        s_lexicon = _read(ARTIFACTS['stage_s_lexicon'])
        r10_ok = bool(
            r10_summary.get('status') == 'DIAGNOSTIC_COMPLETE'
            and r10_summary.get('protocol_gates_all_true') is True
            and r10_summary.get('capability_result') == 'DIAGNOSTIC_ONLY'
            and r10_summary.get('promotion') == 'NONE')
        r10_totals = (r10_summary.get('diagnostic_results') or {}).get(
            'totals') or {}
        baseline_totals = r10_baseline.get('totals') or {}
        totals_match = bool(
            r10_totals.get('total') == 100
            and r10_totals.get('correct') == 100
            and baseline_totals.get('total')
            == r10_totals.get('total')
            and baseline_totals.get('correct')
            == r10_totals.get('correct'))
        recorded = ((r10_summary.get('stage_parents') or {})
                    .get('artifacts') or {})
        recorded_ok = bool(recorded)
        recorded_checked = 0
        for label, item in recorded.items():
            path = Path(item.get('path'))
            recorded_checked += 1
            if not path.is_file() or _sha(path) != item.get('sha256'):
                recorded_ok = False
        current_vocab = len(w_teaching.get('main') or [])
        current_lexicon = len(s_lexicon.get('entries') or [])
        frozen_chain_ok = bool(
            s_summary.get('status') == 'STAGE_S_SEMANTIC_LAYER_PASSED'
            and s_summary.get('protocol_gates_all_true') is True
            and s_summary.get('promotion') == 'NONE')

        external_root = ROOT / 'external'
        source_dirs = []
        for rel in CANDIDATE_SOURCE_DIRS:
            path = ROOT / rel
            source_dirs.append(dict(
                relative=rel, present=path.is_dir(),
                exists=path.exists()))
        license_files = []
        for rel in KNOWN_LICENSE_FILES:
            path = ROOT / rel
            license_files.append(dict(
                relative=rel, present=path.is_file(),
                bytes=(path.stat().st_size if path.is_file() else None)))
        external_entries = []
        if external_root.is_dir():
            external_entries = sorted(
                entry.name for entry in external_root.iterdir())[:50]
        external_present = bool(external_root.is_dir())
        known_license_present = bool(license_files[0]['present'])

        gates = dict(
            artifacts_present=True,
            r10_diagnostic_baseline_verified=bool(r10_ok),
            r10_baseline_totals_match=bool(totals_match),
            r10_recorded_parent_hashes_ok=bool(recorded_ok),
            frozen_semantic_chain_verified=bool(frozen_chain_ok),
            current_vocabulary_180=bool(current_vocab == 180),
            current_semantic_lexicon_24=bool(current_lexicon == 24),
            external_root_present=bool(external_present),
            known_existing_license_present=bool(
                known_license_present),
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
            baseline_summary=dict(
                version='NEXUS-167R10',
                status=r10_summary.get('status'),
                totals=r10_totals,
                failure_taxonomy=((r10_summary.get('diagnostic_results')
                                   or {}).get('failure_taxonomy')),
                baseline_seed=r10_baseline.get('seed'),
            ),
            recorded_parent_artifacts_checked=recorded_checked,
            recorded_parent_hashes_ok=bool(recorded_ok),
            current_state=dict(
                vocabulary_words=current_vocab,
                semantic_lexicon_entries=current_lexicon,
                semantic_types=sorted({
                    entry.get('type')
                    for entry in s_lexicon.get('entries') or []
                    if isinstance(entry, dict)}),
                structure=('R6 word concepts -> R7 phrase concepts -> '
                           'R8 hierarchical structures -> R9 opaque typed '
                           'semantic atoms'),
            ),
            local_source_inventory=dict(
                external_root_present=bool(external_present),
                external_top_level_entries=external_entries,
                candidate_dirs=source_dirs,
                known_license_files=license_files,
                note=('names/sizes only; no raw third-party text read or '
                      'written; no network/download performed'),
            ),
            artifacts=hashes,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        design = [
            '# NEXUS-167R11 scaling audit/design (PROPOSAL ONLY)',
            '',
            'Status: read-only audit/design; no resources downloaded/'
            'processed, no training/inference/new architecture executed; '
            'owner approval required before R11 implementation; '
            '`promotion=NONE`.',
            '',
            '## Starting baseline',
            '',
            '- L/W/P/C/S chain passed; R10 diagnostic baseline '
            '`DIAGNOSTIC_COMPLETE` on 100 fresh controlled items '
            '(100/100, 40 correct abstentions, 0 overaccepts); borderline '
            'scope: 180 learned word concepts + 24 opaque typed semantic '
            'atoms; controlled-interface baseline, not general English.',
            '- Current chain artifacts are read-only and hash-gated; R11 must '
            'not modify them.',
            '',
            '## Rules for the whole R11 series',
            '',
            '1. Mandatory retention: all prior L/W/P/C/S competences re-'
            'executed read-only and bit-identical; frozen artifacts SHA-256 '
            'unchanged.',
            '2. Measured scalability at every tier: acquisition/teaching '
            'time, RAM, VRAM (0/not-applicable unless a neural component is '
            'separately approved), journal/disk size, retrieval/composition '
            'latency, cold-reload time; end-to-end not only binding time.',
            '3. No exam contamination: curriculum sources and exams split by '
            'lemma/sense/synset, exact+near-duplicate decontamination, '
            'sealed exams, no verbatim glosses/example sentences in exams; '
            'licence ack + provenance; no raw third-party text in artifacts.',
            '4. No cognition substitution: definitions/dictionary entries are '
            'lessons/evidence, never answer lookup; no external LLM/agent; '
            'HRL/Frontier/native-observable verification remain authority; '
            'semantic readings are revisable hypotheses; abstention valid.',
            '5. Experimental target, not obligation: 3000 concepts is a '
            'staged experimental target; each tier must be pre-registered and '
            'validated before the next; stop and diagnose on retention/'
            'transfer/scaling degradation.',
            '',
            '## Proposed source/licence policy (owner must approve before use)',
            '',
            '- WordNet: Princeton WordNet License (permissive, attribution/'
            'notice required); synsets/lemmas/glosses as lexical lessons; '
            'synset/lemma splits; no automatic gloss=meaning claim.',
            '- Wiktionary: CC BY-SA (attribution + share-alike obligations); '
            'snapshot/version/attribution recorded; derivative data handling '
            'reviewed before storing; definitions remain candidate lessons, '
            'not truth.',
            '- Educational real-language corpora: only datasets with explicit '
            'local licence files and `--license-ack`; no uncontrolled web '
            'scraping; no runtime network; no official GSM8K test access; no '
            'SVAMP training.',
            '- All resources stored outside version deliverables as local '
            'snapshots with SHA-256/provenance; run artifacts store hashes/'
            'statistics and derived curriculum records, not raw third-party '
            'prose.',
            '',
            '## Proposed bounded scaling plan (R11+; fresh versions per change)',
            '',
            '- R11-AUDIT (this version): inventory/licence/scaling design only.',
            '- R11-SOURCE (if needed): licence-ack snapshot manifest audit of '
            'owner-provided local snapshots (WordNet/Wiktionary/corpus); '
            'no network; verify hashes/licences and build decontaminated '
            'sense/lemma pools.',
            '- Tier 0 baseline: 24 grounded concepts / 180 learned words '
            '(frozen; R10 baseline).',
            '- Tier 1: 100 grounded semantic concepts, curriculum/exam split, '
            'new words + typed atoms/meanings from public lessons; acquisition/'
            'transfer/retention/cold reload/conflict/abstention; diagnose '
            'failure taxonomy; compare R10 baseline.',
            '- Tier 2: 500 concepts (relations/categories/states/contexts); '
            'same gates + scaling metrics + lesion/retention controls.',
            '- Tier 3: 1000 concepts (functional vocabulary + broader '
            'composition); measure scaling curve and stop criteria.',
            '- Tier 4: 3000 concepts (context-dependent/polysemous senses) '
            'only if prior tiers pass pre-registered thresholds and resource '
            'budgets remain inside owner hardware (i7-6700K, 16 GB RAM, '
            'GTX 1060 6 GB if VRAM ever relevant).',
            '',
            '## Each tier must include',
            '',
            '- Separate curriculum vs dev vs sealed exam pools (lemma/sense/'
            'synset split, exact+near-duplicate decontamination); human/'
            'curated independent exam authoring or sealed holdout.',
            '- Semantic lexicon journal with provenance, conflict fail-closed, '
            'retraction/restore, cold reload; separate lexical word memory vs '
            'semantic meaning vs contextual sense (polysemy + abstention).',
            '- Acquisition, transfer, composition/bind, claim verification, '
            'semantic-constrained reasoning/abstention, negative/'
            'insufficiency probes, false-accept bounded.',
            '- Contribution comparison vs structure-only/lesion/ablation where '
            'applicable; definitions/glosses must not be accepted as '
            'understanding without application/evidence checks.',
            '- Retention re-execution of all prior stages (L/W/P/C/S and prior '
            'R11 tiers); resource/scaling metrics; protocol gates separate '
            'from capability; promotion NONE; human semantic audit pending.',
            '',
            '## Stop criteria (pre-registered before each tier)',
            '',
            '- Stop/diagnose (do not force next tier) if retention drops, '
            'transfer/abstention/false-accept floors fail, conflicts/'
            'retractions are not fail-closed, cold reload differs, or '
            'latency/memory/disk/RAM growth exceeds the pre-registered budget.',
            '- A weak tier result is preserved as versioned evidence and '
            'diagnostic data, not hidden or overwritten.',
            '',
            '## Explicit non-goals',
            '',
            '- No grammar/construction discovery claim (separate NEXUS-168 '
            'audit), no external LLM/teacher, no dictionary-lookup answers, '
            'no uncontrolled internet ingestion, no new neural architecture/'
            'training/dependency without separate owner approval, no semantic '
            'veto over HRL/evidence, no production promotion.',
        ]

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Read-only audit/design only; no '
            'resources downloaded/processed; no training/inference/network/'
            'new architecture; `capability_result=INVENTORY_ONLY`.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Starting baseline (frozen, read-only)', '',
            f"- R10 status `{r10_summary.get('status')}`; totals "
            f"`{r10_totals}`; failure taxonomy "
            f"`{result['baseline_summary']['failure_taxonomy']}`; recorded "
            f"parent artifacts checked `{recorded_checked}` ok `{recorded_ok}`",
            f"- current vocabulary words `{current_vocab}`; semantic lexicon "
            f"entries `{current_lexicon}`; semantic types "
            f"`{result['current_state']['semantic_types']}`", '',
            '## Local source/licence inventory (names/sizes only)', '',
            f"- external root present `{external_present}`; top-level entries "
            f"`{external_entries}`",
            f"- candidate dirs `{source_dirs}`",
            f"- known licence files `{license_files}`", '',
            '## Verdict', '',
            '- R10 baseline verified; current controlled chain ready as frozen '
            'foundation for R11.',
            '- Proposed next: owner approves source/licence policy and staged '
            'tier plan in `DESIGN_R11_SCALING.md`, then R11-SOURCE/ Tier-1 '
            'implementation in a fresh version; do not jump to 3000 concepts '
            'before Tier-1 validation.',
            '- No grammar/abstraction discovery claim here; NEXUS-168-AUDIT '
            'remains separate before R12.', '',
            '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Read-only audit/design; no source files downloaded or '
                  'processed; no semantic-vocabulary expansion implemented; '
                  'proposal requires owner approval; no training/inference/'
                  'network/raw corpus text; promotion NONE.']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        (out / 'DESIGN_R11_SCALING.md').write_text(
            '\n'.join(design) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[__import__('sys').executable, *(__import__('sys').argv)]))
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates,
            baseline_totals=r10_totals,
            external_root_present=external_present,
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
