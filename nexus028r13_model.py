"""NEXUS-028R13: spaCy morpho-syntactic Conv-Transformer with R6 Latent Soft Feedback.

Adds open-source Universal Dependencies POS + DEP + Lemma features (via spaCy en_core_web_sm,
CPU-only, non-LLM) to TransducerR11's proven Conv + R6 Soft Feedback architecture.
"""

import re
import spacy
import torch
from torch import nn
from torch.nn import functional as F

import nexus028 as old
import nexus028r5 as typed
import nexus028r8_model as r8_model
import nexus028r9_model as r9_model
import nexus028r10_model as r10_model
import nexus028r13_contract as contract


LIMIT = 128
MAX_DECODE_TOKENS = 80

POS_TAGS = (
    '<pad>', 'ADJ', 'ADP', 'ADV', 'AUX', 'CCONJ', 'DET', 'INTJ', 'NOUN', 'NUM',
    'PART', 'PRON', 'PROPN', 'PUNCT', 'SCONJ', 'SYM', 'VERB', 'X', 'SPACE', 'MARKER',
)
POS_STOI = {t: i for i, t in enumerate(POS_TAGS)}

DEP_TAGS = (
    '<pad>', 'ROOT', 'nsubj', 'nsubjpass', 'dobj', 'pobj', 'iobj', 'attr', 'acomp',
    'amod', 'advmod', 'aux', 'auxpass', 'cc', 'conj', 'det', 'prep', 'nummod',
    'compound', 'punct', 'mark', 'advcl', 'relcl', 'ccomp', 'xcomp', 'neg',
    'npadvmod', 'poss', 'quantmod', 'appos', 'OTHER', 'MARKER',
)
DEP_STOI = {t: i for i, t in enumerate(DEP_TAGS)}

_NLP = None
_SPACY_CACHE = {}


def get_nlp():
    global _NLP
    if _NLP is None:
        _NLP = spacy.load('en_core_web_sm', disable=['ner'])
    return _NLP


def spacy_align(source):
    """Return aligned (pos_ids, dep_ids, lemmas) matching every token in `source`.

    Cached by tuple(source) so training epochs have zero repeated spaCy CPU overhead.
    """
    key = tuple(source)
    cached = _SPACY_CACHE.get(key)
    if cached is not None:
        return cached

    n = len(source)
    pos_ids = [POS_STOI['MARKER']] * n
    dep_ids = [DEP_STOI['MARKER']] * n
    lemmas = list(source)

    if source and source[0] == '@forward' and n > 1:
        raw_tokens = source[1:]
        doc = get_nlp()(' '.join(raw_tokens))
        # Align spaCy tokens back to raw_tokens by character/token progression
        si = 0
        for idx, tok in enumerate(raw_tokens):
            p_id = POS_STOI['X']
            d_id = DEP_STOI['OTHER']
            lem = tok
            if tok.startswith('@'):
                p_id = POS_STOI['MARKER']
                d_id = DEP_STOI['MARKER']
            else:
                # Advance si until we find matching prefix/token
                while si < len(doc) and not doc[si].text.strip():
                    si += 1
                if si < len(doc):
                    sp = doc[si]
                    p_id = POS_STOI.get(sp.pos_, POS_STOI['X'])
                    d_id = DEP_STOI.get(sp.dep_, DEP_STOI['OTHER'])
                    lem = sp.lemma_ if sp.lemma_ else tok
                    # Consume all spaCy sub-tokens covered by `tok` (e.g. km/h -> km / h)
                    consumed = len(sp.text)
                    si += 1
                    while si < len(doc) and consumed < len(tok):
                        consumed += len(doc[si].text)
                        si += 1
            pos_ids[idx + 1] = p_id
            dep_ids[idx + 1] = d_id
            lemmas[idx + 1] = lem

    res = (pos_ids, dep_ids, lemmas)
    if len(_SPACY_CACHE) < 50000:
        _SPACY_CACHE[key] = res
    return res


