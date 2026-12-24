"""Fit, execute, and score bounded Phase E alignment diagnostics."""

import argparse
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

import torch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
D = ROOT / 'NEXUS-083R2-D'
sys.path.insert(1, str(ROOT))
sys.path.insert(1, str(D / 'runtime_inputs'))
sys.path.insert(1, str(ROOT / 'NEXUS-083R2'))
from observations import extract
from alignment import (CHANNELS, alias_map, apply, oracle_positions, proposal, slot_features,
                       teach, translated_aliases)
from native_bridge import binding_evidence, execute, native_bank, slot_evidence

spec = importlib.util.spec_from_file_location('nexus083_history', ROOT / 'NEXUS-083/run.py')
history = importlib.util.module_from_spec(spec)
sys.path.insert(1, str(ROOT / 'NEXUS-083'))
spec.loader.exec_module(history)

VERSION = 'NEXUS-083R2-E'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as file:
        for data in iter(lambda: file.read(2**20), b''):
            h.update(data)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def sealed(file, sha):
    if digest(file) != sha:
        raise ValueError(f'Seal mismatch: {file}')
    return file


def public_inputs(split):
    manifest = read(D / 'runtime_inputs/manifest.json')
    name = f'{split}.jsonl'
    source = sealed(D / 'runtime_inputs' / name, manifest['sha256'][name])
    rows = jsonl(source)
    if len(rows) != manifest['cases'][split] or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Public case count or identity mismatch')
    if any(set(row) != {'id', 'text'} for row in rows):
        raise ValueError('Raw runtime inputs must contain only an ID and text')
    return rows


def private_rows(split, kind):
    manifest = read(D / 'dataset_manifest.json')
    key = f'evaluator_private/{split}_{kind}.jsonl'
    return jsonl(sealed(D / key, manifest['sha256'][key]))


@torch.no_grad()
def observe(brain, public):
    all_records = {}
    for offset in range(0, len(public), 16):
        grouped = public[offset:offset+16]
        records = extract(brain.engine.academy, [row['text'] for row in grouped])
        for row, record in zip(grouped, records):
            all_records[row['id']] = record
    if len(all_records) != len(public):
        raise RuntimeError('Academy observation count mismatch')
    return all_records


def fit(brain, folder, report):
    refs = private_rows('study', 'reference')
    observed = observe(brain, public_inputs('study'))
    pairs = set()
    for row in refs:
        tokens = observed[row['id']]['tokens']
        if tokens != row['tokens']:
            raise RuntimeError('Study occurrences do not match Academy tokenization')
        addresses = alias_map(tokens, row['spans'].values())
        edges, _ = oracle_positions(row['spans'])
        pairs.update(translated_aliases(tokens, addresses, edge) for edge in edges)
    model = teach(observed, refs, native_bank(brain.rt, pairs))
    for bank in model.values():
        for record in bank.values():
            slots = [record['fit']] if 'fit' in record else list(record.values())
            if not all(torch.isfinite(value).all().item() for slot in slots for value in slot.values()):
                raise FloatingPointError('Nonfinite affine fit')
    artifact = folder / 'frozen_alignment.pt'
    history.tensor_file(artifact, model)
    coefficients = sum(tensor.numel() for group in model.values() for record in group.values()
                       for fit in ([record['fit']] if 'fit' in record else list(record.values()))
                       for tensor in fit.values())
    report.update(status='FROZEN_STUDY_AFFINE_FIT', artifact_sha256=digest(artifact),
                  study_cases=len(refs), native_reference_pairs=len(pairs),
                  stored_affine_values=coefficients, optimizer_updates=0, penalty=1.0,
                  selection='fixed preregistered arms; no exam fitting')


