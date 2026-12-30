"""NEXUS-132 Semantic Contract v3 model: fine-grained relation transducer.

Reuses the frozen 128x2 factorized transducer architecture (Base110 / ROLES /
masked pointer decoding) but constructs a new contract-v3 model from scratch.
No NEXUS-115/116R1 weights are loaded: their relation space is contract v2 and
incompatible with contract v3.

Parser input uses a transparent contract-v3 structural mask: open-class
argument/constraint words are normalized to @ent while function words and the
predicate token are preserved.  The mask is a grammar schema, not a semantic
answer table; the mapping from predicate verb to fine relation is learned.
"""

import torch
from torch import nn
from torch.nn import functional as F

from language093 import masked
from nexus028r8_model import encode_ngrams, token_shape
from model110 import Base110, ROLES, encode_source, realize_semantic
from corpus132 import (
    CONSTRAINT_ATTRIBUTES, INTENTS, POLARITIES, RELATIONS, STRUCTURES,
    TEMPLATES, combo, tokenize,
)


PLACEHOLDERS = ('{owner}', '{item}', '{qty}', '{verb}', '{type}', '{color}')


def _template_function_words():
    words = set()
    for _relation, _intent, _structure, _polarity, pattern, _colored in TEMPLATES:
        text = pattern
        for placeholder in PLACEHOLDERS:
            text = text.replace(placeholder, ' ')
        words.update(tokenize(text))
    return frozenset(words)


FUNCTION_WORDS = _template_function_words()
BASE_CONTROLS132 = (
    '@pad', '@unk', '@start', '@end', '@none', '@constraint',
    *CONSTRAINT_ATTRIBUTES,
    '@intent', '@relation', '@structure', '@polarity',
    '@owner', '@item', '@quantity',
)
FACTORS132 = (
    ('intent', INTENTS),
    ('relation', RELATIONS),
    ('structure', STRUCTURES),
    ('polarity', POLARITIES),
)


def combo_token(index):
    return f'@combo{index}'


def build_vocabulary(rows, combos):
    controls = list(BASE_CONTROLS132) + [
        *INTENTS, *RELATIONS, *STRUCTURES, *POLARITIES,
        *[combo_token(i) for i in range(len(combos))],
    ]
    words = set()
    for row in rows:
        words.update(tokenize(row['text']))
    return [*controls, *sorted(words - set(controls))]


def constraint_values(row):
    raw = row.get('constraints') or {}
    return {attr: (raw.get(attr) if raw.get(attr) not in (None, '@none') else None)
            for attr in CONSTRAINT_ATTRIBUTES}


def semantic_key(row):
    return (
        row['intent'], row['relation'], row['structure'], row['polarity'],
        row['owner'], row['item'], row['quantity'],
        tuple((attr, constraint_values(row)[attr]) for attr in CONSTRAINT_ATTRIBUTES),
    )


def entity_vocabulary(rows):
    words = set()
    for row in rows:
        for role in ROLES:
            value = row.get(role)
            if value and value != '@none':
                words.update(tokenize(value))
        for value in constraint_values(row).values():
            if value is not None:
                words.update(tokenize(value))
    return sorted(words)