def encode_ngrams_with_lemmas(sources, lemmas_list, max_len, device):
    """Compute character 3/4-gram EmbeddingBag over BOTH raw token and spaCy lemma."""
    flat_ids = []
    offsets = []
    for src, lems in zip(sources, lemmas_list):
        for pos in range(max_len):
            offsets.append(len(flat_ids))
            if pos < len(src):
                ids = r8_model.char_ngram_ids(src[pos])
                if lems[pos] and lems[pos].casefold() != src[pos].casefold() and not src[pos].startswith('@'):
                    ids = sorted(set(ids) | set(r8_model.char_ngram_ids(lems[pos])))
                flat_ids.extend(ids)
            else:
                flat_ids.append(0)
    return (torch.tensor(flat_ids, dtype=torch.long, device=device),
            torch.tensor(offsets, dtype=torch.long, device=device))


class TransducerR13(nn.Module):
    """spaCy-enriched Conv-Transformer with R6 Latent Soft Feedback refinement."""

    def __init__(self, vocab_size, dim=128, nhead=4, num_layers=2, ff_dim=384,
                 academy_dim=96, dropout=0.20):
        super().__init__()
        self.v = vocab_size
        self.dim = dim
        self.nhead = nhead
        self.num_layers = num_layers
        self.ff_dim = ff_dim
        self.academy_dim = academy_dim
        self.dropout_rate = dropout

        self.word = nn.Embedding(vocab_size, dim, padding_idx=0)
        self.ngrams = nn.EmbeddingBag(r8_model.NGRAM_BUCKETS, dim, mode='mean', padding_idx=0)
        self.shape = nn.Embedding(r8_model.SHAPE_BUCKETS, dim, padding_idx=0)
        self.upos = nn.Embedding(len(POS_TAGS), dim, padding_idx=0)
        self.udep = nn.Embedding(len(DEP_TAGS), dim, padding_idx=0)
        self.pos = nn.Embedding(LIMIT + 1, dim)
        self.ac = nn.Linear(academy_dim, dim, bias=False)

        self.local_conv = nn.Conv1d(dim, dim, kernel_size=3, padding=1)
        self.local_drop = nn.Dropout(dropout)
        self.enc_norm = nn.LayerNorm(dim)
        self.dec_norm = nn.LayerNorm(dim)

        enc_layer = nn.TransformerEncoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        dec_layer = nn.TransformerDecoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.encoder = nn.TransformerEncoder(enc_layer, num_layers, enable_nested_tensor=False)
        self.decoder = nn.TransformerDecoder(dec_layer, num_layers)

        self.fb_proj = nn.Linear(dim, dim)
        self.fb_norm = nn.LayerNorm(dim)
        refine_layer = nn.TransformerDecoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.refine_decoder = nn.TransformerDecoder(refine_layer, 1)

        self.out = nn.Linear(dim, vocab_size)
        self.ptrq = nn.Linear(dim, dim, bias=False)
        self.ptrk = nn.Linear(dim, dim, bias=False)

    def encode(self, s, sh, up, ud, ng_ids, ng_off, ac):
        B, L = s.shape
        pad = s.eq(0)
        pos = self.pos(torch.arange(L, device=s.device))[None]
        ng = self.ngrams(ng_ids, ng_off).view(B, L, self.dim)
        raw = self.word(s) + ng + self.shape(sh) + self.upos(up) + self.udep(ud) + pos + self.ac(ac)[:, None]
        raw = raw.masked_fill(pad[:, :, None], 0.0)
        conv = F.gelu(self.local_conv(raw.transpose(1, 2)).transpose(1, 2))
        fused = self.enc_norm(raw + self.local_drop(conv))
        mem = self.encoder(fused, src_key_padding_mask=pad)
        return mem, pad

    def _project_logits(self, h, mem, pad):
        ptr = (self.ptrq(h) @ self.ptrk(mem).transpose(1, 2)) / (self.dim ** 0.5)
        ptr = ptr.masked_fill(pad[:, None], -1e4)
        return torch.cat((self.out(h), ptr), -1)

    def decode_both(self, mem, pad, y, corrupt_prob=0.0):
        B, T = y.shape
        L = mem.shape[1]
        pos = self.pos(torch.arange(T, device=y.device))[None]
        base = self.word(y.clamp(max=self.v - 1))
        idx = (y - self.v).clamp(0, L - 1)
        copyvec = mem.gather(1, idx[:, :, None].expand(-1, -1, self.dim))
        inp = self.dec_norm(torch.where(y[:, :, None] >= self.v, copyvec, base) + pos)
        mask = torch.triu(torch.ones(T, T, device=y.device, dtype=torch.bool), 1)
        tgt_pad = y.eq(0)

        d1 = self.decoder(inp, mem, tgt_mask=mask, tgt_key_padding_mask=tgt_pad, memory_key_padding_mask=pad)
        logits1 = self._project_logits(d1, mem, pad)

        probs1 = F.softmax(logits1, dim=-1)
        soft_fb = probs1[:, :, :self.v] @ self.word.weight + probs1[:, :, self.v:] @ mem

        if corrupt_prob > 0.0:
            corrupt_mask = (torch.rand(B, T, device=y.device) < corrupt_prob) & (~tgt_pad)
            if corrupt_mask.any():
                rand_pos = torch.randint(0, L, (B, T), device=y.device)
                rand_mem = mem.gather(1, rand_pos[:, :, None].expand(-1, -1, self.dim))
                soft_fb = torch.where(corrupt_mask[:, :, None], rand_mem, soft_fb)

        d2_in = self.fb_norm(d1 + self.local_drop(F.gelu(self.fb_proj(soft_fb))))
        d2 = self.refine_decoder(d2_in, mem, tgt_mask=mask, tgt_key_padding_mask=tgt_pad, memory_key_padding_mask=pad)
        logits2 = self._project_logits(d2, mem, pad)
        return logits2, logits1

    def decode(self, mem, pad, y, corrupt_prob=0.0):
        logits2, _ = self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)
        return logits2

    def forward(self, s, sh, up, ud, ng_ids, ng_off, ac, y, corrupt_prob=0.0):
        mem, pad = self.encode(s, sh, up, ud, ng_ids, ng_off, ac)
        return self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)


