"""Owner-run NEXUS-083R2-C, frozen Academy relational cartography."""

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
ROOT = HERE.parent
sys.path.insert(1, str(ROOT))
from academy_capture import capture
from nexus.checkpoint import file_hash
from nexus021 import modelhash
from nexus076_e1 import ACADEMY, ACADEMY_SHA, Context, academy

VERSION = 'NEXUS-083R2-C'
BATCH = 16


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def resource_peak():
    spec = importlib.util.spec_from_file_location('nexus083c_resources', ROOT / 'NEXUS-077/reproduce.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.resource_peak()


def collect(folder, context, manifest):
    for split, expected in manifest['cases'].items():
        file = HERE / f'{split}_text.json'
        if file_hash(file) != manifest['sha256'][file.name]:
            raise ValueError(f'Modified public dataset: {file.name}')
        public = read(file)
        if (len(public) != expected or len({row['id'] for row in public}) != expected
                or any(set(row) != {'id', 'text'} for row in public)):
            raise ValueError(f'Invalid public input schema: {file.name}')
        records = {}
        for start in range(0, len(public), BATCH):
            batch = public[start:start + BATCH]
            observed = capture(context, [row['text'] for row in batch])
            if len(observed) != len(batch):
                raise ValueError('Academy batch returned a different number of rows')
            records.update({row['id']: value for row, value in zip(batch, observed)})
        with (folder / f'{split}_activations.pt').open('xb') as output:
            torch.save(records, output)
        print(f'{split}: {len(records)}/{expected}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('phase-c',), default='phase-c')
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cuda')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    folder = HERE / 'runs' / f'phase-c-{stamp}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    begin = time.monotonic()
    manifest = read(HERE / 'parent_manifest.json')
    source_manifests = (manifest, read(ROOT / 'NEXUS-083/parent_manifest.json'))
    pinned = {str(ROOT / path): digest for source in source_manifests
              for path, digest in source['artifacts'].items()}
    report = dict(version=VERSION, mode=args.mode, status='BLOCKED', promotion='PENDING',
                  device=args.device, batch_size=BATCH, optimizer_updates=0, fitted_parameters=0,
                  phase_b_run=manifest['phase_b_run'], command=[sys.executable, *sys.argv],
                  academy_checkpoint=dict(path=str(ACADEMY), sha256=ACADEMY_SHA))
    try:
        for path, digest in pinned.items():
            if not Path(path).is_file() or file_hash(Path(path)) != digest:
                raise ValueError(f'Protected dependency mismatch: {path}')
        b = read(ROOT / manifest['phase_b_run'] / 'summary.json')
        if not b['scores']['criteria_met_in_every_context'] or b['parent_integrity'] != 'UNCHANGED':
            raise RuntimeError('Phase B prerequisite has not cleared')
        if args.device == 'cuda':
            torch.cuda.reset_peak_memory_stats()
        context = Context(torch.device(args.device))
        before = modelhash(context.model)
        write(folder / 'head_schema.json', dict(roles=list(academy.TOKEN_ROLES),
                                                relations=list(academy.REL_TYPES)))
        dataset = read(HERE / 'dataset_manifest.json')
        collect(folder, context, dataset)
        report['academy_weights_unchanged'] = modelhash(context.model) == before
        if not report['academy_weights_unchanged']:
            raise RuntimeError('Frozen Academy weights changed')
        scorer = subprocess.run([sys.executable, '-B', str(HERE / 'grade_phase_c.py'), str(folder)],
                                capture_output=True, encoding='utf-8', timeout=300, check=False)
        if scorer.returncode != 0:
            raise RuntimeError(f'Independent linguistic evaluator failed: {scorer.stderr}')
        findings = read(folder / 'linguistic_geometry.json')
        exam = findings['exam']['geometry']
        report.update(status='MEASURED_LINGUISTIC_CARTOGRAPHY', partition_cases=dataset['cases'],
                      exam_geometry={k: v for k, v in exam.items()
                                     if '/academy.pass2.norm/' in k or '/academy.pool/' in k
                                     or '/lexical.bag/' in k}, exam_native_heads=findings['exam']['native_heads'],
                      integrated_frontier_calls=0)
    except Exception as exc:
        report.update(error=str(exc), traceback=traceback.format_exc())
        print(report['traceback'], file=sys.stderr)
    finally:
        changed = [path for path, digest in pinned.items()
                   if not Path(path).is_file() or file_hash(Path(path)) != digest]
        write(folder / 'integrity.json', dict(before=pinned, changed=changed))
        report['parent_integrity'] = 'FAIL' if changed else 'UNCHANGED'
        if changed:
            report['status'] = 'BLOCKED'
        report.update(elapsed_seconds=time.monotonic() - begin, **resource_peak(),
                      activation_bytes=sum(f.stat().st_size for f in folder.glob('*_activations.pt')))
        if args.device == 'cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name != 'report.zip':
                    archive.write(path, 'run/' + path.name)
            for path in sorted(HERE.iterdir()):
                if path.is_file() and path.suffix in ('.md', '.py', '.json'):
                    archive.write(path, f'source/{VERSION}/{path.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


if __name__ == '__main__':
    sys.exit(main())
