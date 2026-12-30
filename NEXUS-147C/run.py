"""NEXUS-147C owner entry: read-only reproducibility audit + gate validity.

No model inference, no training, no network, no historical file modification.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import audit_reproducibility147c as reproducibility
import gate_validity147c as gate_validity


VERSION = 'NEXUS-147C'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _repro_markdown(audit):
    lines = ['# NEXUS-147C — Reproducibility audit', '',
             'Read-only recomputation from saved artifacts; no inference/training/network.', '']
    for run_id, result in audit['runs'].items():
        counts = result['counts']
        lines += [f'## {run_id}', '',
                  f"- Checks: `MATCH={counts.get('MATCH', 0)}`, "
                  f"`MISMATCH={counts.get('MISMATCH', 0)}`, "
                  f"`MISSING={counts.get('MISSING', 0)}`, "
                  f"`UNVERIFIABLE={counts.get('UNVERIFIABLE', 0)}`", '',
                  '| Check | Status | Detail |', '|---|---|---|']
        for check in result['checks']:
            detail = str(check.get('detail') or '').replace('|', '\\|')[:300]
            lines.append(f"| `{check['id']}` | `{check['status']}` | {detail} |")
        lines.append('')
    controls = audit['negative_controls']
    lines += ['## Negative-control selfchecks', '',
              f"- All controls passed: `{controls['all_ok']}`",
              f"- `{controls['checks']}`", '']
    return '\n'.join(lines) + '\n'


def _gate_markdown(analysis):
    lines = ['# NEXUS-147C — Gate validity and gate families', '',
             f"Analyzed run: `{analysis['run']}`", '',
             f"- Gates present/passed: `{analysis['gate_counts']}`",
             f"- Gate families: `{json.dumps(analysis['gate_families'], ensure_ascii=True, sort_keys=True)}`",
             f"- Unclassified gates: `{analysis['unclassified_gates']}`", '',
             '## Template overlap audit', '',
             f"`{json.dumps(analysis['template_overlap'], ensure_ascii=True, sort_keys=True)}`", '',
             '## Claim validity', '']
    for claim in analysis['claims']:
        lines += [f"### {claim['id']}", '',
                  f"- Claim: {claim['claim']}",
                  f"- Verdict: `{claim['verdict']}`",
                  f"- Evidence: `{json.dumps(claim['evidence'], ensure_ascii=True, sort_keys=True)}`",
                  f"- Why: {claim['why']}",
                  f"- Needed: {claim['needed']}", '']
    lines += ['## Gaps', '']
    lines += [f'- {gap}' for gap in analysis['gaps']]
    lines += ['', '## Pre-registration protocol requirements', '']
    lines += [f"- {item}" for item in analysis['protocol']['required_before_claim']]
    lines.append('')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-147C/runs')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()

    repro_audit = reproducibility.audit_all(ROOT)
    gv = gate_validity.analyze(ROOT)
    all_checks = [check for result in repro_audit['runs'].values()
                  for check in result['checks']]
    statuses = [check['status'] for check in all_checks]
    if 'MISMATCH' in statuses:
        provenance_status = 'MISMATCH'
    elif 'MISSING' in statuses or 'UNVERIFIABLE' in statuses:
        provenance_status = 'UNKNOWN'
    else:
        provenance_status = 'VERIFIED'
    summary = dict(
        version=VERSION,
        status='AUDIT_ONLY',
        capability_result='NOT_RUN',
        provenance_status=provenance_status,
        promotion='NONE',
        note=('NEXUS-147C read-only reproducibility + gate-validity audit; no '
              'inference/training/network; historical runs untouched.'),
        negative_controls=repro_audit['negative_controls'],
        reproducibility_counts={
            run_id: result['counts']
            for run_id, result in repro_audit['runs'].items()},
        gate_validity_verdicts={
            claim['id']: claim['verdict'] for claim in gv['claims']},
        gate_families=gv['gate_families'],
        template_overlap=gv['template_overlap'],
        elapsed_seconds=None,
    )
    _write(out / 'reproducibility.json', repro_audit)
    (out / 'REPRODUCIBILITY.md').write_text(
        _repro_markdown(repro_audit), encoding='utf-8', newline='\n')
    _write(out / 'gate-validity.json', gv)
    (out / 'GATE_VALIDITY.md').write_text(
        _gate_markdown(gv), encoding='utf-8', newline='\n')
    summary['elapsed_seconds'] = round(time.monotonic() - started, 3)
    _write(out / 'summary.json', summary)
    lines = [
        f'# {VERSION} — AUDIT_ONLY', '',
        'Production promotion — none.',
        'Read-only reproducibility audit + gate-validity/gate-family analysis; '
        'no model inference, training or network.', '',
        f"capability_result — `{summary['capability_result']}`",
        f"provenance_status — `{summary['provenance_status']}`",
        'promotion — `NONE`.', '',
        '## Reproducibility counts', '']
    for run_id, counts in summary['reproducibility_counts'].items():
        lines.append(
            f"- `{run_id}`: MATCH={counts.get('MATCH', 0)}, "
            f"MISMATCH={counts.get('MISMATCH', 0)}, "
            f"MISSING={counts.get('MISSING', 0)}, "
            f"UNVERIFIABLE={counts.get('UNVERIFIABLE', 0)}")
    lines += ['', '## Gate-validity verdicts', '']
    for claim in gv['claims']:
        lines.append(f"- `{claim['id']}`: `{claim['verdict']}`")
    lines += ['', '## Negative controls', '',
              f"- All passed: `{repro_audit['negative_controls']['all_ok']}`", '',
              '## Scope and limits', '',
              '- Read-only audit of saved artifacts; no retraining, no model call, no network call.',
              '- T1 raw per-case predictions are not persisted; those items are marked UNVERIFIABLE, not PASS.',
              '- Gate validity analysis is a retrospective review/checklist, not proof of any cognitive competence; it documents why B2 T1 PASS does not establish internet-derived competence.',
              '- CellBoundary principles credited in THIRD_PARTY_NOTICES_ADDENDUM.md (MIT; mentioned revision c5b0a640); no CellBoundary code copied or depended on.',
              '- `promotion = NONE`; human semantic audit pending.', '']
    (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                   newline='\n')
    _write(out / 'manifest.json', dict(
        version=VERSION,
        source={p.name: _sha(p) for p in HERE.iterdir()
                if p.suffix in ('.py', '.md')},
        command=[sys.executable, *sys.argv]))
    with ZipFile(out / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as z:
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix != '.zip':
                z.write(path, 'run/' + path.name)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                z.write(path, 'source/' + VERSION + '/' + path.name)
    print(json.dumps(dict(
        stage='DONE', status=summary['status'],
        capability_result=summary['capability_result'],
        provenance_status=summary['provenance_status'],
        counts=summary['reproducibility_counts'],
        verdicts=summary['gate_validity_verdicts'],
        folder=str(out)), ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