def _summary(prediction):
    if not prediction:
        return None
    out = {key: prediction.get(key) for key in
           ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')}
    out['constraints'] = constraint_values(prediction)
    return out


def mask_positions132(raw_tokens):
    """Structural mask for contract-v3 surfaces; gold never enters this."""
    predicate = set()
    numeric = [index for index, word in enumerate(raw_tokens) if word.isdigit()]
    if len(numeric) == 1:
        quantity_index = numeric[0]
        if quantity_index > 0:
            candidate = raw_tokens[quantity_index - 1]
            if candidate not in FUNCTION_WORDS and not candidate.startswith('@'):
                predicate.add(quantity_index - 1)
    elif not numeric:
        for index in range(len(raw_tokens) - 1, -1, -1):
            word = raw_tokens[index]
            if word not in FUNCTION_WORDS and not word.startswith('@'):
                predicate.add(index)
                break
    return {index for index, word in enumerate(raw_tokens)
            if index not in predicate
            and word not in FUNCTION_WORDS
            and not word.startswith('@')}


def encode_with_mask132(model, raw_tokens, mask_set):
    if not raw_tokens:
        raw_tokens = ['@none']
    encoded_tokens, id_values, shape_values = [], [], []
    for index, word in enumerate(raw_tokens):
        if index in mask_set:
            encoded_tokens.append('@ent')
            id_values.append(1)
            shape_values.append(1)
        else:
            encoded_tokens.append(word)
            id_values.append(model.ids.get(word, 1))
            shape_values.append(token_shape(word))
    ids = torch.tensor([id_values], device=model.device)
    shapes = torch.tensor([shape_values], device=model.device)
    grams, offsets = encode_ngrams([encoded_tokens], len(encoded_tokens),
                                   model.device)
    context = torch.zeros((1, model.net.academy_dim), device=model.device)
    memory, pad = model.net.encode(ids, shapes, grams, offsets, context)
    return raw_tokens, memory, pad


def encode_parse_structural(model, raw_tokens):
    return encode_with_mask132(model, raw_tokens, mask_positions132(raw_tokens))


def encode_parse_entity(model, raw_tokens):
    mask_set = {index for index, word in enumerate(raw_tokens)
                if word in model.entity_words}
    return encode_with_mask132(model, raw_tokens, mask_set)


def _parse_with_encoder(model, text, encode_fn):
    model.eval()
    with torch.no_grad():
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_fn(model, raw)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words],
            dtype=torch.bool, device=model.device)
        ptr = (model.role_queries @ memory[0].T) * (model.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, model.none_logits[:, None]], dim=1)
        reps, _ = model.factor_representation(memory, pad)
        output = dict(text=text)
        for index, (key, labels) in enumerate(FACTORS132):
            output[key] = labels[int(model.heads[index](reps[index]).argmax())]
        for role_index, role in enumerate(ROLES):
            position = int(ptr[role_index].argmax())
            output[role] = '@none' if position == len(words) else words[position]
        constraint_reps, _, constraint_ptr = \
            model.constraint_representation(memory, pad)
        presence_logits = [
            head(constraint_reps[index])
            for index, head in enumerate(model.constraint_presence_heads)
        ]
        constraints = {}
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            present = int(presence_logits[index].argmax()) == 1
            if present:
                position = int(constraint_ptr[index].argmax())
                constraints[attr] = (words[position]
                                     if position < len(words) else None)
            else:
                constraints[attr] = None
        output['constraints'] = constraints
        return output


