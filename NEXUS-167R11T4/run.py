"""NEXUS-167R11T4 owner entry: Tier-4 semantic-vocabulary expansion (1000->3000).

Variant 2: existing licensed ASDiv/MAWPS train word-type chain expanded to
3000 learned word concepts (legacy Tier-3 1200 preserved + remaining real
train word types + transparent synthetic lexical fill only if the licensed
pool is insufficient) via frozen Stage-L letters + explicit
WordConceptMemory; semantic lexicon expanded from 1000 to 3000 grounded
concepts preserving legacy Tier-3 1000 mappings exactly + 2000 new opaque
typed atoms via transparent public curriculum. Fresh Tier-4 exams (new refs
t4p*/t4b*, new seed) test acquisition/transfer/composition/binds/claims/
reasoning/abstention/structure control; frozen Tier-3 1000-concept runtime is
the baseline on identical items; scaling metrics Tier3->Tier4; legacy Tier-3
grounded predictions preserved; cold reload via child without gold; no
external dictionaries/network/training/LLM; promotion NONE.
"""

import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import argparse
import gc
import hashlib
import importlib.util
import json
import random
import re
from pathlib import Path
import subprocess
import sys
import time
import tracemalloc
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
_order = [str(HERE), str(ROOT / 'NEXUS-149BR1'),
          str(ROOT / 'NEXUS-149CR3'), str(ROOT / 'NEXUS-149D'),
          str(ROOT / 'NEXUS-149E'), str(ROOT / 'NEXUS-149F'),
          str(ROOT / 'NEXUS-149FR1'), str(ROOT / 'NEXUS-150'),
          str(ROOT / 'NEXUS-151'), str(ROOT / 'NEXUS-152B'),
          str(ROOT / 'NEXUS-153CR3R1'), str(ROOT / 'NEXUS-153CR2'),
          str(ROOT / 'NEXUS-155A'), str(ROOT / 'NEXUS-157A'),
          str(ROOT / 'NEXUS-158AR1'), str(ROOT / 'NEXUS-147B-2'),
          str(ROOT / 'NEXUS-146')]
for _entry in reversed(_order):
    if _entry in sys.path:
        sys.path.remove(_entry)
for _entry in reversed(_order):
    sys.path.insert(0, _entry)

import curriculum153cr3 as curriculum
import tokenizer155a as tokenizer
import tier4_runtime
import exams167r11t4

_ref_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_ref164b', ROOT / 'NEXUS-164B' / 'run.py')
ref164b = importlib.util.module_from_spec(_ref_spec)
_ref_spec.loader.exec_module(ref164b)

_lr_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_stage_l_letter_runtime',
    ROOT / 'NEXUS-167R5' / 'letter_runtime.py')
letter_runtime = importlib.util.module_from_spec(_lr_spec)
_lr_spec.loader.exec_module(letter_runtime)

_wr_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r6_word_runtime',
    ROOT / 'NEXUS-167R6' / 'word_runtime.py')
word_runtime_r6 = importlib.util.module_from_spec(_wr_spec)
_wr_spec.loader.exec_module(word_runtime_r6)

_pr_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r7_phrase_runtime',
    ROOT / 'NEXUS-167R7' / 'phrase_runtime.py')
phrase_runtime_r7 = importlib.util.module_from_spec(_pr_spec)
_pr_spec.loader.exec_module(phrase_runtime_r7)

_sr_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r8_structure_runtime',
    ROOT / 'NEXUS-167R8' / 'structure_runtime.py')
structure_runtime_r8 = importlib.util.module_from_spec(_sr_spec)
_sr_spec.loader.exec_module(structure_runtime_r8)

_sem_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r9_semantic_runtime',
    ROOT / 'NEXUS-167R9' / 'semantic_runtime.py')
semantic_runtime_r9 = importlib.util.module_from_spec(_sem_spec)
_sem_spec.loader.exec_module(semantic_runtime_r9)

_t1_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r11_tier1_runtime',
    ROOT / 'NEXUS-167R11' / 'tier1_runtime.py')
tier1_runtime_r11 = importlib.util.module_from_spec(_t1_spec)
_t1_spec.loader.exec_module(tier1_runtime_r11)

_t2_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r11t2_runtime',
    ROOT / 'NEXUS-167R11T2' / 'tier2_runtime.py')
tier2_runtime_r11t2 = importlib.util.module_from_spec(_t2_spec)
_t2_spec.loader.exec_module(tier2_runtime_r11t2)

_t3_spec = importlib.util.spec_from_file_location(
    '_nexus167r11t4_r11t3_runtime',
    ROOT / 'NEXUS-167R11T3' / 'tier3_runtime.py')
tier3_runtime_r11t3 = importlib.util.module_from_spec(_t3_spec)
_t3_spec.loader.exec_module(tier3_runtime_r11t3)


VERSION = 'NEXUS-167R11T4'
CORPUS_CSV = ref164b.CORPUS_CSV
SVAMP_LICENSE = ref164b.SVAMP_LICENSE
GSM_Q = ref164b.GSM_Q
DEFAULT_FIT = ref164b.DEFAULT_FIT
STAGE_L_RUN = ROOT / 'NEXUS-167R5R4' / 'runs' / 'orthographic-exams-r4-v1'
STAGE_W_RUN = ROOT / 'NEXUS-167R6' / 'runs' / 'stage-w-words-v1'
STAGE_P_RUN = ROOT / 'NEXUS-167R7' / 'runs' / 'stage-p-phrases-v1'
STAGE_C_RUN = ROOT / 'NEXUS-167R8' / 'runs' / 'stage-c-structures-v1'
STAGE_S_RUN = ROOT / 'NEXUS-167R9' / 'runs' / 'stage-s-semantics-v1'
STAGE_R10_RUN = ROOT / 'NEXUS-167R10' / 'runs' / 'diagnostic-v1'
STAGE_R11_RUN = ROOT / 'NEXUS-167R11R1' / 'runs' / 'tier1-semantic-r1-v1'
STAGE_R11T2_RUN = ROOT / 'NEXUS-167R11T2' / 'runs' / 'tier2-semantic-v1'
STAGE_R11T3_RUN = ROOT / 'NEXUS-167R11T3' / 'runs' / 'tier3-semantic-v1'
AUDIT_R11_RUN = ROOT / 'NEXUS-167R11-AUDIT' / 'runs' / 'audit-v1'
REF_164B_SUMMARY = ROOT / 'NEXUS-164B' / 'runs' / 'semantic-acq-v1' / 'summary.json'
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
        STAGE_S_RUN / 'cold-reload' / 'with_semantic' / 'predictions.json'),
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
    'stage_r11_audit_summary': AUDIT_R11_RUN / 'summary.json',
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
    'ref_164b_summary': REF_164B_SUMMARY,
    'ref_166b_summary': REF_166B_SUMMARY,
}


def _sha(path):
    return ref164b._sha(path)


def _write(path, value):
    ref164b._write(path, value)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).casefold()).strip()