def run_prediction(brain, args, folder, report):
    receipt = read(args.fit_dir / 'summary.json')
    if receipt['status'] != 'FROZEN_STUDY_AFFINE_FIT' or receipt['parent_integrity'] != 'UNCHANGED':
        raise ValueError('A successful frozen study receipt is required')
    artifact = sealed(args.fit_dir / 'frozen_alignment.pt', receipt['artifact_sha256'])
    model = torch.load(artifact, map_location='cpu', weights_only=True)
    public = public_inputs(args.split)
    observed = observe(brain, public)
    oracle = None
    if args.track == 'oracle':
        oracle = {r['id']: r['spans'] for r in private_rows(args.split, 'oracle_spans')}
        if set(oracle) != set(observed):
            raise ValueError('Oracle positions and public cases do not match')
    r6 = brain.rt
    arms = (tuple(model['projections']) + ('disabled',)) if oracle is not None else CHANNELS
    receipt_arms = {}
    for arm in arms:
        print(args.split, args.track, arm, flush=True)
        projection = model['projections'].get(arm)
        discovery_channel = arm if oracle is None else 'contextual'
        submissions, traces, activations = [], {}, {}
        for index, row in enumerate(public):
            name = row['id']
            record = observed[name]
            hypotheses = proposal(record, model['discovery'][discovery_channel], discovery_channel,
                                  oracle[name] if oracle is not None else None)
            binding = binding_evidence(r6, record['tokens'], hypotheses) if hypotheses and oracle is None else []
            slots = []
            if projection is not None:
                for candidate, aliases, _ in hypotheses:
                    features = [slot_features(record, projection['channel'], edge,
                                              translated_aliases(record['tokens'], aliases, edge),
                                              projection['variant']) for edge in candidate['edges']]
                    slots.append(apply(projection['fit'], torch.stack(features)))
            support = slot_evidence(r6, record['tokens'], hypotheses, slots) if binding else []
            if hypotheses:
                # Binding contributes advisory evidence only. Keep the candidate list prior to selection.
                selected = (max(range(len(hypotheses)), key=lambda i: hypotheses[i][2] + .1*binding[i] + .1*support[i])
                            if binding else 0)
                candidate, aliases, _ = hypotheses[selected]
                vectors = slots[selected] if slots else None
                if vectors is not None:
                    activations[name] = vectors
                result, trace = execute(r6, record['tokens'], candidate, aliases, vectors)
                traces[name] = dict(**trace, aliases=aliases, binding_007=binding, r7_slot_evidence=support,
                                    local_scores=[value for _, _, value in hypotheses])
            else:
                selected, result = None, None
                traces[name] = dict(controller_calls=0, steps=0, binding_007=[])
            submissions.append(dict(id=name, candidates=[c for c, _, _ in hypotheses],
                                    selected=selected, native=result))
            if (index + 1) % 64 == 0:
                print(f'  {index + 1}/{len(public)}', flush=True)
        label = 'ordered_lexical' if arm == 'ordered_lexical' else 'contextual'
        prediction_path = folder / f'{arm}_predictions.json'
        trace_path = folder / f'{arm}_native_trace.json'
        slot_path = folder / f'{arm}_slots.pt'
        history.write(prediction_path,
                      dict(track=f'{args.track}_{label}', artifact_sha256=receipt['artifact_sha256'],
                           predictions=submissions))
        history.write(trace_path, traces)
        if activations:
            history.tensor_file(slot_path, activations)
        receipt_arms[arm] = dict(controller_calls=sum(t['controller_calls'] for t in traces.values()),
                                 frontier_steps=sum(t['steps'] for t in traces.values()),
                                 binding_scored=sum(bool(t['binding_007']) for t in traces.values()),
                                 predictions_sha256=digest(prediction_path), trace_sha256=digest(trace_path),
                                 slots_sha256=digest(slot_path) if activations else None)
    if oracle is None:
        legacy_model, legacy_checkpoint = history.load_model(brain, '081R3-R1-progressive')
        before = brain.engine.hash_model(legacy_model)
        legacy = {}
        for row in public:
            output = legacy_model.forward_proposal(row['text'])
            legacy[row['id']] = dict(frames=output['frames'], reason=output.get('reason'))
        if brain.engine.hash_model(legacy_model) != before:
            raise RuntimeError('Frozen 081 control weights changed')
        path = folder / 'legacy081_predictions.json'
        history.write(path, legacy)
        report['legacy081'] = dict(checkpoint=legacy_checkpoint, sha256=digest(path))
    report.update(status='FROZEN_PREDICTIONS_SAVED', split=args.split, track=args.track, arms=receipt_arms,
                  artifact_sha256=receipt['artifact_sha256'], public_cases=len(public))


