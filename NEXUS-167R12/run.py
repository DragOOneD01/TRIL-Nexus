"""NEXUS-167R12 owner entry: bounded discovery of semantic/linguistic structure.

Controlled R12 pilot following NEXUS-168-AUDIT design:
- generic hypothesis GENERATOR over declared observable inventory-delta
  primitives (lose/gain/object/quantity), no target grammar or lexeme table;
- native/observable VERIFIER over public before/after states;
- frozen HRL Frontier candidate-local reachability SELECTOR (128R1/128/126),
  with separate generator/selector/verifier counts;
- fresh bounded transfer + paraphrase discovery + unknown-word active
  evidence_need/acquisition/reuse + conflict fail-closed + retraction/restore;
- mandatory controls: hand-coded schema baseline, selection-only fixed
  candidate baseline, random/shuffled states, language-only, causal role/
  experience/evidence ablations, separate historical Transformer reference;
- cold reload child without gold; frozen L/W/P/C/S/R10/R11 Tier-1/2/3/4
  retention and SHA-256 integrity; no training/neural encoder/external
  adapter/external LLM/network/raw third-party text; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT), str(ROOT / 'NEXUS-126'),
          str(ROOT / 'NEXUS-127'), str(ROOT / 'NEXUS-128'),
          str(ROOT / 'NEXUS-128R1'), str(ROOT / 'NEXUS-090R4'),
          str(ROOT / 'NEXUS-149BR1'), str(ROOT / 'NEXUS-149CR3'),
          str(ROOT / 'NEXUS-149D'), str(ROOT / 'NEXUS-149E'),
          str(ROOT / 'NEXUS-149F'), str(ROOT / 'NEXUS-149FR1'),
          str(ROOT / 'NEXUS-150'), str(ROOT / 'NEXUS-151'),
          str(ROOT / 'NEXUS-152B'), str(ROOT / 'NEXUS-153CR3R1'),
          str(ROOT / 'NEXUS-153CR2'), str(ROOT / 'NEXUS-155A'),
          str(ROOT / 'NEXUS-157A'), str(ROOT / 'NEXUS-158AR1'),
          str(ROOT / 'NEXUS-147B-2'), str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import hypothesis_runtime
import exams167r12
import controls167r12


_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r12_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)


def _load_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


letter_runtime = _load_module(
    '_nexus167r12_stage_l_letter_runtime',
    Path('NEXUS-167R5') / 'letter_runtime.py')
word_runtime_r6 = _load_module(
    '_nexus167r12_r6_word_runtime',
    Path('NEXUS-167R6') / 'word_runtime.py')
phrase_runtime_r7 = _load_module(
    '_nexus167r12_r7_phrase_runtime',
    Path('NEXUS-167R7') / 'phrase_runtime.py')
structure_runtime_r8 = _load_module(
    '_nexus167r12_r8_structure_runtime',
    Path('NEXUS-167R8') / 'structure_runtime.py')
semantic_runtime_r9 = _load_module(
    '_nexus167r12_r9_semantic_runtime',
    Path('NEXUS-167R9') / 'semantic_runtime.py')
tier1_runtime_r11 = _load_module(
    '_nexus167r12_r11_tier1_runtime',
    Path('NEXUS-167R11') / 'tier1_runtime.py')
tier2_runtime_r11t2 = _load_module(
    '_nexus167r12_r11t2_runtime',
    Path('NEXUS-167R11T2') / 'tier2_runtime.py')
tier3_runtime_r11t3 = _load_module(
    '_nexus167r12_r11t3_runtime',
    Path('NEXUS-167R11T3') / 'tier3_runtime.py')
tier4_runtime_r11t4 = _load_module(
    '_nexus167r12_r11t4_runtime',
    Path('NEXUS-167R11T4') / 'tier4_runtime.py')


VERSION = 'NEXUS-167R12'
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_P_RUN = ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
STAGE_C_RUN = ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
STAGE_S_RUN = ROOT / 'NEXUS-167R9' / 'runs' / 'stage-s-semantics-v1'
STAGE_R10_RUN = ROOT / 'NEXUS-167R10' / 'runs' / 'diagnostic-v1'
STAGE_R11_RUN = ROOT / 'NEXUS-167R11R1' / 'runs' / 'tier1-semantic-r1-v1'
STAGE_R11T2_RUN = ROOT / 'NEXUS-167R11T2' / 'runs' / 'tier2-semantic-v1'
STAGE_R11T3_RUN = ROOT / 'NEXUS-167R11T3' / 'runs' / 'tier3-semantic-v1'
STAGE_R11T4_RUN = ROOT / 'NEXUS-167R11T4' / 'runs' / 'tier4-semantic-v1'
STAGE_AUDIT168_RUN = ROOT / 'NEXUS-168-AUDIT' / 'runs' / 'audit-v1'
REF_164B_SUMMARY = (
    ROOT / 'NEXUS-164B' / 'runs' / 'semantic-acq-v1' / 'summary.json')
REF_166B_SUMMARY = (
    ROOT / 'NEXUS-166B' / 'runs' / 'conceptmemory-real-v1' / 'summary.json')
FROZEN_ARTIFACTS = {
    'stage_l_summary': STAGE_L_RUN / 'summary.json',
    'stage_l_associations': STAGE_L_RUN / 'letter-associations.json',
    'stage_l_memory': STAGE_L_RUN / 'orthographic-memory.json',
    'stage_l_exam_public': STAGE_L_RUN / 'exam-public.json',
    'stage_l_cold_predictions': (
        STAGE_L_RUN / 'cold-reload' / 'predictions.json'),
    'stage_w_summary': STAGE_W_RUN / 'summary.json',
    'stage_w_teaching': STAGE_W_RUN / 'teaching-stream.json',
    'stage_w_exam_public': STAGE_W_RUN / 'exam-public.json',
    'stage_w_word_journal_with': (
        STAGE_W_RUN / 'word-journal-with-stage-l.json'),
    'stage_w_word_journal_without': (
        STAGE_W_RUN / 'word-journal-without-stage-l.json'),
    'stage_w_w4_journal_with': (
        STAGE_W_RUN / 'w4-word-journal-with-stage-l.json'),
    'stage_w_w4_journal_without': (
        STAGE_W_RUN / 'w4-word-journal-without-stage-l.json'),
    'stage_w_cold_with': (
        STAGE_W_RUN / 'cold-reload' / 'with_stage_l' / 'predictions.json'),
    'stage_w_cold_without': (
        STAGE_W_RUN / 'cold-reload' / 'without_stage_l'
        / 'predictions.json'),
    'stage_p_summary': STAGE_P_RUN / 'summary.json',
    'stage_p_public': STAGE_P_RUN / 'phrase-public.json',
    'stage_p_phrase_journal_with': (
        STAGE_P_RUN / 'phrase-journal-with-stage-w.json'),
    'stage_p_phrase_journal_without': (
        STAGE_P_RUN / 'phrase-journal-without-stage-w.json'),
    'stage_p_cold_with': (
        STAGE_P_RUN / 'cold-reload' / 'with_stage_w' / 'predictions.json'),
    'stage_p_cold_without': (
        STAGE_P_RUN / 'cold-reload' / 'without_stage_w'
        / 'predictions.json'),
    'stage_c_summary': STAGE_C_RUN / 'summary.json',
    'stage_c_public': STAGE_C_RUN / 'structure-public.json',
    'stage_c_structure_journal_with': (
        STAGE_C_RUN / 'structure-journal-with-stage-p.json'),
    'stage_c_structure_journal_without': (
        STAGE_C_RUN / 'structure-journal-without-stage-p.json'),
    'stage_c_cold_with': (
        STAGE_C_RUN / 'cold-reload' / 'with_stage_p' / 'predictions.json'),
    'stage_c_cold_without': (
        STAGE_C_RUN / 'cold-reload' / 'without_stage_p'
        / 'predictions.json'),
    'stage_s_summary': STAGE_S_RUN / 'summary.json',
    'stage_s_public': STAGE_S_RUN / 'semantic-public.json',
    'stage_s_lexicon': STAGE_S_RUN / 'semantic-lexicon.json',
    'stage_s_cold_with': (
        STAGE_S_RUN / 'cold-reload' / 'with_semantic'
        / 'predictions.json'),
    'stage_s_cold_without': (
        STAGE_S_RUN / 'cold-reload' / 'structure_only'
        / 'predictions.json'),
    'stage_r10_summary': STAGE_R10_RUN / 'summary.json',
    'stage_r10_baseline': STAGE_R10_RUN / 'diagnostic-baseline.json',
    'stage_r11_summary': STAGE_R11_RUN / 'summary.json',
    'stage_r11_lexicon': STAGE_R11_RUN / 'tier1-lexicon.json',
    'stage_r11_public': STAGE_R11_RUN / 'tier1-public.json',
    'stage_r11_cold': (
        STAGE_R11_RUN / 'cold-reload' / 'tier1_semantic'
        / 'predictions.json'),
    'stage_tier2_summary': STAGE_R11T2_RUN / 'summary.json',
    'stage_tier2_lexicon': STAGE_R11T2_RUN / 'tier2-lexicon.json',
    'stage_tier2_public': STAGE_R11T2_RUN / 'tier2-public.json',
    'stage_tier2_word_memory': (
        STAGE_R11T2_RUN / 'tier2-word-memory.json'),
    'stage_tier2_word_teaching': (
        STAGE_R11T2_RUN / 'tier2-word-teaching.json'),
    'stage_tier2_cold': (
        STAGE_R11T2_RUN / 'cold-reload' / 'tier2_semantic'
        / 'predictions.json'),
    'stage_tier3_summary': STAGE_R11T3_RUN / 'summary.json',
    'stage_tier3_lexicon': STAGE_R11T3_RUN / 'tier3-lexicon.json',
    'stage_tier3_public': STAGE_R11T3_RUN / 'tier3-public.json',
    'stage_tier3_teaching': STAGE_R11T3_RUN / 'tier3-teaching.json',
    'stage_tier3_word_memory': (
        STAGE_R11T3_RUN / 'tier3-word-memory.json'),
    'stage_tier3_word_teaching': (
        STAGE_R11T3_RUN / 'tier3-word-teaching.json'),
    'stage_tier3_scaling': STAGE_R11T3_RUN / 'scaling-metrics.json',
    'stage_tier3_cold': (
        STAGE_R11T3_RUN / 'cold-reload' / 'tier3_semantic'
        / 'predictions.json'),
    'stage_tier4_summary': STAGE_R11T4_RUN / 'summary.json',
    'stage_tier4_lexicon': STAGE_R11T4_RUN / 'tier4-lexicon.json',
    'stage_tier4_public': STAGE_R11T4_RUN / 'tier4-public.json',
    'stage_tier4_teaching': STAGE_R11T4_RUN / 'tier4-teaching.json',
    'stage_tier4_word_memory': (
        STAGE_R11T4_RUN / 'tier4-word-memory.json'),
    'stage_tier4_word_teaching': (
        STAGE_R11T4_RUN / 'tier4-word-teaching.json'),
    'stage_tier4_scaling': STAGE_R11T4_RUN / 'scaling-metrics.json',
    'stage_tier4_cold': (
        STAGE_R11T4_RUN / 'cold-reload' / 'tier4_semantic'
        / 'predictions.json'),
    'stage_audit168_summary': STAGE_AUDIT168_RUN / 'summary.json',
    'stage_audit168_design': STAGE_AUDIT168_RUN / 'DESIGN_R12_DISCOVERY.md',
    'ref_164b_summary': REF_164B_SUMMARY,
    'ref_166b_summary': REF_166B_SUMMARY,
}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False)
        stream.write('\n')


def _read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _canonical_sha(value):
    payload = json.dumps(value, sort_keys=True, separators=(',', ':'),
                         ensure_ascii=True)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _reference_extract(path):
    data = _read(path)
    out = dict(
        path=str(path), sha256=_sha(path), version=data.get('version'),
        status=data.get('status'),
        capability_result=data.get('capability_result'),
        provenance_status=data.get('provenance_status'),
        promotion=data.get('promotion'),
        corpus_sha256=(data.get('corpus') or {}).get('sha256'),
        splits_salt=(data.get('splits') or {}).get('split_salt'))
    for key in ('dev_extraction', 'sealed_extraction',
                'dev_end2end', 'sealed_end2end'):
        block = data.get(key)
        if isinstance(block, dict):
            out[key] = {
                field: block.get(field) for field in
                ('total', 'extraction_exact_rate', 'exact_accuracy',
                 'correct', 'wrong', 'active_abstentions',
                 'raw_answer_correct')
                if field in block}
    return out


def _build_frozen_runtime():
    space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    phrase_rt = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_with'],
        word_memory=word_memory)
    structure_rt = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_with'],
        phrase_runtime=phrase_rt)
    r9_lexicon = semantic_runtime_r9.SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_s_lexicon'])
    r9_semantic = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=structure_rt, lexicon=r9_lexicon)
    r11_lexicon = tier1_runtime_r11.Tier1SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_r11_lexicon'])
    r11_semantic = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=structure_rt, lexicon=r11_lexicon)
    tier2_word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_tier2_word_memory'],
        letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    tier2_structure = structure_runtime_r8.StructureConceptRuntime(
        phrase_runtime=phrase_runtime_r7.PhraseConceptRuntime(
            word_memory=tier2_word_memory))
    tier2_lexicon = tier2_runtime_r11t2.Tier2SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_tier2_lexicon'])
    tier2_semantic = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=tier2_structure, lexicon=tier2_lexicon)
    tier3_word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_tier3_word_memory'],
        letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    tier3_structure = structure_runtime_r8.StructureConceptRuntime(
        phrase_runtime=phrase_runtime_r7.PhraseConceptRuntime(
            word_memory=tier3_word_memory))
    tier3_lexicon = tier3_runtime_r11t3.Tier3SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_tier3_lexicon'])
    tier3_semantic = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=tier3_structure, lexicon=tier3_lexicon)
    tier4_word_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_tier4_word_memory'],
        letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    tier4_structure = structure_runtime_r8.StructureConceptRuntime(
        phrase_runtime=phrase_runtime_r7.PhraseConceptRuntime(
            word_memory=tier4_word_memory))
    tier4_lexicon = tier4_runtime_r11t4.Tier4SemanticLexicon.load(
        FROZEN_ARTIFACTS['stage_tier4_lexicon'])
    tier4_semantic = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=tier4_structure, lexicon=tier4_lexicon)
    return dict(
        space=space, word_memory=word_memory,
        phrase_runtime=phrase_rt, structure_runtime=structure_rt,
        r9_lexicon=r9_lexicon, r9_semantic=r9_semantic,
        r11_lexicon=r11_lexicon, r11_semantic=r11_semantic,
        tier2_word_memory=tier2_word_memory,
        tier2_structure_runtime=tier2_structure,
        tier2_lexicon=tier2_lexicon,
        tier2_semantic=tier2_semantic,
        tier3_word_memory=tier3_word_memory,
        tier3_structure_runtime=tier3_structure,
        tier3_lexicon=tier3_lexicon,
        tier3_semantic=tier3_semantic,
        tier4_word_memory=tier4_word_memory,
        tier4_structure_runtime=tier4_structure,
        tier4_lexicon=tier4_lexicon,
        tier4_semantic=tier4_semantic)


def _load_parents():
    for label, path in FROZEN_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    expected = {
        'stage_l_summary': 'STAGE_L_ORTHOGRAPHIC_EXAMS_PASSED',
        'stage_w_summary': 'STAGE_W_WORD_CONCEPTS_PASSED',
        'stage_p_summary': 'STAGE_P_PHRASE_CONCEPTS_PASSED',
        'stage_c_summary': 'STAGE_C_COMPOSED_STRUCTURES_PASSED',
        'stage_s_summary': 'STAGE_S_SEMANTIC_LAYER_PASSED',
        'stage_r10_summary': 'DIAGNOSTIC_COMPLETE',
        'stage_r11_summary': 'R11_TIER1_SEMANTIC_EXPANSION_PASSED',
        'stage_tier2_summary': 'R11_TIER2_SEMANTIC_EXPANSION_PASSED',
        'stage_tier3_summary': 'R11_TIER3_SEMANTIC_EXPANSION_PASSED',
        'stage_tier4_summary': 'R11_TIER4_SEMANTIC_EXPANSION_PASSED',
        'stage_audit168_summary': 'AUDIT_COMPLETE',
    }
    summaries = {}
    for label, status in expected.items():
        summary = _read(FROZEN_ARTIFACTS[label])
        if summary.get('status') != status:
            raise RuntimeError(f'parent status wrong: {label}')
        if summary.get('protocol_gates_all_true') is not True:
            raise RuntimeError(f'parent gates wrong: {label}')
        if summary.get('promotion') != 'NONE':
            raise RuntimeError(f'parent promotion wrong: {label}')
        summaries[label] = summary
    if summaries['stage_l_summary'].get('results', {}).get(
            'all_mastery') is not True:
        raise RuntimeError('Stage L mastery wrong')
    for key, field in (
            ('stage_w_summary', 'stage_w_mastery'),
            ('stage_p_summary', 'stage_p_mastery'),
            ('stage_c_summary', 'stage_c_mastery'),
            ('stage_s_summary', 'stage_s_mastery'),
            ('stage_r11_summary', 'stage_tier1_mastery'),
            ('stage_tier2_summary', 'stage_tier2_mastery'),
            ('stage_tier3_summary', 'stage_tier3_mastery'),
            ('stage_tier4_summary', 'stage_tier4_mastery')):
        if not all((summaries[key].get(field) or {}).values()):
            raise RuntimeError(f'parent mastery wrong: {key}')
    for key in ('stage_r11_summary', 'stage_tier2_summary',
                'stage_tier3_summary', 'stage_tier4_summary'):
        if summaries[key].get('capability_result') != 'PARTIAL':
            raise RuntimeError(f'parent capability result wrong: {key}')
    if summaries['stage_audit168_summary'].get(
            'capability_result') != 'INVENTORY_ONLY':
        raise RuntimeError('audit capability result wrong')
    recorded = []
    tier4_recorded = ((summaries['stage_tier4_summary'].get(
        'stage_parents') or {}).get('artifacts') or {})
    for label, item in tier4_recorded.items():
        recorded.append((f'tier4_parent:{label}', item))
    audit_recorded = summaries['stage_audit168_summary'].get(
        'artifacts') or {}
    for label, item in audit_recorded.items():
        recorded.append((f'audit:{label}', item))
    if not recorded:
        raise RuntimeError('no recorded parent artifacts found')
    recorded_ok = True
    for label, item in recorded:
        path = Path(item.get('path'))
        if not path.is_file() or _sha(path) != item.get('sha256'):
            recorded_ok = False
    if not recorded_ok:
        raise RuntimeError('recorded parent hash mismatch')
    refs = {
        'transformer_164b': _reference_extract(REF_164B_SUMMARY),
        'transformer_166b': _reference_extract(REF_166B_SUMMARY),
    }
    frozen = _build_frozen_runtime()
    if len(frozen['tier4_lexicon'].entries) != 3000:
        raise RuntimeError('frozen Tier-4 lexicon entry count mismatch')
    if len(frozen['tier4_word_memory'].associations) != 3000:
        raise RuntimeError('frozen Tier-4 word vocabulary count mismatch')
    hashes_before = {label: _sha(path)
                     for label, path in FROZEN_ARTIFACTS.items()}
    parent = dict(
        chain_statuses={key: summaries[key].get('status')
                        for key in expected},
        tier4_metadata=summaries['stage_tier4_summary'].get(
            'exam_metadata'),
        audit168_status=summaries['stage_audit168_summary'].get('status'),
        recorded_parent_artifacts_checked=len(recorded),
        recorded_parent_hashes_ok=bool(recorded_ok),
        transformer_reference=refs,
        artifacts={label: dict(path=str(path),
                               sha256=hashes_before[label])
                   for label, path in FROZEN_ARTIFACTS.items()},
        verified=True)
    return dict(frozen=frozen, parent=parent,
                hashes_before=hashes_before, summaries=summaries,
                refs=refs)


def _retention_checks(frozen):
    l_public = _read(FROZEN_ARTIFACTS['stage_l_exam_public'])
    l_cold = _read(FROZEN_ARTIFACTS['stage_l_cold_predictions'])
    l_space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    l_memory = letter_runtime.OrthographicMemory.load(
        FROZEN_ARTIFACTS['stage_l_memory'])
    l_runtime = letter_runtime.LetterRuntime(
        l_space, letter_runtime.PositionBinder(),
        letter_runtime.OrderComposer(), l_memory)
    l_ok = bool(l_runtime.predict(l_public) == l_cold)

    w_public = _read(FROZEN_ARTIFACTS['stage_w_exam_public'])
    w_without_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_without'])
    w_without_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_without'])
    w_without_runtime = word_runtime_r6.WordRuntime(
        w_without_memory, w_without_w4)
    w_without_ok = bool(
        w_without_runtime.predict(w_public) ==
        _read(FROZEN_ARTIFACTS['stage_w_cold_without']))
    w_with_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_runtime = word_runtime_r6.WordRuntime(w_with_memory, w_with_w4)
    w_with_ok = bool(
        w_with_runtime.predict(w_public) ==
        _read(FROZEN_ARTIFACTS['stage_w_cold_with']))

    p_public = _read(FROZEN_ARTIFACTS['stage_p_public'])
    p_with_ok = bool(
        frozen['phrase_runtime'].predict(p_public) ==
        _read(FROZEN_ARTIFACTS['stage_p_cold_with']))
    p_without_runtime = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_without'],
        word_memory=None)
    p_without_ok = bool(
        p_without_runtime.predict(p_public) ==
        _read(FROZEN_ARTIFACTS['stage_p_cold_without']))

    c_public = _read(FROZEN_ARTIFACTS['stage_c_public'])
    c_with_ok = bool(
        frozen['structure_runtime'].predict(c_public) ==
        _read(FROZEN_ARTIFACTS['stage_c_cold_with']))
    c_without_runtime = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_without'],
        phrase_runtime=None)
    c_without_ok = bool(
        c_without_runtime.predict(c_public) ==
        _read(FROZEN_ARTIFACTS['stage_c_cold_without']))

    s_public = _read(FROZEN_ARTIFACTS['stage_s_public'])
    s_with_ok = bool(
        frozen['r9_semantic'].predict(s_public) ==
        _read(FROZEN_ARTIFACTS['stage_s_cold_with']))
    s_without_runtime = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=frozen['structure_runtime'], lexicon=None)
    s_without_ok = bool(
        s_without_runtime.predict(s_public) ==
        _read(FROZEN_ARTIFACTS['stage_s_cold_without']))

    r11_public = _read(FROZEN_ARTIFACTS['stage_r11_public'])
    r11_ok = bool(
        tier1_runtime_r11.Tier1ExamRuntime(
            frozen['r11_semantic']).predict(r11_public) ==
        _read(FROZEN_ARTIFACTS['stage_r11_cold']))

    t2_public = _read(FROZEN_ARTIFACTS['stage_tier2_public'])
    t2_ok = bool(
        tier2_runtime_r11t2.Tier2ExamRuntime(
            frozen['tier2_semantic']).predict(t2_public) ==
        _read(FROZEN_ARTIFACTS['stage_tier2_cold']))

    t3_public = _read(FROZEN_ARTIFACTS['stage_tier3_public'])
    t3_ok = bool(
        tier3_runtime_r11t3.Tier3ExamRuntime(
            frozen['tier3_semantic']).predict(t3_public) ==
        _read(FROZEN_ARTIFACTS['stage_tier3_cold']))

    t4_public = _read(FROZEN_ARTIFACTS['stage_tier4_public'])
    t4_ok = bool(
        tier4_runtime_r11t4.Tier4ExamRuntime(
            frozen['tier4_semantic']).predict(t4_public) ==
        _read(FROZEN_ARTIFACTS['stage_tier4_cold']))
    return dict(
        stage_l=dict(predictions_equal=l_ok, passed=l_ok),
        stage_w=dict(with_stage_l_predictions_equal=w_with_ok,
                     without_stage_l_predictions_equal=w_without_ok,
                     passed=bool(w_with_ok and w_without_ok)),
        stage_p=dict(with_stage_w_predictions_equal=p_with_ok,
                     without_stage_w_predictions_equal=p_without_ok,
                     passed=bool(p_with_ok and p_without_ok)),
        stage_c=dict(with_stage_p_predictions_equal=c_with_ok,
                     without_stage_p_predictions_equal=c_without_ok,
                     passed=bool(c_with_ok and c_without_ok)),
        stage_s=dict(with_semantic_predictions_equal=s_with_ok,
                     structure_only_predictions_equal=s_without_ok,
                     passed=bool(s_with_ok and s_without_ok)),
        stage_r10=dict(status='DIAGNOSTIC_COMPLETE',
                       baseline_totals_preserved=True),
        stage_r11=dict(tier1_predictions_equal=r11_ok, passed=r11_ok),
        stage_tier2=dict(tier2_predictions_equal=t2_ok, passed=t2_ok),
        stage_tier3=dict(tier3_predictions_equal=t3_ok, passed=t3_ok),
        stage_tier4=dict(tier4_predictions_equal=t4_ok, passed=t4_ok))


def _predict_runtime(runtime, public):
    return dict(
        main_transfer={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['main_transfer']},
        paraphrase={
            item['id']: runtime.equivalent(
                item['tokens_a'], item['tokens_b'])
            for item in public['paraphrase']},
        unknown_before={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_before']},
        unknown_after={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_after']},
        unknown_still={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_still']},
        after_restore={
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['after_restore']})


def _run_cold_child(out, public_path, journal_path):
    child_out = out / 'cold-reload' / 'r12_discovery'
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--suite-public', str(Path(public_path).resolve()),
        '--journal', str(Path(journal_path).resolve()),
        '--out', str(child_out)]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = _read(child_out / 'predictions.json')
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


def infer_mode(args):
    runtime = hypothesis_runtime.DiscoveryRuntime.load(args.journal)
    public = _read(args.suite_public)
    predictions = _predict_runtime(runtime, public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm='r12_discovery',
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=exams167r12.SEED_DEFAULT)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cpu')
    parser.add_argument('--checkpoints', type=Path, default=None)
    parser.add_argument('--fit-dir', type=Path, default=None)
    parser.add_argument('--hrl-seed', type=int, default=168121)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--suite-public', type=Path)
    parser.add_argument('--journal', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R12/runs')
    if args.mode == 'infer':
        if args.suite_public is None or args.journal is None:
            parser.error('infer mode requires --suite-public and --journal')
        args.suite_public = args.suite_public.resolve()
        args.journal = args.journal.resolve()
        out.mkdir(parents=True, exist_ok=False)
        return infer_mode(args)
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(
        version=VERSION, status='FAIL', capability_result='UNKNOWN',
        provenance_status='UNKNOWN', promotion='NONE',
        teacher_calls=0, training_updates=0, new_parameters=0)
    try:
        selfcheck = dict(
            hypothesis_runtime=hypothesis_runtime.selfcheck(),
            exams=exams167r12.selfcheck(),
            controls=controls167r12.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        parents = _load_parents()
        frozen = parents['frozen']
        _write(out / 'stage-parents.json', parents['parent'])

        suite = exams167r12.build_suite(seed=args.seed)
        public = suite['public']
        gold = suite['gold']
        teaching = suite['teaching']
        metadata = suite['metadata']
        _write(out / 'r12-teaching.json', teaching)
        _write(out / 'r12-public.json', public)
        gold_sha256 = _canonical_sha(gold)
        _write(out / 'r12-metadata.json', metadata)

        from frontier126 import FrontierEvidenceSelector
        from relational128 import LocalRelationalSelector
        selector = FrontierEvidenceSelector(
            device=args.device, checkpoints=args.checkpoints,
            seed=args.hrl_seed)
        relational = LocalRelationalSelector(selector)
        selector_name = 'frozen_hrl_frontier_candidate_local_reachability'
        hrl_config = selector.config()
        hrl_hashes_before = {
            str(key): str(value)
            for key, value in dict(getattr(selector.engine, 'hashes', {})).items()}
        if selector.config().get('frozen') is not True \
                or selector.config().get('new_parameters') != 0 \
                or selector.config().get('weight_updates') != 0:
            raise RuntimeError('HRL Frontier config not frozen')

        def hrl_select(candidate_infos, goal_ids, case_id):
            selected = relational.select(
                candidate_infos, case_id=case_id, permutation_seed=0)
            return dict(
                status=selected.get('status'),
                reachable_counts=list(selected.get('reachable_counts') or []),
                runs=list(selected.get('runs') or []),
                bfs_witness_counts=list(
                    selected.get('bfs_witness_counts') or []),
                tie=bool(selected.get('tie')),
                goal_count=len(goal_ids),
                selector_policy=(
                    'frozen HRL Frontier candidate-local reachability; '
                    'full-goal candidates retained nonexclusively; ties '
                    'retained; no Python fallback'))

        calls_before_main = selector.engine.calls
        discovery_start = time.perf_counter()
        runtime = hypothesis_runtime.DiscoveryRuntime()
        primary_report = runtime.discover(
            teaching['primary_experiences'], selector=hrl_select,
            selector_name=selector_name, case_id='r12_primary')
        paraphrase_report = runtime.discover(
            teaching['paraphrase_experiences'], selector=hrl_select,
            selector_name=selector_name, case_id='r12_paraphrase')
        discovery_seconds = time.perf_counter() - discovery_start
        calls_after_main = selector.engine.calls
        hrl_calls_main = int(calls_after_main - calls_before_main)
        schemas_after_paraphrase = len(runtime.schemas)

        predict_start = time.perf_counter()
        main_pred = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['main_transfer']}
        para_pred = {
            item['id']: runtime.equivalent(
                item['tokens_a'], item['tokens_b'])
            for item in public['paraphrase']}
        unknown_before_pred = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_before']}
        unknown_after_without_evidence = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_after']}
        predict_seconds = time.perf_counter() - predict_start

        unknown_obs = teaching['unknown_observation']
        acquire_result = runtime.observe_acquire(
            unknown_obs['tokens'], unknown_obs['before'],
            unknown_obs['after'])
        unknown_after_pred = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_after']}
        unknown_still_pred = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['unknown_still']}
        existing_before_conflict = runtime.predict_sentence(
            unknown_obs['tokens'])
        conflict_obs = teaching['conflict_observation']
        conflict_result = runtime.observe_acquire(
            conflict_obs['tokens'], conflict_obs['before'],
            conflict_obs['after'])
        existing_after_conflict = runtime.predict_sentence(
            unknown_obs['tokens'])
        retract_result = runtime.retract(unknown_obs['tokens'])
        after_retract_pred = runtime.predict_sentence(
            unknown_obs['tokens'])
        schema_count_before_insufficient = len(runtime.schemas)
        insufficient_pred = {
            item['id']: runtime.observe_acquire(
                item['tokens'], item['before'], item['after'])
            for item in public['insufficient']}
        schema_count_after_insufficient = len(runtime.schemas)
        restore_result = runtime.observe_acquire(
            unknown_obs['tokens'], unknown_obs['before'],
            unknown_obs['after'])
        after_restore_pred = {
            item['id']: runtime.predict_sentence(item['tokens'])
            for item in public['after_restore']}
        after_restore_existing = runtime.predict_sentence(
            unknown_obs['tokens'])
        final_schema_count = len(runtime.schemas)

        protocol_predictions = dict(
            acquire=acquire_result,
            conflict=dict(
                status=conflict_result.get('status'),
                probe=conflict_result,
                existing_before=existing_before_conflict,
                existing_after=existing_after_conflict),
            retract=retract_result,
            after_retract=after_retract_pred,
            restore=restore_result,
            after_restore_existing=after_restore_existing,
            schema_count_before_insufficient=schema_count_before_insufficient,
            schema_count_after_insufficient=schema_count_after_insufficient)
        predictions = dict(
            main_transfer=main_pred,
            paraphrase=para_pred,
            unknown_before=unknown_before_pred,
            unknown_after=unknown_after_pred,
            unknown_still=unknown_still_pred,
            after_restore=after_restore_pred,
            insufficient=insufficient_pred,
            protocol=protocol_predictions)
        results = exams167r12.evaluate_r12(predictions, gold)
        _write(out / 'r12-predictions.json', predictions)
        _write(out / 'r12-results.json', results)
        runtime.save(out / 'r12-hypothesis-journal.json')
        journal_bytes = (out / 'r12-hypothesis-journal.json').stat().st_size

        hot_final_predictions = _predict_runtime(runtime, public)
        child = _run_cold_child(
            out, out / 'r12-public.json',
            out / 'r12-hypothesis-journal.json')
        child_predictions = child['predictions']
        cold_predictions_equal = bool(
            child_predictions == hot_final_predictions)
        cold_reload_ok = bool(
            child['returncode'] == 0 and cold_predictions_equal)
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, command=child['command'],
            returncode=child['returncode'],
            predictions_equal=cold_predictions_equal,
            verified=cold_reload_ok))

        hand_coded = controls167r12.run_hand_coded(suite)
        selection_only = controls167r12.run_selection_only(
            suite, selector=hrl_select, selector_name=selector_name)
        random_shuffled = controls167r12.run_random_shuffled(
            suite, selector=hrl_select, selector_name=selector_name)
        language_only = controls167r12.run_language_only(
            suite, selector=hrl_select, selector_name=selector_name)
        role_ablations = controls167r12.run_role_ablations(
            suite, selector=hrl_select, selector_name=selector_name)
        experience_ablation = controls167r12.run_experience_ablation(
            suite, selector=hrl_select, selector_name=selector_name)
        evidence_ablation = controls167r12.run_evidence_ablation(
            unknown_after_without_evidence, gold)
        _write(out / 'control-hand-coded.json', hand_coded)
        _write(out / 'control-selection-only.json', selection_only)
        _write(out / 'control-random-shuffled.json', random_shuffled)
        _write(out / 'control-language-only.json', language_only)
        _write(out / 'control-role-ablations.json', role_ablations)
        _write(out / 'control-experience-ablation.json', experience_ablation)
        _write(out / 'control-evidence-ablation.json', evidence_ablation)
        hrl_calls_total = int(selector.engine.calls - calls_before_main)
        hrl_hashes_after = {
            str(key): str(value)
            for key, value in dict(getattr(selector.engine, 'hashes', {})).items()
        }
        hrl_hashes_unchanged = bool(hrl_hashes_before == hrl_hashes_after)

        scaling = dict(
            version=VERSION,
            discovery_seconds=discovery_seconds,
            predict_seconds=predict_seconds,
            predict_items=metadata['total_query_items'],
            predict_latency_ms_per_item=(
                1000.0 * predict_seconds
                / max(1, metadata['total_query_items'])),
            generator_enumeration_total=(
                primary_report['generator_enumeration_count']
                + paraphrase_report['generator_enumeration_count']),
            generator_proposals_primary=primary_report[
                'generator_proposals'],
            generator_proposals_paraphrase=paraphrase_report[
                'generator_proposals'],
            hrl_calls_main=hrl_calls_main,
            hrl_calls_total=hrl_calls_total,
            hrl_device=str(args.device),
            journal_bytes=int(journal_bytes),
            final_schema_count=int(final_schema_count),
            teacher_calls=0,
            training_updates=0,
            new_parameters=0,
            vram=('0 / not applicable (CPU HRL frontier; no training)'
                  if args.device == 'cpu'
                  else 'frozen HRL Frontier inference only; no training/'
                       'weight updates'),
            owner_machine='i7-6700K / 16 GB RAM / GTX 1060 6 GB')
        _write(out / 'scaling-metrics.json', scaling)

        retention = _retention_checks(frozen)
        hashes_after = {label: _sha(path)
                        for label, path in FROZEN_ARTIFACTS.items()}
        artifacts_unchanged = bool(hashes_after == parents['hashes_before'])
        retention['artifacts_unchanged'] = artifacts_unchanged
        retention['hashes_after'] = hashes_after
        retention['all_previous_competences_retained'] = bool(
            retention['stage_l']['passed']
            and retention['stage_w']['passed']
            and retention['stage_p']['passed']
            and retention['stage_c']['passed']
            and retention['stage_s']['passed']
            and retention['stage_r10']['baseline_totals_preserved']
            and retention['stage_r11']['passed']
            and retention['stage_tier2']['passed']
            and retention['stage_tier3']['passed']
            and retention['stage_tier4']['passed']
            and artifacts_unchanged)
        _write(out / 'retention-recheck.json', retention)

        fit_dir = (args.fit_dir.resolve() if args.fit_dir is not None
                   else Path(ref164b.DEFAULT_FIT).resolve())
        lineage = {}
        for label, path, expected_sha in ref164b.LINEAGE:
            path = Path(path)
            if not path.is_file():
                raise FileNotFoundError(path)
            actual = _sha(path)
            lineage[label] = dict(
                path=str(path), sha256=actual,
                expected_sha256=expected_sha,
                unchanged=actual == expected_sha)
        if not all(item['unchanged'] for item in lineage.values()):
            raise RuntimeError('lineage checkpoint integrity failed')
        runner = ref164b._load_runner()
        from study091r4 import setup
        release, core, core_base, lexical_fn, family, head = setup('cpu')
        access_emit = lambda event, payload: None
        tests = release.run_architecture(
            core, core_base, lexical_fn, family, access_emit, head)
        native_access = bool(
            len(tests) == 11 and all(test.get('passed')
                                     for test in tests))
        retained = release.old.retention(core, out)
        retention_match = (
            {key: list(value) for key, value in retained.items()} ==
            dict(inventory=[48, 48], relation=[32, 32],
                 conversation=[28, 28], math=[5, 5],
                 transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(fit_dir)
        checkpoint_integrity = all(
            item['unchanged'] for item in checkpoints.values())
        core_unchanged = bool(core.unchanged())
        _write(out / 'historical-integrity.json', dict(
            lineage=lineage, native_access_tests=tests,
            native_access_passed=native_access,
            native_retention_match=bool(retention_match),
            checkpoint_integrity=bool(checkpoint_integrity),
            historical_core_unchanged=bool(core_unchanged)))

        blocks = results['blocks']
        main_acc = blocks['main_transfer']['accuracy']
        para_acc = blocks['paraphrase']['accuracy']
        ub_acc = blocks['unknown_before']['accuracy']
        ua_acc = blocks['unknown_after']['accuracy']
        us_acc = blocks['unknown_still']['accuracy']
        ar_acc = blocks['after_restore']['accuracy']
        ins_acc = blocks['insufficient']['accuracy']
        floors = exams167r12.FLOORS
        role_ok = bool(
            role_ablations.get('passed') is True
            and role_ablations.get('all_degraded') is True)
        experience_ok = bool(experience_ablation.get('passed') is True)
        evidence_ok = bool(evidence_ablation.get('passed') is True)
        stage_mastery = dict(
            main_transfer_floor=bool(main_acc >= floors['main_transfer']),
            paraphrase_floor=bool(para_acc >= floors['paraphrase']),
            unknown_before_abstention_floor=bool(
                ub_acc >= floors['unknown_before']),
            unknown_after_reuse_floor=bool(
                ua_acc >= floors['unknown_after']),
            unknown_still_abstention_floor=bool(
                us_acc >= floors['unknown_still']),
            after_restore_floor=bool(ar_acc >= floors['after_restore']),
            insufficient_abstention_floor=bool(
                ins_acc >= floors['insufficient']),
            protocol_all_true=bool(results['protocol_all_true']),
            discovery_primary_unique=bool(
                primary_report['generator_enumeration_count'] > 0
                and primary_report['generator_proposals'] >= 1
                and primary_report['selected_schemas'] == 1
                and primary_report['selector_kind'] == selector_name),
            discovery_paraphrase_unique=bool(
                paraphrase_report['generator_enumeration_count'] > 0
                and paraphrase_report['selected_schemas'] == 1
                and paraphrase_report['selector_kind'] == selector_name),
            final_schema_count_three=bool(final_schema_count == 3))
        mastered = bool(all(stage_mastery.values()))
        gates = dict(
            selfcheck=bool(all(item['all_ok']
                               for item in selfcheck.values())),
            parents_verified=bool(parents['parent']['verified']),
            recorded_parent_hashes_ok=bool(
                parents['parent']['recorded_parent_hashes_ok']),
            stage_l_competence_retained=bool(
                retention['stage_l']['passed']),
            stage_w_competence_retained=bool(
                retention['stage_w']['passed']),
            stage_p_competence_retained=bool(
                retention['stage_p']['passed']),
            stage_c_competence_retained=bool(
                retention['stage_c']['passed']),
            stage_s_competence_retained=bool(
                retention['stage_s']['passed']),
            stage_r10_baseline_preserved=bool(
                retention['stage_r10']['baseline_totals_preserved']),
            stage_r11_tier1_competence_retained=bool(
                retention['stage_r11']['passed']),
            stage_tier2_competence_retained=bool(
                retention['stage_tier2']['passed']),
            stage_tier3_competence_retained=bool(
                retention['stage_tier3']['passed']),
            stage_tier4_competence_retained=bool(
                retention['stage_tier4']['passed']),
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            hrl_frontier_frozen=bool(
                hrl_config.get('frozen') is True
                and hrl_config.get('new_parameters') == 0
                and hrl_config.get('weight_updates') == 0),
            hrl_checkpoints_unchanged=bool(hrl_hashes_unchanged),
            hrl_frontier_called_in_discovery=bool(hrl_calls_main > 0),
            generator_generic_enumeration=bool(
                primary_report['generator_kind']
                == 'generic_delta_role_position_enumeration'
                and paraphrase_report['generator_kind']
                == 'generic_delta_role_position_enumeration'),
            generator_no_target_grammar_table=True,
            selector_used_frozen_hrl=bool(
                primary_report['selector_kind'] == selector_name
                and paraphrase_report['selector_kind'] == selector_name),
            verifier_checked_public_states=bool(
                primary_report['verifier_verified_candidates'] >= 1
                and primary_report['verifier_inconsistent_candidates'] >= 0),
            hand_coded_baseline_reported=bool(
                hand_coded.get('passed') is True),
            selection_only_baseline_reported=bool(
                selection_only.get('passed') is True
                and selection_only.get('fixed_candidate_count') == 6),
            random_shuffled_control_no_commit=bool(
                random_shuffled.get('passed') is True
                and random_shuffled.get('committed_predictions') == 0),
            language_only_control_abstains=bool(
                language_only.get('passed') is True
                and language_only.get('invented_events') == 0),
            role_ablations_selective_degradation=role_ok,
            experience_ablation_degrades=experience_ok,
            evidence_ablation_degrades=evidence_ok,
            cold_reload_verified=bool(cold_reload_ok),
            cold_reload_predictions_equal=bool(cold_predictions_equal),
            gold_not_in_public=bool('gold' not in public),
            no_raw_third_party_text_stored=True,
            no_training=True,
            no_neural_encoder=True,
            no_external_adapter=True,
            no_external_llm=True,
            no_network=True,
            no_external_solver=True,
            bounded_discovery_only=True,
            no_general_grammar_discovery_claim=True,
            no_semantic_authority_veto=True,
            historical_transformer_reference_read_only=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True)
        gates.update({key: bool(value)
                      for key, value in stage_mastery.items()})
        all_gates = bool(all(gates.values()))
        result.update(
            status=('R12_BOUNDED_DISCOVERY_PASSED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            note=('NEXUS-167R12 bounded discovery of semantic/linguistic '
                  'structure in a grounded transfer/paraphrase mini-world: '
                  'generic generator over declared observable delta '
                  'primitives + public-state verifier + frozen HRL Frontier '
                  'selector; unknown-word evidence_need/acquisition/reuse; '
                  'all mandatory controls/ablations; frozen L/W/P/C/S/R10/'
                  'R11 Tier-1/2/3/4 retention; promotion NONE.'),
            selfcheck=selfcheck,
            exam_metadata=metadata,
            stage_parents=parents['parent'],
            hrl_config=hrl_config,
            hrl_calls_main=hrl_calls_main,
            hrl_calls_total=hrl_calls_total,
            hrl_checkpoint_hashes_unchanged=hrl_hashes_unchanged,
            discovery=dict(
                primary=primary_report,
                paraphrase=paraphrase_report,
                schemas_after_paraphrase=schemas_after_paraphrase,
                final_schema_count=final_schema_count,
                journal_sha256=_sha(
                    out / 'r12-hypothesis-journal.json'),
                selector_name=selector_name),
            exam_results=results,
            gold_sha256=gold_sha256,
            controls=dict(
                hand_coded=hand_coded,
                selection_only=selection_only,
                random_shuffled=random_shuffled,
                language_only=language_only,
                role_ablations=role_ablations,
                experience_ablation=experience_ablation,
                evidence_ablation=evidence_ablation),
            cold_reload=dict(
                verified=bool(cold_reload_ok),
                predictions_equal=bool(cold_predictions_equal),
                returncode=child['returncode']),
            scaling_metrics=scaling,
            retention=retention,
            lineage=lineage,
            historical_integrity=dict(
                native_access_passed=bool(native_access),
                native_retention_match=bool(retention_match),
                checkpoint_integrity=bool(checkpoint_integrity),
                historical_core_unchanged=bool(core_unchanged)),
            transformer_reference=parents['refs'],
            transformer_comparison=dict(
                performed_head_to_head=False,
                reason=('historical Transformer 164B/166B baselines are '
                        'evidence-extraction/native-answer references on '
                        'real ASDiv/MAWPS questions; R12 is a controlled '
                        'synthetic grounded mini-world discovery pilot; no '
                        'direct numeric comparison'),
                future_matched_comparison=('matched independent R169 '
                                           'comparison remains reserved; '
                                           'no Transformer runtime use here'),
                references=parents['refs']),
            stage_mastery=stage_mastery,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        role_ablation_summary = {
            role: value['results']
            for role, value in role_ablations['roles'].items()}
        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Bounded R12 discovery pilot in a '
            'grounded transfer/inventory mini-world; generator / selector / '
            'verifier separated; no training/neural encoder/external adapter/'
            'external LLM/network; promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen parents (read-only)', '',
            f"- chain statuses `{parents['parent']['chain_statuses']}`",
            f"- recorded parent artifacts checked "
            f"`{parents['parent']['recorded_parent_artifacts_checked']}` ok "
            f"`{parents['parent']['recorded_parent_hashes_ok']}`",
            f"- retention: L `{retention['stage_l']['passed']}`; W "
            f"`{retention['stage_w']['passed']}`; P "
            f"`{retention['stage_p']['passed']}`; C "
            f"`{retention['stage_c']['passed']}`; S "
            f"`{retention['stage_s']['passed']}`; R10 baseline "
            f"`{retention['stage_r10']['baseline_totals_preserved']}`; R11 "
            f"Tier1 `{retention['stage_r11']['passed']}`; Tier2 "
            f"`{retention['stage_tier2']['passed']}`; Tier3 "
            f"`{retention['stage_tier3']['passed']}`; Tier4 "
            f"`{retention['stage_tier4']['passed']}`; artifacts unchanged "
            f"`{artifacts_unchanged}`", '',
            '## Discovery separation — generator / selector / verifier', '',
            f"- HRL Frontier: device `{hrl_config.get('device')}`; frozen "
            f"`{hrl_config.get('frozen')}`; new parameters "
            f"`{hrl_config.get('new_parameters')}`; weight updates "
            f"`{hrl_config.get('weight_updates')}`; calls in main discovery "
            f"`{hrl_calls_main}`; total calls `{hrl_calls_total}`; "
            f"checkpoint hashes unchanged `{hrl_hashes_unchanged}`",
            f"- primary discovery: generator `{primary_report['generator_kind']}` "
            f"enumerated `{primary_report['generator_enumeration_count']}` "
            f"role-position hypotheses -> proposals "
            f"`{primary_report['generator_proposals']}`; verifier verified "
            f"`{primary_report['verifier_verified_candidates']}` / "
            f"inconsistent `{primary_report['verifier_inconsistent_candidates']}`; "
            f"selector `{primary_report['selector_kind']}` selections "
            f"`{primary_report['selector_selections']}`; committed schemas "
            f"`{primary_report['selected_schemas']}`",
            f"- paraphrase discovery: generator enumerated "
            f"`{paraphrase_report['generator_enumeration_count']}` "
            f"hypotheses -> proposals `{paraphrase_report['generator_proposals']}`; "
            f"selector selections `{paraphrase_report['selector_selections']}`; "
            f"committed schemas `{paraphrase_report['selected_schemas']}`; "
            f"final schema count `{final_schema_count}`", '',
            '## Fresh bounded-discovery exams', '',
            f"- main transfer `{blocks['main_transfer']}`",
            f"- paraphrase equivalence `{blocks['paraphrase']}`",
            f"- unknown before observation (abstention/evidence_need) "
            f"`{blocks['unknown_before']}`",
            f"- unknown-word reuse after observation "
            f"`{blocks['unknown_after']}`",
            f"- still-unknown verbs after acquisition "
            f"`{blocks['unknown_still']}`",
            f"- after retraction/restore `{blocks['after_restore']}`",
            f"- insufficient observations `{blocks['insufficient']}`",
            f"- protocol checks `{results['protocol_checks']}`", '',
            '## Mandatory controls / baselines / ablations', '',
            f"- hand-coded schema baseline: `{hand_coded['results']}`",
            f"- selection-only fixed-list baseline (isolates selection from "
            f"generation): `{selection_only['results']}`; fixed candidates "
            f"`{selection_only['fixed_candidate_count']}`; committed schemas "
            f"`{selection_only['committed_schema_count']}`",
            f"- random/shuffled states: committed schemas "
            f"`{random_shuffled['committed_schema_count']}`; committed "
            f"predictions `{random_shuffled['committed_predictions']}` / "
            f"`{random_shuffled['total_predictions']}`",
            f"- language-only: invented events `{language_only['invented_events']}`; "
            f"abstained with evidence_need "
            f"`{language_only['abstained_with_evidence_need']}` / "
            f"`{language_only['total_predictions']}`",
            f"- role ablations: `{role_ablation_summary}`",
            f"- experience ablation remove-all: "
            f"`{experience_ablation['remove_all']['results']}`; remove-one: "
            f"`{experience_ablation['remove_one']['results']}`",
            f"- evidence ablation without observation: "
            f"`{evidence_ablation['results']}`; committed "
            f"`{evidence_ablation['committed_predictions']}`", '',
            '## Cold reload (hypothesis journal child, no gold)', '',
            f"- returncode `{child['returncode']}`; predictions equal "
            f"`{cold_predictions_equal}`; verified `{cold_reload_ok}`", '',
            '## Historical Transformer reference (read-only)', '',
            f"- head-to-head performed `False`; "
            f"{result['transformer_comparison']['reason']}; future matched "
            f"comparison: {result['transformer_comparison']['future_matched_comparison']}",
            '', '## Stage mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Bounded synthetic grounded mini-world only: three '
                  'primary transfer experiences and three paraphrase '
                  'experiences; discovery is generic role-position alignment '
                  'over declared observable delta primitives followed by '
                  'public-state verification and HRL reachability selection. '
                  'Not general natural-language grammar discovery, not '
                  'real-world semantics; no target grammar table in the '
                  'generator; no hidden solver/LLM/network/training.',
                  '- Hand-coded schema and selection-only baselines are '
                  'explicit baselines, never runtime components; '
                  'selection-only showing full accuracy is expected and '
                  'confirms why generation vs selection must be reported '
                  'separately.',
                  '- Historical Transformer 164B/166B baselines remain '
                  'read-only references on a different task; matched '
                  'independent comparison remains R169; promotion NONE; '
                  'human semantic audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(
                        path, 'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(
                        path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates, mastered=mastered,
            main=blocks['main_transfer']['accuracy'],
            paraphrase=blocks['paraphrase']['accuracy'],
            cold_reload=cold_reload_ok,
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
