"""NEXUS-028R10: Conv-Transformer with pointer marginalization and R6-style draft refinement.

Key additions over 028R9 (immutable):
1. Strict span non-duplication for @quantity @lit slots (prevents duplicating a single leg).
2. Two-pass refinement (@refine) inspired by NEXUS-005R6 soft_corrupt:
   Pass 1 produces a coarse typed draft; Pass 2 attends over [input, '@draft', draft_tokens]
   with copy pointers strictly grounded in the original input span (copy_limit) to repair
   corrupted units, ops, dropped legs, or wrong query roles.
3. LIMIT = 180 for refined sequences while enforcing INPUT_LIMIT = 128 on raw human input
   (preserving recovery-controlled-length abstention on overly long inputs).
"""

import torch
from torch import nn
from torch.nn import functional as F

import nexus028r5 as typed
import nexus028r8_model as r8_model
import nexus028r9_model as r9_model


INPUT_LIMIT = 128
LIMIT = 180
MAX_DECODE_TOKENS = 80


class TransducerR10(nn.Module):
    """Regularized Conv-Transformer supporting @forward, @refine, and @reverse modes."""

    def __init__(self, vocab_size, dim=128, nhead=4, num_layers=2, ff_dim=384,
                 academy_dim=96, dropout=0.25):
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

        self.out = nn.Linear(dim, vocab_size)
        self.ptrq = nn.Linear(dim, dim, bias=False)
        self.ptrk = nn.Linear(dim, dim, bias=False)

    def encode(self, s, sh, ng_ids, ng_off, ac):
        B, L = s.shape
        pad = s.eq(0)
        pos = self.pos(torch.arange(L, device=s.device))[None]
        ng = self.ngrams(ng_ids, ng_off).view(B, L, self.dim)
        raw = self.word(s) + ng + self.shape(sh) + pos + self.ac(ac)[:, None]
        raw = raw.masked_fill(pad[:, :, None], 0.0)
        conv = F.gelu(self.local_conv(raw.transpose(1, 2)).transpose(1, 2))
        fused = self.enc_norm(raw + self.local_drop(conv))
        mem = self.encoder(fused, src_key_padding_mask=pad)
        return mem, pad

    def decode(self, mem, pad, y):
        pos = self.pos(torch.arange(y.shape[1], device=y.device))[None]
        base = self.word(y.clamp(max=self.v - 1))
        idx = (y - self.v).clamp(0, mem.shape[1] - 1)
        copyvec = mem.gather(1, idx[:, :, None].expand(-1, -1, self.dim))
        inp = self.dec_norm(torch.where(y[:, :, None] >= self.v, copyvec, base) + pos)
        mask = torch.triu(torch.ones(y.shape[1], y.shape[1], device=y.device, dtype=torch.bool), 1)
        d = self.decoder(inp, mem, tgt_mask=mask, tgt_key_padding_mask=y.eq(0), memory_key_padding_mask=pad)
        ptr = (self.ptrq(d) @ self.ptrk(mem).transpose(1, 2)) / (self.dim ** 0.5)
        ptr = ptr.masked_fill(pad[:, None], -1e4)
        return torch.cat((self.out(d), ptr), -1)

    def forward(self, s, sh, ng_ids, ng_off, ac, y):
        mem, pad = self.encode(s, sh, ng_ids, ng_off, ac)
        return self.decode(mem, pad, y)


def copy_span_limit(source):
    """For @refine rows, copies must ground in the original input span before '@draft'."""
    if source and source[0] == '@refine' and '@draft' in source:
        return source.index('@draft')
    return len(source)


def target_with_occurrences_r10(vocab, row):
    """Multi-occurrence pointer targets grounded strictly within copy_span_limit."""
    src = row['source']
    lim = copy_span_limit(src)
    tf_ids = []
    copy_positions = []
    in_ask = False
    for tok in row['target']:
        if isinstance(tok, str):
            if tok == '@ask':
                in_ask = True
            tf_ids.append(vocab.sid(tok))
            copy_positions.append(None)
        else:
            val = tok['copy']
            matches = [i for i in range(1, lim) if src[i] == val]
            if not matches:
                raise ValueError(f'Copy target {val!r} not found in grounded input span')
            chosen_pos = matches[-1] if in_ask else matches[0]
            tf_ids.append(vocab.n + chosen_pos)
            copy_positions.append(matches)
    tf_ids.append(2)
    copy_positions.append(None)
    return tf_ids, copy_positions