def child_run(args, folder):
    start = time.monotonic()
    report = dict(version=VERSION, mode=args.mode, status='BLOCKED', promotion='PENDING', device=args.device,
                  command=[sys.executable, *sys.argv], optimizer_updates=0)
    pins = {}
    try:
        pins = history.protect()
        for name, sha in read(HERE / 'parent_manifest.json')['artifacts'].items():
            path = sealed(ROOT / name, sha)
            pins[str(path)] = sha
        torch.set_num_threads(2)
        brain = history.Cognitive(args.device)
        pins.update(brain.rt.paths)
        if args.device == 'cuda':
            torch.cuda.reset_peak_memory_stats()
        if args.mode == 'fit':
            fit(brain, folder, report)
        elif args.mode == 'predict':
            run_prediction(brain, args, folder, report)
        else:
            from assess import assess
            assess(brain.rt, args, folder, report)
        report['parent_weights_unchanged'] = history.frozen_check(brain)
        if not report['parent_weights_unchanged']:
            raise RuntimeError('Historical weights changed')
    except Exception as exc:
        report.update(status='BLOCKED', error=str(exc), traceback=traceback.format_exc())
        print(report['traceback'], file=sys.stderr)
    finally:
        changed = [path for path, sha in pins.items() if not Path(path).is_file() or digest(Path(path)) != sha]
        history.write(folder / 'integrity.json', dict(before=pins, changed=changed))
        report['parent_integrity'] = 'FAIL' if changed else 'UNCHANGED'
        if changed:
            report['status'] = 'BLOCKED'
        report.update(elapsed_seconds=time.monotonic()-start, **history.resource_peak(),
                      activation_bytes=sum(path.stat().st_size for path in folder.glob('*_slots.pt')))
        if args.device == 'cuda' and torch.cuda.is_available():
            report.update(cuda_peak_allocated=torch.cuda.max_memory_allocated(),
                          cuda_peak_reserved=torch.cuda.max_memory_reserved())
        history.write(folder / 'summary.json', report)
        with ZipFile(folder / 'report.zip', 'x', ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.iterdir()):
                if path.is_file() and path.name != 'report.zip':
                    archive.write(path, 'run/' + path.name)
            for path in sorted(HERE.iterdir()):
                if path.is_file() and path.suffix in ('.md', '.py', '.json'):
                    archive.write(path, f'source/{VERSION}/{path.name}')
        print(report['status'], folder, flush=True)
    return int(report['status'] == 'BLOCKED')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('fit', 'predict', 'assess'), required=True)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--split', choices=('dev', 'exam'), default='dev')
    parser.add_argument('--track', choices=('oracle', 'autonomous', 'both'), default='both')
    parser.add_argument('--fit-dir', type=Path)
    parser.add_argument('--pred-dir', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.mode != 'fit' and args.fit_dir is None:
        parser.error('--fit-dir is required')
    if args.mode == 'assess' and args.pred_dir is None:
        parser.error('--pred-dir is required for independent assessment')
    args.out.mkdir(parents=True, exist_ok=False)
    if args.mode == 'predict' and args.track == 'both':
        statuses = {}
        for name in ('oracle', 'autonomous'):
            command = [sys.executable, '-B', str(Path(__file__).resolve()), '--mode', 'predict',
                       '--device', args.device, '--split', args.split, '--track', name,
                       '--fit-dir', str(args.fit_dir), '--out', str(args.out / name)]
            statuses[name] = subprocess.run(command, check=False).returncode
        history.write(args.out / 'tracks.json', statuses)
        return int(any(statuses.values()))
    return child_run(args, args.out)


if __name__ == '__main__':
    sys.exit(main())
