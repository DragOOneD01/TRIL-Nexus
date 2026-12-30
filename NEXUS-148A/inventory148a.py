"""NEXUS-148A read-only external-evaluation inventory and protocol input.

No model inference, no training, no network, no benchmark data downloaded.
"""

from hashlib import sha256
import json
from pathlib import Path


VERSION = 'NEXUS-148A'

COMPONENTS = (
    ('NEXUS-136R4/model136.py', ('class Factor136',)),
    ('NEXUS-136/train136.py', ('def select_objective', 'def _native_evaluate')),
    ('NEXUS-136R1/corpus136.py', ('OBJECTS =', 'ATTRIBUTES =')),
    ('NEXUS-090R4/runtime090r4.py', ('class Runtime', 'def adjudicate_r4')),
    ('NEXUS-090R4/dialogue090r4.py', ('class Dialogue', 'def speak')),
    ('NEXUS-090R1/access090r1.py', ('def interpret',)),
    ('NEXUS-086R1/native086.py', ('class Runtime',)),
    ('NEXUS-086R1/quant086.py', ('QUESTIONS =',)),
    ('NEXUS-085/grammar085.py', ('def encode',)),
    ('NEXUS-145B/harness145b.py', ('def run_hrl_loop_stage',)),
    ('NEXUS-146R2/language146r2.py', ('def parse_evidence',)),
    ('NEXUS-147B-1/evidence_integrity147b.py', ('def audit_evidence',)),
    ('NEXUS-147D/t1_147d.py', ('class EvidenceAdjudicator',)),
    ('NEXUS-147D/t2_147d.py', ('class QueryIntentNet',)),
    ('NEXUS-147C/audit_reproducibility147c.py', ('def audit_all',)),
    ('NEXUS-147B-2R1/gateway147b2.py', ('class PinnedHTTPS',)),
    ('NEXUS-128/relational128.py', ('class LocalRelationalSelector',)),
    ('NEXUS-126/frontier126.py', ('class FrontierEvidenceSelector',)),
    ('nexus039_frontier_core.py', ('FrozenFrontierEngine',)),
    ('nexus010.py', ('class Journal',)),
    ('nexus012.py', ('class PublicHTTPS',)),
    ('NEXUS-144B/harness144b.py', ('def run_hrl_loop_stage',)),
    ('NEXUS-141/induce141.py', ('def evaluate_query_probes',)),
    ('NEXUS-143/induce143.py', ('def evaluate_query_probes',)),
)

BASELINE_ARTIFACTS = (
    'NEXUS-145B-R1/runs/category-v1/REPORT.md',
    'NEXUS-146R2/runs/language-v1/REPORT.md',
    'NEXUS-147B-1/runs/planning-v1/REPORT.md',
    'NEXUS-147D/runs/d-v1/REPORT.md',
    'NEXUS-147CR1/runs/audit-v1/REPORT.md',
)

ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)


def _sha(path):
    return sha256(path.read_bytes()).hexdigest()


def competency_audit():
    """Honest local status against external word-problem/grid demands."""
    return [
        dict(skill='addition_and_subtraction',
             local_evidence='NEXUS-090R4 native inventory VM add/sub in bounded domains; NEXUS-147B-1 probes',
             status='demonstrated_in_controlled_domains',
             gsm8k_need='integrated natural-language world extraction + multi-step solve'),
        dict(skill='multiplication_and_division',
             local_evidence='not integrated in current frozen direct-frozen inventory route',
             status='needs_audit / not_integrated',
             gsm8k_need='native arithmetic operation + language grounding'),
        dict(skill='operation_composition',
             local_evidence='NEXUS-126/128/144B/145B bounded composition loops',
             status='demonstrated_bounded_only',
             gsm8k_need='autonomous multi-step plan from raw text'),
        dict(skill='autonomous_objective_identification',
             local_evidence='NEXUS-147B-1 harness-derived evidence needs; harness graph construction external',
             status='partial',
             gsm8k_need='raw word-problem objective extraction without harness labels'),
        dict(skill='semantic_grounding',
             local_evidence='NEXUS-136R4 concept model + NEXUS-146R2 bounded paraphrases',
             status='developing_closed_vocabulary',
             gsm8k_need='open-vocabulary quantities/entities/units'),
        dict(skill='new_meaning_acquisition',
             local_evidence='NEXUS-145B-R1/146R2 category acquisition; NEXUS-147B-2 synthetic trust only',
             status='developing_diagnostic',
             gsm8k_need='independent curriculum and verified transfer'),
        dict(skill='multi_step_reasoning',
             local_evidence='limited composition experiments; no GSM8K solver',
             status='not_validated_integrated',
             gsm8k_need='full pipeline'),
        dict(skill='unit_conversion',
             local_evidence='not found integrated in current validated route',
             status='needs_audit',
             gsm8k_need='new competence'),
        dict(skill='fractions_and_proportions',
             local_evidence='not found integrated in current validated route',
             status='needs_audit',
             gsm8k_need='new competence'),
        dict(skill='error_recovery',
             local_evidence='NEXUS-090R1/090R4 recovery and NEXUS-142R2/143R1 retraction',
             status='demonstrated_controlled',
             gsm8k_need='integrated recovery in multi-step solve'),
        dict(skill='arc_grid_induction',
             local_evidence='HRL Frontier relational graphs; no grid/DSL search integrated',
             status='not_implemented',
             larc_need='perception/DSL induction from grids and natural instructions'),
    ]


