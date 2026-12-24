"""NEXUS-028R8 bilingual neural transducer with character n-gram morphology and beam decoding.

Frozen-core language interface: no external LLM, no runtime answer lookup.
"""

import hashlib
import re

import torch
from torch import nn
from torch.nn import functional as F

import nexus028 as old
import nexus028r5 as typed


LIMIT = 128
NGRAM_BUCKETS = 4096
SHAPE_BUCKETS = 8
MAX_DECODE_TOKENS = 80


def token_shape(token):
    """Lexical surface shape bucket (0=pad, 1=marker, 2=number, 3=title, 4=upper, 5=lower, 6=punct, 7=other)."""
    if not token:
        return 0
    if token.startswith('@') or (token.startswith('<') and token.endswith('>')):
        return 1
    if token.isdigit():
        return 2
    if token.isalpha():
        if token.isupper():
            return 4
        if token[0].isupper():
            return 3
        return 5
    if all(not ch.isalnum() for ch in token):
        return 6
    return 7


def char_ngram_ids(token):
    """Deterministic hashed character 3-gram and 4-gram indices for open-vocabulary morphology."""
    if not token or token in old.SPECIAL:
        return [0]
    if token.startswith('@'):
        h = int.from_bytes(hashlib.blake2b(token.encode('utf-8'), digest_size=4).digest(), 'little')
        return [1 + (h % (NGRAM_BUCKETS - 1))]
    lowered = f'<{token.casefold()}>'
    grams = set()
    for n in (3, 4):
        if len(lowered) >= n:
            for i in range(len(lowered) - n + 1):
                grams.add(lowered[i:i + n])
    if not grams:
        grams.add(lowered)
    ids = []
    for g in sorted(grams):
        h = int.from_bytes(hashlib.blake2b(g.encode('utf-8'), digest_size=4).digest(), 'little')
        ids.append(1 + (h % (NGRAM_BUCKETS - 1)))
    return ids


def encode_ngrams(sources, max_len, device):
    """Pack character n-gram indices and offsets for nn.EmbeddingBag over (B * L) positions."""
    flat_ids = []
    offsets = []
    for src in sources:
        for pos in range(max_len):
            offsets.append(len(flat_ids))
            if pos < len(src):
                flat_ids.extend(char_ngram_ids(src[pos]))
            else:
                flat_ids.append(0)
    return (torch.tensor(flat_ids, dtype=torch.long, device=device),
            torch.tensor(offsets, dtype=torch.long, device=device))


class TransducerR8(nn.Module):
    """Shared encoder-decoder Transformer with char n-gram morphology, lexical shape, and pointer copy."""

    def __init__(self, vocab_size, dim=192, nhead=6, num_layers=3, ff_dim=512,
                 academy_dim=96, dropout=0.1):
        super().__init__()
        self.v = vocab_size
        self.dim = dim
        self.nhead = nhead
        self.num_layers = num_layers
        self.ff_dim = ff_dim
        self.academy_dim = academy_dim

        self.word = nn.Embedding(vocab_size, dim, padding_idx=0)
        self.ngrams = nn.EmbeddingBag(NGRAM_BUCKETS, dim, mode='mean', padding_idx=0)
        self.shape = nn.Embedding(SHAPE_BUCKETS, dim, padding_idx=0)
        self.pos = nn.Embedding(LIMIT + 1, dim)
        self.ac = nn.Linear(academy_dim, dim, bias=False)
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
        mem = self.encoder(self.enc_norm(raw), src_key_padding_mask=pad)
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


def pack_batch(vocab, rows, ac, device):
    """Build padded tensors for TransducerR8 including char n-grams and lexical shapes."""
    sources = [r['source'] for r in rows]
    targets = [vocab.target(r) for r in rows]
    L = max(len(src) for src in sources)
    T = max(len(t) for t in targets)
    s = torch.zeros(len(rows), L, dtype=torch.long)
    sh = torch.zeros(len(rows), L, dtype=torch.long)
    y = torch.zeros(len(rows), T, dtype=torch.long)
    gold = torch.zeros(len(rows), T, dtype=torch.long)
    for i, (src, tgt) in enumerate(zip(sources, targets)):
        s[i, :len(src)] = torch.tensor([vocab.sid(tok) for tok in src], dtype=torch.long)
        sh[i, :len(src)] = torch.tensor([token_shape(tok) for tok in src], dtype=torch.long)
        y[i, :len(tgt)] = torch.tensor([1] + tgt[:-1], dtype=torch.long)
        gold[i, :len(tgt)] = torch.tensor(tgt, dtype=torch.long)
    ng_ids, ng_off = encode_ngrams(sources, L, device)
    return s.to(device), sh.to(device), ng_ids, ng_off, ac.to(device), y.to(device), gold.to(device)


def forward_admissible_ids(prefix, source, vocab):
    """Return allowed output token/copy IDs for typed contract syntax (no answer selection)."""
    if not prefix:
        kinds = ('@quantity', '@class', '@math', '@road', '@research', '@reject')
        return [vocab.stoi[m] for m in kinds if m in vocab.stoi]
    if prefix[0] == '@reject':
        return [vocab.stoi['@end' if len(prefix) == 1 else '<eos>']]
    allowed = typed.admissible(prefix)
    if allowed is None:
        return None
    markers, pattern = allowed
    choices = [vocab.stoi[m] for m in markers if m in vocab.stoi]
    if pattern is not None:
        choices.extend(vocab.n + i for i, word in enumerate(source) if i and pattern.fullmatch(word))
    return choices


@torch.no_grad()
def greedy_batch(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS):
    """Fast batched greedy decoding for dev-set monitoring."""
    model.eval()
    out = []
    for i in range(0, len(rows), 24):
        chunk = rows[i:i + 24]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, ng_ids, ng_off, aa, _, _ = pack_batch(vocab, dummy, ac[i:i + 24], device)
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


@torch.no_grad()
def beam_decode(model, vocab, source, ac_vec, device, constrained_forward=False,
                beam_size=4, maxlen=MAX_DECODE_TOKENS):
    """Single-sequence beam search with optional forward typed-contract syntax mask."""
    model.eval()
    if len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, ng_ids, ng_off, aa, _, _ = pack_batch(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)

    reserved = {vocab.stoi[m] for m in ('<pad>', '<bos>', '<unk>')}
    all_valid = [i for i in range(vocab.n + len(source)) if i not in reserved]

    # Each beam: (score, token_ids, decoded_prefix, terminated)
    beams = [(0.0, [1], [], False)]
    completed = []

    for _ in range(maxlen):
        active = [b for b in beams if not b[3]]
        if not active:
            break
        # Batch active beams together for one decoder forward pass
        y = torch.tensor([b[1] for b in active], dtype=torch.long, device=device)
        mem_b = mem.expand(len(active), -1, -1)
        pad_b = pad.expand(len(active), -1)
        logp_batch = F.log_softmax(model.decode(mem_b, pad_b, y)[:, -1], dim=-1)

        candidates = []
        for idx_b, (score, ids, prefix, _) in enumerate(active):
            logp = logp_batch[idx_b]
            allowed = forward_admissible_ids(prefix, source, vocab) if constrained_forward else None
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
        norm_score, raw_score, best_prefix = completed[0]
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