class Factor132(Base110):
    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        dim = self.net.dim
        width = self.net.academy_dim
        self.factor_queries = nn.Parameter(
            torch.randn(len(FACTORS132), dim) * 0.02)
        self.heads = nn.ModuleList([
            nn.Linear(dim, len(labels)) for _key, labels in FACTORS132
        ])
        self.factor_embeds = nn.ModuleList([
            nn.Embedding(len(labels), width) for _key, labels in FACTORS132
        ])
        self.constraint_queries = nn.Parameter(
            torch.randn(len(CONSTRAINT_ATTRIBUTES), dim) * 0.02)
        self.constraint_none_logits = nn.Parameter(
            torch.zeros(len(CONSTRAINT_ATTRIBUTES)))
        self.constraint_presence_heads = nn.ModuleList([
            nn.Linear(dim, 2) for _ in CONSTRAINT_ATTRIBUTES
        ])

    def parse_parts(self, text):
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_parse_structural(self, raw)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words], dtype=torch.bool, device=self.device)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, memory, pad, pooled, ptr

    def factor_representation(self, memory, pad):
        mask = ~pad[0]
        logits = (self.factor_queries @ memory[0].T) * (self.net.dim ** -0.5)
        logits = logits.masked_fill(~mask[None, :], -1e9)
        attention = F.softmax(logits, dim=-1)
        reps = attention @ memory[0]
        return reps, attention

    def constraint_representation(self, memory, pad):
        mask = ~pad[0]
        logits = (self.constraint_queries @ memory[0].T) * (self.net.dim ** -0.5)
        logits = logits.masked_fill(~mask[None, :], -1e9)
        attention = F.softmax(logits, dim=-1)
        reps = attention @ memory[0]
        ptr = torch.cat([logits, self.constraint_none_logits[:, None]], dim=1)
        return reps, attention, ptr

    def forward_parts(self, row):
        words, memory, pad, pooled, ptr = self.parse_parts(row['text'])
        reps, attention = self.factor_representation(memory, pad)
        logits = [head(reps[index]) for index, head in enumerate(self.heads)]
        losses = []
        for index, (key, labels) in enumerate(FACTORS132):
            target = labels.index(row[key])
            losses.append(F.cross_entropy(
                logits[index][None],
                torch.tensor([target], device=self.device)))
        losses.extend(self.role_losses(words, ptr, row))
        constraint_reps, constraint_attention, constraint_ptr = \
            self.constraint_representation(memory, pad)
        presence_logits = [
            head(constraint_reps[index])
            for index, head in enumerate(self.constraint_presence_heads)
        ]
        gold_constraints = constraint_values(row)
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            value = gold_constraints[attr]
            present = 1 if value is not None else 0
            losses.append(F.cross_entropy(
                presence_logits[index][None],
                torch.tensor([present], device=self.device)))
            logp = F.log_softmax(constraint_ptr[index], dim=-1)
            if value is None:
                losses.append(-logp[len(words)])
            else:
                positions = [pos for pos, word in enumerate(words)
                             if word == value]
                if positions:
                    losses.append(-torch.logsumexp(logp[positions], dim=0))
                else:
                    losses.append(-logp[len(words)])
        return dict(
            loss=torch.stack(losses).mean(), reps=reps,
            constraint_reps=constraint_reps,
            constraint_attention=constraint_attention,
            logits=logits, constraint_logits=presence_logits,
            constraint_ptr=constraint_ptr)

    def forward_loss(self, row):
        return self.forward_parts(row)['loss']

    def factor_context(self, row):
        parts = []
        for index, (key, labels) in enumerate(FACTORS132):
            value = torch.tensor([labels.index(row[key])], device=self.device)
            parts.append(self.factor_embeds[index](value))
        return torch.stack(parts, dim=0).sum(dim=0)

    def semantic_tokens(self, row):
        values = constraint_values(row)
        tokens = ['@intent', row['intent'], '@relation', row['relation'],
                  '@structure', row['structure'], '@polarity', row['polarity'],
                  '@owner', row['owner'], '@item', row['item'],
                  '@quantity', row['quantity']]
        for attr in CONSTRAINT_ATTRIBUTES:
            value = values[attr]
            tokens.extend(['@constraint', attr,
                           value if value is not None else '@none'])
        return tokens

    def parse_factors(self, text):
        return _parse_with_encoder(self, text, encode_parse_structural)

    def parse_factors_entity_mask(self, text):
        return _parse_with_encoder(self, text, encode_parse_entity)


