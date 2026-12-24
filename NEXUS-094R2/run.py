"""NEXUS-094R2 formal self-probe entry point. Diagnostic only; no training."""

import argparse
import json
import os
from pathlib import Path
import sys
import time
import traceback


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-094R2', 'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1',
    'NEXUS-092', 'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1',
    'NEXUS-081', 'NEXUS-090R1', 'NEXUS-090R2', 'NEXUS-090R3', 'NEXUS-087',
    'NEXUS-086R2', 'NEXUS-085', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
from cognition093 import PARENT as PARENT_OF_093, PARENT_SHA as PARENT_OF_093_SHA
from cognition094 import PARENT, PARENT_SHA, inventory
from corpus091r3 import load, sha, write


OWNER = ROOT / 'NEXUS-093/runs/owner-run-v1'
SOURCE_093 = {
    'AGENTS.md': 'b75795afacfd9728e1fec32097b4379276fa7e0a747db9f16106da88d5934326',
    'cognition093.py': '311e41f70aab175dbc9f46e8ea1b920d30de4e2ba833e8cb35173ca458043b76',
    'exam093.py': 'a7b9f2bd0f333786f75e14a3a2091654c963f67e7f31954e7412461a84f7dd5f',
    'HANDOFF.md': '074ccecd5960a64e2d4433b0c360b8c404833e1a42e7fd9a5cb21ac6614a5518',
    'language093.py': '92dfaebded0b68244d610cc710382b79c4733c33e39caa84f2c5627a2b19bf59',
    'lessons093.py': 'b30ed3ec490bea5b62643c7941ff854e3b67b7af742de3f73c2737dfc95c3d49',
    'README.md': '1f37435ee4a60a1b12bcbcd7e4abd2659cdde3a75648228e8bcb2adfc228608d',
    'run.py': '9dfd5ce15966d49f30547219b81d1665c476a4bf8ae4e0b8a901f4df102341b9',
    'train093.py': 'ec5374b5307b7c0b304b27a40491a6609b71e43f43b666ac9a9f68392d897c57',
}
SOURCE_094 = {
    'AGENTS.md': '3787b450588d87c8f177db5ca5fc823aebf3c4bf26f7a4beb220ed42e1f88076',
    'AUDIT.md': '84cdae7df13a752d0005edf1582da84c19efb843a87bebba5271246a9880feeb',
    'cognition094.py': '9d6f1204131d61a47d8fdaa67cc633415e1cac50a3e8e8afc349c73e7fa13d6a',
    'exam094.py': '11e09ff0b5cd5f96fe4ee790ddee56a3c4a72a02478089b3be99cad1f566d194',
    'IMPLEMENTATION_REPORT.md': '0309db604e6653d6c4d18c68c2ab1e6a2cbc5659f4b2cfd28a70927475e0a105',
    'language094.py': '2adcf905b665e28ec88160329677d9b5d3c3caf6c4854ee95bd086d336361099',
    'lessons094.py': '2e9751d35ba81acfe27401e703e3a4dec2f2d4f78560aa1437fb1588078fecd1',
    'PROTOCOL.md': '8adfd86282fee5b10e0152e25cb858d74850792bb93fb1bb02df228a82ddf807',
    'README.md': 'a561c4083f7b9430be52c221b2c176455419bfff8e36602d4aa6b82fb1144122',
    'run.py': '460db9e0c812be258c613b2401ef18d3d16d81efab087847192ff1b4bf361331',
    'STUDY.md': 'a0599aceb2d3e8d07c652fe9077fd52774719b3603ca2c2358a56ea4e457410f',
    'train094.py': '93b03f5c546e3cac3c54d6f2605d5144461b20d5ed03c6e88f6915bcc0321a78',
}
SOURCE_094R1 = {
    'AGENTS.md': 'f4b4f9eb8830582229884fe24eca151bcb967e44c85a1cd276fb11a2a1d2d968',
    'DIAGNOSIS.md': '215c1aee7f1aa7d49f37ef4877a3428aa35f85d813bf007f4302f138e7b6028f',
    'exam094r1.py': 'd8d9210e758a88e6d0b4cc6ba4db76ba52a8bfa2e582a0c82536d8fb911884db',
    'IMPLEMENTATION_REPORT.md': '4b9b3b174476a4b97c386e086eb30dd05050221163055e82b7eac05df9abd86f',
    'language094r1.py': '6d37271d662afbf14fe47a20c77eb5ca1e6dde6182e3a972010c9d1fc697931d',
    'lessons094r1.py': '5d10b91334422a3689d5cf84dc3a4df1a12ef652fb2c6436bbbffa07322637c8',
    'README.md': 'c4344071b33b53dabe41d10da46c07b611d1757d30017039d39dc7f82ed81ba2',
    'run.py': '9229101d1071222005484c081229fdc7d21cbed460fa32e3460c8dc15ef33812',
    'train094r1.py': '27f6c5cc61c43cb8317e396e0282b9b231f9bc01366818834fb40dae2e726d10',
}
CRITICAL_PROTECTED = {
    'AGENTS.md': '136751b3f7c81bca482a3fca25aeae692d08b628e5bd29d195bc71ab020af081',
    'NEXUS-087/dialogue087.py': '313773bdecd4ba87902b623135c578f8f9469df3d43d70e2b82358f9493d7edc',
    'nexus010.py': '99b4b64c12d5778afffd3ec4509a4e67e8e6984ae7e8aefa7fb1476f6488edb5',
    'NEXUS-090R1/access090r1.py': '930427d5834c5f8a3ed3a7fadfb6a1f7059f6402b6bfa0da07c42211f8d2f532',
}