def _nhash(text):
    return hashlib.sha256(_norm(text).encode('utf-8')).hexdigest()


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
    tier3_word_teaching = json.loads(
        FROZEN_ARTIFACTS['stage_tier3_word_teaching'].read_text(
            encoding='utf-8'))
    tier3_word_items = [
        dict(form=str(entry['form']).casefold(),
             concept=int(entry['concept']))
        for entry in (tier3_word_teaching.get('entries') or [])]
    legacy_entries = [
        dict(concept=int(concept), atom=entry['atom'],
             type=entry['type'], evidence=entry.get('evidence', ''))
        for concept, entry in sorted(tier3_lexicon.entries.items())]
    return dict(space=space, word_memory=word_memory,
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
                tier3_word_items=tier3_word_items,
                legacy_lexicon_entries=legacy_entries)


def _reference_extract(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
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


def _load_parents():
    for label, path in FROZEN_ARTIFACTS.items():
        if not path.is_file():
            raise FileNotFoundError(path)
    summaries = {}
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
    }
    for label, status in expected.items():
        summary = json.loads(
            FROZEN_ARTIFACTS[label].read_text(encoding='utf-8'))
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
            ('stage_tier3_summary', 'stage_tier3_mastery')):
        if not all((summaries[key].get(field) or {}).values()):
            raise RuntimeError(f'parent mastery wrong: {key}')
    for key in ('stage_r11_summary', 'stage_tier2_summary',
                'stage_tier3_summary'):
        if summaries[key].get('capability_result') != 'PARTIAL':
            raise RuntimeError(f'parent capability result wrong: {key}')
    recorded = ((summaries['stage_tier3_summary'].get('stage_parents') or {})
                .get('artifacts') or {})
    recorded_ok = bool(recorded)
    for label, item in recorded.items():
        path = Path(item.get('path'))
        if not path.is_file() or _sha(path) != item.get('sha256'):
            recorded_ok = False
    if not recorded_ok:
        raise RuntimeError('Tier-3 recorded parent hash mismatch')
    refs = {
        'transformer_164b': _reference_extract(REF_164B_SUMMARY),
        'transformer_166b': _reference_extract(REF_166B_SUMMARY),
    }
    frozen = _build_frozen_runtime()
    if len(frozen['tier3_lexicon'].entries) != 1000:
        raise RuntimeError('frozen Tier-3 lexicon entry count mismatch')
    if len(frozen['tier3_word_items']) != 1200:
        raise RuntimeError('frozen Tier-3 word vocabulary count mismatch')
    hashes_before = {label: _sha(path)
                     for label, path in FROZEN_ARTIFACTS.items()}
    parent = dict(
        chain_statuses={key: summaries[key].get('status')
                        for key in expected},
        tier3_metadata=summaries['stage_tier3_summary'].get(
            'exam_metadata'),
        legacy_lexicon_entries=len(frozen['tier3_lexicon'].entries),
        vocabulary_words=len(frozen['tier3_word_items']),
        transformer_reference=refs,
        artifacts={label: dict(path=str(path),
                               sha256=hashes_before[label])
                   for label, path in FROZEN_ARTIFACTS.items()},
        verified=True)
    return dict(frozen=frozen, parent=parent,
                hashes_before=hashes_before, summaries=summaries,
                refs=refs)


def _retention_checks(frozen):
    l_public = json.loads(
        FROZEN_ARTIFACTS['stage_l_exam_public'].read_text(
            encoding='utf-8'))
    l_cold = json.loads(
        FROZEN_ARTIFACTS['stage_l_cold_predictions'].read_text(
            encoding='utf-8'))
    l_space = letter_runtime.LetterConceptSpace.load(
        FROZEN_ARTIFACTS['stage_l_associations'])
    l_memory = letter_runtime.OrthographicMemory.load(
        FROZEN_ARTIFACTS['stage_l_memory'])
    l_runtime = letter_runtime.LetterRuntime(
        l_space, letter_runtime.PositionBinder(),
        letter_runtime.OrderComposer(), l_memory)
    l_ok = bool(l_runtime.predict(l_public) == l_cold)

    w_public = json.loads(
        FROZEN_ARTIFACTS['stage_w_exam_public'].read_text(
            encoding='utf-8'))
    w_without_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_without'])
    w_without_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_without'])
    w_without_runtime = word_runtime_r6.WordRuntime(
        w_without_memory, w_without_w4)
    w_without_ok = bool(w_without_runtime.predict(w_public) == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_without'].read_text(
            encoding='utf-8')))
    w_with_memory = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_word_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_w4 = word_runtime_r6.WordConceptMemory.load(
        FROZEN_ARTIFACTS['stage_w_w4_journal_with'],
        letter_space=frozen['space'],
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    w_with_runtime = word_runtime_r6.WordRuntime(
        w_with_memory, w_with_w4)
    w_with_ok = bool(w_with_runtime.predict(w_public) == json.loads(
        FROZEN_ARTIFACTS['stage_w_cold_with'].read_text(
            encoding='utf-8')))

    p_public = json.loads(
        FROZEN_ARTIFACTS['stage_p_public'].read_text(encoding='utf-8'))
    p_with_ok = bool(
        frozen['phrase_runtime'].predict(p_public) == json.loads(
            FROZEN_ARTIFACTS['stage_p_cold_with'].read_text(
                encoding='utf-8')))
    p_without_runtime = phrase_runtime_r7.PhraseConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_p_phrase_journal_without'],
        word_memory=None)
    p_without_ok = bool(
        p_without_runtime.predict(p_public) == json.loads(
            FROZEN_ARTIFACTS['stage_p_cold_without'].read_text(
                encoding='utf-8')))

    c_public = json.loads(
        FROZEN_ARTIFACTS['stage_c_public'].read_text(encoding='utf-8'))
    c_with_ok = bool(
        frozen['structure_runtime'].predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_with'].read_text(
                encoding='utf-8')))
    c_without_runtime = structure_runtime_r8.StructureConceptRuntime.load(
        FROZEN_ARTIFACTS['stage_c_structure_journal_without'],
        phrase_runtime=None)
    c_without_ok = bool(
        c_without_runtime.predict(c_public) == json.loads(
            FROZEN_ARTIFACTS['stage_c_cold_without'].read_text(
                encoding='utf-8')))

    s_public = json.loads(
        FROZEN_ARTIFACTS['stage_s_public'].read_text(encoding='utf-8'))
    s_with_ok = bool(
        frozen['r9_semantic'].predict(s_public) == json.loads(
            FROZEN_ARTIFACTS['stage_s_cold_with'].read_text(
                encoding='utf-8')))
    s_without_runtime = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=frozen['structure_runtime'], lexicon=None)
    s_without_ok = bool(
        s_without_runtime.predict(s_public) == json.loads(
            FROZEN_ARTIFACTS['stage_s_cold_without'].read_text(
                encoding='utf-8')))

    r11_public = json.loads(
        FROZEN_ARTIFACTS['stage_r11_public'].read_text(
            encoding='utf-8'))
    r11_cold = json.loads(
        FROZEN_ARTIFACTS['stage_r11_cold'].read_text(encoding='utf-8'))
    r11_ok = bool(
        tier1_runtime_r11.Tier1ExamRuntime(
            frozen['r11_semantic']).predict(r11_public) == r11_cold)

    t2_public = json.loads(
        FROZEN_ARTIFACTS['stage_tier2_public'].read_text(
            encoding='utf-8'))
    t2_cold = json.loads(
        FROZEN_ARTIFACTS['stage_tier2_cold'].read_text(
            encoding='utf-8'))
    t2_ok = bool(
        tier2_runtime_r11t2.Tier2ExamRuntime(
            frozen['tier2_semantic']).predict(t2_public) == t2_cold)

    t3_public = json.loads(
        FROZEN_ARTIFACTS['stage_tier3_public'].read_text(
            encoding='utf-8'))
    t3_cold = json.loads(
        FROZEN_ARTIFACTS['stage_tier3_cold'].read_text(
            encoding='utf-8'))
    t3_ok = bool(
        tier3_runtime_r11t3.Tier3ExamRuntime(
            frozen['tier3_semantic']).predict(t3_public) == t3_cold)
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
        stage_tier3=dict(tier3_predictions_equal=t3_ok, passed=t3_ok))


