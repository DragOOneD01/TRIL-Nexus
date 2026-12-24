"""Owner-run teacher qualification and gated offline curriculum collection."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import traceback
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / 'NEXUS-091'
VERSION = 'NEXUS-091R1'
sys.path.insert(1, str(PARENT))

from review091 import make_review, score
from teacher091r1 import DEFAULT_MODEL, Ollama, fingerprint, write
from worlds091 import DOMAINS, worlds


def load(path):
    return json.loads(path.read_bytes())


def emit(folder, stage, **metrics):
    row = dict(stage=stage, **metrics)
    line = json.dumps(row, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
    with (folder / 'diagnostics.jsonl').open('a', encoding='utf-8', newline='\n') as stream:
        stream.write(line + '\n')
    print(line, flush=True)


def seal(folder, data):
    summary = folder / 'summary.json'
    write(summary, data)
    write(folder / 'summary.seal.json', dict(sha256=sha256(summary.read_bytes()).hexdigest()))


def opened(folder, status):
    raw = (folder / 'summary.json').read_bytes()
    if sha256(raw).hexdigest() != load(folder / 'summary.seal.json')['sha256']:
        raise ValueError(f'Run seal mismatch at {folder}')
    report = json.loads(raw)
    if report['version'] != VERSION or report['status'] != status:
        raise ValueError(f'{folder} does not contain a sealed {status} run')
    return report


def verify_sources():
    for path, digest in load(HERE / 'manifest.json')['files'].items():
        if sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Protected input changed: {path}')


def generate(args, folder, report, pilot):
    qualification = None
    if pilot:
        qualification = opened(args.qualification, 'TEACHER_QUALIFIED_FOR_BOUNDED_PILOT')
        report['qualification'] = str(args.qualification.resolve())
        report['qualification_receipt'] = load(args.qualification / 'summary.seal.json')['sha256']
    requested = args.teacher_model or (qualification['model_tag'] if qualification else DEFAULT_MODEL)
    teacher = Ollama(args.teacher_timeout, requested)
    metadata = teacher.preflight()
    report['teacher'] = metadata
    installed = metadata['model']['digest']
    if qualification and (installed != qualification['model_digest']
                          or teacher.model_tag != qualification['model_tag']):
        raise ValueError('The installed teacher differs from the qualified local model')
    selected = ([*worlds('pilot', 1280), *worlds('development', 64)] if pilot else worlds('qualification', 128))
    cache = HERE / 'teacher-cache'
    cache.mkdir(exist_ok=True)
    write(folder / 'worlds.json', selected)
    generated = []
    samples = []
    started = time.monotonic()
    try:
        for index, world in enumerate(selected, 1):
            row = teacher.generate(world, cache)
            generated.append(row)
            if index == 1 or index % 16 == 0:
                running = teacher.resident()
                samples.append(dict(index=index, models=[
                    dict(name=r.get('name') or r.get('model'), size=r.get('size'), size_vram=r.get('size_vram'),
                         context_length=r.get('context_length')) for r in running]))
            emit(folder, 'GENERATED', id=world['id'], domain=world['domain'], index=index, total=len(selected),
                 cached=row['cached'], seconds=row['seconds'], output_tokens=row['generation_tokens'])
    finally:
        write(folder / 'generations.json', generated)
        write(folder / 'resident-samples.json', samples)
        report['teacher_generation_calls'] = teacher.calls
        fresh = [x for x in generated if not x['cached']]
        seconds = sum(x['seconds'] for x in fresh)
        tokens = sum(x['generation_tokens'] or 0 for x in fresh)
        report.update(generated=len(generated), requested=len(selected), cache_hits=len(generated) - len(fresh),
                      generation_seconds=round(time.monotonic() - started, 3), fresh_tokens=tokens,
                      fresh_tokens_per_second=round(tokens / seconds, 3) if seconds else None)
        resident = teacher.resident()
        if teacher.calls or teacher.is_resident(resident):
            report['resident_after_unload'] = teacher.unload()
        else:
            report['resident_after_unload'] = resident
        report['teacher_unloaded'] = True
    packet = make_review(folder, selected, generated)
    report.update(packet, status='PILOT_REVIEW_REQUIRED' if pilot else 'QUALIFICATION_REVIEW_REQUIRED',
                  model_digest=installed, model_tag=teacher.model_tag, prompt_protocol=1)
    emit(folder, 'REVIEW_REQUIRED', review_html=str(folder / 'review.html'), cases=packet['reviewable'])


def assess(args, folder, report, pilot):
    generation = opened(args.input, 'PILOT_REVIEW_REQUIRED' if pilot else 'QUALIFICATION_REVIEW_REQUIRED')
    if not generation.get('teacher_unloaded'):
        raise ValueError('The teacher generation stage did not record an unload')
    accepted, details = score(args.input, args.review)
    if generation['packet'] != load(args.input / 'review-packet.json')['packet']:
        raise ValueError('Review packet differs from the sealed generation run')
    report.update(model_digest=generation['model_digest'], model_tag=generation['model_tag'],
                  generation_run=str(args.input.resolve()),
                  generation_receipt=load(args.input / 'summary.seal.json')['sha256'],
                  submission_fingerprint=fingerprint(load_utf8(args.review)), teacher_calls_during_assessment=0,
                  review_counts=dict(Counter(row['disposition'] for row in details)),
                  semantic_accuracy=len(accepted)/len(details), rejection_rate=1-len(accepted)/len(details))
    by_domain = {domain: [sum(r['domain'] == domain for r in accepted), sum(r['domain'] == domain for r in details)]
                 for domain in DOMAINS}
    report['by_domain'] = by_domain
    write(folder / 'review-results.json', details)
    write(folder / 'reviewer-observations.json', load_utf8(args.review))
    if pilot:
        training, development = [], []
        for domain in DOMAINS:
            family = [row for row in accepted if row['domain'] == domain]
            training.extend([r for r in family if r['id'].startswith('pilot-')][:128])
            development.extend(r for r in family if r['id'].startswith('development-'))
        ready = len(training) == 1024 and all(sum(r['domain'] == d for r in development) >= 6 for d in DOMAINS)
        report['counts'] = dict(training=len(training), development=len(development))
        write(folder / 'reviewed-training.json', training)
        write(folder / 'reviewed-development.json', development)
        report['training_and_dev_fingerprints'] = dict(training=fingerprint(training), development=fingerprint(development))
        report['status'] = 'PILOT_CORPUS_REVIEWED' if ready else 'PILOT_CORPUS_INSUFFICIENT'
        report['scope'] = 'Independently reviewed utterances only. Native learner and examination gates are pending.'
    else:
        from native091 import grounding, setup
        if len(accepted) < 116 or not all(a >= 12 and b == 16 for a, b in by_domain.values()):
            report.update(status='TEACHER_QUALIFICATION_FAILED', native_status='NOT_RUN_REVIEW_THRESHOLD')
            write(folder / 'accepted.json', accepted)
            return
        release, core, base, lexical, family, head = setup(args.device)
        native_results = []
        for row in accepted:
            proof = grounding(core, row)
            entry = dict(id=row['id'], domain=row['domain'], **proof)
            native_results.append(entry)
            emit(folder, 'NATIVE_TARGET', id=row['id'], domain=row['domain'], status=proof['status'])
        write(folder / 'native-targets.json', native_results)
        access_tests = release.run_architecture(core, base, lexical, family,
                                                lambda name, row: emit(folder, name, **row), head)
        if not core.unchanged():
            raise RuntimeError('Frozen native weights changed during qualification')
        tally = dict(Counter(r['status'] for r in native_results))
        access = len(access_tests) == 11 and all(test['passed'] for test in access_tests)
        native_pass = bool(tally.get('NATIVE_VERIFIED')) and bool(tally.get('ABSTAIN_VERIFIED')) and not tally.get('FAILED')
        report.update(status='TEACHER_QUALIFIED_FOR_BOUNDED_PILOT' if native_pass and access
                      else 'TEACHER_QUALIFICATION_FAILED', native_status=tally, access=access,
                      access_gates=access_tests)
        write(folder / 'accepted.json', accepted)
    report['qualification_is_not_promotion'] = True


def load_utf8(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def package(folder):
    with ZipFile(folder / 'results.zip', 'x', ZIP_DEFLATED, compresslevel=5) as archive:
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix != '.zip':
                archive.write(file, 'run/' + file.name)
        for file in sorted(HERE.iterdir()):
            if file.is_file():
                archive.write(file, 'source/NEXUS-091R1/' + file.name)
        for name in ('worlds091.py', 'review091.py', 'native091.py', 'teacher091.py'):
            archive.write(PARENT / name, 'source/NEXUS-091/' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', required=True, choices=('qualify', 'grade-qualification', 'pilot', 'grade-pilot'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--review', type=Path)
    parser.add_argument('--qualification', type=Path)
    parser.add_argument('--device', choices=('cuda', 'cpu'), default='cuda')
    parser.add_argument('--teacher-timeout', type=int, default=180, choices=range(30, 601), metavar='30..600')
    parser.add_argument('--teacher-model', help=f'Exact installed Qwen 3.5 4B tag (default {DEFAULT_MODEL})')
    args = parser.parse_args()
    assess_mode = args.mode.startswith('grade')
    if assess_mode and (args.input is None or args.review is None):
        parser.error('Grading requires --input and --review')
    if args.mode == 'pilot' and args.qualification is None:
        parser.error('Pilot generation requires a sealed --qualification run')
    verify_sources()
    folder = args.out.resolve()
    if not folder.is_relative_to(HERE / 'runs'):
        parser.error(f'--out must be a new directory inside {VERSION}/runs')
    folder.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    report = dict(version=VERSION, mode=args.mode, status='BLOCKED', promotion='NONE',
                  neural_updates=0, device=args.device,
                  command=[sys.executable, *sys.argv])
    try:
        if assess_mode:
            assess(args, folder, report, args.mode == 'grade-pilot')
        else:
            generate(args, folder, report, args.mode == 'pilot')
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'], flush=True)
    report['elapsed_seconds'] = round(time.monotonic() - start, 3)
    seal(folder, report)
    package(folder)
    print(report['status'], folder, flush=True)
    return int(report['status'] not in ('QUALIFICATION_REVIEW_REQUIRED', 'TEACHER_QUALIFIED_FOR_BOUNDED_PILOT',
                                       'PILOT_REVIEW_REQUIRED', 'PILOT_CORPUS_REVIEWED'))


if __name__ == '__main__':
    raise SystemExit(main())
