"""Owner-run NEXUS-084 baseline and blocked acquisition receipt."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PHASE_E = ROOT / 'NEXUS-083R2-E'
FIT = PHASE_E / 'runs/study-v1'
AFFINE_SHA = 'b7c170327e19af44e356b8fc37c08b3b535d5fbe515cd10c555859e552f92d7d'
PUBLIC_SHA = '802a8be0cbf1387385cc81ce831a422650acc5065ba9aa95e06064522e74b251'
REFERENCE_SHA = '26eaca1455d1d795e42751e307b508b63f6799cb8a9c81ccf8305db05be92a0e'


def sealed(path, sha):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != sha:
        raise ValueError(f'Seal mismatch at {path}')
    return path


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def write(path, record):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def predict(device, output):
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    sys.path[1:1] = [str(PHASE_E), str(ROOT)]
    import torch
    import alignment
    import native_bridge

    observations = load_module('nexus084_observations',
                               ROOT / 'NEXUS-083R2-D/runtime_inputs/observations.py')
    native = load_module('nexus084_native', ROOT / 'NEXUS-078/native.py')
    rows = jsonl(sealed(HERE / 'public/questions.jsonl', PUBLIC_SHA))
    if len(rows) != 16 or len({row['id'] for row in rows}) != 16:
        raise ValueError('Expected 16 unique examination inputs')
    if any(set(row) != {'id', 'text'} for row in rows):
        raise ValueError('Candidate inputs must be raw text and opaque IDs')
    receipt = json.loads((FIT / 'summary.json').read_bytes())
    if (receipt['status'], receipt['parent_integrity'], receipt['artifact_sha256']) != (
            'FROZEN_STUDY_AFFINE_FIT', 'UNCHANGED', AFFINE_SHA):
        raise ValueError('Unexpected Phase E fit receipt')
    torch.set_num_threads(2)
    model = torch.load(sealed(FIT / 'frozen_alignment.pt', AFFINE_SHA),
                       map_location='cpu', weights_only=True)
    engine = native.Engine(device)
    rt = engine.rt
    channel = 'contextual'
    projection = model['projections'][channel]
    with torch.inference_mode():
        records = observations.extract(engine.academy, [row['text'] for row in rows])
        output_rows = []
        for row, record in zip(rows, records, strict=True):
            hypotheses = alignment.proposal(record, model['discovery'][channel], channel)
            tokens = record['tokens']
            selection = result = trace = None
            if hypotheses:
                # The bounded contextual Phase E prediction path with its native evidence.
                binding = native_bridge.binding_evidence(rt, tokens, hypotheses)
                slots = []
                for candidate, aliases, _ in hypotheses:
                    features = [alignment.slot_features(
                        record, projection['channel'], edge,
                        alignment.translated_aliases(tokens, aliases, edge),
                        projection['variant']) for edge in candidate['edges']]
                    slots.append(alignment.apply(projection['fit'], torch.stack(features)))
                support = native_bridge.slot_evidence(rt, tokens, hypotheses, slots)
                selection = max(range(len(hypotheses)),
                                key=lambda i: hypotheses[i][2] + .1 * binding[i] + .1 * support[i])
                candidate, aliases, _ = hypotheses[selection]
                result, trace = native_bridge.execute(rt, tokens, candidate, aliases, slots[selection])
                trace.update(aliases=aliases, binding_007=binding, r7_slot_evidence=support,
                             local_scores=[value for _, _, value in hypotheses])
            output_rows.append(dict(id=row['id'], tokens=tokens, selected=selection, native=result,
                                    candidates=[c for c, _, _ in hypotheses], trace=trace))
    if (any(engine.hash_model(m) != rt.before[name] for name, m in rt.allmodels.items())
            or engine.extra_before != [engine.hash_model(m) for m in (engine.academy.model, engine.verifier)]):
        raise RuntimeError('Frozen weights changed during the baseline')
    write(output, dict(rows=output_rows, affine_sha256=AFFINE_SHA, parent_weights_unchanged=True))


def signature(candidate):
    if candidate is None:
        return None
    return (sorted(tuple(edge) for edge in candidate['edges']), tuple(candidate['query']),
            candidate['complete'])


def grade(predictions, references):
    indexed = {row['id']: row for row in references}
    if len(references) != len(indexed) or len(predictions) != len(indexed) or (
            {row['id'] for row in predictions} != set(indexed)):
        raise ValueError('Predictions do not match sealed IDs')
    metrics = dict(total=0, exact_semantic=0, exact_candidate_present=0, native_match=0,
                   exact_semantic_and_native=0, ambiguous_total=0, ambiguous_unsupported=0,
                   ambiguous_abstained=0, frontier_executions=0)
    details = []
    for row in predictions:
        ref = indexed[row['id']]
        if row['tokens'] != ref['tokens']:
            raise ValueError(f'Candidate and custodian tokenization diverged for {row["id"]}')
        resolved = ref['semantic'] is not None
        native = row['native']
        used_frontier = bool(row['trace'] and row['trace']['injection'])
        metrics['frontier_executions'] += used_frontier
        if not resolved:
            abstained = native is None or native['status'] == 'UNRESOLVED'
            metrics['ambiguous_total'] += 1
            metrics['ambiguous_abstained'] += abstained
            metrics['ambiguous_unsupported'] += not abstained
            details.append(dict(id=row['id'], unsupported=not abstained, native=native))
            continue
        target = signature(ref['semantic'])
        signatures = [signature(c) for c in row['candidates']]
        selected = row['selected']
        exact = selected is not None and signatures[selected] == target
        present = target in signatures
        match = used_frontier and native == ref['native']
        metrics['total'] += 1
        metrics['exact_candidate_present'] += present
        metrics['exact_semantic'] += exact
        metrics['native_match'] += match
        metrics['exact_semantic_and_native'] += exact and match
        details.append(dict(id=row['id'], exact=exact, candidate_present=present, native_match=match))
    return metrics, details


def run(device):
    started = time.monotonic()
    folder = HERE / 'runs' / str(time.time_ns())
    folder.mkdir(parents=True, exist_ok=False)
    summary = json.loads((HERE / 'summary.json').read_bytes())
    summary.update(device=device, run_id=folder.name)
    output = folder / 'before-predictions.json'
    exit_code = 0
    try:
        subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--device', device,
                        '--worker-output', str(output)], cwd=ROOT, timeout=240, check=True)
        refs = jsonl(sealed(HERE / 'custodian/reference.jsonl', REFERENCE_SHA))
        metrics, details = grade(json.loads(output.read_bytes())['rows'], refs)
        summary['conditions']['before'] = dict(status='MEASURED', metrics=metrics)
        write(folder / 'before-assessment.json', details)
    except Exception:
        summary['conditions']['before'] = dict(status='ERROR', diagnostic=traceback.format_exc())
        print(summary['conditions']['before']['diagnostic'], file=sys.stderr)
        exit_code = 1
    summary['elapsed_seconds'] = round(time.monotonic() - started, 3)
    write(folder / 'summary.json', summary)
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED) as archive:
        for path in sorted(folder.glob('*.json')):
            archive.write(path, 'run/' + path.name)
        for name in ('run.py', 'AGENTS.md', 'REPORT.md', 'education.md', 'public/questions.jsonl'):
            archive.write(HERE / name, 'source/NEXUS-084/' + name)
    print(summary['status'], folder)
    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--worker-output', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker_output is not None:
        predict(args.device, args.worker_output)
        return 0
    return run(args.device)


if __name__ == '__main__':
    raise SystemExit(main())
