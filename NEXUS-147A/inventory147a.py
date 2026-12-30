"""NEXUS-147A read-only inventory and design input.

Read-only scan for the proposed NEXUS-147 direction: unknown / insufficient
evidence -> explicit investigation objective, HRL-selected evidence acquisition,
return to the original problem, plus evidence-integrity states beyond hashes.
No model inference, no training, no network, no checkpoint modification.
"""

from hashlib import sha256
import json
from pathlib import Path


VERSION = 'NEXUS-147A'

COMPONENTS = (
    # existing natural-language / evidence-acquisition harnesses
    ('NEXUS-144B/harness144b.py', ('def retrieve_candidates',
                                   'def run_hrl_loop_stage')),
    ('NEXUS-145B/harness145b.py', ('def generate_category_hypotheses',
                                   'def select_reconcile_categories')),
    ('NEXUS-146/language146.py', ('def parse_evidence',)),
    ('NEXUS-146R2/language146r2.py', ('def parse_evidence',
                                      'def detect_surfaces')),
    ('NEXUS-146R2/probes146r2.py', ('def build_streams',
                                    'def build_presentations')),
    ('NEXUS-146R2/first_contact.py', ('NEXUS-146R2',)),
    ('NEXUS-146R3R1/first_contact.py', ('NEXUS-146R3R1',
                                        'def _verify_historical_manifests')),
    # validated open-vocabulary conversation / clarification / native schema
    ('NEXUS-090R4/runtime090r4.py', ('class Runtime',
                                     'def adjudicate_r4')),
    ('NEXUS-090R4/dialogue090r4.py', ('class Dialogue', 'def speak')),
    ('NEXUS-090R3/runtime090r3.py', ('class Runtime', 'def adjudicate')),
    ('NEXUS-086R2/runtime086r2.py', ('def clarification',)),
    ('NEXUS-085/grammar085.py', ('def encode',)),
    ('NEXUS-086R1/quant086.py', ('QUESTIONS =',)),
    ('NEXUS-086R1/native086.py', ('class Runtime',)),
    # HRL / Frontier / relational selection
    ('nexus021r1.py', ('def graph', 'class Composer')),
    ('nexus039_frontier_core.py', ('FrozenFrontierEngine',)),
    ('NEXUS-126/frontier126.py', ('class FrontierEvidenceSelector',)),
    ('NEXUS-128/relational128.py', ('class LocalRelationalSelector',)),
    ('NEXUS-128R3/run.py', ('NEXUS-128R3',)),
    # memory / journals / progressive revision / consequence induction
    ('nexus010.py', ('class Journal', 'class Index')),
    ('NEXUS-079/address.py', ('def encode',)),
    ('NEXUS-141/induce141.py', ('def evaluate_query_probes',)),
    ('NEXUS-142R2/run.py', ('NEXUS-142R2',)),
    ('NEXUS-143R1/run.py', ('NEXUS-143R1',)),
    # frozen concept-grounded model checkpoint
    ('NEXUS-136R4/model136.py', ('class Factor136',)),
    ('NEXUS-136R1/corpus136.py', ('OBJECTS =', 'ATTRIBUTES =')),
    ('NEXUS-136/train136.py', ('def select_objective',
                               'def _native_evaluate')),
)

BASELINE_REPORTS = (
    'NEXUS-145B-R1/runs/category-v1/REPORT.md',
    'NEXUS-146R2/runs/language-v1/REPORT.md',
    'NEXUS-146R2/runs/language-v1/summary.json',
    'NEXUS-146R3R1/runs/first-contact-1/LIVE_REPORT.md',
    'NEXUS-146R3R1/runs/first-contact-1/summary.json',
)

ARMS = ('concept_first-frozen', 'concept_first-trainable',
        'direct-frozen', 'direct-trainable')
STEPS = (256, 512, 1024, 2048)


def _sha(path):
    return sha256(path.read_bytes()).hexdigest()


