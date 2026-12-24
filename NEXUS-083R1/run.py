"""Owner-run NEXUS-083R1 intervention correction."""

import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

import torch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'NEXUS-083'
sys.path.insert(1, str(PARENT))
spec = importlib.util.spec_from_file_location('nexus083_parent', PARENT / 'run.py')
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)

from intervention083r1 import semantic_patches

VERSION = 'NEXUS-083R1'
MANIFEST = json.loads((HERE / 'parent_manifest.json').read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('interventions',), default='interventions')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--checkpoint', choices=tuple(parent.MANIFEST['translators']),
                        default='081R3-R1-progressive')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')
    folder = HERE / 'runs' / f'interventions-{stamp}-{time.time_ns()}'
    folder.mkdir(parents=True, exist_ok=False)
    report = dict(version=VERSION, parent='NEXUS-083', mode=args.mode, status='BLOCKED',
                  promotion='PENDING', alignment='CONDITIONAL_PENDING', device=args.device,
                  failed_parent_run=MANIFEST['failed_run'], optimizer_updates=0,
                  new_architecture_parameters=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    pinned = {str(parent.ROOT / path): digest for path, digest in MANIFEST['artifacts'].items()}
    try:
        for path, digest in pinned.items():
            if not Path(path).is_file() or parent.file_hash(Path(path)) != digest:
                raise ValueError(f'Protected NEXUS-083 dependency mismatch: {path}')
        pinned.update(parent.protect())
        rows = parent.study()
        brain = parent.Cognitive(args.device)
        pinned.update(brain.rt.paths)
        if args.device == 'cuda':
            torch.cuda.reset_peak_memory_stats()
        model, identity = parent.load_model(brain, args.checkpoint)
        translator_before = brain.engine.hash_model(model)
        changes = semantic_patches(model, brain, rows)
        parent.write(folder / 'semantic_activation_interventions.json', changes)
        report.update(checkpoint=identity, semantic_interventions=len(changes),
                      semantic_frame_changes=sum(row['frames_changed'] for row in changes),
                      native_output_changes=sum(row['native_outputs_changed'] for row in changes),
                      native_decision_changes=sum(row['native_decisions_changed'] for row in changes))
        rectangles = parent.native_rectangles(brain)
        parent.write(folder / 'native_019R1_interventions.json', rectangles)
        report['rectangles'] = {key: dict(correct=sum(row['correct'] for row in rows), total=len(rows))
                                for key, rows in rectangles.items()}
        report['parent_weights_unchanged'] = (
            brain.engine.hash_model(model) == translator_before and parent.frozen_check(brain))
        if not report['parent_weights_unchanged']:
            raise RuntimeError('Frozen weights changed during interventions')
        report['status'] = 'MEASURED_CAUSAL_DIAGNOSTICS'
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
        report.update(elapsed_seconds=time.monotonic() - start, **parent.resource_peak())
        if args.device == 'cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        parent.write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name != 'report.zip':
                    archive.write(path, 'run/' + path.name)
            for source, prefix in ((HERE, VERSION), (PARENT, 'NEXUS-083')):
                for path in sorted(source.iterdir()):
                    if path.is_file() and path.suffix in ('.md', '.py', '.json'):
                        archive.write(path, f'source/{prefix}/{path.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


if __name__ == '__main__':
    sys.exit(main())
