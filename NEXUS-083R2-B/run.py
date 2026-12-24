"""Owner-run NEXUS-083R2 Phase B. Native relational cartography only."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

import torch

HERE = Path(__file__).resolve().parent
PHASE_A = HERE.parent / 'NEXUS-083R2'
sys.path.insert(1, str(PHASE_A))
spec = importlib.util.spec_from_file_location('nexus083r2_phase_a', PHASE_A / 'run.py')
phase_a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phase_a)
parent = phase_a.parent

from cartography import context_geometry, displacements, rectangle_geometry

VERSION = 'NEXUS-083R2-B'
MANIFEST = json.loads((HERE / 'parent_manifest.json').read_bytes())
BATCH = 12


def merge(parts):
    observed = dict(cases=[key for part in parts for key in part['cases']])
    for metric in ('r6', 'r6_max_logit_delta', 'frontier_max_adjacency_delta'):
        observed[metric] = {arm: [value for part in parts for value in part[metric][arm]]
                            for arm in parts[0][metric]}
    observed['frontier'] = {}
    for arm in parts[0]['frontier']:
        runs = [part['frontier'][arm] for part in parts]
        observed['frontier'][arm] = {
            **{metric: [value for chunk in runs for value in chunk[metric]]
               for metric in ('distance', 'steps', 'reason')},
            **{metric: sum(chunk[metric] for chunk in runs)
               for metric in ('controller_calls', 'frontier_steps')},
        }
    return observed


def measure(rt, folder, rows, dataset):
    parts = []
    context_states = {}
    for context in dataset['contexts']:
        selected = [row for row in rows if row['context'] == context]
        for offset in range(0, len(selected), BATCH):
            batch = selected[offset:offset + BATCH]
            if len({len(row['scaffold']) for row in batch}) != 1:
                raise ValueError(f'The {context} batch must have equal graph sizes')
            predictions, tensors = phase_a.collect(rt, batch)
            parts.append(predictions)
            parent.tensor_file(folder / f'{context}-{offset:03d}-activations.pt',
                               dict(cases=predictions['cases'], **tensors))
            deltas = displacements(tensors)
            for i, row in enumerate(batch):
                context_states.setdefault(row['semantic_key'], {})[context] = {
                    key: value[i].clone() for key, value in deltas.items()
                }
            print(f'{context}: {offset + len(batch)}/{len(selected)}', flush=True)
    observed = merge(parts)
    if observed['cases'] != [row['id'] for row in rows]:
        raise ValueError('Phase B cases are missing or out of sealed order')
    parent.write(folder / 'native_predictions.json', observed)
    parent.write(folder / 'rectangle_geometry.json', rectangle_geometry(rt, rows))
    parent.write(folder / 'context_geometry.json', context_geometry(context_states))
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('phase-b',), default='phase-b')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    folder = HERE / 'runs' / f'phase-b-{stamp}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(version=VERSION, phase='B', status='BLOCKED', promotion='PENDING',
                  device=args.device, batch_size=BATCH, phase_a_run=MANIFEST['phase_a_run'],
                  optimizer_updates=0, trainable_parameters=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    pinned = {str(parent.ROOT / path): digest for manifest in (phase_a.MANIFEST, MANIFEST)
              for path, digest in manifest['artifacts'].items()}
    try:
        for path, digest in pinned.items():
            if not Path(path).is_file() or parent.file_hash(Path(path)) != digest:
                raise ValueError(f'Protected Phase B dependency mismatch: {path}')
        pinned.update(parent.protect())
        passed = parent.read(parent.ROOT / MANIFEST['phase_a_run'] / 'summary.json')
        if passed.get('phase_a_gate') is not True or passed.get('parent_integrity') != 'UNCHANGED':
            raise RuntimeError('Phase A prerequisite has not cleared')
        dataset = parent.read(HERE / 'dataset_manifest.json')
        source = HERE / 'native_cases.json'
        if parent.file_hash(source) != dataset['sha256'][source.name]:
            raise ValueError('Sealed Phase B cases were modified')
        rows = parent.read(source)
        if len(rows) != dataset['native_cases']:
            raise ValueError('Unexpected Phase B case count')
        brain = parent.Cognitive(args.device)
        pinned.update(brain.rt.paths)
        if args.device == 'cuda':
            torch.cuda.reset_peak_memory_stats()
        predictions = measure(brain.rt, folder, rows, dataset)
        result = subprocess.run([sys.executable, '-B', str(HERE / 'grade_phase_b.py'), str(folder)],
                                capture_output=True, encoding='utf-8', timeout=60, check=False)
        if result.returncode:
            raise RuntimeError(f'Independent Phase B grader failed: {result.stderr}')
        grades = parent.read(folder / 'native_grades.json')
        report.update(native_cases=len(rows), heldout_pairs=dataset['heldout_pairs'], contexts=dataset['contexts'],
                      scores=grades, controller_calls=sum(row['controller_calls'] for row in predictions['frontier'].values()),
                      frontier_steps=sum(row['frontier_steps'] for row in predictions['frontier'].values()),
                      parent_weights_unchanged=parent.frozen_check(brain))
        if not report['parent_weights_unchanged']:
            raise RuntimeError('Frozen weights changed during native cartography')
        report['status'] = 'MEASURED_CARTOGRAPHY_CRITERIA_MET' if grades['criteria_met_in_every_context'] else 'MEASURED_CARTOGRAPHY_LIMITS'
    except Exception as exc:
        report.update(error=str(exc), traceback=traceback.format_exc())
        print(report['traceback'], file=sys.stderr)
    finally:
        changed = [path for path, digest in pinned.items()
                   if not Path(path).is_file() or parent.file_hash(Path(path)) != digest]
        parent.write(folder / 'integrity.json', dict(before=pinned, changed=changed))
        report['parent_integrity'] = 'FAIL' if changed else 'UNCHANGED'
        if changed:
            report['status'] = 'BLOCKED'
        report.update(elapsed_seconds=time.monotonic() - start, **parent.resource_peak(),
                      activation_bytes=sum(path.stat().st_size for path in folder.glob('*-activations.pt')))
        if args.device == 'cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        parent.write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name != 'report.zip':
                    archive.write(path, 'run/' + path.name)
            for source, prefix in ((HERE, VERSION), (PHASE_A, 'NEXUS-083R2')):
                for path in sorted(source.iterdir()):
                    if path.is_file() and path.suffix in ('.md', '.py', '.json'):
                        archive.write(path, f'source/{prefix}/{path.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


if __name__ == '__main__':
    sys.exit(main())