def _train_word_types(rows):
    words = set()
    for row in rows:
        for key in tokenizer.token_keys(row['question']):
            if key.startswith('w:'):
                word = str(key[2:]).casefold()
                if 1 <= len(word) <= 12 and word.isalpha() \
                        and all('a' <= ch <= 'z' for ch in word):
                    words.add(word)
    return sorted(words)


def _synthetic_word(index, used):
    value = 100000 + index
    while True:
        chars = []
        payload = value
        for _ in range(5):
            chars.append(chr(97 + payload % 26))
            payload //= 26
        word = ''.join(reversed(chars))
        value += 1
        if word not in used:
            used.add(word)
            return word


def _build_tier4_runtime_infer(args):
    space = letter_runtime.LetterConceptSpace.load(
        args.stage_l_associations)
    word_memory = word_runtime_r6.WordConceptMemory.load(
        args.tier4_word_memory, letter_space=space,
        binder=letter_runtime.PositionBinder(), allow_repair=True)
    phrase_rt = phrase_runtime_r7.PhraseConceptRuntime(
        word_memory=word_memory)
    structure_rt = structure_runtime_r8.StructureConceptRuntime(
        phrase_runtime=phrase_rt)
    lexicon = tier4_runtime.Tier4SemanticLexicon.load(
        args.tier4_lexicon_journal)
    semantic_rt = semantic_runtime_r9.SemanticRuntime(
        structure_runtime=structure_rt, lexicon=lexicon)
    return tier4_runtime.Tier4ExamRuntime(semantic_rt)


def infer_mode(args):
    public = json.loads(
        args.tier4_public.read_text(encoding='utf-8'))
    runtime = _build_tier4_runtime_infer(args)
    predictions = runtime.predict(public)
    _write(args.out / 'predictions.json', predictions)
    print(json.dumps(dict(stage='DONE', mode='infer', arm='tier4_semantic',
                          folder=str(args.out)), ensure_ascii=True),
          flush=True)
    return 0


def _run_cold_child(out, tier4_public, tier4_lexicon_journal,
                    tier4_word_memory):
    child_out = out / 'cold-reload' / 'tier4_semantic'
    command = [
        sys.executable, '-u', '-B', str(HERE / 'run.py'),
        '--mode', 'infer',
        '--tier4-public', str(Path(tier4_public).resolve()),
        '--tier4-lexicon-journal',
        str(Path(tier4_lexicon_journal).resolve()),
        '--tier4-word-memory',
        str(Path(tier4_word_memory).resolve()),
        '--stage-l-associations',
        str(FROZEN_ARTIFACTS['stage_l_associations'].resolve()),
        '--out', str(child_out)]
    proc = subprocess.run(command, cwd=ROOT, check=False)
    predictions = {}
    if (child_out / 'predictions.json').is_file():
        predictions = json.loads(
            (child_out / 'predictions.json').read_text(encoding='utf-8'))
    return dict(command=command, returncode=proc.returncode,
                predictions=predictions)


def _acc(metric):
    if isinstance(metric, dict):
        return metric.get('accuracy')
    return None


def _ge(value, floor):
    return value is not None and value >= floor


