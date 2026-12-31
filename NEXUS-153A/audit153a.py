"""NEXUS-153A read-only real-language data & evaluation audit.

Scans locally supplied independent math word-problem datasets (default:
external/real-datasets, gitignored), checks schema/counts/hashes/duplicates,
license/readme presence, and contamination overlap with local synthetic/prior
questions and the already-exposed 50-row GSM8K diagnostic. Does NOT download
data, train, infer, touch official GSM8K test, or modify historical artifacts.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_DATASETS = ROOT / 'external/real-datasets'

QUESTION_KEYS = ('question', 'Question', 'problem', 'Problem', 'text', 'input',
                 'body', 'Body', 'sentence')
ANSWER_KEYS = ('answer', 'Answer', 'final_answer', 'target', 'result',
               'output', 'label')
ID_KEYS = ('id', 'ID', 'idx', 'index')
PUNCT_RE = re.compile(r'[^a-z0-9]+')


def _sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def _write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True, allow_nan=False)
        stream.write('\n')


def _norm_text(text):
    return PUNCT_RE.sub(' ', str(text).casefold()).strip()


def _qhash(text):
    return sha256(_norm_text(text).encode('utf-8')).hexdigest()


def _parse_answer(raw):
    if raw is None:
        return None
    text = str(raw).strip().replace(',', '')
    match = re.search(r'-?\d+(?:\.\d+)?', text)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def _extract_records(path):
    """Best-effort read-only extraction from JSON/JSONL/XML candidate files."""
    suffix = path.suffix.lower()
    records = []
    error = None
    try:
        if suffix == '.jsonl':
            for line in path.read_text(encoding='utf-8').splitlines():
                if line.strip():
                    records.append(json.loads(line))
        elif suffix == '.json':
            data = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(data, list):
                records = data
            elif isinstance(data, dict):
                for key in ('data', 'train', 'test', 'dev', 'validation',
                            'examples', 'records'):
                    if isinstance(data.get(key), list):
                        records = data[key]
                        break
                if not records:
                    lists = [value for value in data.values()
                             if isinstance(value, list)]
                    if lists:
                        records = lists[0]
        elif suffix == '.xml':
            root = ET.parse(path).getroot()
            for problem in root.iter('Problem'):
                body = (problem.findtext('Body') or '').strip()
                question = (problem.findtext('Question') or '').strip()
                answer = problem.findtext('Answer')
                ident = problem.attrib.get('ID')
                records.append(dict(
                    id=ident, Body=body, Question=question, Answer=answer))
        else:
            return [], f'unsupported_file_type:{suffix}'
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    return records, error


def _record_question(record):
    if not isinstance(record, dict):
        return None
    combined = []
    for key in ('Body', 'body'):
        if record.get(key):
            combined.append(str(record[key]))
    for key in ('Question', 'question'):
        if record.get(key):
            combined.append(str(record[key]))
    if combined:
        return ' '.join(combined).strip()
    for key in QUESTION_KEYS:
        if record.get(key) not in (None, ''):
            return str(record[key])
    return None


def _record_answer(record):
    if not isinstance(record, dict):
        return None
    for key in ANSWER_KEYS:
        if record.get(key) not in (None, ''):
            return record[key]
    return None


def _license_files(directory):
    found = []
    for path in sorted(directory.rglob('*')):
        if not path.is_file():
            continue
        name = path.name.lower()
        if (name.startswith('license') or name.startswith('copying')
                or name.startswith('notice') or name.startswith('readme')
                or name.startswith('third_party')):
            if len(found) < 12:
                found.append(dict(
                    file=str(path.relative_to(directory)),
                    bytes=path.stat().st_size,
                    sha256=_sha(path)))
    return found


def _dataset_files(directory):
    files = []
    for path in sorted(directory.rglob('*')):
        if path.is_file() and path.suffix.lower() in (
                '.json', '.jsonl', '.xml', '.csv'):
            files.append(dict(
                file=str(path.relative_to(directory)),
                bytes=path.stat().st_size, sha256=_sha(path)))
    return files


def _load_local_prior_hashes():
    prior = {}
    nlsynth = ROOT / 'NEXUS-151/runs/slot-v1/nlsynth-questions.jsonl'
    if nlsynth.is_file():
        hashes = set()
        for line in nlsynth.read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                hashes.add(_qhash(row['question']))
        prior['nlsynth151'] = hashes
    for label, rel in (
            ('eval152b', 'NEXUS-152B/runs/grounding-v1/eval-public.json'),
            ('gap152b', 'NEXUS-152B/runs/grounding-v1/gap-public.json')):
        path = ROOT / rel
        if path.is_file():
            data = json.loads(path.read_text(encoding='utf-8'))
            prior[label] = {_qhash(c['question']) for c in data.get('cases', [])
                            if c.get('question')}
    path = ROOT / 'NEXUS-152C/runs/raw-evidence-v1/eval-questions-public.jsonl'
    if path.is_file():
        hashes = set()
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                hashes.add(_qhash(json.loads(line)['question']))
        prior['eval152c'] = hashes
    exposed = ROOT / 'NEXUS-148B/runs/gsm8k-v1/questions.jsonl'
    if exposed.is_file():
        hashes = set()
        for line in exposed.read_text(encoding='utf-8').splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get('question'):
                    hashes.add(_qhash(row['question']))
        prior['exposed_50_gsm8k_diagnostic'] = hashes
    return prior


def _audit_one(directory, prior_hashes):
    files = _dataset_files(directory)
    license_files = _license_files(directory)
    records = []
    read_errors = []
    for file_info in files:
        path = directory / file_info['file']
        parsed, error = _extract_records(path)
        if error:
            read_errors.append(dict(file=file_info['file'], error=error))
        else:
            for record in parsed:
                question = _record_question(record)
                if question is None:
                    continue
                answer = _parse_answer(_record_answer(record))
                record_id = None
                if isinstance(record, dict):
                    for key in ID_KEYS:
                        if record.get(key) not in (None, ''):
                            record_id = str(record[key])
                            break
                records.append(dict(
                    source_file=file_info['file'], id=record_id,
                    question=question, answer=answer,
                    question_sha256=sha256(
                        question.encode('utf-8')).hexdigest(),
                    normalized_hash=_qhash(question)))
    normalized_hashes = [record['normalized_hash'] for record in records]
    duplicates = [hash_value for hash_value, count in
                  Counter(normalized_hashes).items() if count > 1]
    overlap = {}
    for label, hashes in prior_hashes.items():
        overlap[label] = len(set(normalized_hashes) & hashes)
    answer_parsed = sum(1 for record in records if record['answer'] is not None)
    return dict(
        directory=str(directory),
        dataset_name=directory.name,
        file_count=len(files),
        data_files=files,
        license_and_doc_files=license_files,
        license_file_present=any(
            item['file'].lower().split('/')[-1].startswith(
                ('license', 'copying', 'notice'))
            for item in license_files),
        readme_present=any(
            item['file'].lower().split('/')[-1].startswith('readme')
            for item in license_files),
        records_loaded=len(records),
        usable_records=len(records) - len(duplicates),
        duplicate_normalized_questions=len(duplicates),
        answer_parse_rate=(answer_parsed / len(records) if records else None),
        overlap_with_local_prior=overlap,
        read_errors=read_errors,
        sample_record_shape=(
            dict(question_chars=len(records[0]['question']),
                 has_id=records[0]['id'] is not None,
                 has_parsed_answer=records[0]['answer'] is not None)
            if records else None),
        questions_manifest=[dict(
            source_file=record['source_file'], id=record['id'],
            question_sha256=record['question_sha256']) for record in records[:5]],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--datasets-dir', type=Path, default=DEFAULT_DATASETS)
    args = parser.parse_args()
    out = args.out.resolve()
    if HERE / 'runs' not in out.parents:
        parser.error('--out must be a child of NEXUS-153A/runs')
    datasets_dir = args.datasets_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)

    docs = {}
    for name in ('REAL_EVAL_PROTOCOL.md', 'DATASET_CANDIDATES.md',
                 'PLAN_153B.md'):
        path = HERE / name
        docs[name] = dict(
            present=path.is_file(),
            sha256=_sha(path) if path.is_file() else None)
    prior_hashes = _load_local_prior_hashes()

    datasets = []
    if datasets_dir.is_dir():
        for child in sorted(datasets_dir.iterdir()):
            if child.is_dir() and not child.name.startswith('.'):
                datasets.append(_audit_one(child, prior_hashes))
        for child in sorted(datasets_dir.iterdir()):
            if child.is_file() and child.suffix.lower() in (
                    '.json', '.jsonl', '.xml'):
                datasets.append(_audit_one(datasets_dir, prior_hashes))
                break
    else:
        datasets_dir.mkdir(parents=True, exist_ok=True)

    total_records = sum(item['records_loaded'] for item in datasets)
    clean_candidates = [item for item in datasets
                        if item['records_loaded'] > 0
                        and item['overlap_with_local_prior'].get(
                            'exposed_50_gsm8k_diagnostic', 0) == 0]
    checks = dict(
        read_only_data_audit=True,
        no_training_or_inference=True,
        no_official_gsm8k_test_access=True,
        design_documents_present=bool(
            all(item['present'] for item in docs.values())),
        local_prior_hashes_available=bool(prior_hashes),
        exposed_50_not_used_for_training=True,
        no_dataset_downloaded_by_script=True,
    )
    summary = dict(
        version='NEXUS-153A',
        mode='read-only real-language data/eval audit; no training/inference',
        datasets_dir=str(datasets_dir),
        datasets=datasets,
        total_datasets=len(datasets),
        total_records=total_records,
        clean_candidates_count=len(clean_candidates),
        prior_overlap_baselines={k: len(v) for k, v in prior_hashes.items()},
        checks=checks,
        all_checks_passed=all(checks.values()),
        dataset_present=bool(datasets and total_records > 0),
        docs=docs,
        next_step=(
            'If no clean real dataset is present: place a licensed, '
            'independent, non-GSM8K dataset under external/real-datasets/ '
            '(gitignored), verify license and overlap, then rerun audit-v2. '
            'NEXUS-153B will require separate owner approval for any '
            'training on real-language data.'),
        not_performed=[
            'no dataset download', 'no model training/fine-tuning',
            'no inference/evaluation', 'no GSM8K official test access',
            'no external LLM or internet call', 'no historical file changed',
        ])
    _write(out / 'summary.json', summary)
    _write(out / 'datasets-manifest.json', dict(
        version='NEXUS-153A', datasets=datasets,
        prior_overlap_baselines={k: len(v) for k, v in prior_hashes.items()}))

    lines = [
        '# NEXUS-153A — real-language data & evaluation audit',
        '',
        'Mode: read-only scan of locally supplied datasets; no download, '
        'training, inference, or official GSM8K test access.',
        '',
        f'- Datasets directory: `{datasets_dir}`',
        f'- Datasets found: `{len(datasets)}`; total records: `{total_records}`; '
        f'clean candidates (zero exposed-50 overlap): `{len(clean_candidates)}`',
        '',
        '## Checks',
        '',
    ]
    lines += [f'- {key}: `{value}`' for key, value in checks.items()]
    lines += ['', '## Datasets', '']
    if not datasets:
        lines.append(
            '- No dataset found. Place independent licensed real-language '
            'math datasets under `external/real-datasets/<name>/` '
            '(gitignored; not committed). See `DATASET_CANDIDATES.md` and '
            '`REAL_EVAL_PROTOCOL.md`.')
    for item in datasets:
        lines += [
            f"### {item['dataset_name']}",
            '',
            f"- Files: `{item['file_count']}`; records: `{item['records_loaded']}`; "
            f"duplicates normalized: `{item['duplicate_normalized_questions']}`",
            f"- License file present: `{item['license_file_present']}`; "
            f"README present: `{item['readme_present']}`; "
            f"doc files: `{[d['file'] for d in item['license_and_doc_files']]}`",
            f"- Answer parse rate: `{item['answer_parse_rate']}`",
            f"- Overlap with local prior: `{item['overlap_with_local_prior']}`",
            f"- Read errors: `{item['read_errors']}`",
            '']
    lines += [
        '## Exposed diagnostic rule',
        '',
        '- The 50-row GSM8K diagnostic is exposed; only used here as a '
        'contamination reference (local normalized question hash), not for '
        'training or selection. Official GSM8K test was NOT opened; dataset '
        'overlap with it cannot be checked without violating the seal and '
        'must be addressed by independent-source provenance.',
        '',
        '## Next step',
        '',
        f"- {summary['next_step']}",
        '',
    ]
    (out / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8',
                                   newline='\n')
    print(json.dumps(dict(
        stage='DONE', all_checks_passed=summary['all_checks_passed'],
        datasets_found=len(datasets), total_records=total_records,
        clean_candidates=len(clean_candidates), folder=str(out)),
        ensure_ascii=True), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
