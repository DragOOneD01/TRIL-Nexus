"""NEXUS-028R9 bilingual neural transducer with local Conv-Attention and pointer marginalization.

Key upgrades over 028R8 (without modifying any prior version):
1. Multi-occurrence pointer marginalization (logsumexp over all matching source positions)
   so @ask and repeated terms can point locally to the question span instead of premise pos 0.
2. Local Conv1d(k=3) residual before Transformer encoder to bind numbers to adjacent units
   and entities to adjacent roles.
3. Compact regularized architecture (dim=128, 2+2 layers, dropout=0.25) + filler word dropout
   during training to prevent template memorization.
4. Structural non-duplication of the exact same source span index across @quantity @lit slots.
"""

import torch
from torch import nn
from torch.nn import functional as F

import nexus028 as old
import nexus028r5 as typed
import nexus028r8_model as r8_model


LIMIT = r8_model.LIMIT
NGRAM_BUCKETS = r8_model.NGRAM_BUCKETS
SHAPE_BUCKETS = r8_model.SHAPE_BUCKETS
MAX_DECODE_TOKENS = r8_model.MAX_DECODE_TOKENS

# Lexical words preserved during filler word-dropout (units, quantifiers, interrogatives)
KEEP_WORDS = frozenset({
    'km', 'm', 'h', 'min', 'km/h', 'kilometre', 'kilometres', 'kilometer', 'kilometers',
    'metre', 'metres', 'meter', 'meters', 'hour', 'hours', 'minute', 'minutes', 'per',
    'speed', 'rate', 'distance', 'duration', 'time', 'total', 'combined', 'together',
    'sum', 'add', 'adds', 'plus', 'unknown', 'missing', 'not', 'yet', 'supplied', 'given',
    'provided', 'omitted', 'without', 'who', 'which', 'what', 'how', 'far', 'many', 'much',
    'long', 'is', 'are', 'as', 'and', 'then', 'next', 'after', 'in', 'at', 'for', 'of',
})


class TransducerR9(nn.Module):
    """Regularized Conv-Transformer encoder-decoder with char n-grams and pointer copy."""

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
        self.ngrams = nn.EmbeddingBag(NGRAM_BUCKETS, dim, mode='mean', padding_idx=0)
        self.shape = nn.Embedding(SHAPE_BUCKETS, dim, padding_idx=0)
        self.pos = nn.Embedding(LIMIT + 1, dim)
        self.ac = nn.Linear(academy_dim, dim, bias=False)

        # Local k=3 conv fuses adjacent tokens (e.g. "36 km", "45 minutes", "is the architect")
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


def target_with_occurrences(vocab, row):
    """Build decoder teacher-forcing IDs and multi-occurrence pointer masks for a row.

    For @ask copy targets (which appear in both premise and question), teacher-forcing
    uses the LAST occurrence (inside the question), while the loss marginalizes over ALL
    matching occurrences in source via logsumexp.
    """
    src = row['source']
    tf_ids = []
    copy_positions = []  # list of None (vocab target) or list[int] (all matching src indices)
    in_ask = False
    for tok in row['target']:
        if isinstance(tok, str):
            if tok == '@ask':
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
    tf_ids.append(2)  # <eos>
    copy_positions.append(None)
    return tf_ids, copy_positions