def _target_with_occ_r13(vocab, row):
    """Multi-occurrence copy targets (uses last occurrence after @ask/@ask_entity)."""
    src = row['source']
    tf_ids = []
    copy_positions = []
    in_ask = False
    for tok in row['target']:
        if isinstance(tok, str):
            if tok in ('@ask', '@ask_entity'):
                in_ask = True
            tf_ids.append(vocab.sid(tok))
            copy_positions.append(None)
        else:
            val = tok['copy']
            matches = [i for i, w in enumerate(src) if w == val]
            if not matches:
                raise ValueError(f'Copy target {val!r} not found in source')
            chosen_pos = matches[-1] if in_ask else matches[0]
            tf_ids.append(vocab.n + chosen_pos)
            copy_positions.append(matches)
    tf_ids.append(2)
    copy_positions.append(None)
    return tf_ids, copy_positions


def pack_batch_r13(vocab, rows, ac, device, word_dropout=0.0, rng=None):
    """Pack batch with spaCy POS/DEP/lemma features and multi-occurrence copy masks."""
    sources = [r['source'] for r in rows]
    parsed = [_target_with_occ_r13(vocab, r) if r.get('target') else ([2], [None]) for r in rows]
    aligned = [spacy_align(src) for src in sources]
    L = max(len(src) for src in sources)
    T = max(len(tf) for tf, _ in parsed)

    s = torch.zeros(len(rows), L, dtype=torch.long)
    sh = torch.zeros(len(rows), L, dtype=torch.long)
    up = torch.zeros(len(rows), L, dtype=torch.long)
    ud = torch.zeros(len(rows), L, dtype=torch.long)
    y = torch.zeros(len(rows), T, dtype=torch.long)
    gold_vocab = torch.zeros(len(rows), T, dtype=torch.long)
    is_copy = torch.zeros(len(rows), T, dtype=torch.bool)
    copy_mask = torch.zeros(len(rows), T, L, dtype=torch.bool)
    lemmas_list = []

    for i, (row, (tf_ids, cpos), (pos_ids, dep_ids, lems)) in enumerate(zip(rows, parsed, aligned)):
        src = row['source']
        lemmas_list.append(lems)
        copied_vals = {tok['copy'] for tok in row.get('target', []) if isinstance(tok, dict)}
        for pos, tok in enumerate(src):
            wid = vocab.sid(tok)
            if (word_dropout > 0.0 and rng is not None and row.get('mode') == '@forward'
                    and pos > 0 and not tok.startswith('@') and not tok.isdigit()
                    and tok not in copied_vals and tok.casefold() not in r9_model.KEEP_WORDS
                    and rng.random() < word_dropout):
                wid = 3
            s[i, pos] = wid
            sh[i, pos] = r8_model.token_shape(tok)
            up[i, pos] = pos_ids[pos]
            ud[i, pos] = dep_ids[pos]
        y[i, :len(tf_ids)] = torch.tensor([1] + tf_ids[:-1], dtype=torch.long)
        for t, (tid, matches) in enumerate(zip(tf_ids, cpos)):
            if matches is None:
                gold_vocab[i, t] = tid
            else:
                is_copy[i, t] = True
                for m in matches:
                    copy_mask[i, t, m] = True

    ng_ids, ng_off = encode_ngrams_with_lemmas(sources, lemmas_list, L, device)
    return (
        s.to(device), sh.to(device), up.to(device), ud.to(device), ng_ids, ng_off,
        ac.to(device), y.to(device), gold_vocab.to(device), is_copy.to(device), copy_mask.to(device),
    )


