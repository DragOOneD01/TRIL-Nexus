"""NEXUS-028R11: Conv-Transformer with genuine R6-style Latent Soft Feedback & Recovery.

Directly implements the verified NEXUS-005R6 soft_corrupt principle in the bilingual decoder:
- Pass 1 (coarse decoder): produces logits1 over [vocab, copy_span].
- Soft Token Feedback (no argmax, no text concatenation):
    soft_fb = softmax(logits1)[:, :, :V] @ word.weight + softmax(logits1)[:, :, V:] @ mem
- Latent Corruption (training prob=0.25, stress prob=1.0): randomly replaces soft_fb positions
  with a mismatched memory/vocab embedding so Pass 2 learns genuine error recovery.
- Pass 2 (refinement decoder): fuses d1 + fb_proj(soft_fb) and re-attends to mem to produce logits2.
"""

import torch
from torch import nn
from torch.nn import functional as F

import nexus028r5 as typed
import nexus028r8_model as r8_model
import nexus028r9_model as r9_model
import nexus028r10_model as r10_model


LIMIT = 128
MAX_DECODE_TOKENS = 80


class TransducerR11(nn.Module):
    """Conv-Transformer with 2-stage R6 Latent Soft Feedback refinement."""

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

        # R6-style Soft Feedback fusion + second-stage refinement decoder layer
        self.fb_proj = nn.Linear(dim, dim)
        self.fb_norm = nn.LayerNorm(dim)
        refine_layer = nn.TransformerDecoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.refine_decoder = nn.TransformerDecoder(refine_layer, 1)

        # Shared output & pointer heads across coarse (Pass 1) and refined (Pass 2)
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

    def _project_logits(self, h, mem, pad):
        ptr = (self.ptrq(h) @ self.ptrk(mem).transpose(1, 2)) / (self.dim ** 0.5)
        ptr = ptr.masked_fill(pad[:, None], -1e4)
        return torch.cat((self.out(h), ptr), -1)

    def decode_both(self, mem, pad, y, corrupt_prob=0.0):
        """Return (refined_logits, coarse_logits) using continuous R6 Soft Feedback."""
        B, T = y.shape
        L = mem.shape[1]
        pos = self.pos(torch.arange(T, device=y.device))[None]
        base = self.word(y.clamp(max=self.v - 1))
        idx = (y - self.v).clamp(0, L - 1)
        copyvec = mem.gather(1, idx[:, :, None].expand(-1, -1, self.dim))
        inp = self.dec_norm(torch.where(y[:, :, None] >= self.v, copyvec, base) + pos)
        mask = torch.triu(torch.ones(T, T, device=y.device, dtype=torch.bool), 1)
        tgt_pad = y.eq(0)

        # Pass 1 (coarse)
        d1 = self.decoder(inp, mem, tgt_mask=mask, tgt_key_padding_mask=tgt_pad, memory_key_padding_mask=pad)
        logits1 = self._project_logits(d1, mem, pad)

        # Continuous expected embedding (R6 Soft Token Feedback: no argmax!)
        probs1 = F.softmax(logits1, dim=-1)
        vocab_exp = probs1[:, :, :self.v] @ self.word.weight
        copy_exp = probs1[:, :, self.v:] @ mem
        soft_fb = vocab_exp + copy_exp

        # R6 soft_corrupt: randomly corrupt intermediate soft_fb so Pass 2 learns real recovery
        if corrupt_prob > 0.0:
            corrupt_mask = (torch.rand(B, T, device=y.device) < corrupt_prob) & (~tgt_pad)
            if corrupt_mask.any():
                rand_pos = torch.randint(0, L, (B, T), device=y.device)
                rand_mem = mem.gather(1, rand_pos[:, :, None].expand(-1, -1, self.dim))
                soft_fb = torch.where(corrupt_mask[:, :, None], rand_mem, soft_fb)

        # Pass 2 (refinement: re-attends to mem with fused soft feedback)
        d2_in = self.fb_norm(d1 + self.local_drop(F.gelu(self.fb_proj(soft_fb))))
        d2 = self.refine_decoder(d2_in, mem, tgt_mask=mask, tgt_key_padding_mask=tgt_pad, memory_key_padding_mask=pad)
        logits2 = self._project_logits(d2, mem, pad)
        return logits2, logits1

    def decode(self, mem, pad, y, corrupt_prob=0.0):
        logits2, _ = self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)
        return logits2

    def forward(self, s, sh, ng_ids, ng_off, ac, y, corrupt_prob=0.0):
        mem, pad = self.encode(s, sh, ng_ids, ng_off, ac)
        return self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)


@torch.no_grad()
def greedy_batch_r11(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS, corrupt_prob=0.0):
    """Fast batched greedy decoding using Pass-2 refined logits."""
    model.eval()
    out = []
    for i in range(0, len(rows), 24):
        chunk = rows[i:i + 24]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, ng_ids, ng_off, aa, _, _, _, _ = r9_model.pack_batch_r9(vocab, dummy, ac[i:i + 24], device)
        mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)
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
def beam_decode_r11(model, vocab, source, ac_vec, device, constrained_forward=False,
                    beam_size=4, maxlen=MAX_DECODE_TOKENS, use_coarse=False, corrupt_prob=0.0):
    """Beam search with strict @lit non-duplication and selectable Pass-1/Pass-2 logits."""
    model.eval()
    if len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, ng_ids, ng_off, aa, _, _, _, _ = r9_model.pack_batch_r9(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, ng_ids, ng_off, aa)

    copy_lim = len(source)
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
        logits2, logits1 = model.decode_both(mem_b, pad_b, y, corrupt_prob=corrupt_prob)
        logits = logits1 if use_coarse else logits2
        logp_batch = F.log_softmax(logits[:, -1], dim=-1)

        candidates = []
        for idx_b, (score, ids, prefix, _) in enumerate(active):
            logp = logp_batch[idx_b]
            allowed = (
                r10_model._forward_admissible_r10(prefix, ids, source, vocab, copy_lim)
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