def protected():
    manifest = load(OWNER / 'manifest.json')
    if (manifest.get('parent') != str(PARENT_OF_093.relative_to(ROOT))
            or manifest.get('parent_sha256') != PARENT_OF_093_SHA):
        raise ValueError('NEXUS-093 manifest parent checkpoint differs')
    if manifest.get('source') != SOURCE_093:
        raise ValueError('NEXUS-093 source manifest differs from the pinned source')
    manifest_protected = {name.replace('\\', '/'): digest
                          for name, digest in manifest.get('protected', {}).items()}
    for name, digest in CRITICAL_PROTECTED.items():
        if manifest_protected.get(name) != digest:
            raise ValueError(f'NEXUS-093 manifest changed a critical protected pin: {name}')
    pins = {ROOT / name.replace('\\', '/'): digest
            for name, digest in manifest['protected'].items()}
    pins.update({ROOT / 'NEXUS-093' / name: digest
                 for name, digest in manifest['source'].items()})
    pins.update({ROOT / 'NEXUS-094' / name: digest
                 for name, digest in SOURCE_094.items()})
    pins.update({ROOT / 'NEXUS-094R1' / name: digest
                 for name, digest in SOURCE_094R1.items()})
    pins[PARENT] = PARENT_SHA
    for path in (PARENT.with_suffix('.sha256'), OWNER / 'training.json',
                 OWNER / 'summary.json', OWNER / 'cold-exam/summary.json',
                 OWNER / 'cold-exam/REPORT.md', OWNER / 'manifest.json'):
        pins.setdefault(path, sha(path))
    verify(pins)
    run = load(OWNER / 'training.json')
    selection = run.get('selection') or {}
    if selection.get('step') != 2048 or selection.get('sha256') != PARENT_SHA:
        raise ValueError('NEXUS-093 selected checkpoint is not the expected step 2048')
    if run.get('status') != 'TRAINED_DIAGNOSTIC' or run.get('teacher_calls') != 0:
        raise ValueError('NEXUS-093 training receipt is not a bounded diagnostic run')
    return pins


def verify(pins):
    for path, digest in pins.items():
        if sha(path) != digest:
            raise ValueError(f'Protected input differs: {path}')


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('self-probe',), default='self-probe')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-094R2/runs')
    args.out = path
    if args.fit_dir is not None:
        args.fit_dir = args.fit_dir.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, True)
    result = dict(version='NEXUS-094R2', status='FAIL', promotion='NONE', teacher_calls=0,
                  command=[sys.executable, *sys.argv])
    start = time.monotonic()
    results = []
    try:
        pins = protected()
        write(args.out / 'manifest.json',
              dict(parent=str(PARENT.relative_to(ROOT)), parent_sha256=PARENT_SHA,
                   protected={str(p.relative_to(ROOT)): digest for p, digest in pins.items()},
                   source={p.name: sha(p) for p in HERE.iterdir() if p.suffix in ('.py', '.md')}))
        write(args.out / 'competencies.json', inventory())
        from study091r4 import setup
        from selfprobe094r2 import load_model, run_probe, summarize
        _, core, base, _, _, _ = setup(args.device)
        model, model_info = load_model(core, args.fit_dir)
        emit('MODEL', **model_info)
        results = run_probe(core, base, model, args.out, model_info, emit)
        summary = summarize(results, model_info)
        result.update(summary)
        verify(pins)
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    if result.get('status') == 'SELF_PROBE_COMPLETE':
        try:
            from selfprobe094r2 import write_report
            write_report(args.out, result, results)
        except Exception:
            with (args.out / 'REPORT.md').open('x', encoding='utf-8') as stream:
                stream.write('# NEXUS-094R2 — report generation failed\n\nSee summary.json.\n')
    else:
        with (args.out / 'REPORT.md').open('x', encoding='utf-8') as stream:
            stream.write('# NEXUS-094R2 — FAIL\n\nSee summary.json for the blocking error.\n')
    emit('DONE', status=result['status'], folder=str(args.out))
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