def pack_batch_r10(vocab, rows, ac, device, word_dropout=0.0, rng=None):
    """Pack batch for TransducerR10 with grounded copy masks and filler word dropout."""
    sources = [r['source'] for r in rows]
    parsed = [target_with_occurrences_r10(vocab, r) if r.get('target') else ([2], [None]) for r in rows]
    L = max(len(src) for src in sources)
    T = max(len(tf) for tf, _ in parsed)

    s = torch.zeros(len(rows), L, dtype=torch.long)
    sh = torch.zeros(len(rows), L, dtype=torch.long)
    y = torch.zeros(len(rows), T, dtype=torch.long)
    gold_vocab = torch.zeros(len(rows), T, dtype=torch.long)
    is_copy = torch.zeros(len(rows), T, dtype=torch.bool)
    copy_mask = torch.zeros(len(rows), T, L, dtype=torch.bool)

    for i, (row, (tf_ids, cpos)) in enumerate(zip(rows, parsed)):
        src = row['source']
        lim = copy_span_limit(src)
        copied_vals = {tok['copy'] for tok in row.get('target', []) if isinstance(tok, dict)}
        for pos, tok in enumerate(src):
            wid = vocab.sid(tok)
            if (word_dropout > 0.0 and rng is not None
                    and row.get('mode') in ('@forward', '@refine')
                    and 0 < pos < lim and not tok.startswith('@') and not tok.isdigit()
                    and tok not in copied_vals and tok.casefold() not in r9_model.KEEP_WORDS
                    and rng.random() < word_dropout):
                wid = 3  # <unk>
            s[i, pos] = wid
            sh[i, pos] = r8_model.token_shape(tok)
        y[i, :len(tf_ids)] = torch.tensor([1] + tf_ids[:-1], dtype=torch.long)
        for t, (tid, matches) in enumerate(zip(tf_ids, cpos)):
            if matches is None:
                gold_vocab[i, t] = tid
            else:
                is_copy[i, t] = True
                for m in matches:
                    copy_mask[i, t, m] = True

    ng_ids, ng_off = r8_model.encode_ngrams(sources, L, device)
    return (
        s.to(device), sh.to(device), ng_ids, ng_off, ac.to(device),
        y.to(device), gold_vocab.to(device), is_copy.to(device), copy_mask.to(device),
    )


@torch.no_grad()
def greedy_batch_r10(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS):
    """Fast batched greedy decoding for dev-set selection."""
    model.eval()
    out = []
    for i in range(0, len(rows), 24):
        chunk = rows[i:i + 24]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r10(vocab, dummy, ac[i:i + 24], device)
        mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)
        y = torch.ones(len(chunk), 1, dtype=torch.long, device=device)
        finished = [False] * len(chunk)
        scores = [[] for _ in chunk]
        for _ in range(maxlen):
            logp = F.log_softmax(model.decode(mem, pad, y)[:, -1], dim=-1)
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


def _forward_admissible_r10(prefix, ids, source, vocab, copy_lim):
    """Typed contract syntax mask with strict source-span conservation for @quantity @lit."""
    if not prefix:
        kinds = ('@quantity', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]
    allowed = typed.admissible(prefix)
    if allowed is None:
        return None
    markers, pattern = allowed
    used_lit = r9_model._used_quantity_copy_ids(prefix, ids, vocab.n)

    # If @quantity, only offer @lit when at least one unconsumed numeric token exists in input span!
    if prefix[0] == '@quantity' and '@lit' in markers:
        has_unused_num = any(
            (vocab.n + i) not in used_lit and typed.NATURAL.fullmatch(source[i])
            for i in range(1, copy_lim)
        )
        if not has_unused_num:
            markers = tuple(m for m in markers if m != '@lit')

    choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
    if pattern is not None:
        for i in range(1, copy_lim):
            if pattern.fullmatch(source[i]):
                tid = vocab.n + i
                if prefix[0] == '@quantity' and prefix[-1] == '@lit' and tid in used_lit:
                    continue
                choices.append(tid)
    return choices


@torch.no_grad()
def beam_decode_r10(model, vocab, source, ac_vec, device, constrained_forward=False,
                    beam_size=4, maxlen=MAX_DECODE_TOKENS):
    """Beam search with grounded copy_limit and strict @lit non-duplication."""
    model.eval()
    copy_lim = copy_span_limit(source)
    if copy_lim > INPUT_LIMIT or len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r10(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)

    reserved = {vocab.stoi[m] for m in ('<pad>', '<bos>', '<unk>')}
    all_valid = [i for i in range(vocab.n + copy_lim) if i not in reserved]

    beams = [(0.0, [1], [], False)]
    completed = []

    for _ in range(maxlen):
        active = [b for b in beams if not b[3]]
        if not active:
            break
        y = torch.tensor([b[1] for b in active], dtype=torch.long, device=device)
        mem_b = mem.expand(len(active), -1, -1)
        pad_b = pad.expand(len(active), -1)
        logp_batch = F.log_softmax(model.decode(mem_b, pad_b, y)[:, -1], dim=-1)

        candidates = []
        for idx_b, (score, ids, prefix, _) in enumerate(active):
            logp = logp_batch[idx_b]
            allowed = (
                _forward_admissible_r10(prefix, ids, source, vocab, copy_lim)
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