def _quantity_next_r13(tokens):
    """Up to 9 steps, supporting @calc:sub as well as add/mul/div."""
    index, depth, steps = 1, 0, 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == '@lit':
            if index == len(tokens):
                return (), typed.NATURAL
            index += 1
        if token in ('@lit', '@missing'):
            if index == len(tokens):
                return typed.UNIT_MARKERS, None
            index += 1
            depth += 1
            steps += 1
        elif token == '@out':
            if index == len(tokens):
                return typed.UNIT_MARKERS, None
            if index + 1 == len(tokens):
                return ('@end',), None
            return ('<eos>',), None
        else:
            depth -= 1
            steps += 1
    markers = []
    if steps < 9:
        if steps + depth + 1 <= 9:
            markers.extend(('@lit', '@missing'))
        if depth >= 2:
            markers.extend('@calc:' + op for op in contract.OPERATIONS)
    if depth == 1:
        markers.append('@out')
    return tuple(markers), None


def _attr_next_r13(tokens):
    """Typed syntax for @attr @fact <e> <p> ... @ask_entity <e> @end."""
    index, facts, asked = 1, 0, False
    while index < len(tokens):
        tok = tokens[index]
        index += 1
        if tok == '@end':
            return ('<eos>',), None
        if tok == '@fact':
            if len(tokens) - index < 2:
                return (), typed.LABEL
            index += 2
            facts += 1
        elif tok == '@ask_entity':
            if len(tokens) - index < 1:
                return (), typed.LABEL
            index += 1
            asked = True
        else:
            return (), None
    markers = []
    if facts < 8 and not asked:
        markers.append('@fact')
    if facts and not asked:
        markers.append('@ask_entity')
    if asked:
        markers.append('@end')
    return tuple(markers), None


def forward_admissible_r13(prefix, ids, source, vocab):
    """Typed contract syntax mask for @quantity (with @calc:sub), @attr, @class, @road, @math, @research, @reject."""
    if not prefix:
        kinds = ('@quantity', '@attr', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]
    if prefix[0] == '@quantity':
        allowed = _quantity_next_r13(prefix)
    elif prefix[0] == '@attr':
        allowed = _attr_next_r13(prefix)
    else:
        allowed = typed.admissible(prefix)
    if allowed is None:
        return None

    markers, pattern = allowed
    used_lit = r9_model._used_quantity_copy_ids(prefix, ids, vocab.n)

    if prefix[0] == '@quantity' and '@lit' in markers:
        has_unused_num = any(
            (vocab.n + i) not in used_lit and typed.NATURAL.fullmatch(source[i])
            for i in range(1, len(source))
        )
        if not has_unused_num:
            markers = tuple(m for m in markers if m != '@lit')

    choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
    if pattern is not None:
        for i in range(1, len(source)):
            if pattern.fullmatch(source[i]):
                tid = vocab.n + i
                if prefix[0] == '@quantity' and prefix[-1] == '@lit' and tid in used_lit:
                    continue
                choices.append(tid)
    return choices