def parse_metrics(model, rows, study_combos, encoder='structural'):
    model.eval()
    if encoder not in ('structural', 'entity_mask'):
        raise ValueError(f'Unknown parse encoder: {encoder}')
    parse_with = (model.parse_factors if encoder == 'structural'
                  else model.parse_factors_entity_mask)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    counts = dict(total=len(rows), intent=0, relation=0, structure=0,
                  polarity=0, arguments=0, parse_exact=0,
                  constraints_exact=0, novel_total=0, novel_parse_exact=0,
                  seen_total=0, seen_parse_exact=0)
    confusions = {key: {} for key in factor_keys}
    attribute_stats = {
        attr: dict(total=0, correct=0, present_total=0, present_correct=0,
                   absent_total=0, absent_correct=0)
        for attr in CONSTRAINT_ATTRIBUTES
    }
    by_relation = {}
    errors = []
    for row in rows:
        predicted = parse_with(row['text'])
        gold = dict(row)
        novel = combo(gold) not in study_combos
        for key in factor_keys:
            counts[key] += int(predicted[key] == gold[key])
            bucket = confusions[key].setdefault(gold[key], {})
            pred_value = predicted[key]
            bucket[pred_value] = bucket.get(pred_value, 0) + 1
        args_ok = all(predicted[role] == gold[role] for role in ROLES)
        counts['arguments'] += int(args_ok)
        gold_constraints = constraint_values(gold)
        pred_constraints = constraint_values(predicted)
        constraints_ok = all(pred_constraints[attr] == gold_constraints[attr]
                             for attr in CONSTRAINT_ATTRIBUTES)
        counts['constraints_exact'] += int(constraints_ok)
        for attr in CONSTRAINT_ATTRIBUTES:
            stats = attribute_stats[attr]
            gold_value = gold_constraints[attr]
            pred_value = pred_constraints[attr]
            stats['total'] += 1
            stats['correct'] += int(gold_value == pred_value)
            if gold_value is None:
                stats['absent_total'] += 1
                stats['absent_correct'] += int(pred_value is None)
            else:
                stats['present_total'] += 1
                stats['present_correct'] += int(pred_value == gold_value)
        exact = semantic_key(predicted) == semantic_key(gold)
        counts['parse_exact'] += int(exact)
        if novel:
            counts['novel_total'] += 1
            counts['novel_parse_exact'] += int(exact)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
        rel_bucket = by_relation.setdefault(
            gold['relation'], dict(total=0, parse_exact=0, relation_correct=0,
                                    relation_rate=0.0, parse_exact_rate=0.0))
        rel_bucket['total'] += 1
        rel_bucket['parse_exact'] += int(exact)
        rel_bucket['relation_correct'] += int(
            predicted['relation'] == gold['relation'])
        if not exact and len(errors) < 16:
            errors.append(dict(
                text=row['text'],
                gold=_summary(gold), predicted=_summary(predicted)))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'constraints_exact'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = (
        counts['novel_parse_exact'] / max(1, counts['novel_total']))
    counts['seen_parse_exact_rate'] = (
        counts['seen_parse_exact'] / max(1, counts['seen_total']))
    for bucket in by_relation.values():
        bucket['parse_exact_rate'] = bucket['parse_exact'] / max(1, bucket['total'])
        bucket['relation_rate'] = bucket['relation_correct'] / max(1, bucket['total'])
    counts['confusions'] = confusions
    counts['by_relation'] = by_relation
    counts['attribute_stats'] = attribute_stats
    counts['errors_examples'] = errors
    counts['encoder'] = encoder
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
def beam_realize132(model, row, width=16, max_len=32):
    model.eval()
    source = model.semantic_tokens(row)
    if source is None:
        return []
    context = model.factor_context(row)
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
    candidates, seen = [], set()
    for ids, score in pool:
        tokens = _decode_ids(model, words, ids)
        key = tuple(tokens)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(dict(
            tokens=tokens, text=' '.join(tokens), score=float(score),
            terminated=bool(ids and ids[-1] == end_id)))
        if len(candidates) >= width:
            break
    return candidates


def _lexeme_preserved(row, tokens):
    lexical = row.get('lexical_verb')
    return bool(lexical) and lexical in tokens


@torch.no_grad()
def greedy_evaluate(model, rows, study_combos):
    model.eval()
    details = parse_metrics(model, rows, study_combos, encoder='structural')
    counts = dict(
        realize_semantic=0, realize_lexeme_preserved=0, realize_exact_text=0,
        novel_realize_semantic=0, novel_realize_lexeme_preserved=0,
        novel_realize_exact_text=0, seen_realize_semantic=0,
        seen_realize_lexeme_preserved=0, seen_realize_exact_text=0)
    for row in rows:
        gold = dict(row)
        novel = combo(gold) not in study_combos
        tokens = realize_semantic(model, gold)
        text = ' '.join(tokens)
        pred = model.parse_factors(text) if text else None
        semantic_ok = bool(pred) and semantic_key(pred) == semantic_key(gold)
        lexeme_ok = _lexeme_preserved(gold, tokens)
        exact_text = tokens == tokenize(gold['text'])
        counts['realize_semantic'] += int(semantic_ok)
        counts['realize_lexeme_preserved'] += int(lexeme_ok)
        counts['realize_exact_text'] += int(exact_text)
        prefix = 'novel_' if novel else 'seen_'
        counts[prefix + 'realize_semantic'] += int(semantic_ok)
        counts[prefix + 'realize_lexeme_preserved'] += int(lexeme_ok)
        counts[prefix + 'realize_exact_text'] += int(exact_text)
    details.update(counts)
    for key in ('realize_semantic', 'realize_lexeme_preserved',
                'realize_exact_text'):
        details[key + '_rate'] = counts[key] / max(1, details['total'])
        details['novel_' + key + '_rate'] = (
            counts['novel_' + key] / max(1, details['novel_total']))
        details['seen_' + key + '_rate'] = (
            counts['seen_' + key] / max(1, details['seen_total']))
    return details


