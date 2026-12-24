"""NEXUS-106 owner entry point: verifiable utterance-level policy optimization."""

import argparse
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[1:1] = [str(ROOT / name) for name in (
    'NEXUS-106', 'NEXUS-105R1', 'NEXUS-105', 'NEXUS-104', 'NEXUS-103',
    'NEXUS-102R2', 'NEXUS-102R1', 'NEXUS-102', 'NEXUS-101', 'NEXUS-100R1',
    'NEXUS-100', 'NEXUS-099', 'NEXUS-098', 'NEXUS-097R1', 'NEXUS-097',
    'NEXUS-096R1', 'NEXUS-096', 'NEXUS-095R1', 'NEXUS-095', 'NEXUS-094R2',
    'NEXUS-094R1', 'NEXUS-094', 'NEXUS-093', 'NEXUS-092R1', 'NEXUS-092',
    'NEXUS-091R4', 'NEXUS-091R3', 'NEXUS-091R2', 'NEXUS-081R1', 'NEXUS-081',
    'NEXUS-090R1', 'NEXUS-090R2', 'NEXUS-090R3', 'NEXUS-087', 'NEXUS-086R2',
    'NEXUS-085', 'NEXUS-080-C-R3', '')]
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
from cognition093 import PARENT as PARENT_OF_093, PARENT_SHA as PARENT_OF_093_SHA
from cognition094 import PARENT, PARENT_SHA, inventory
from corpus091r3 import load, sha, write
from worker106 import BASE_100R1_SHA, PRIOR_105_SHA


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
SOURCE_094R2 = {
    'AGENTS.md': '21b29dd454fe001abcf89a7768c80e49970f4764f71c790a754c310dfec687ec',
    'IMPLEMENTATION_REPORT.md': '137234eb490295cf88a2867504ac03f2935b4a4b2294c7ab53bc2392ae29e232',
    'README.md': '75125ed7a68f4dca2ba244bb98a76971d6f1b50eed1f619fd4ee01c2be7fe252',
    'run.py': '17351d9d880c3c840771d693cdc71e98b697941859c049dafd319f20d2374a88',
    'selfprobe094r2.py': '43c1fff5cf053ce43b7852710c25e9ce44ba14bc4aedd348279fe2a4e006f50b',
    'SELF_PROBE.md': 'cec8f216ed62c6ec2d43c00e130a5e5fcdae1ad55983dd9a69efee35eb79b395',
}
SOURCE_095 = {
    'AGENTS.md': '8995b74f53232e8e7ba037d16b528ef1ad0287d9ffa19f2ff85df7938d1456ad',
    'DESIGN.md': '70997de9b30764a503301c8204902c8e1b77b1e667b743dc8ae6517b80d9ae99',
    'exam095.py': '6f52cf9784ca022ccb0c0731e48c86c79260e65493792c7767eaf39a0a7d7435',
    'IMPLEMENTATION_REPORT.md': 'ed1bc74d333582105566c196b78f90b643af5186174722ff9b0451d09fc1c411',
    'models095.py': 'bda6db710ef0b3d1aa1131bfb16ea32f12cb23966bf6caece4bbe762863b8138',
    'README.md': '428be5e3a5978ca51ad7b421167fcc3833881c46724ecec71ac9d5f395bf6429',
    'run.py': 'a9286643e9dc65d051389610676d14545ab0aa7012c4a5955b5690af9da01d9b',
    'train095.py': '03471361d04509fcdd74293accd75273dc6696dc40f2ce1b5fcad326bfe53e79',
}
SOURCE_095R1 = {
    'AGENTS.md': 'c5d4b7a7667079bb7607b2044f966f339fb031760370a9a1da0a3aef62ec179c',
    'exam095r1.py': '53026ceb225a7a8341f1c0a7599078a69676a3812b5052465deef698e0fc0461',
    'IMPLEMENTATION_REPORT.md': 'd89630503e92f4f3556247099b0d0a79f18f5d99c82fe607e73d499cb7cf3518',
    'README.md': '69964edcb2b489a9b15656c97317308c52059df21b0a548f6be1b8311ead4fce',
    'run.py': '10146894efecee409c2022f547b9eb7c4914020ab2b2fb1ec811905a41526ae5',
    'train095r1.py': '984dc6e7c5287ffcfcd4b9cf22ac29f0b924513a022d8ccc486ec6f1640ed200',
}
SOURCE_096 = {
    'AGENTS.md': 'd61799d3bdf6be8f32abc7b11b49e6297659db9f2c84659745a6e2a192bb5be2',
    'DESIGN.md': 'f11bb35d6c329216d9a4e45a740bc14f0193ac157b0a4558025a1232033fe82c',
    'exam096.py': '27dc729575a509319bbb45fd4c6e6ad6a3fb63586ac7d9e63cc55b5564fd1c9a',
    'IMPLEMENTATION_REPORT.md': '923b8015672694076c192053d6facbbd8f86ea1965b66a84b9f3be7938de3660',
    'README.md': '67e671c07a9f65723b4f9edf7519c2cb031dfda1a42d5ed7958b4050e9b33965',
    'rerank096.py': '2fb0b7b333b0359bd9c359b72364ef531d0c464e1819129216d16eed0ef259b5',
    'run.py': 'a4b3cda3ff64688ba594b024f8f5fd3055b89819b5b3e2c65246b9cab53ae65d',
    'train096.py': 'a7a44c2b2740a7dc00c38bced7ee15a7dfb334d793fe4638c5a36b5955c1152f',
}
SOURCE_096R1 = {
    'AGENTS.md': '07deecdcd412ad92d023ccb84f8986dad681048eabd8d2fdb26e57c65a49c83b',
    'exam096r1.py': 'e81767b5ac07b1981d47da334c6e6fe8d2d0d0ff7a66dcff7f05b0a5f42ea617',
    'IMPLEMENTATION_REPORT.md': '14ae27a932b001d6d215cb34ecf60f7184d19e2afb7dce137233f785123f88f6',
    'README.md': '55896484df14aad6a243b6351ec7bc7f07d282dcd541f8e5069c819d5c39985b',
    'rerank096r1.py': 'e752351916a93308da3c184f15f165e9eae3b9def20c13eeed03acc16005207b',
    'run.py': 'e274f76c29d58963da87bab3aa7786b78c704607872ac05d810736f80eab992b',
    'train096r1.py': 'b518f387a096514eff9b2801f699a73ceaefc3ed533b85588b3c7dd3513a1e33',
}
SOURCE_097 = {
    'AGENTS.md': '0dbba19d467047eb72c8f300620a6e50bd30897cb1af42044bf69d4e22b88341',
    'corpus097.py': '2378103553008ece7b9fd16c550bc4e029e534d0c4311c983299b39cd50fdabc',
    'DESIGN.md': '58ef922cff6f614838e36299853748536e1173edd65d34ffb1dc653069d1f5db',
    'exam097.py': '10184cdeab38d3d9a9b6a8a3ea2d339c6872662c20c829f58fcee101ee56fbfa',
    'IMPLEMENTATION_REPORT.md': 'c96f32ef5cfc0474f25756fe28e3903ae2d5ff9b1eedbe4411a3a30b6ec424ec',
    'lessons097.py': '3530e1850825fff4bbac505157242e473f86dc7db0300f5382c1973bfc4a0e5c',
    'README.md': '3533defff429e2dc1317d7479a92ff77d48d037d8a3c4bb0ef2b10e25632e46b',
    'run.py': '9b08f248a0d29d94cafae0e8acfbd440de7de09685cc04b181607a56c99b191a',
    'train097.py': 'c45a7657ea6d7f7aa50ac277c8e033ecc04c5c286690ab4696a247f7e8e47777',
}
SOURCE_097R1 = {
    'AGENTS.md': '1b87e85bf5e1bbf6b5b1cdc2a62d42b1df6129339c8b46051a54d7f036bf6661',
    'corpus097r1.py': 'ad29c78edd756e24394490570e6c62d6e3c44b319e31349b279a5c1e8597a909',
    'DESIGN.md': '026b12b290e08fea930e945edeb3709a93fa78b10263fc1bdac04104324d454a',
    'exam097r1.py': '38e710e0cf4eae15db25d5f471110a95ebfc6a172b485b5e081236a59973e698',
    'IMPLEMENTATION_REPORT.md': 'a2692c7572ea36140931c876a54a6be5555c4585a41d3d38a6f2236a81786dde',
    'lessons097r1.py': '955f9ece8b2cf805123d1bf50e210e9dd3bad8f70cdf43c60529cf64dd4760ab',
    'README.md': '02a8bccb9949d37aa0d14329de8317eeb029aeba0926636afa095d2cca467ae4',
    'run.py': '02a03a10690cb003c638243bb9f1d412d492c8638424b104966d3b42bb2c5f58',
    'train097r1.py': '1d9dc77bb649c6c20f7c155ff375223ae8e3cf9148fd7b957b3bd0f01b9e1fd5',
}
SOURCE_100 = {
    'AGENTS.md': '9928837b7312b3e9d5dcc8ba92743aacabb3bf7804b52d66a347bd255ed814f7',
    'corpus100.py': '937a2116eff043199770aad8a17183a5dec2f291f42f76efc47fcec5f6403d6e',
    'DESIGN.md': '657a5c8f8b72195049fd67456eecc5be458292fc4c91e94740dbd86d3f12724c',
    'exam100.py': '0f2104bf3dd4f7a0101da9987fd375b5c83ea68a97d07ff17c0cc9b523eb4511',
    'IMPLEMENTATION_REPORT.md': '047a59fb10321d89b894721f4acadc1f999cb7d1489ac39e7a4c979803e96f91',
    'lessons100.py': '9ef8c50d52538b753bbea9bf31cda548bcc31e8e800eb28a96cd4188a75d606f',
    'models100.py': 'e58c5dbfc85cfc6a216ca1f1f559ae3c1896b260f1717986e8b627ec29474928',
    'README.md': 'ba1bc9ad9b7633a3a0ac27b4b59719a3661fbd3c2d5df0987688927b9d5679fd',
    'run.py': 'ffd63f77306e241f4c0e315bcad37f169b6c2a1a773f9448637b627ec7737415',
    'train100.py': '38c9e08ad4b8dbf9f8914f0eaf0560e1a9fa0eac898bb6c3c00b26f5510f01f9',
}
SOURCE_100R1 = {
    'AGENTS.md': 'ad5e4a71bbf67846708537e42e675fba12263640e50590ef1e041ef54054aee0',
    'DESIGN.md': '6e54abc8257ecee6098529fb9026836e30bf337d844285936c4f91a17ed8a830',
    'exam100r1.py': '8e723d5aa8cba5f90c6b0886473952c002f11ec5a86aacebb8bda556ad30e4fb',
    'IMPLEMENTATION_REPORT.md': '644e15d0632f06d7c75a9dbbeff2fd87ae87394eb671177b2f7ceb9d54fb4331',
    'lessons100r1.py': '2ae26c8cb3c268241f853ea1e3c7211ac4d78c4bba80b3e31d9a0fe6320a2c02',
    'README.md': '60e0580151b347bb2c8380c1a62458f388d762288febd369d82bb78f02f5b7d7',
    'run.py': '66c877dd1c146f22562af3e60f942557c099dfa23e188454012381db15c91833',
    'train100r1.py': '725e69198fcbdad0f0cff2c564531024b48953134778be99fa82b9a375dffd83',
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
    for prefix, source in (('NEXUS-094', SOURCE_094), ('NEXUS-094R1', SOURCE_094R1),
                           ('NEXUS-094R2', SOURCE_094R2), ('NEXUS-095', SOURCE_095),
                           ('NEXUS-095R1', SOURCE_095R1), ('NEXUS-096', SOURCE_096),
                           ('NEXUS-096R1', SOURCE_096R1), ('NEXUS-097', SOURCE_097),
                           ('NEXUS-097R1', SOURCE_097R1), ('NEXUS-100', SOURCE_100),
                           ('NEXUS-100R1', SOURCE_100R1)):
        pins.update({ROOT / prefix / name: digest for name, digest in source.items()})
    pins[PARENT] = PARENT_SHA
    pins[ROOT / 'NEXUS-100R1/runs/factorial-topk-v1/step-4096.pt'] = BASE_100R1_SHA
    pins[ROOT / 'NEXUS-105/runs/plan-memory-v1/step-0128.pt'] = PRIOR_105_SHA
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


def archive(folder, references):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as zip:
        for prefix, source in [('run', folder), *references]:
            for path in sorted(source.rglob('*')):
                if path.is_file() and path.suffix != '.zip':
                    zip.write(path, prefix + '/' + path.relative_to(source).as_posix(),
                              compress_type=ZIP_STORED if path.suffix == '.pt' else ZIP_DEFLATED)
        for path in HERE.iterdir():
            if path.suffix in ('.py', '.md'):
                zip.write(path, 'source/NEXUS-106/' + path.name)


def log(folder, display):
    def emit(stage, **fields):
        line = json.dumps(dict(stage=stage, **fields), ensure_ascii=True, allow_nan=False)
        with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        if display:
            print(line, flush=True)
    return emit


def report(folder, data):
    lines = [f"# NEXUS-106 — {data['status']}", '',
             'Production promotion — none.',
             'Base parser — frozen NEXUS-100R1 factorized top-k parser (read-only).',
             'VHRL-adapted policy — utterance-level stochastic worker + verifiable HRL/Frontier reward (no transformer growth).']
    if 'routes' in data:
        lines += ['', '| Integrated family | Raw greedy | Committed | Grounded | Total | False positives | Abstentions |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for kind, counts in data['families'].items():
            lines.append(
                f"| {kind} | {counts.get('raw_semantic', 0)} | {counts.get('committed_semantic', 0)} "
                f"| {counts.get('grounded', 0)} | {counts.get('total', 0)} "
                f"| {counts.get('semantic_false_positives', 0)} | {counts.get('abstentions', 0)} |")
        lines += ['', f"Integrated general grounded rate — {data.get('general_grounded_rate', 0):.1%}.",
                  f"Gates — {data.get('gates')}.",
                  f"Calibration — {data.get('calibration')}.",
                  'Human independent examination — unavailable.']
    if data.get('error'):
        lines += ['', 'See summary.json for the blocking error.']
    with (folder / 'REPORT.md').open('x', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def checkpoint(core, fit):
    from train106 import restore
    result = load(fit / 'training.json')
    picked = result['selection']
    if result['status'] != 'TRAINED_DIAGNOSTIC':
        raise ValueError('A development-selected checkpoint is required')
    model, _ = restore(Path(picked['path']), core, picked['sha256'])
    return model.eval()


def interactive(core, base, args, emit):
    from cognition094 import Contact094
    model = checkpoint(core, args.fit_dir)
    dialog = Contact094(core, base, args.session or args.out / 'dialogue', inventory(),
                        model, args.route)
    while True:
        try:
            text = input('You > ').strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.casefold() in ('/quit', 'quit', 'exit'):
            break
        if text:
            event = dialog.speak(text)
            emit('TURN', **event)
            print('TRIL > ' + event['response'], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('all', 'exam', 'interactive', 'reopen'), default='all')
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--updates', type=int, choices=(128, 256, 512, 1024, 2048, 4096), default=2048)
    parser.add_argument('--seed', type=int, default=106031)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--base-fit', type=Path)
    parser.add_argument('--prior-fit', type=Path)
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--session', type=Path)
    parser.add_argument('--query', help=argparse.SUPPRESS)
    parser.add_argument('--route', choices=('native', 'integrated'), default='integrated')
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    path = args.out.resolve()
    if HERE / 'runs' not in path.parents:
        parser.error('--out must be a child of NEXUS-106/runs')
    args.out = path
    for key in ('prepared', 'fit_dir', 'base_fit', 'prior_fit', 'resume', 'session'):
        item = getattr(args, key)
        if item is not None:
            setattr(args, key, item.resolve())
    if args.mode == 'all' and args.base_fit is None:
        parser.error('--base-fit is required for all')
    if args.mode in ('exam', 'interactive', 'reopen') and args.fit_dir is None:
        parser.error('This mode requires --fit-dir')
    if args.mode == 'exam' and args.prepared is None:
        parser.error('This mode requires --prepared')
    from study091r4 import setup

    if args.mode == 'reopen':
        if args.session is None or not args.query:
            parser.error('Reopening requires a session and a query')
        from cognition094 import Contact094
        _, core, base, _, _, _ = setup(args.device)
        dialogue = Contact094(core, base, args.session, inventory(),
                              checkpoint(core, args.fit_dir), 'integrated')
        write(args.out, dict(pid=os.getpid(), event=dialogue.speak(args.query)))
        return 0
    args.out.mkdir(parents=True, exist_ok=False)
    emit = log(args.out, args.mode != 'interactive' or args.debug)
    result = dict(version='NEXUS-106', status='FAIL', promotion='NONE',
                  teacher_calls=0, command=[sys.executable, *sys.argv])
    start = time.monotonic()
    refs = []
    try:
        pins = protected()
        write(args.out / 'manifest.json',
              dict(parent=str(PARENT.relative_to(ROOT)), parent_sha256=PARENT_SHA,
                   protected={str(p.relative_to(ROOT)): digest for p, digest in pins.items()},
                   source={p.name: sha(p) for p in HERE.iterdir() if p.suffix in ('.py', '.md')}))
        release, core, base, lexical, family, head = setup(args.device)
        if args.mode == 'interactive':
            interactive(core, base, args, emit)
            verify(pins)
            return 0
        write(args.out / 'competencies.json', inventory())
        prepared = args.prepared or args.out / 'prepared'
        if args.prepared:
            refs.append(('prepared', prepared))
        if args.mode == 'all' and not args.prepared:
            from lessons106 import prepare
            prepare(prepared)
        if args.mode == 'all':
            from train106 import fit
            result.update(fit(core, args.out, prepared, args, emit))
            write(args.out / 'training.json', result)
        if args.mode == 'exam':
            from exam106 import examine
            result.update(examine(release, core, base, lexical, family, head, args.out,
                                  args.fit_dir, prepared, emit))
            refs.append(('fit', args.fit_dir))
        if args.mode == 'all':
            del release, core, base, lexical, family, head
            gc.collect()
            import torch
            if args.device == 'cuda':
                torch.cuda.empty_cache()
            cold = args.out / 'cold-exam'
            command = [sys.executable, '-u', '-B', str(HERE / 'run.py'), '--mode', 'exam',
                       '--device', args.device, '--fit-dir', str(args.out),
                       '--prepared', str(prepared), '--out', str(cold), '--child']
            proc = subprocess.run(command, cwd=ROOT, check=False)
            if (cold / 'summary.json').is_file():
                result.update({k: v for k, v in load(cold / 'summary.json').items()
                               if k != 'command'})
            result['cold_command'] = command
            if proc.returncode:
                raise RuntimeError(f'Cold examination failed. See {cold}')
        verify(pins)
    except Exception:
        result.update(status='FAIL', error=traceback.format_exc())
        emit('ERROR', detail=result['error'])
    result['seconds'] = time.monotonic() - start
    write(args.out / 'summary.json', result)
    report(args.out, result)
    emit('DONE', status=result['status'], folder=str(args.out))
    if not args.child:
        archive(args.out, refs)
    return int('error' in result)


if __name__ == '__main__':
    raise SystemExit(main())
