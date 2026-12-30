"""NEXUS-117R2 decomposed faithful realizer with category-aware semantics.

Reuses NEXUS-116R1's validated realization decomposition:
  positive-normalized base realizer + learned positive->negative edit.
Adapted only for Factor117R2 category-aware semantic keys and category
embeddings in the realization context.
"""

import torch
from torch.nn import functional as F

from language093 import masked
from nexus028r9_model import pointer_marginal_loss
from model110 import encode_source
from model113 import tokenize
from epistemic114r1 import frame_mismatch
from model117r2 import _summary, parse_metrics, semantic_key


def sequence_loss(model, source_tokens, target_text, context=None):
    words, memory, pad = encode_source(model, source_tokens, context)
    vocab_size = len(model.vocab)
    target = tokenize(target_text)
    target_words = [*target, '@end']
    prefix = [model.ids['@start']]
    vocab_targets, copy_flags = [], []
    matrix = torch.zeros((len(target_words), len(words)), dtype=torch.bool,
                         device=model.device)
    for index, word in enumerate(target_words):
        hits = [pos for pos, value in enumerate(words)
                if not value.startswith('@') and value == word]
        use_copy = (not word.startswith('@')) and (bool(hits) or word not in model.ids)
        if use_copy and not hits:
            use_copy = False
        vocab_targets.append(model.ids.get(word, 1))
        copy_flags.append(use_copy)
        if hits:
            for pos in hits:
                matrix[index, pos] = True
        prefix.append(vocab_size + hits[0] if use_copy else model.ids.get(word, 1))
    prefix_tensor = torch.tensor([prefix[:-1]], device=model.device)
    raw = model.net.decode(memory, pad, prefix_tensor)[0]
    rows = []
    for index in range(len(target_words)):
        rows.append(masked(model, raw[index], words, '@rev'))
    scores = torch.nan_to_num(torch.stack(rows, dim=0), neginf=-1e9)
    return pointer_marginal_loss(
        scores[None], vocab_size,
        torch.tensor([vocab_targets], device=model.device),
        torch.tensor([copy_flags], device=model.device),
        matrix[None], label_smoothing=0.0)


def _decode_ids(model, source_words, ids):
    vocab_size = len(model.vocab)
    end_id = model.ids['@end']
    output = []
    for index in ids:
        if index == end_id:
            break
        if index < vocab_size:
            token = model.vocab[index]
        else:
            position = index - vocab_size
            if position < 0 or position >= len(source_words):
                continue
            token = source_words[position]
        if not token.startswith('@'):
            output.append(token)
    return output


@torch.no_grad()
def decode_source_greedy(model, source_tokens, context=None, max_len=32):
    model.eval()
    words, memory, pad = encode_source(model, source_tokens, context)
    prefix = [model.ids['@start']]
    output = []
    for _ in range(max_len):
        batch = torch.tensor([prefix], device=model.device)
        scores = masked(model, model.net.decode(memory, pad, batch)[0, -1],
                        words, '@rev')
        index = int(scores.argmax())
        if index == model.ids['@end']:
            break
        prefix.append(index)
        word = (model.vocab[index] if index < len(model.vocab)
                else words[index - len(model.vocab)])
        if not word.startswith('@'):
            output.append(word)
    return output


@torch.no_grad()
def decode_source_beam(model, source_tokens, context=None, width=16, max_len=32):
    model.eval()
    words, memory, pad = encode_source(model, source_tokens, context)
    start_id = model.ids['@start']
    end_id = model.ids['@end']
    active = [((start_id,), 0.0)]
    finished = []
    for _ in range(max_len):
        if not active:
            break
        prefixes = torch.tensor([list(prefix) for prefix, _ in active],
                                device=model.device)
        count = len(active)
        batch_memory = memory.expand(count, -1, -1).contiguous()
        batch_pad = pad.expand(count, -1)
        last = model.net.decode(batch_memory, batch_pad, prefixes)[:, -1]
        scores = masked(model, last, words, '@rev')
        logp = F.log_softmax(scores, dim=-1)
        expanded = []
        for beam_index, (prefix, score) in enumerate(active):
            top = torch.topk(logp[beam_index],
                             k=min(2 * width, logp.shape[-1]))
            for value, token in zip(top.values.tolist(), top.indices.tolist()):
                new_score = score + float(value)
                new_prefix = prefix + (int(token),)
                if token == end_id:
                    finished.append((new_prefix, new_score))
                else:
                    expanded.append((new_prefix, new_score))
        active = sorted(expanded, key=lambda item: item[1], reverse=True)[:width]
        finished = sorted(finished, key=lambda item: item[1], reverse=True)[:width]
        if len(finished) >= width and active and active[0][1] <= finished[-1][1]:
            active = []
            break
    pool = sorted([*finished, *active], key=lambda item: item[1], reverse=True)
    candidates, seen = [], set()
    for ids, score in pool:
        tokens = _decode_ids(model, words, ids)
        key = tuple(tokens)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(dict(tokens=tokens, text=' '.join(tokens),
                               score=float(score),
                               terminated=bool(ids and ids[-1] == end_id)))
        if len(candidates) >= width:
            break
    return candidates


def _base_row(row):
    if row['polarity'] == '@positive':
        return row
    return dict(row, polarity='@positive')


