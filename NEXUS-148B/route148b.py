"""NEXUS-148B route runner (child process; isolated stack per route)."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time
import tracemalloc
import traceback


ROOT = Path(__file__).resolve().parents[1]


def _load_questions(path):
    rows = []
    with Path(path).open(encoding='utf-8') as stream:
        for line in stream:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _runtime_memory():
    return dict(
        peak_ram_bytes=(tracemalloc.get_traced_memory()[1]
                        if tracemalloc.is_tracing() else None),
        peak_vram_bytes=None)


def route_nexus136r4(questions, device, fit_dir, out):
    sys.path.insert(1, str(ROOT / 'NEXUS-146'))
    spec = importlib.util.spec_from_file_location(
        '_nexus146_runner', ROOT / 'NEXUS-146' / 'run.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    from study091r4 import setup
    release, core, base, lexical, family, head = setup(device)
    model, info = runner._load_direct_frozen(core, Path(fit_dir))
    import torch
    answers = []
    for row in questions:
        started = time.monotonic()
        record = dict(id=row['id'], route='nexus136r4',
                      status='abstained', answer=None,
                      detail=None, latency_seconds=None,
                      peak_ram_bytes=None, peak_vram_bytes=None)
        try:
            objective, chosen, candidates = runner.select_objective(
                model, None, row['question'], 'frozen')
            if objective is None:
                record['status'] = 'parse_failure'
                record['detail'] = 'no objective parsed by frozen model'
            else:
                native = runner._native_evaluate(
                    core, dict(world=[]), objective)
                issue = native.get('issue')
                kind = issue.get('kind') if isinstance(issue, dict) else issue
                if native.get('executed') and native.get('answer') is not None:
                    record['status'] = 'verified_answer'
                    record['answer'] = native.get('answer')
                else:
                    record['status'] = 'abstained'
                    record['detail'] = f'native_not_executed:{kind}'
            if torch.cuda.is_available():
                record['peak_vram_bytes'] = int(torch.cuda.max_memory_allocated())
        except Exception as exc:
            record['status'] = 'route_error'
            record['detail'] = f'{type(exc).__name__}: {exc}'
        record['latency_seconds'] = round(time.monotonic() - started, 4)
        record['peak_ram_bytes'] = tracemalloc.get_traced_memory()[1]
        answers.append(record)
    return answers, dict(route='nexus136r4', checkpoint=info,
                         stack='NEXUS-136R4 direct-frozen + NEXUS-090R3 native')


def route_nexus090r4(questions, device, fit_dir, out):
    r4_dir = ROOT / 'NEXUS-090R4'
    sys.path.insert(0, str(r4_dir))
    spec = importlib.util.spec_from_file_location(
        'nexus090r4_owner_release', r4_dir / 'run.py')
    r4 = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = r4
    spec.loader.exec_module(r4)
    core, base, vocabulary, family, head = r4.setup(device)
    from dialogue090r4 import Dialogue
    import torch
    session_root = Path(out) / 'sessions'
    answers = []
    for index, row in enumerate(questions):
        started = time.monotonic()
        record = dict(id=row['id'], route='nexus090r4',
                      status='abstained', answer=None,
                      detail=None, latency_seconds=None,
                      peak_ram_bytes=None, peak_vram_bytes=None)
        try:
            folder = session_root / row['id']
            folder.mkdir(parents=True, exist_ok=False)
            dialogue = Dialogue(core, base, folder)
            event = dialogue.speak(row['question'])
            interp = event.get('interpretation') or {}
            native = interp.get('native') or {}
            if (event.get('type') == 'verified'
                    and interp.get('status') == 'EXECUTED'
                    and isinstance(native.get('answer'), int)):
                record['status'] = 'verified_answer'
                record['answer'] = native.get('answer')
            else:
                record['status'] = 'abstained'
                record['detail'] = (
                    f"type={event.get('type')};"
                    f"response={str(event.get('response'))[:160]}")
            if torch.cuda.is_available():
                record['peak_vram_bytes'] = int(torch.cuda.max_memory_allocated())
        except Exception as exc:
            record['status'] = 'route_error'
            record['detail'] = f'{type(exc).__name__}: {exc}'
        record['latency_seconds'] = round(time.monotonic() - started, 4)
        record['peak_ram_bytes'] = tracemalloc.get_traced_memory()[1]
        answers.append(record)
    return answers, dict(route='nexus090r4',
                         stack='NEXUS-090R4 open-vocabulary Dialogue')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--route', required=True,
                        choices=('nexus136r4', 'nexus090r4'))
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--fit-dir', type=Path, required=True)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    tracemalloc.start()
    questions = _load_questions(args.questions)
    try:
        fn = (route_nexus136r4 if args.route == 'nexus136r4'
              else route_nexus090r4)
        answers, meta = fn(questions, args.device, args.fit_dir, args.out)
        meta['status'] = 'completed'
    except Exception:
        answers = []
        meta = dict(route=args.route, status='route_error',
                    error=traceback.format_exc())
    with (args.out / 'answers.jsonl').open('w', encoding='utf-8') as stream:
        for row in answers:
            stream.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + '\n')
    with (args.out / 'route-meta.json').open('w', encoding='utf-8') as stream:
        json.dump(meta, stream, indent=2, ensure_ascii=True, sort_keys=True)
        stream.write('\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