@torch.no_grad()
def evaluate_beam132(model, parser, rows, study_combos, width=16, max_len=32):
    model.eval()
    parser.eval()
    variants = ('greedy', 'greedy_lexeme', 'greedy_exact_text',
                'beam_top_reverse', 'beam_verified', 'beam_lexeme_verified',
                'beam_oracle')
    buckets = {
        name: dict(seen=0, novel=0, seen_total=0, novel_total=0)
        for name in variants
    }
    records, novel_details = [], []
    for index, row in enumerate(rows):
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
        greedy_exact = (bool(greedy_pred)
                        and semantic_key(greedy_pred) == semantic_key(gold))
        greedy_lexeme = _lexeme_preserved(gold, greedy_tokens)
        greedy_exact_text = greedy_tokens == tokenize(gold['text'])
        evaluated = []
        for candidate in beam_realize132(model, row, width=width,
                                         max_len=max_len):
            text = candidate['text']
            pred = parser.parse_factors(text) if text else None
            exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
            lexeme = _lexeme_preserved(gold, candidate['tokens'])
            exact_text = candidate['tokens'] == tokenize(gold['text'])
            evaluated.append(dict(
                text=text, tokens=candidate['tokens'], score=candidate['score'],
                exact=exact, lexeme_preserved=lexeme, exact_text=exact_text,
                predicted=_summary(pred), terminated=candidate['terminated']))
        top_reverse = evaluated[0] if evaluated else None
        verified = next((item for item in evaluated if item['exact']), None)
        lexeme_verified = next(
            (item for item in evaluated
             if item['exact'] and item['lexeme_preserved']), None)
        flags = dict(
            greedy=greedy_exact,
            greedy_lexeme=bool(greedy_exact and greedy_lexeme),
            greedy_exact_text=greedy_exact_text,
            beam_top_reverse=bool(top_reverse and top_reverse['exact']),
            beam_verified=bool(verified),
            beam_lexeme_verified=bool(lexeme_verified),
            beam_oracle=any(item['exact'] for item in evaluated))
        for name, ok in flags.items():
            buckets[name]['novel' if novel else 'seen'] += int(ok)
        record = dict(
            id=row.get('id') or row.get('source_id') or f'row-{index:04d}',
            text=row['text'], gold_text=gold['text'],
            relation=gold['relation'], lexical_verb=gold.get('lexical_verb'),
            structure=gold['structure'], polarity=gold['polarity'],
            novel=novel, greedy_text=greedy_text,
            greedy_prediction=_summary(greedy_pred) if greedy_pred else None,
            greedy_exact=greedy_exact,
            greedy_lexeme_preserved=greedy_lexeme,
            greedy_exact_text=greedy_exact_text,
            top_beam_text=(top_reverse['text'] if top_reverse else None),
            top_beam_exact=bool(top_reverse and top_reverse['exact']),
            beam_lexeme_verified_text=(
                lexeme_verified['text'] if lexeme_verified else None),
            flags=flags)
        records.append(record)
        if novel and len(novel_details) < 24:
            novel_details.append(dict(
                id=record['id'], text=row['text'],
                gold=_summary(gold), relation=gold['relation'],
                greedy=dict(text=greedy_text, exact=greedy_exact,
                            lexeme_preserved=greedy_lexeme,
                            exact_text=greedy_exact_text),
                candidates=evaluated))
    for bucket in buckets.values():
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    return dict(realization=buckets, beam_width=width,
                records=records, novel_candidates=novel_details)