@torch.no_grad()
def greedy_batch_r13(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS, corrupt_prob=0.0):
    model.eval()
    out = []
    for i in range(0, len(rows), 24):
        chunk = rows[i:i + 24]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, up, ud, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r13(vocab, dummy, ac[i:i + 24], device)
        mem, pad = model.encode(s, sh, up, ud, ng_ids, ng_off, aa)
        y = torch.ones(len(chunk), 1, dtype=torch.long, device=device)
        finished = [False] * len(chunk)
        scores = [[] for _ in chunk]
        for _ in range(maxlen):
            logp = F.log_softmax(model.decode(mem, pad, y, corrupt_prob=corrupt_prob)[:, -1], dim=-1)
            ids = logp.argmax(-1)
            for b, tok_id in enumerate(ids.tolist()):
                if not finished[b]:
                    scores[b].append(float(logp[b, tok_id].exp()))
                if tok_id == 2:
                    finished[b] = True
            y = torch.cat((y, ids[:, None]), dim=1)
            if all(finished):
                break
        for b, r in enumerate(chunk):
            ids = y[b, 1:].tolist()
            try:
                out.append({
                    'tokens': vocab.output(ids, r['source']),
                    'terminated': 2 in ids,
                    'confidence': min(scores[b], default=0.0),
                })
            except (IndexError, ValueError):
                out.append({'tokens': [], 'terminated': False, 'confidence': 0.0})
    return out


@torch.no_grad()
def beam_decode_r13(model, vocab, source, ac_vec, device, constrained_forward=False,
                    beam_size=4, maxlen=MAX_DECODE_TOKENS, use_coarse=False, corrupt_prob=0.0):
    model.eval()
    if len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, up, ud, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r13(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, up, ud, ng_ids, ng_off, aa)

    reserved = {vocab.stoi[m] for m in ('<pad>', '<bos>', '<unk>')}
    all_valid = [i for i in range(vocab.n + len(source)) if i not in reserved]

    beams = [(0.0, [1], [], False)]
    completed = []

    for _ in range(maxlen):
        active = [b for b in beams if not b[3]]
        if not active:
            break
        y = torch.tensor([b[1] for b in active], dtype=torch.long, device=device)
        mem_b = mem.expand(len(active), -1, -1)
        pad_b = pad.expand(len(active), -1)
        logits2, logits1 = model.decode_both(mem_b, pad_b, y, corrupt_prob=corrupt_prob)
        logits = logits1 if use_coarse else logits2
        logp_batch = F.log_softmax(logits[:, -1], dim=-1)

        candidates = []
        for idx_b, (score, ids, prefix, _) in enumerate(active):
            logp = logp_batch[idx_b]
            allowed = (
                forward_admissible_r13(prefix, ids, source, vocab)
                if constrained_forward else all_valid
            )
            if allowed is None:
                allowed = all_valid
            if not allowed:
                continue
            allowed_t = torch.tensor(allowed, dtype=torch.long, device=device)
            k = min(beam_size, len(allowed))
            top_vals, top_pos = torch.topk(logp[allowed_t], k)
            for val, pos in zip(top_vals.tolist(), top_pos.tolist()):
                tok_id = allowed[pos]
                new_score = score + val
                if tok_id == 2:
                    completed.append((new_score / max(1, len(prefix) + 1), new_score, prefix))
                else:
                    try:
                        tok_obj = vocab.output([tok_id], source)[0]
                    except (IndexError, ValueError):
                        continue
                    candidates.append((new_score, ids + [tok_id], prefix + [tok_obj], False))

        if not candidates:
            break
        candidates.sort(key=lambda x: x[0], reverse=True)
        beams = candidates[:beam_size]
        if len(completed) >= beam_size and completed[0][1] >= beams[0][0]:
            break

    if completed:
        completed.sort(key=lambda x: x[0], reverse=True)
        norm_score, _, best_prefix = completed[0]
        return {
            'tokens': best_prefix,
            'terminated': True,
            'confidence': float(torch.tensor(norm_score).exp().item()),
        }
    if beams:
        return {
            'tokens': beams[0][2],
            'terminated': False,
            'reason': 'decode budget exhausted',
            'confidence': 0.0,
        }
    return {'tokens': [], 'terminated': False, 'reason': 'no admissible token', 'confidence': 0.0}
