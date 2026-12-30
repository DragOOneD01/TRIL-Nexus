"""NEXUS-149A read-only Academy Phase B inventory/design input.

Focus: latest validated direct-frozen NEXUS-136R4 lineage (not NEXUS-090R4 as
primary model). No inference, training, network or benchmark data access.
"""

from hashlib import sha256
from pathlib import Path

VERSION = 'NEXUS-149A'
COMPONENTS = (
    ('NEXUS-136R4/model136.py', ('class Factor136',)),
    ('NEXUS-136/train136.py', ('def select_objective', 'def _native_evaluate')),
    ('NEXUS-136R1/corpus136.py', ('OBJECTS =', 'ATTRIBUTES =')),
    ('NEXUS-136R4/runs/concept-acquisition-v1/arms/direct-frozen/step-2048.pt', ()),
    ('NEXUS-145B/harness145b.py', ('def run_hrl_loop_stage',
                                   'def generate_category_hypotheses')),
    ('NEXUS-146R2/language146r2.py', ('def parse_evidence', 'def detect_surfaces')),
    ('NEXUS-147B-1/evidence_integrity147b.py', ('def audit_evidence',)),
    ('NEXUS-147D/t1_147d.py', ('class EvidenceAdjudicator',)),
    ('NEXUS-147D/t2_147d.py', ('class QueryIntentNet',)),
    ('NEXUS-147C/audit_reproducibility147c.py', ('def audit_all',)),
    ('NEXUS-148B/data148b.py', ('def select_diagnostic', 'def parse_gold')),
    ('NEXUS-148B/run.py', ('VERSION =', 'def main')),
    ('NEXUS-148A/PROTOCOL.md', ('We do not fine-tune TRIL to pass tests',)),
    ('NEXUS-090R1/access090r1.py', ('def interpret',)),
    ('NEXUS-086R1/native086.py', ('class Runtime',)),
    ('NEXUS-086R1/quant086.py', ('ROLE_ORDER =', 'QUESTIONS =')),
    ('NEXUS-085/grammar085.py', ('def encode',)),
    ('NEXUS-128/relational128.py', ('class LocalRelationalSelector',)),
    ('NEXUS-126/frontier126.py', ('class FrontierEvidenceSelector',)),
    ('NEXUS-128R3/run.py', ('NEXUS-128R3',)),
    ('nexus039_frontier_core.py', ('FrozenFrontierEngine',)),
    ('nexus010.py', ('class Journal', 'class Index')),
    ('NEXUS-144B/harness144b.py', ('def run_hrl_loop_stage',)),
    ('NEXUS-141/induce141.py', ('def evaluate_query_probes',)),
    ('NEXUS-143/induce143.py', ('def evaluate_query_probes',)),
)
BASELINE = (
    'NEXUS-145B-R1/runs/category-v1/REPORT.md',
    'NEXUS-146R2/runs/language-v1/REPORT.md',
    'NEXUS-147B-1/runs/planning-v1/REPORT.md',
    'NEXUS-147D/runs/d-v1/REPORT.md',
    'NEXUS-148A/runs/inventory-v1/REPORT.md',
    'NEXUS-148B/runs/gsm8k-v1/REPORT.md',
    'NEXUS-148B/runs/gsm8k-v1/diagnostic-results.json',
)
ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)


def _sha(path):
    return sha256(path.read_bytes()).hexdigest()


def build_inventory(root, fit_dir):
    root, fit_dir = Path(root), Path(fit_dir)
    rows = []
    for relative, markers in COMPONENTS:
        path = root / relative
        exists = path.is_file()
        text = (path.read_text(encoding='utf-8', errors='replace')
                if exists and path.suffix != '.pt' else '')
        found = {m: (m in text) for m in markers}
        rows.append(dict(path=relative, exists=exists, markers=found,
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
    baseline = [dict(path=p, exists=(root / p).is_file(),
                     sha256=(_sha(root / p) if (root / p).is_file() else None))
                for p in BASELINE]
    parent = fit_dir / 'arms/direct-frozen/step-2048.pt'
    return dict(
        version=VERSION,
        component_count=len(rows), components=rows,
        all_components_present=all(r['exists'] for r in rows),
        all_markers_ok=all(r['markers_ok'] for r in rows),
        checkpoints=cps,
        all_checkpoints_unchanged=all(r['unchanged'] for r in cps),
        baseline_artifacts=baseline,
        all_baseline_present=all(r['exists'] for r in baseline),
        parent_checkpoint=dict(
            path=str(parent),
            exists=parent.is_file(),
            sha256=(_sha(parent) if parent.is_file() else None),
            role='latest validated direct-frozen NEXUS-136R4 model'),
        lineage_note=(
            'Primary parent is the latest validated direct-frozen NEXUS-136R4 '
            'lineage (checkpoint step-2048). NEXUS-090R4 was only a historical '
            'secondary route in 148B and is NOT the primary model for Academy '
            'Phase B. Historical VM/HRL/memory mechanisms are reused read-only '
            'as generic infrastructure.'),
        gsm8k_baseline=dict(
            score='0/50 both routes; 100% abstention',
            route_136r4='43 unresolved_argument_binding + 7 parse_failure',
            diagnosis='no general math-language interface, extended arithmetic, '
                      'or multi-step planner integrated'),
        phase_b_targets=[
            'general math-language interface: raw text -> quantities, entities, '
            'relations, goal, operations (independent curriculum)',
            'extended versioned native arithmetic operations: mul/div/fractions/'
            'ratios/units with native verification',
            'multi-step planner/working memory with verification, rollback, '
            'evidence need and error recovery (HRL/Frontier authority)',
            'semantic grounding/new concept acquisition from independent material',
            'same frozen GSM8K diagnostic after training; test only after freeze',
        ],
        non_negotiable=(
            'No fitting to GSM8K/test/diagnostic; no benchmark-specific rules, '
            'parser, lookup or hidden solver; no external LLM/internet at eval; '
            'train general competencies from independent curriculum; publish '
            'honest development-stage results including 0/low scores.'),
    )


def markdown(inv):
    lines = ['# NEXUS-149A — Academy Phase B inventory/design input', '',
             f"- Components scanned: `{inv['component_count']}`",
             f"- All present: `{inv['all_components_present']}`",
             f"- All markers OK: `{inv['all_markers_ok']}`",
             f"- All 16 NEXUS-136R4 sidecars unchanged: `{inv['all_checkpoints_unchanged']}`",
             f"- Baseline artifacts present: `{inv['all_baseline_present']}`",
             f"- Parent checkpoint: `{inv['parent_checkpoint']['sha256']}`",
             '', '## Lineage', '', inv['lineage_note'], '',
             '## GSM8K baseline', '', f"- `{inv['gsm8k_baseline']}`", '',
             '## Phase B targets', '']
    lines += [f'- {x}' for x in inv['phase_b_targets']]
    lines += ['', '## Non-negotiable', '', inv['non_negotiable'], '']
    return '\n'.join(lines) + '\n'
