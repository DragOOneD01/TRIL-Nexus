"""Sequential offline paraphrase generation and independent native screening."""

import json
import time

from lessons091r2 import FAMILIES, lesson
from teacher091r1 import DEFAULT_MODEL, OPTIONS, Ollama, fingerprint, write


SCHEMA = dict(type='object', additionalProperties=False, required=['examples'], properties={
    'examples': dict(type='array', maxItems=4, items=dict(type='object', additionalProperties=False,
        required=['id', 'text'], properties=dict(id=dict(type='string'), text=dict(type='string'))))})
INSTRUCTIONS = """You rewrite English sentences for a supervised language corpus. The supplied text is the
only source of meaning. Rewrite each example into natural English. Preserve the order and meaning of every
sentence, identifiers, adjectives, all digits and every change to inventory. Keep an actual question a question.
Never answer a question, add quantities, omit a clause or turn a fact into a question. If a safe alternative is
difficult, copy that sentence. Return an object with examples, each with the original id and the rewritten text."""


def batch(teacher, rows, cache):
    supplied = [dict(id=row['id'], text=row['seed']) for row in rows]
    prompt = json.dumps(supplied, ensure_ascii=False)
    payload = dict(model=teacher.model_tag, system=INSTRUCTIONS, prompt=prompt, format=SCHEMA, stream=False,
                   keep_alive='2m', options=dict(OPTIONS, num_predict=520), **teacher.configure)
    key = fingerprint([teacher.model['digest'], payload])
    path = cache / f'{key}.json'
    if path.is_file():
        result = json.loads(path.read_bytes())
        if result['sha256'] != fingerprint(result['reply']) or result['key'] != key:
            raise ValueError(f'Teacher cache integrity mismatch: {path}')
        return result['reply'], True
    teacher.calls += 1
    raw = teacher.request('/api/generate', payload)
    # Keep only usable response metadata, excluding thinking traces.
    reply = {key: raw.get(key) for key in ('response', 'done', 'done_reason', 'eval_count', 'eval_duration',
                                           'total_duration', 'prompt_eval_count')}
    write(path, dict(reply=reply, key=key, sha256=fingerprint(reply)))
    return reply, False


def generate(folder, cache, attempts, timeout, emit):
    teacher = Ollama(timeout, DEFAULT_MODEL)
    metadata = teacher.preflight()
    write(folder / 'teacher.json', metadata)
    cache.mkdir(parents=True, exist_ok=True)
    rows = [lesson('train', i) for i in range(attempts)]
    started = time.monotonic()
    sampled = []
    with (folder / 'teacher-output.jsonl').open('x', encoding='utf-8', newline='\n') as stream:
        try:
            for start in range(0, len(rows), 4):
                group = rows[start:start+4]
                reply, cached = batch(teacher, group, cache)
                try:
                    decoded = json.loads(reply['response'])['examples'] if reply['done'] and reply['done_reason'] != 'length' else []
                except (TypeError, ValueError, KeyError):
                    decoded = []
                source_ids = {row['id'] for row in group}
                texts = {}
                if isinstance(decoded, list):
                    for row in decoded:
                        if (isinstance(row, dict) and isinstance(row.get('id'), str) and row['id'] in source_ids
                                and isinstance(row.get('text'), str)):
                            texts[row['id']] = None if row['id'] in texts else row['text'].strip()
                for row in group:
                    stream.write(json.dumps(dict(row, text=texts.get(row['id']), cached=cached),
                                            ensure_ascii=True) + '\n')
                stream.flush()
                if start % 64 == 0:
                    sampled.append(dict(index=start, models=teacher.resident()))
                emit('TEACHER', attempted=start+len(group), total=attempts, realized=sum(bool(t) for t in texts.values()),
                     cache_hit=cached, generated_tokens=reply['eval_count'])
        finally:
            resident = teacher.resident()
            remaining = teacher.unload() if teacher.calls or teacher.is_resident(resident) else resident
            write(folder / 'teacher-residency.json', dict(after_unload=remaining, samples=sampled,
                  seconds=round(time.monotonic()-started, 3), calls=teacher.calls, unloaded=True))


def certify(core, base, record):
    from learner091r2 import tokens, transferable
    text = record.get('text')
    if not text or len(text) > 400:
        return None, 'missing_or_oversized'
    if text.count('?') != record['seed'].count('?'):
        return None, 'changed_dialogue_act'
    if not transferable(record):
        return None, 'pointer_target_missing'
    result, state = core.interpret(text, base, record['background'], statement=True)
    if result['status'] != 'EXECUTED' or result.get('operations') != record['operations']:
        return None, 'native_binding_mismatch'
    native = result.get('native', {})
    if native.get('status') != 'EXECUTED' or type(native.get('answer')) is not int:
        return None, 'native_outcome_unavailable'
    delta = [op for op in record['operations'] if op['op'] not in ('initial', 'current')]
    if state != [*record['background'], *delta]:
        return None, 'inconsistent_state'
    changed = ([w for w in tokens(text) if w.isalnum()] !=
               [w for w in tokens(record['seed']) if w.isalnum()])
    return dict(record, teacher_rephrased=changed, certificate=dict(status='EXECUTED',
        answer=native['answer'], proof=result.get('residual', {}).get('outcome'))), 'accepted'


def admit(folder, core, base, target, emit):
    from learner091r2 import stream as semantic_tokens, tokens
    results = {key: dict(accepted=0, rejected=0, selected=0, rephrased=0) for key in FAMILIES}
    training = []
    seen = set()
    with (folder / 'teacher-output.jsonl').open(encoding='utf-8') as stream:
        candidates = [json.loads(line) for line in stream]
    open_terms = {word for row in candidates for word in semantic_tokens(row['operations'])
                  if not word.startswith('@')}
    for row in candidates:
        family = results[row['family']]
        certified, reason = certify(core, base, row)
        key = (row['text'] or '').casefold()
        if certified and (open_terms & set(tokens(row['text']))) - set(semantic_tokens(row['operations'])):
            certified, reason = None, 'uncopyable_reverse_argument'
        if certified and key in seen:
            certified, reason = None, 'duplicate_surface'
        if certified:
            seen.add(key)
            family['accepted'] += 1
            if family['selected'] < target // len(results):
                family['selected'] += 1
                family['rephrased'] += int(certified['teacher_rephrased'])
                training.append(certified)
        else:
            family['rejected'] += 1
        emit('NATIVE_ADMISSION', case=row['id'], family=row['family'], verdict=reason,
             selected=len(training), requested=target)
        if len(training) == target:
            break
    write(folder / 'dataset.json', training)
    paraphrases = sum(row['teacher_rephrased'] for row in training)
    status = ('INSUFFICIENT_VERIFIED_LESSONS' if len(training) != target else
              'INSUFFICIENT_TEACHER_VARIATION' if paraphrases < target // 10 else 'CORPUS_READY')
    return dict(counts=results, selected=len(training), requested=target, teacher_rephrased=paraphrases,
                status=status,
                digest=fingerprint(training))