def build_inventory(root, fit_dir):
    root = Path(root)
    fit_dir = Path(fit_dir)
    rows = []
    for relative, markers in COMPONENTS:
        path = root / relative
        exists = path.is_file()
        text = path.read_text(encoding='utf-8', errors='replace') if exists else ''
        found = {m: (m in text) for m in markers}
        rows.append(dict(
            path=relative, exists=exists, markers=found,
            markers_ok=bool(exists and all(found.values())),
            sha256=(_sha(path) if exists else None)))
    cps = []
    for arm in ARMS:
        for step in STEPS:
            path = fit_dir / 'arms' / arm / f'step-{step:04d}.pt'
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file()
            digest = _sha(path) if exists else None
            receipt = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
            cps.append(dict(key=f'{arm}-step-{step}', exists=exists,
                            sidecar_exists=sidecar.is_file(),
                            unchanged=bool(exists and receipt is not None
                                           and digest == receipt)))
    baseline = []
    for relative in BASELINE_ARTIFACTS:
        path = root / relative
        baseline.append(dict(path=relative, exists=path.is_file(),
                             sha256=(_sha(path) if path.is_file() else None)))
    # No benchmark assets may exist yet in this inventory-only version.
    root_names = [p.name.casefold() for p in root.iterdir()]
    benchmark_present = any(
        ('gsm8k' in name or 'arc-agi' in name or name.startswith('larc'))
        for name in root_names)
    return dict(
        version=VERSION,
        component_count=len(rows),
        components=rows,
        all_components_present=all(r['exists'] for r in rows),
        all_markers_ok=all(r['markers_ok'] for r in rows),
        checkpoints=cps,
        all_checkpoints_unchanged=all(r['unchanged'] for r in cps),
        baseline_artifacts=baseline,
        all_baseline_present=all(r['exists'] for r in baseline),
        benchmark_assets_present=benchmark_present,
        competencies=competency_audit(),
        benchmark_identity_note=(
            'Web search suggests larscore.com is associated with LocalScore '
            '(localscore.ai), a local AI hardware-speed benchmark, not a '
            'reasoning benchmark. LARC = Language-complete ARC (Acquaviva et al., '
            '2022; samacqua/LARC). Deleted comment identity is not confirmed.'),
        planned_baselines={
            'GSM8K': dict(
                source='openai/grade-school-math official JSONL; MIT licence to verify before redistribution',
                diagnostic='deterministic hash-selected subset of official train split (default 50)',
                sealed_exam='official test split (1319), untouched until freeze',
                routes=['NEXUS-090R4 open-vocabulary dialogue (fresh session per problem)',
                        'NEXUS-136R4 frozen model parse/native probe'],
                scoring='exact numeric match against evaluator-only gold #### answer; no LLM judge',
                expected_zero_shot='near-zero/abstention; no integrated word-problem solver'),
            'ARC-AGI': dict(
                source='official ARC-AGI numeric grid JSON; verify licence and record hash',
                status='planned after GSM8K baseline; no grid DSL integrated'),
            'LARC': dict(
                source='Language-complete ARC (samacqua/LARC); verify licence/citation',
                status='planned after GSM8K baseline; natural-language instructions + ARC grids'),
        },
    )


def inventory_markdown(inv):
    lines = ['# NEXUS-148A — External-evaluation inventory and protocol input', '',
             f"- Components scanned: `{inv['component_count']}`",
             f"- All components present: `{inv['all_components_present']}`",
             f"- All interface markers found: `{inv['all_markers_ok']}`",
             f"- All 16 NEXUS-136R4 sidecars unchanged: `{inv['all_checkpoints_unchanged']}`",
             f"- Baseline artifacts present: `{inv['all_baseline_present']}`",
             f"- Benchmark assets present locally: `{inv['benchmark_assets_present']}`",
             '', '## Competency audit', '',
             '| Skill | Local evidence | Status | External need |',
             '|---|---|---|---|']
    for row in inv['competencies']:
        need = row.get('gsm8k_need') or row.get('larc_need')
        lines.append(f"| `{row['skill']}` | {row['local_evidence']} | "
                     f"`{row['status']}` | {need} |")
    lines += ['', '## Benchmark identity note', '', inv['benchmark_identity_note'], '']
    return '\n'.join(lines) + '\n'
