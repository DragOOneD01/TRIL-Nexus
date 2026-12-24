"""Initialize deterministic CUDA before loading the original Academy runner."""

import os

if os.environ.get('CUBLAS_WORKSPACE_CONFIG') not in (':4096:8', ':16:8'):
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'

import argparse
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / 'NEXUS-083R2-ACADEMY'
sys.path.insert(1, str(PARENT))
spec = importlib.util.spec_from_file_location('nexus083_academy_released_entry', PARENT / 'run.py')
academy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(academy)


def compare_saved(args, device, data, baseline):
    from academy_train import cache_references, run_arm

    args.run.mkdir(parents=True, exist_ok=False)
    academy.write(args.run / 'baseline_dev.json', baseline)
    source = PARENT / 'runs/pilot-v1/baseline_dev.json'
    academy.write(args.run / 'baseline_provenance.json', dict(
        source=str(source), sha256=academy.digest(source), prepared_corpus_sha256=data.hash,
        cublas_workspace_config=os.environ['CUBLAS_WORKSPACE_CONFIG']))
    cache = cache_references(args.run, data.rel[:384], device)
    results = {}
    for arm in ('control', 'experimental'):
        result = run_arm(args.run / arm, data, device, arm, args.updates, args.batch, args.eval_every,
                         cache, baseline)
        if result is None:
            print('Pilot paused. Use resume with this pilot directory and budget.', flush=True)
            return
        results[arm] = result
    academy.finish_comparison(args.run, baseline, results)


def main():
    if '--reuse-saved-baseline' not in sys.argv[1:]:
        return academy.main()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-saved-baseline', action='store_true', required=True)
    parser.add_argument('--mode', choices=('compare',), required=True)
    parser.add_argument('--device', choices=('cuda',), default='cuda')
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--updates', type=int, default=192)
    parser.add_argument('--batch', type=int, default=6)
    parser.add_argument('--eval-every', type=int, default=48)
    args = parser.parse_args()

    manifest = academy.read(HERE / 'parent_manifest.json')
    if any(getattr(args, key) != expected for key, expected in manifest['pilot'].items()):
        parser.error('Baseline reuse requires the original pilot device and budget')
    pins = academy.protect()
    for name, sha in manifest['artifacts'].items():
        pins[ROOT / name] = sha
    academy.check(pins)
    corpus = 'NEXUS-083R2-ACADEMY/local-corpus-v1/prepared.json'
    if academy.digest(args.corpus / 'prepared.json') != manifest['artifacts'][corpus]:
        raise ValueError('The selected corpus does not match the saved pilot baseline')
    baseline = academy.read(PARENT / 'runs/pilot-v1/baseline_dev.json')

    import torch
    from academy_train import Dataset
    if not torch.cuda.is_available():
        raise RuntimeError('Requested CUDA unavailable')
    torch.set_num_threads(2)
    academy.leakage_check(args.corpus)
    data = Dataset(args.corpus)
    try:
        compare_saved(args, torch.device(args.device), data, baseline)
    finally:
        academy.check(pins)


if __name__ == '__main__':
    sys.exit(main())