def pack_batch_r9(vocab, rows, ac, device, word_dropout=0.0, rng=None):
    """Pack batch with multi-occurrence copy masks and optional filler word dropout."""
    sources = [r['source'] for r in rows]
    parsed = [target_with_occurrences(vocab, r) if r.get('target') else ([2], [None]) for r in rows]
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
        copied_vals = {tok['copy'] for tok in row.get('target', []) if isinstance(tok, dict)}
        for pos, tok in enumerate(src):
            wid = vocab.sid(tok)
            # Apply filler word-dropout only on @forward training rows, never on numbers/units/copied words
            if (word_dropout > 0.0 and rng is not None and row.get('mode') == '@forward'
                    and pos > 0 and not tok.startswith('@') and not tok.isdigit()
                    and tok not in copied_vals and tok.casefold() not in KEEP_WORDS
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


def pointer_marginal_loss(logits, vocab_size, gold_vocab, is_copy, copy_mask, label_smoothing=0.05):
    """Exact cross-entropy with logsumexp marginalization over all matching copy positions."""
    logp = F.log_softmax(logits, dim=-1)  # (B, T, V + L)
    # 1. Vocab targets (ignore pad=0 and copy steps)
    vocab_mask = (~is_copy) & gold_vocab.ne(0)
    loss_sum = logits.new_tensor(0.0)
    count = 0

    if vocab_mask.any():
        v_logp = logp[vocab_mask]  # (Nv, V+L)
        v_gold = gold_vocab[vocab_mask]  # (Nv,)
        nll = -v_logp.gather(1, v_gold[:, None]).squeeze(1)
        if label_smoothing > 0.0:
            smooth = -v_logp[:, :vocab_size].mean(dim=-1)
            v_loss = (1.0 - label_smoothing) * nll + label_smoothing * smooth
        else:
            v_loss = nll
        loss_sum = loss_sum + v_loss.sum()
        count += int(vocab_mask.sum().item())

    # 2. Copy targets: log(sum_{pos in matches} P(copy pos))
    if is_copy.any():
        ptr_logp = logp[:, :, vocab_size:][is_copy]  # (Nc, L)
        cmask = copy_mask[is_copy]  # (Nc, L)
        masked_ptr = ptr_logp.masked_fill(~cmask, -1e9)
        c_nll = -torch.logsumexp(masked_ptr, dim=-1)
        loss_sum = loss_sum + c_nll.sum()
        count += int(is_copy.sum().item())

    return loss_sum / max(1, count)


@torch.no_grad()
def greedy_batch_r9(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS):
    """Fast batched greedy decoding for dev-set selection."""
    model.eval()
    out = []
    for i in range(0, len(rows), 24):
        chunk = rows[i:i + 24]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r9(vocab, dummy, ac[i:i + 24], device)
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


def _used_quantity_copy_ids(prefix, ids, vocab_n):
    """Return copy token IDs already consumed by @lit slots in a @quantity prefix."""
    if not prefix or prefix[0] != '@quantity':
        return set()
    used = set()
    for pos, tok in enumerate(prefix):
        if pos > 0 and prefix[pos - 1] == '@lit' and isinstance(tok, dict):
            # ids[pos + 1] corresponds to prefix[pos] because ids[0] == <bos>
            if pos + 1 < len(ids) and ids[pos + 1] >= vocab_n:
                used.add(ids[pos + 1])
    return used


@torch.no_grad()
def beam_decode_r9(model, vocab, source, ac_vec, device, constrained_forward=False,
                   beam_size=4, maxlen=MAX_DECODE_TOKENS):
    """Beam search with forward typed-contract syntax mask and @lit source-span non-duplication."""
    model.eval()
    if len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, ng_ids, ng_off, aa, _, _, _, _ = pack_batch_r9(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)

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
        logp_batch = F.log_softmax(model.decode(mem_b, pad_b, y)[:, -1], dim=-1)

        candidates = []
        for idx_b, (score, ids, prefix, _) in enumerate(active):
            logp = logp_batch[idx_b]
            allowed = r8_model.forward_admissible_ids(prefix, source, vocab) if constrained_forward else None
            if allowed is None:
                allowed = all_valid
            # Structural non-duplication: a single numeric span in the input cannot fill two @lit slots
            if constrained_forward and prefix and prefix[0] == '@quantity' and prefix[-1] == '@lit':
                used_lit = _used_quantity_copy_ids(prefix, ids, vocab.n)
                filtered = [a for a in allowed if a not in used_lit]
                if filtered:
                    allowed = filtered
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
