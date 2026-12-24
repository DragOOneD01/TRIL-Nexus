"""NEXUS-111 staged parser, beam realization and parser-guided verification."""

import torch
from torch.nn import functional as F

from language093 import masked
from corpus110 import combo
from model110 import (FACTORS, ROLES, Factor110, encode_source,
                      realize_semantic, semantic_key)


class Factor111(Factor110):
    """Same 128x2 factorized architecture, trained in parse then reverse stages."""

    pass


def parse_metrics(model, rows, study_combos):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0, polarity=0,
                  arguments=0, parse_exact=0, novel_total=0, novel_parse_exact=0,
                  seen_total=0, seen_parse_exact=0)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    confusions = {key: {} for key in factor_keys}
    errors = []
    for row in rows:
        predicted = model.parse_factors(row['text'])
        gold = dict(row)
        novel = combo(gold) not in study_combos
        counts['intent'] += int(predicted['intent'] == gold['intent'])
        counts['relation'] += int(predicted['relation'] == gold['relation'])
        counts['structure'] += int(predicted['structure'] == gold['structure'])
        counts['polarity'] += int(predicted['polarity'] == gold['polarity'])
        for key in factor_keys:
            bucket = confusions[key].setdefault(gold[key], {})
            pred_value = predicted[key]
            bucket[pred_value] = bucket.get(pred_value, 0) + 1
        args_ok = all(predicted[role] == gold[role] for role in ROLES)
        counts['arguments'] += int(args_ok)
        exact = semantic_key(predicted) == semantic_key(gold)
        counts['parse_exact'] += int(exact)
        if novel:
            counts['novel_total'] += 1
            counts['novel_parse_exact'] += int(exact)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
        if not exact and len(errors) < 12:
            keys = (*factor_keys, *ROLES)
            errors.append(dict(
                text=row['text'],
                gold={key: gold.get(key) for key in keys},
                predicted={key: predicted.get(key) for key in keys}))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments', 'parse_exact'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    counts['confusions'] = confusions
    counts['errors_examples'] = errors
    return counts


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
def beam_realize(model, row, width=16, max_len=32):
    """Top-width reverse candidates by cumulative reverse log-probability."""
    model.eval()
    source = model.semantic_tokens(row)
    if source is None:
        return []
    context = model.factor_context(row) if hasattr(model, 'factor_context') else None
    words, memory, pad = encode_source(model, source, context)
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
                    finished.append((new_score, new_prefix))
                else:
                    expanded.append((new_score, new_prefix))
        active = sorted(expanded, key=lambda item: item[0], reverse=True)[:width]
        finished = sorted(finished, key=lambda item: item[0], reverse=True)[:width]
        if len(finished) >= width and active and active[0][0] <= finished[-1][0]:
            active = []
            break
    pool = sorted([*finished, *active], key=lambda item: item[0], reverse=True)
    candidates = []
    seen = set()
    for score, ids in pool:
        tokens = _decode_ids(model, words, ids)
        key = tuple(tokens)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(dict(
            tokens=tokens,
            text=' '.join(tokens),
            score=float(score),
            terminated=bool(ids and ids[-1] == end_id)))
        if len(candidates) >= width:
            break
    return candidates


@torch.no_grad()
def evaluate_beam(model, parser, rows, study_combos, width=16, max_len=32):
    model.eval()
    parser.eval()
    variants = ('greedy', 'beam_top_reverse', 'beam_verified', 'beam_oracle')
    buckets = {
        name: dict(seen=0, novel=0, seen_total=0, novel_total=0)
        for name in variants
    }
    novel_details = []
    keys = ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')
    for row in rows:
        gold = dict(row)
        novel = combo(gold) not in study_combos
        for bucket in buckets.values():
            if novel:
                bucket['novel_total'] += 1
            else:
                bucket['seen_total'] += 1
        greedy_tokens = realize_semantic(model, gold)
        greedy_text = ' '.join(greedy_tokens)
        greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
        greedy_ok = bool(greedy_pred) and semantic_key(greedy_pred) == semantic_key(gold)
        candidates = beam_realize(model, row, width=width, max_len=max_len)
        evaluated = []
        for candidate in candidates:
            text = candidate['text']
            pred = parser.parse_factors(text) if text else None
            exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
            evaluated.append(dict(
                text=text,
                score=candidate['score'],
                exact=exact,
                predicted=({key: pred.get(key) for key in keys} if pred else None),
                terminated=candidate['terminated']))
        top_reverse = evaluated[0] if evaluated else None
        verified = next((item for item in evaluated if item['exact']), None)
        if verified is None:
            verified = top_reverse
        oracle = any(item['exact'] for item in evaluated)
        flags = dict(
            greedy=greedy_ok,
            beam_top_reverse=bool(top_reverse and top_reverse['exact']),
            beam_verified=bool(verified and verified['exact']),
            beam_oracle=oracle)
        for name, ok in flags.items():
            key = 'novel' if novel else 'seen'
            buckets[name][key] += int(ok)
        if novel and len(novel_details) < 24:
            novel_details.append(dict(
                text=row['text'],
                gold={key: gold.get(key) for key in keys},
                greedy=dict(text=greedy_text, exact=greedy_ok),
                candidates=evaluated))
    for bucket in buckets.values():
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    return dict(
        parse_active=parse_metrics(model, rows, study_combos),
        parse_teacher=parse_metrics(parser, rows, study_combos),
        realization=buckets,
        beam_width=width,
        novel_candidates=novel_details)
