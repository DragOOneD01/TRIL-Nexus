"""NEXUS-111R1 fixed beam realization and parser-guided verification."""

import torch
from torch.nn import functional as F

from language093 import masked
from corpus110 import combo
from model110 import encode_source, realize_semantic, semantic_key
from model111 import Factor111, parse_metrics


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
    """Top-width reverse candidates by cumulative reverse log-probability.

    Active and finished entries consistently store (prefix_tuple, score).
    """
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
                    finished.append((new_prefix, new_score))
                else:
                    expanded.append((new_prefix, new_score))
        active = sorted(expanded, key=lambda item: item[1], reverse=True)[:width]
        finished = sorted(finished, key=lambda item: item[1], reverse=True)[:width]
        if len(finished) >= width and active and active[0][1] <= finished[-1][1]:
            active = []
            break
    pool = sorted([*finished, *active], key=lambda item: item[1], reverse=True)
    candidates = []
    seen = set()
    for ids, score in pool:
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
