"""Repaired Phase E assessor. Reuses existing fit and prediction receipts."""

import argparse
import importlib.util
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / 'NEXUS-083R2-E'
VERSION = 'NEXUS-083R2-E-R1'
sys.path.insert(1, str(PARENT))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


phase_e = load_module('nexus083e_released_entry', PARENT / 'run.py')
assessor = load_module('nexus083e_r1_assessor', HERE / 'assessor_e_r1.py')
history = phase_e.history


def assess_run(args):
    folder = args.out
    start = time.monotonic()
    report = dict(version=VERSION, parent='NEXUS-083R2-E', mode='assess', status='BLOCKED',
                  split=args.split, device=args.device, command=[sys.executable, *sys.argv],
                  promotion='PENDING', optimizer_updates=0)
    pins = {}
    try:
        pins = history.protect()
        for manifest in (PARENT / 'parent_manifest.json', HERE / 'parent_manifest.json'):
            for name, sha in phase_e.read(manifest)['artifacts'].items():
                source = phase_e.sealed(ROOT / name, sha)
                pins[str(source)] = sha
        fit = phase_e.read(args.fit_dir / 'summary.json')
        if fit['status'] != 'FROZEN_STUDY_AFFINE_FIT' or fit['parent_integrity'] != 'UNCHANGED':
            raise ValueError('A successful frozen study receipt is required')
        phase_e.sealed(args.fit_dir / 'frozen_alignment.pt', fit['artifact_sha256'])
        for track in ('oracle', 'autonomous'):
            receipt = phase_e.read(args.pred_dir / track / 'summary.json')
            actual = (receipt['status'], receipt['split'], receipt['track'], receipt['artifact_sha256'],
                      receipt['parent_integrity'])
            expected = ('FROZEN_PREDICTIONS_SAVED', args.split, track, fit['artifact_sha256'], 'UNCHANGED')
            if actual != expected:
                raise ValueError(f'Unmatched execution receipt for {track}')
        torch.set_num_threads(2)
        brain = history.Cognitive(args.device)
        pins.update(brain.rt.paths)
        if args.device == 'cuda':
            torch.cuda.reset_peak_memory_stats()
        assessor.assess(brain.rt, args, folder, report, phase_e)
        report['parent_weights_unchanged'] = history.frozen_check(brain)
        if not report['parent_weights_unchanged']:
            raise RuntimeError('Historical weights changed')
    except Exception as exc:
        report.update(status='BLOCKED', error=str(exc), traceback=traceback.format_exc())
        print(report['traceback'], file=sys.stderr)
    finally:
        changed = [path for path, sha in pins.items()
                   if not Path(path).is_file() or phase_e.digest(Path(path)) != sha]
        history.write(folder / 'integrity.json', dict(before=pins, changed=changed))
        report['parent_integrity'] = 'FAIL' if changed else 'UNCHANGED'
        if changed:
            report['status'] = 'BLOCKED'
        report.update(elapsed_seconds=time.monotonic()-start, **history.resource_peak())
        if args.device == 'cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        history.write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name != 'report.zip':
                    archive.write(path, 'run/' + path.name)
            for directory in (HERE, PARENT):
                for path in sorted(directory.iterdir()):
                    if path.is_file() and path.suffix in ('.md', '.py', '.json'):
                        archive.write(path, f'source/{directory.name}/{path.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('assess',), default='assess')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--split', choices=('dev', 'exam'), required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--pred-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    return assess_run(args)


if __name__ == '__main__':
    sys.exit(main())