def build_inventory(root, fit_dir):
    root = Path(root)
    fit_dir = Path(fit_dir)
    rows = []
    for relative, markers in COMPONENTS:
        path = root / relative
        exists = path.is_file()
        text = path.read_text(encoding='utf-8', errors='replace') if exists else ''
        found = {marker: (marker in text) for marker in markers}
        rows.append(dict(
            path=relative,
            exists=exists,
            markers=found,
            markers_ok=bool(exists and found and all(found.values())),
            bytes=(path.stat().st_size if exists else None),
            sha256=(_sha(path) if exists else None),
        ))

    checkpoints = []
    for arm in ARMS:
        for step in STEPS:
            path = fit_dir / 'arms' / arm / f'step-{step:04d}.pt'
            sidecar = path.with_suffix('.sha256')
            exists = path.is_file()
            if exists:
                digest = _sha(path)
            else:
                digest = None
            receipt = (sidecar.read_text(encoding='ascii').strip()
                       if sidecar.is_file() else None)
            checkpoints.append(dict(
                key=f'{arm}-step-{step}',
                path=str(path),
                exists=exists,
                sidecar_exists=sidecar.is_file(),
                sha256=digest,
                sidecar=receipt,
                unchanged=bool(exists and receipt is not None
                               and digest == receipt),
            ))

    baseline = []
    for relative in BASELINE_REPORTS:
        path = root / relative
        row = dict(path=relative, exists=path.is_file(),
                   sha256=(_sha(path) if path.is_file() else None))
        if path.is_file() and path.suffix == '.json':
            try:
                payload = json.loads(path.read_text(encoding='utf-8'))
                row['status'] = payload.get('status')
                row['capability_result'] = payload.get('capability_result')
                row['provenance_status'] = payload.get('provenance_status')
                row['promotion'] = payload.get('promotion')
            except Exception as exc:
                row['parse_error'] = str(exc)
        baseline.append(row)

    return dict(
        version=VERSION,
        component_count=len(rows),
        components=rows,
        all_components_present=all(row['exists'] for row in rows),
        all_markers_ok=all(row['markers_ok'] for row in rows),
        checkpoints=checkpoints,
        all_checkpoints_unchanged=all(row['unchanged']
                                      for row in checkpoints),
        baseline_artifacts=baseline,
        all_baseline_present=all(row['exists'] for row in baseline),
        cellboundary_inspiration=dict(
            mentioned_revision='c5b0a640',
            license='MIT',
            dependency_adopted=False,
            code_copied=False,
            principles_only=(
                'unknown -> investigation objective; evidence integrity beyond '
                'hash; reproducibility audit; gate validity (isolated design '
                'inputs, not runtime dependencies)'),
            notice=('No CellBoundary code was copied in NEXUS-147A. If future '
                    'code is adapted, add MIT notice in THIRD_PARTY_NOTICES.md '
                    'and versioned derived-file notes.'),
        ),
        gaps=dict(
            evidence_planning=(
                'No native mechanism yet turns an unresolved/insufficient '
                'request into a structured investigation objective and HRL '
                'selection of the next evidence acquisition step.'),
            evidence_integrity=(
                'Recent journals check integrity/hash but do not yet classify '
                'evidence as VERIFIED/UNVERIFIED/MISSING/INVALID with '
                'content-claim correspondence, circular references and '
                'contradictions separated from hash integrity.'),
            reproducibility_audit=(
                'No generic audit tool yet recomputes historical metrics from '
                'saved predictions and compares with reports.'),
            gate_validity=(
                'Gate validity (does a passing gate measure the claimed '
                'competence?) is not yet separately evaluated.'),
            first_contact_aggregate=(
                'Open-vocabulary NEXUS-090R4 stack has no cross-item aggregate '
                'total operation and no meta-dialogue repair; this must remain '
                'UNKNOWN/abstention unless a new native capability is validated.'),
        ),
    )


def inventory_markdown(inventory):
    lines = [
        '# NEXUS-147A — Read-only inventory and design input', '',
        f"- Components scanned: `{inventory['component_count']}`",
        f"- All components present: `{inventory['all_components_present']}`",
        f"- All interface markers found: `{inventory['all_markers_ok']}`",
        f"- All 16 NEXUS-136R4 checkpoint sidecars unchanged: "
        f"`{inventory['all_checkpoints_unchanged']}`",
        f"- All baseline artifacts present: `{inventory['all_baseline_present']}`",
        '', '## Components', '',
        '| Path | Exists | Markers OK | SHA-256 (prefix) |',
        '|---|---:|---:|---|']
    for row in inventory['components']:
        digest = row['sha256'][:12] if row['sha256'] else None
        lines.append(
            f"| `{row['path']}` | {row['exists']} | "
            f"{row['markers_ok']} | `{digest}` |")
    lines += ['', '## Baseline artifacts', '',
              '| Path | Exists | Status / capability / provenance |',
              '|---|---|---|']
    for row in inventory['baseline_artifacts']:
        status = row.get('status')
        cap = row.get('capability_result')
        prov = row.get('provenance_status')
        lines.append(
            f"| `{row['path']}` | {row['exists']} | "
            f"`{status}` / `{cap}` / `{prov}` |")
    lines += ['', '## Gaps recorded', '']
    for key, value in inventory['gaps'].items():
        lines.append(f'- **{key}**: {value}')
    lines += ['', '## CellBoundary inspiration (principle-level only)', '',
              f"- Mentioned revision: `{inventory['cellboundary_inspiration']['mentioned_revision']}`",
              f"- License: `{inventory['cellboundary_inspiration']['license']}`",
              f"- Dependency adopted: `{inventory['cellboundary_inspiration']['dependency_adopted']}`",
              f"- Code copied: `{inventory['cellboundary_inspiration']['code_copied']}`",
              f"- Notice: {inventory['cellboundary_inspiration']['notice']}", '']
    return '\n'.join(lines) + '\n'