def composed_candidates(model, row, width=16, max_len=32):
    base_row = _base_row(row)
    base_source = model.semantic_tokens(base_row)
    base_context = model.factor_context(base_row)
    if row['polarity'] == '@positive':
        base = decode_source_beam(model, base_source, base_context,
                                  width=width, max_len=max_len)
        return [dict(text=item['text'], tokens=item['tokens'],
                     score=item['score'], path='base') for item in base]
    base = decode_source_beam(model, base_source, base_context,
                              width=min(width, 8), max_len=max_len)
    edit_context = model.factor_context(row)
    finals = []
    for bc in base[:4]:
        edit_source = ['@polarity', '@negative', *bc['tokens']]
        edits = decode_source_beam(model, edit_source, edit_context,
                                   width=min(width, 4), max_len=max_len)
        for ec in edits:
            finals.append(dict(text=ec['text'], tokens=ec['tokens'],
                               score=bc['score'] + ec['score'],
                               path='base+edit', base_text=bc['text']))
    finals.sort(key=lambda item: item['score'], reverse=True)
    dedup, seen = [], set()
    for item in finals:
        if item['text'] in seen:
            continue
        seen.add(item['text'])
        dedup.append(item)
        if len(dedup) >= width:
            break
    return dedup


def greedy_composed_text(model, row, max_len=32):
    base_row = _base_row(row)
    base_tokens = decode_source_greedy(
        model, model.semantic_tokens(base_row),
        model.factor_context(base_row), max_len=max_len)
    if row['polarity'] == '@positive':
        return base_tokens
    edit_source = ['@polarity', '@negative', *base_tokens]
    return decode_source_greedy(model, edit_source, model.factor_context(row),
                                max_len=max_len)


@torch.no_grad()
def evaluate_composed(model, parser, rows, study_combos, width=16, max_len=32):
    model.eval()
    parser.eval()
    variants = ('greedy', 'beam_top_reverse', 'beam_verified',
                'beam_faithful', 'beam_oracle')
    buckets = {name: dict(seen=0, novel=0, seen_total=0, novel_total=0)
               for name in variants}
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    novel_details = []
    for row in rows:
        gold = dict(row)
        novel = tuple(gold[k] for k in factor_keys) not in study_combos
        for bucket in buckets.values():
            bucket['novel_total' if novel else 'seen_total'] += 1
        greedy_text = ' '.join(greedy_composed_text(model, gold, max_len=max_len))
        greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
        greedy_exact = (bool(greedy_pred) and
                        semantic_key(greedy_pred) == semantic_key(gold))
        candidates = composed_candidates(model, row, width=width, max_len=max_len)
        evaluated = []
        for candidate in candidates:
            text = candidate['text']
            pred = parser.parse_factors(text) if text else None
            exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
            mismatch = frame_mismatch(gold['text'], text, gold) if text else 999
            evaluated.append(dict(
                text=text, tokens=candidate['tokens'],
                score=candidate['score'], exact=exact,
                frame_mismatch=mismatch,
                faithful=(exact and mismatch <= 1),
                path=candidate['path'],
                predicted=_summary(pred)))
        top = evaluated[0] if evaluated else None
        verified = next((item for item in evaluated if item['exact']), None)
        faithful = next((item for item in evaluated if item['faithful']), None)
        flags = dict(
            greedy=greedy_exact,
            beam_top_reverse=bool(top and top['exact']),
            beam_verified=bool(verified),
            beam_faithful=bool(faithful),
            beam_oracle=any(item['exact'] for item in evaluated))
        for name, ok in flags.items():
            buckets[name]['novel' if novel else 'seen'] += int(ok)
        if novel and len(novel_details) < 24:
            novel_details.append(dict(
                text=row['text'], gold=_summary(gold),
                greedy=dict(text=greedy_text, exact=greedy_exact),
                candidates=[dict(text=item['text'], score=item['score'],
                                 exact=item['exact'],
                                 frame_mismatch=item['frame_mismatch'],
                                 faithful=item['faithful'],
                                 predicted=item['predicted'],
                                 path=item['path'])
                            for item in evaluated]))
    for bucket in buckets.values():
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    return dict(realization=buckets, beam_width=width,
                novel_candidates=novel_details)


@torch.no_grad()
def greedy_evaluate(model, rows, study_combos, max_len=32):
    model.eval()
    details = parse_metrics(model, rows, study_combos)
    counts = dict(realize_semantic=0, realize_faithful=0,
                  novel_realize_semantic=0, novel_realize_faithful=0,
                  seen_realize_semantic=0, seen_realize_faithful=0)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    for row in rows:
        gold = dict(row)
        novel = tuple(gold[k] for k in factor_keys) not in study_combos
        text = ' '.join(greedy_composed_text(model, gold, max_len=max_len))
        pred = model.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
        mismatch = frame_mismatch(gold['text'], text, gold) if text else 999
        faithful = exact and mismatch <= 1
        counts['realize_semantic'] += int(exact)
        counts['realize_faithful'] += int(faithful)
        if novel:
            counts['novel_realize_semantic'] += int(exact)
            counts['novel_realize_faithful'] += int(faithful)
        else:
            counts['seen_realize_semantic'] += int(exact)
            counts['seen_realize_faithful'] += int(faithful)
    details.update(counts)
    for key in ('realize_semantic', 'realize_faithful'):
        details[key + '_rate'] = counts[key] / max(1, details['total'])
        details['novel_' + key + '_rate'] = (
            counts['novel_' + key] / max(1, details['novel_total']))
        details['seen_' + key + '_rate'] = (
            counts['seen_' + key] / max(1, details['seen_total']))
    return details