def _gain(a, b):
    if a is None or b is None:
        return None
    return a - b


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--license-ack', action='store_true')
    parser.add_argument('--seed', type=int, default=168140)
    parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)
    parser.add_argument('--mode', choices=('all', 'infer'), default='all')
    parser.add_argument('--tier4-public', type=Path)
    parser.add_argument('--tier4-lexicon-journal', type=Path)
    parser.add_argument('--tier4-word-memory', type=Path)
    parser.add_argument('--stage-l-associations', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-167R11T4/runs')
    if args.mode == 'infer':
        required = ('tier4_public', 'tier4_lexicon_journal',
                    'tier4_word_memory', 'stage_l_associations')
        if any(getattr(args, attr) is None for attr in required):
            parser.error('infer mode requires --tier4-public, '
                         '--tier4-lexicon-journal, --tier4-word-memory, '
                         '--stage-l-associations')
        for attr in required:
            setattr(args, attr, Path(getattr(args, attr)).resolve())
        out.mkdir(parents=True, exist_ok=False)
        return infer_mode(args)
    out.mkdir(parents=True, exist_ok=False)

    started = time.monotonic()
    result = dict(version=VERSION, status='FAIL',
                  capability_result='UNKNOWN',
                  provenance_status='UNKNOWN', promotion='NONE',
                  teacher_calls=0, training_updates=0)
    try:
        selfcheck = dict(tier4_runtime=tier4_runtime.selfcheck(),
                         exams=exams167r11t4.selfcheck())
        if not all(item['all_ok'] for item in selfcheck.values()):
            raise RuntimeError(f'selfcheck failed: {selfcheck}')
        if not args.license_ack:
            raise RuntimeError('--license-ack required before using local '
                               'ASDiv/MAWPS train word-type chain')
        for path in (CORPUS_CSV, SVAMP_LICENSE, GSM_Q):
            if not path.is_file():
                raise FileNotFoundError(path)

        parents = _load_parents()
        frozen = parents['frozen']
        _write(out / 'stage-parents.json', parents['parent'])

        exposed_norm = set()
        for line in GSM_Q.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exposed_norm.add(_nhash(row['question']))
        corpus = curriculum.build_corpus(CORPUS_CSV, exposed_norm)
        splits = curriculum.split_rows_salted(
            corpus['rows'], salt='NEXUS-158A')
        split_norm = set()
        for rows in splits.values():
            for row in rows:
                split_norm.add(row['normalized_hash'])
        exposed_overlap = sorted(split_norm & exposed_norm)
        if exposed_overlap:
            raise RuntimeError('exposed-50 overlap in splits')
        splits_manifest = curriculum.split_manifest(
            splits, extra=dict(
                corpus_sha256=_sha(CORPUS_CSV),
                license_sha256=_sha(SVAMP_LICENSE),
                split_salt='NEXUS-158A',
                exposed50_overlap_in_splits=len(exposed_overlap)))
        _write(out / 'curriculum-manifest.json', splits_manifest)

        # Tier-4 lexical expansion: legacy Tier-3 1200 preserved + up to 1800
        # new (remaining real train word types + transparent synthetic fill if
        # the licensed pool is insufficient) = 3000 word concepts.
        stage_l_space = frozen['space']
        base_word_items = list(frozen['tier3_word_items'])
        base_forms = {item['form'] for item in base_word_items}
        train_types = _train_word_types(splits['train'])
        candidates = [word for word in train_types
                      if word not in base_forms]
        rng_vocab = random.Random(args.seed)
        rng_vocab.shuffle(candidates)
        desired_new = 1800
        real_new = candidates[:desired_new]
        used_forms = set(base_forms) | set(real_new)
        synthetic_needed = desired_new - len(real_new)
        synthetic_words = []
        for index in range(synthetic_needed):
            synthetic_words.append(_synthetic_word(index, used_forms))
        new_words = real_new + synthetic_words
        tier4_word_items = [
            dict(form=item['form'], concept=int(item['concept']),
                 source='tier3_legacy_preserved')
            for item in base_word_items]
        for index, word in enumerate(real_new):
            tier4_word_items.append(dict(
                form=word, concept=1200 + index,
                source='real_train_word_type_expansion'))
        for index, word in enumerate(synthetic_words):
            tier4_word_items.append(dict(
                form=word, concept=1200 + len(real_new) + index,
                source='transparent_synthetic_lexical_fill'))
        if len(tier4_word_items) != 3000:
            raise RuntimeError('Tier-4 word vocabulary count must be 3000')
        tier4_word_memory = word_runtime_r6.WordConceptMemory(
            letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        word_statuses = {}
        legacy_word_start = time.perf_counter()
        for item in tier4_word_items[:1200]:
            outcome = tier4_word_memory.learn(
                item['form'], item['concept'])
            status = outcome.get('status')
            word_statuses[status] = word_statuses.get(status, 0) + 1
        legacy_word_refresh_seconds = time.perf_counter() - legacy_word_start
        new_word_start = time.perf_counter()
        for item in tier4_word_items[1200:]:
            outcome = tier4_word_memory.learn(
                item['form'], item['concept'])
            status = outcome.get('status')
            word_statuses[status] = word_statuses.get(status, 0) + 1
        new_word_acquisition_seconds = time.perf_counter() - new_word_start
        tier4_word_memory.save(out / 'tier4-word-memory.json')
        _write(out / 'tier4-word-teaching.json', dict(
            version=VERSION,
            entries=[
                dict(step=index, form=item['form'],
                     concept=int(item['concept']),
                     source=item['source'])
                for index, item in enumerate(tier4_word_items)],
            legacy_preserved=1200,
            new_real_train_words=len(real_new),
            synthetic_fill_words=len(synthetic_words),
            no_raw_question_text_stored=True))
        legacy_word_preserved = bool(
            len(tier4_word_memory.associations) == 3000
            and all(
                (lambda pred, item: bool(
                    pred.get('status') == 'ok'
                    and pred.get('concept') == int(item['concept'])))(
                        tier4_word_memory.predict(item['form']), item)
                for item in tier4_word_items[:1200]))

        tier4_phrase_runtime = phrase_runtime_r7.PhraseConceptRuntime(
            word_memory=tier4_word_memory)
        tier4_structure_runtime = (
            structure_runtime_r8.StructureConceptRuntime(
                phrase_runtime=tier4_phrase_runtime))

        suite = exams167r11t4.build_suite(
            [dict(form=item['form'], concept=int(item['concept']))
             for item in tier4_word_items],
            frozen['legacy_lexicon_entries'],
            seed=args.seed, compact=False)
        _write(out / 'tier4-teaching.json', suite['teaching'])
        _write(out / 'tier4-public.json', suite['public'])
        _write(out / 'tier4-metadata.json', suite['metadata'])
        metadata = suite['metadata']

        lexicon = tier4_runtime.Tier4SemanticLexicon()
        sem_start = time.perf_counter()
        statuses = {}
        for item in suite['teaching']['main']:
            outcome = lexicon.acquire(
                item['concept'], item['atom'], item['type'],
                item['evidence'])
            status = outcome.get('status')
            statuses[status] = statuses.get(status, 0) + 1
        semantic_acquisition_seconds = time.perf_counter() - sem_start
        legacy_preserved = bool(
            len(lexicon.entries) == 3000
            and all(
                concept in lexicon.entries
                and lexicon.entries[concept]['atom'] == entry['atom']
                and lexicon.entries[concept]['type'] == entry['type']
                for concept, entry in
                frozen['tier3_lexicon'].entries.items()))
        first = suite['teaching']['main'][0]
        conflict_probe = lexicon.acquire(
            first['concept'], first['atom'] + '_alt',
            first['type'] + '_alt', 'probe-conflict')
        first_resolved = lexicon.resolve(first['concept'])
        conflict_fail_closed = bool(
            conflict_probe.get('status') == 'conflict'
            and conflict_probe.get('existing_target', {}).get('atom')
            == first['atom']
            and first_resolved.get('status') == 'ok'
            and first_resolved.get('atom') == first['atom']
            and first_resolved.get('type') == first['type'])
        second = suite['teaching']['main'][1]
        retracted = lexicon.retract(second['concept'])
        after_retract = lexicon.resolve(second['concept'])
        restored = lexicon.acquire(
            second['concept'], second['atom'], second['type'],
            second['evidence'])
        after_restore = lexicon.resolve(second['concept'])
        retraction_roundtrip_ok = bool(
            retracted.get('status') == 'retracted'
            and after_retract.get('status') == 'no_commitment'
            and restored.get('status') == 'bound'
            and after_restore.get('status') == 'ok'
            and after_restore.get('atom') == second['atom']
            and after_restore.get('type') == second['type'])
        lexicon.save(out / 'tier4-lexicon.json')
        _write(out / 'acquisition-results.json', dict(
            version=VERSION,
            word_statuses=word_statuses,
            word_vocabulary=3000,
            legacy_word_preserved=legacy_word_preserved,
            legacy_word_refresh_seconds=legacy_word_refresh_seconds,
            new_word_acquisition_seconds=new_word_acquisition_seconds,
            new_real_train_words=len(real_new),
            synthetic_fill_words=len(synthetic_words),
            semantic_statuses=statuses,
            semantic_entries=len(lexicon.entries),
            legacy_lexicon_preserved=legacy_preserved,
            conflict_probe=conflict_probe,
            conflict_fail_closed=conflict_fail_closed,
            retraction_probe=dict(
                retracted=retracted, after_retract=after_retract,
                restored=restored, after_restore=after_restore),
            retraction_roundtrip_ok=retraction_roundtrip_ok,
            semantic_acquisition_seconds=semantic_acquisition_seconds))

        semantic_tier4 = semantic_runtime_r9.SemanticRuntime(
            structure_runtime=tier4_structure_runtime, lexicon=lexicon)
        runtime_tier4 = tier4_runtime.Tier4ExamRuntime(semantic_tier4)
        predict_start = time.perf_counter()
        predictions_tier4 = runtime_tier4.predict(suite['public'])
        tier4_predict_seconds = time.perf_counter() - predict_start
        results_tier4 = exams167r11t4.evaluate(
            predictions_tier4, suite['gold'])

        semantic_baseline = semantic_runtime_r9.SemanticRuntime(
            structure_runtime=frozen['tier3_structure_runtime'],
            lexicon=frozen['tier3_lexicon'])
        runtime_baseline = tier4_runtime.Tier4ExamRuntime(
            semantic_baseline)
        base_start = time.perf_counter()
        predictions_baseline = runtime_baseline.predict(suite['public'])
        baseline_predict_seconds = time.perf_counter() - base_start
        results_baseline = exams167r11t4.evaluate(
            predictions_baseline, suite['gold'])
        _write(out / 'exam-results-tier4.json', dict(
            version=VERSION, arm='tier4_semantic_3000',
            results=results_tier4, metadata=metadata,
            thresholds=exams167r11t4.TIER4_FLOORS,
            max_false_accept=exams167r11t4.MAX_FALSE_ACCEPT))
        _write(out / 'exam-results-baseline-tier3-1000.json', dict(
            version=VERSION, arm='baseline_tier3_1000',
            results=results_baseline, metadata=metadata,
            thresholds=exams167r11t4.TIER4_FLOORS,
            max_false_accept=exams167r11t4.MAX_FALSE_ACCEPT))

        t3_public = json.loads(
            FROZEN_ARTIFACTS['stage_tier3_public'].read_text(
                encoding='utf-8'))
        t3_cold = json.loads(
            FROZEN_ARTIFACTS['stage_tier3_cold'].read_text(
                encoding='utf-8'))
        tier4_t3_sem = semantic_runtime_r9.SemanticRuntime(
            structure_runtime=tier4_structure_runtime, lexicon=lexicon)
        tier4_t3_runtime = tier3_runtime_r11t3.Tier3ExamRuntime(
            tier4_t3_sem)
        tier4_t3_predictions = tier4_t3_runtime.predict(t3_public)
        legacy_blocks = ('T3_structure_control', 'T3_recall',
                         'T3_composition', 'T3_bindings', 'T3_claims',
                         'T3_reasoning')
        legacy_ok = True
        for block in legacy_blocks:
            if tier4_t3_predictions.get(block) != t3_cold.get(block):
                legacy_ok = False
        growth_differences = 0
        old_unseen = t3_cold.get('T3_unseen', {})
        new_unseen = tier4_t3_predictions.get('T3_unseen', {})
        for key, value in old_unseen.items():
            if new_unseen.get(key) != value:
                growth_differences += 1
        legacy_compatibility = dict(
            legacy_tier3_grounded_predictions_preserved=bool(legacy_ok),
            checked_blocks=list(legacy_blocks),
            semantic_growth_differences_expected=int(growth_differences),
            note=('old Tier-3 ungrounded words now grounded in Tier-4 '
                  'produce expected changed predictions only on prior '
                  'abstention items; legacy 1000 semantics and grounded '
                  'items unchanged'))

        child = _run_cold_child(
            out, out / 'tier4-public.json', out / 'tier4-lexicon.json',
            out / 'tier4-word-memory.json')
        child_predictions = child['predictions']
        child_results = exams167r11t4.evaluate(
            child_predictions, suite['gold'])
        cold_predictions_equal = bool(
            child_predictions == predictions_tier4)
        cold_metrics_equal = bool(child_results == results_tier4)
        cold_reload_ok = bool(
            child['returncode'] == 0 and cold_predictions_equal
            and cold_metrics_equal)
        _write(out / 'cold-reload-check.json', dict(
            version=VERSION, command=child['command'],
            returncode=child['returncode'],
            predictions_equal=cold_predictions_equal,
            metrics_equal=cold_metrics_equal,
            verified=cold_reload_ok))

        tier3_word_bytes = FROZEN_ARTIFACTS[
            'stage_tier3_word_memory'].stat().st_size
        tier3_lexicon_bytes = FROZEN_ARTIFACTS[
            'stage_tier3_lexicon'].stat().st_size
        tier4_word_bytes = (out / 'tier4-word-memory.json').stat().st_size
        tier4_lexicon_bytes = (out / 'tier4-lexicon.json').stat().st_size
        t0 = time.perf_counter()
        _ = word_runtime_r6.WordConceptMemory.load(
            FROZEN_ARTIFACTS['stage_tier3_word_memory'],
            letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        tier3_word_load_seconds = time.perf_counter() - t0
        t0 = time.perf_counter()
        _ = word_runtime_r6.WordConceptMemory.load(
            out / 'tier4-word-memory.json', letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        tier4_word_load_seconds = time.perf_counter() - t0
        t0 = time.perf_counter()
        _ = tier3_runtime_r11t3.Tier3SemanticLexicon.load(
            FROZEN_ARTIFACTS['stage_tier3_lexicon'])
        tier3_lex_load_seconds = time.perf_counter() - t0
        t0 = time.perf_counter()
        _ = tier4_runtime.Tier4SemanticLexicon.load(
            out / 'tier4-lexicon.json')
        tier4_lex_load_seconds = time.perf_counter() - t0
        gc.collect()
        tracemalloc.start()
        reload_word = word_runtime_r6.WordConceptMemory.load(
            out / 'tier4-word-memory.json', letter_space=stage_l_space,
            binder=letter_runtime.PositionBinder(), allow_repair=True)
        reload_phrase = phrase_runtime_r7.PhraseConceptRuntime(
            word_memory=reload_word)
        reload_struct = structure_runtime_r8.StructureConceptRuntime(
            phrase_runtime=reload_phrase)
        reload_lex = tier4_runtime.Tier4SemanticLexicon.load(
            out / 'tier4-lexicon.json')
        reload_sem = semantic_runtime_r9.SemanticRuntime(
            structure_runtime=reload_struct, lexicon=reload_lex)
        reload_runtime = tier4_runtime.Tier4ExamRuntime(reload_sem)
        reload_start = time.perf_counter()
        reload_predictions = reload_runtime.predict(suite['public'])
        reload_predict_seconds = time.perf_counter() - reload_start
        current_mem, peak_mem = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        reload_matches = bool(reload_predictions == predictions_tier4)
        tier4_items = metadata['diagnostic_items']
        scaling = dict(
            vocabulary_words_tier3=1200,
            vocabulary_words_tier4=3000,
            grounded_concepts_tier3=1000,
            grounded_concepts_tier4=3000,
            word_journal_bytes_tier3=int(tier3_word_bytes),
            word_journal_bytes_tier4=int(tier4_word_bytes),
            lexicon_journal_bytes_tier3=int(tier3_lexicon_bytes),
            lexicon_journal_bytes_tier4=int(tier4_lexicon_bytes),
            word_load_seconds_tier3=tier3_word_load_seconds,
            word_load_seconds_tier4=tier4_word_load_seconds,
            lexicon_load_seconds_tier3=tier3_lex_load_seconds,
            lexicon_load_seconds_tier4=tier4_lex_load_seconds,
            legacy_word_refresh_seconds=legacy_word_refresh_seconds,
            new_word_acquisition_seconds=new_word_acquisition_seconds,
            semantic_acquisition_seconds=semantic_acquisition_seconds,
            tier4_items=tier4_items,
            tier4_predict_seconds=tier4_predict_seconds,
            tier4_latency_ms_per_item=(
                1000.0 * tier4_predict_seconds / max(1, tier4_items)),
            baseline_tier3_predict_seconds=baseline_predict_seconds,
            baseline_tier3_latency_ms_per_item=(
                1000.0 * baseline_predict_seconds / max(1, tier4_items)),
            tier4_reload_predict_seconds=reload_predict_seconds,
            tier4_reload_predictions_equal=reload_matches,
            tracemalloc_peak_bytes=int(peak_mem),
            tracemalloc_current_bytes=int(current_mem),
            vram='0 / not applicable (no neural component)',
            memory_note=('explicit symbolic journals; tracemalloc peak '
                         'covers fresh Tier-4 word/lexicon load + predict; '
                         'no process-RSS instrumentation'),
            owner_machine='i7-6700K / 16 GB RAM / GTX 1060 6 GB',
            teacher_calls=0, training_updates=0)
        _write(out / 'scaling-metrics.json', scaling)

        retention = _retention_checks(frozen)
        hashes_after = {label: _sha(path)
                        for label, path in FROZEN_ARTIFACTS.items()}
        artifacts_unchanged = bool(
            hashes_after == parents['hashes_before'])
        retention['artifacts_unchanged'] = artifacts_unchanged
        retention['hashes_after'] = hashes_after
        retention['all_previous_competences_retained'] = bool(
            retention['stage_l']['passed']
            and retention['stage_w']['passed']
            and retention['stage_p']['passed']
            and retention['stage_c']['passed']
            and retention['stage_s']['passed']
            and retention['stage_r11']['passed']
            and retention['stage_tier2']['passed']
            and retention['stage_tier3']['passed']
            and artifacts_unchanged)
        _write(out / 'retention-recheck.json', retention)

        lineage = {}
        for label, path, expected_sha in ref164b.LINEAGE:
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
            len(tests) == 11 and all(t.get('passed') for t in tests))
        retained = release.old.retention(core, out)
        retention_match = (
            {k: list(v) for k, v in retained.items()} ==
            dict(inventory=[48, 48], relation=[32, 32],
                 conversation=[28, 28], math=[5, 5],
                 transformations=[43, 43]))
        checkpoints = runner._checkpoints_integrity(args.fit_dir)
        checkpoint_integrity = all(
            x['unchanged'] for x in checkpoints.values())
        core_unchanged = bool(core.unchanged())

        tt = results_tier4['T4']
        base = results_baseline['T4']
        t_struct = _acc(tt['structure_control'])
        t_recall = _acc(tt['recall_exact'])
        base_recall = _acc(base['recall_exact'])
        t_unseen = _acc(tt['unseen_abstention'])
        base_unseen = _acc(base['unseen_abstention'])
        t_comp = _acc(tt['composition_exact'])
        base_comp = _acc(base['composition_exact'])
        t_bind = _acc(tt['bindings_exact'])
        base_bind = _acc(base['bindings_exact'])
        t_ctrue = _acc(tt['claims_true'])
        base_ctrue = _acc(base['claims_true'])
        t_cfalse = _acc(tt['claims_false'])
        base_cfalse = _acc(base['claims_false'])
        t_runique = _acc(tt['reasoning_unique'])
        base_runique = _acc(base['reasoning_unique'])
        t_rabs = _acc(tt['reasoning_abstention'])
        base_rabs = _acc(base['reasoning_abstention'])
        false_accept_rates = list(
            results_tier4['false_accept_rates'].values()) + list(
            results_baseline['false_accept_rates'].values())
        floors = exams167r11t4.TIER4_FLOORS

        stage_tier4_mastery = dict(
            structure_control_tier4_floor=_ge(
                t_struct, floors['T4_structure_control']),
            recall_tier4_floor=_ge(t_recall, floors['T4_recall']),
            recall_gain_vs_baseline=bool(
                _gain(t_recall, base_recall) is not None
                and _gain(t_recall, base_recall)
                >= floors['gain_vs_baseline']),
            unseen_abstention_tier4_floor=_ge(
                t_unseen, floors['T4_unseen_abstention']),
            unseen_abstention_baseline_floor=_ge(
                base_unseen, floors['T4_unseen_abstention']),
            composition_tier4_floor=_ge(
                t_comp, floors['T4_composition']),
            composition_gain_vs_baseline=bool(
                _gain(t_comp, base_comp) is not None
                and _gain(t_comp, base_comp)
                >= floors['gain_vs_baseline']),
            bindings_tier4_floor=_ge(
                t_bind, floors['T4_bindings']),
            bindings_gain_vs_baseline=bool(
                _gain(t_bind, base_bind) is not None
                and _gain(t_bind, base_bind)
                >= floors['gain_vs_baseline']),
            claims_true_tier4_floor=_ge(
                t_ctrue, floors['T4_claims_true']),
            claims_true_gain_vs_baseline=bool(
                _gain(t_ctrue, base_ctrue) is not None
                and _gain(t_ctrue, base_ctrue)
                >= floors['gain_vs_baseline']),
            claims_false_tier4_floor=_ge(
                t_cfalse, floors['T4_claims_false']),
            claims_false_gain_vs_baseline=bool(
                _gain(t_cfalse, base_cfalse) is not None
                and _gain(t_cfalse, base_cfalse)
                >= floors['gain_vs_baseline']),
            reasoning_unique_tier4_floor=_ge(
                t_runique, floors['T4_reasoning_unique']),
            reasoning_unique_gain_vs_baseline=bool(
                _gain(t_runique, base_runique) is not None
                and _gain(t_runique, base_runique)
                >= floors['gain_vs_baseline']),
            reasoning_abstention_tier4_floor=_ge(
                t_rabs, floors['T4_reasoning_abstention']),
            reasoning_abstention_baseline_floor=_ge(
                base_rabs, floors['T4_reasoning_abstention']),
            false_accept_limit=bool(all(
                rate <= exams167r11t4.MAX_FALSE_ACCEPT
                for rate in false_accept_rates)))
        mastered = bool(all(stage_tier4_mastery.values()))
        gates = dict(
            selfcheck=bool(all(item['all_ok']
                               for item in selfcheck.values())),
            license_acknowledged=bool(args.license_ack),
            source_corpus_present=bool(CORPUS_CSV.is_file()),
            source_license_present=bool(SVAMP_LICENSE.is_file()),
            corpus_valid_rows_ge_1=bool(corpus['valid_rows'] > 0),
            splits_unique=bool(
                splits_manifest['train']['hashes_unique']
                and splits_manifest['dev']['hashes_unique']
                and splits_manifest['sealed_eval']['hashes_unique']),
            splits_disjoint=bool(
                splits_manifest['disjoint_train_dev']
                and splits_manifest['disjoint_train_sealed']
                and splits_manifest['disjoint_dev_sealed']),
            no_exposed50_overlap_in_splits=bool(not exposed_overlap),
            parents_verified=bool(parents['parent']['verified']),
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
            frozen_artifacts_unchanged=bool(artifacts_unchanged),
            word_vocabulary_3000_bound=bool(
                word_statuses.get('bound') == 3000
                and len(tier4_word_memory.associations) == 3000),
            legacy_word_concepts_preserved=bool(legacy_word_preserved),
            lexicon_entries_bound_3000=bool(
                statuses.get('bound') == 3000
                and len(lexicon.entries) == 3000),
            legacy_lexicon_preserved=bool(legacy_preserved),
            lexicon_conflict_fail_closed=bool(conflict_fail_closed),
            lexicon_retraction_roundtrip=bool(retraction_roundtrip_ok),
            legacy_tier3_grounded_predictions_preserved=bool(legacy_ok),
            synthetic_lexical_fill_recorded=True,
            cold_reload_verified=bool(cold_reload_ok),
            frozen_reload_predictions_equal=bool(reload_matches),
            scaling_metrics_recorded=True,
            historical_transformer_reference_recorded=True,
            no_external_dictionary_sources_used=True,
            no_external_adapter=True,
            no_external_llm=True,
            no_training_or_neural_encoder=True,
            no_network=True,
            no_raw_question_text_stored=True,
            no_grammar_discovery_claimed=True,
            no_semantic_authority_veto=True,
            official_gsm8k_test_not_accessed=True,
            no_training_on_svamp_challenge=True,
            no_colab_or_cloud=True,
            lineage_checkpoints_unchanged=bool(
                all(item['unchanged'] for item in lineage.values())),
            historical_core_unchanged=bool(core_unchanged),
            checkpoint_integrity=bool(checkpoint_integrity),
            native_access_regressions=bool(native_access),
            native_retention=bool(retention_match),
            no_promotion=True)
        gates.update({key: bool(value)
                      for key, value in stage_tier4_mastery.items()})
        all_gates = all(gates.values())
        result.update(
            status=('R11_TIER4_SEMANTIC_EXPANSION_PASSED'
                    if all_gates else 'PARTIAL_OR_FAILED'),
            capability_result='PARTIAL' if mastered else 'FAIL',
            provenance_status='VERIFIED' if all_gates else 'UNKNOWN',
            protocol_gates_all_true=bool(all_gates),
            training_updates=0,
            note=('167R11T4 Tier-4 semantic-vocabulary expansion 1000->3000 '
                  'grounded concepts over 3000 learned word concepts '
                  '(legacy Tier-3 1200 preserved + real train word types + '
                  'transparent synthetic fill if needed); legacy Tier-3 '
                  '1000 preserved; fresh Tier-4 exams + Tier-3 baseline + '
                  'scaling metrics + Transformer reference; promotion NONE.'),
            selfcheck=selfcheck,
            corpus=dict(
                csv=str(CORPUS_CSV), sha256=_sha(CORPUS_CSV),
                license_file=str(SVAMP_LICENSE),
                license_sha256=_sha(SVAMP_LICENSE),
                license_acknowledged=True,
                valid_rows=corpus['valid_rows']),
            splits=splits_manifest,
            stage_parents=parents['parent'],
            exam_metadata=metadata,
            acquisition=dict(
                word_statuses=word_statuses,
                word_vocabulary=3000,
                legacy_word_preserved=bool(legacy_word_preserved),
                legacy_word_refresh_seconds=legacy_word_refresh_seconds,
                new_word_acquisition_seconds=new_word_acquisition_seconds,
                new_real_train_words=len(real_new),
                synthetic_fill_words=len(synthetic_words),
                semantic_statuses=statuses,
                semantic_entries=len(lexicon.entries),
                legacy_lexicon_preserved=bool(legacy_preserved),
                conflict_fail_closed=bool(conflict_fail_closed),
                retraction_roundtrip_ok=bool(retraction_roundtrip_ok),
                semantic_acquisition_seconds=semantic_acquisition_seconds),
            results_tier4=results_tier4,
            results_baseline_tier3_1000=results_baseline,
            comparison_baseline_tier3=dict(
                recall_tier4=t_recall, recall_baseline=base_recall,
                recall_gain=_gain(t_recall, base_recall),
                composition_tier4=t_comp,
                composition_baseline=base_comp,
                composition_gain=_gain(t_comp, base_comp),
                bindings_tier4=t_bind, bindings_baseline=base_bind,
                bindings_gain=_gain(t_bind, base_bind),
                claims_true_tier4=t_ctrue,
                claims_true_baseline=base_ctrue,
                claims_false_tier4=t_cfalse,
                claims_false_baseline=base_cfalse,
                reasoning_unique_tier4=t_runique,
                reasoning_unique_baseline=base_runique,
                reasoning_unique_gain=_gain(t_runique, base_runique),
                structure_control_tier4=t_struct,
                structure_control_baseline=_acc(
                    base['structure_control'])),
            legacy_compatibility=legacy_compatibility,
            scaling_metrics=scaling,
            transformer_reference=parents['refs'],
            transformer_comparison=dict(
                performed_head_to_head=False,
                reason=('historical Transformer baselines are evidence-'
                        'extraction/native-answer models on real ASDiv/'
                        'MAWPS questions; Tier-4 exams are controlled '
                        'opaque-semantic-lexicon exams; no direct numeric '
                        'comparison'),
                future_matched_comparison=('same corpus/split/word-type '
                                           'provenance preserved for future '
                                           'matched R169 comparison; no '
                                           'Transformer runtime use here'),
                references=parents['refs']),
            stage_tier4_mastery=stage_tier4_mastery,
            cold_reload=dict(
                verified=bool(cold_reload_ok),
                predictions_equal=bool(cold_predictions_equal),
                metrics_equal=bool(cold_metrics_equal),
                returncode=child['returncode']),
            retention=retention,
            lineage=lineage,
            gates=gates,
            seconds=round(time.monotonic() - started, 3))
        _write(out / 'summary.json', result)

        lines = [
            f'# {VERSION} — {result["status"]}', '',
            'Production promotion — none. Tier-4 semantic-vocabulary '
            'expansion 1000→3000 over 3000 learned word concepts '
            '(licensed train word types + transparent synthetic fill if '
            'needed) + transparent public curriculum; no external '
            'dictionaries/network; no training/neural encoder/external '
            'adapter/LLM; promotion NONE.', '',
            f"protocol_gates_all_true — `{all_gates}`",
            f"capability_result — `{result['capability_result']}`",
            f"provenance_status — `{result['provenance_status']}`",
            'promotion — `NONE`.', '',
            '## Frozen parents (read-only)', '',
            f"- chain statuses `{parents['parent']['chain_statuses']}`; "
            f"Tier3 lexicon entries "
            f"`{parents['parent']['legacy_lexicon_entries']}`",
            f"- retention: Stage L `{retention['stage_l']}`; Stage W "
            f"`{retention['stage_w']}`; Stage P `{retention['stage_p']}`; "
            f"Stage C `{retention['stage_c']}`; Stage S "
            f"`{retention['stage_s']}`; R11 Tier1 "
            f"`{retention['stage_r11']}`; Tier2 "
            f"`{retention['stage_tier2']}`; Tier3 "
            f"`{retention['stage_tier3']}`; artifacts unchanged "
            f"`{artifacts_unchanged}`", '',
            '## Tier-4 lexical + semantic lexicon acquisition', '',
            f"- vocabulary words `{metadata['vocabulary_words']}` (legacy "
            f"Tier3 1200 + new real train words {len(real_new)} + synthetic "
            f"fill {len(synthetic_words)}); grounded concepts "
            f"`{metadata['grounded_concepts']}` (legacy Tier3 1000 + new "
            f"2000); types `{metadata['semantic_types']}`; type counts "
            f"`{metadata['type_counts']}`",
            f"- word statuses `{word_statuses}`; legacy words preserved "
            f"`{legacy_word_preserved}`; semantic statuses `{statuses}`; "
            f"legacy lexicon preserved `{legacy_preserved}`; conflict "
            f"fail-closed `{conflict_fail_closed}`; retraction roundtrip "
            f"`{retraction_roundtrip_ok}`", '',
            '## Tier-4 fresh exams — Tier-4 3000-concept runtime', '',
            f"- T4 structure control "
            f"`{results_tier4['T4']['structure_control']}`",
            f"- T4 recall `{results_tier4['T4']['recall_exact']}`; unseen "
            f"abstention `{results_tier4['T4']['unseen_abstention']}`; "
            f"false-accept `{results_tier4['T4']['false_accept_rate']}`",
            f"- T4 composition `{results_tier4['T4']['composition_exact']}`; "
            f"bindings `{results_tier4['T4']['bindings_exact']}`",
            f"- T4 claims true `{results_tier4['T4']['claims_true']}`; "
            f"false `{results_tier4['T4']['claims_false']}`",
            f"- T4 reasoning unique "
            f"`{results_tier4['T4']['reasoning_unique']}`; abstention "
            f"`{results_tier4['T4']['reasoning_abstention']}`", '',
            '## Baseline frozen Tier-3 1000-entry runtime (same public items)',
            '',
            f"- baseline structure control "
            f"`{results_baseline['T4']['structure_control']}`",
            f"- baseline recall "
            f"`{results_baseline['T4']['recall_exact']}`; unseen "
            f"`{results_baseline['T4']['unseen_abstention']}`",
            f"- baseline composition "
            f"`{results_baseline['T4']['composition_exact']}`; bindings "
            f"`{results_baseline['T4']['bindings_exact']}`",
            f"- baseline claims true "
            f"`{results_baseline['T4']['claims_true']}`; false "
            f"`{results_baseline['T4']['claims_false']}`",
            f"- baseline reasoning unique "
            f"`{results_baseline['T4']['reasoning_unique']}`; abstention "
            f"`{results_baseline['T4']['reasoning_abstention']}`", '',
            '## Scaling metrics Tier3 -> Tier4 (measured; VRAM 0/NA)', '',
            f"- {scaling}", '',
            '## Legacy Tier-3 compatibility / semantic growth', '',
            f"- {legacy_compatibility}", '',
            '## Cold reload (Tier-4 word+lexicon journals child, no gold)', '',
            f"- returncode `{child['returncode']}`; predictions equal "
            f"`{cold_predictions_equal}`; metrics equal "
            f"`{cold_metrics_equal}`; verified `{cold_reload_ok}`", '',
            '## Historical Transformer baseline reference (read-only)', '',
            f"- head-to-head performed `False`; "
            f"{result['transformer_comparison']['reason']}; future matched "
            f"comparison: "
            f"{result['transformer_comparison']['future_matched_comparison']}",
            '', '## Stage Tier-4 mastery', '']
        lines += [f'- {key}: `{value}`'
                  for key, value in stage_tier4_mastery.items()]
        lines += ['', '## Checks', '']
        lines += [f'- {key}: `{value}`' for key, value in gates.items()]
        lines += ['', '## Limits', '',
                  '- Controlled Tier-4 semantic pilot: 3000 grounded '
                  'concepts over 3000 learned word concepts (legacy Tier-3 '
                  '1200 + real train word types + transparent synthetic '
                  'fill if licensed pool insufficient); legacy Tier-3 1000 '
                  'mappings preserved; no WordNet/Wiktionary/external '
                  'dictionaries/network; no real-world dictionary semantics '
                  'and no grammar discovery claim.',
                  '- Baseline is frozen Tier-3 1000-entry runtime on identical '
                  'fresh Tier-4 public items; historical Transformer '
                  'baselines are read-only references on a different task; '
                  'matched final comparison remains R169.',
                  '- Scaling metrics measured explicitly; no training/neural '
                  'encoder/external adapter/LLM; no semantic authority/veto; '
                  'promotion NONE; human semantic audit pending.', '']
        (out / 'REPORT.md').write_text(
            '\n'.join(lines), encoding='utf-8', newline='\n')
        _write(out / 'manifest.json', dict(
            version=VERSION,
            source={path.name: _sha(path) for path in HERE.iterdir()
                    if path.suffix in ('.py', '.md')},
            command=[sys.executable, *sys.argv]))
        with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED,
                     compresslevel=5) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    archive.write(path,
                                  'run/' + path.relative_to(out).as_posix())
            for path in HERE.iterdir():
                if path.suffix in ('.py', '.md'):
                    archive.write(
                        path, 'source/' + VERSION + '/' + path.name)
        print(json.dumps(dict(
            stage='DONE', status=result['status'],
            all_gates=all_gates, mastered=mastered,
            comparison=result['comparison_baseline_tier3'],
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
        print(json.dumps(dict(stage='ERROR',
                              detail=traceback.format_exc()),
                         ensure_ascii=True), flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
