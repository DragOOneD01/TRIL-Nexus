"""NEXUS-028R14: Pretrained DeBERTa-v3-small (non-LLM bidirectional encoder) + R6 Soft Feedback Decoder.

Uses microsoft/deberta-v3-small (44M params, MIT, NOT a generative LLM) purely as a
contextual English word encoder aligned 1-to-1 with TRIL source tokens via subword mean-pooling.
All reasoning, HLR reachability, VM arithmetic, verification, and memory stay 100% in frozen TRIL-Nexus.
"""

import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

import nexus028r8_model as r8_model
import nexus028r9_model as r9_model
import nexus028r13_model as r13_model
import nexus028r13r5 as r13r5


DEBERTA_ID = 'microsoft/deberta-v3-small'
LIMIT = 128
MAX_DECODE_TOKENS = 80

_TOKENIZER = None


def get_tokenizer():
    global _TOKENIZER
    if _TOKENIZER is None:
        _TOKENIZER = AutoTokenizer.from_pretrained(DEBERTA_ID, use_fast=True)
    return _TOKENIZER


def encode_deberta_words(sources, max_len, device):
    """Tokenize word-split English sources with DeBERTa fast tokenizer and build word-pooling map."""
    tok = get_tokenizer()
    fwd_indices = [i for i, s in enumerate(sources) if s and s[0] == '@forward' and len(s) > 1]
    if not fwd_indices:
        return None
    word_lists = [sources[i][1:] for i in fwd_indices]
    enc = tok(
        word_lists,
        is_split_into_words=True,
        padding=True,
        truncation=True,
        max_length=256,
        return_tensors='pt',
    )
    # Build mapping: for each sample in fwd_indices, map subword index -> TRIL source token index (1..L-1)
    B_fwd = len(fwd_indices)
    L_sub = enc['input_ids'].shape[1]
    word_map = torch.zeros(B_fwd, L_sub, dtype=torch.long)
    for bi in range(B_fwd):
        wids = enc.word_ids(batch_index=bi)
        for si, wid in enumerate(wids):
            if wid is not None and wid + 1 < max_len:
                word_map[bi, si] = wid + 1  # +1 because source[0] == '@forward'
    return {
        'fwd_indices': fwd_indices,
        'input_ids': enc['input_ids'].to(device),
        'attention_mask': enc['attention_mask'].to(device),
        'word_map': word_map.to(device),
    }


class DebertaTransducerR14(nn.Module):
    """DeBERTa-v3-small contextual English encoder + R6 Latent Soft Feedback typed decoder."""

    def __init__(self, vocab_size, dim=192, nhead=6, num_layers=2, ff_dim=512,
                 academy_dim=96, dropout=0.20, unfreeze_top_layers=3):
        super().__init__()
        self.v = vocab_size
        self.dim = dim
        self.nhead = nhead
        self.num_layers = num_layers
        self.ff_dim = ff_dim
        self.academy_dim = academy_dim
        self.dropout_rate = dropout
        self.unfreeze_top_layers = unfreeze_top_layers

        # Pretrained bidirectional English encoder (NOT a generative LLM)
        self.deberta = AutoModel.from_pretrained(DEBERTA_ID)
        deb_dim = self.deberta.config.hidden_size
        # Freeze embeddings + lower layers to preserve general English & fit 6GB VRAM comfortably
        for p in self.deberta.parameters():
            p.requires_grad = False
        total_layers = len(self.deberta.encoder.layer)
        for layer in self.deberta.encoder.layer[max(0, total_layers - unfreeze_top_layers):]:
            for p in layer.parameters():
                p.requires_grad = True
        if hasattr(self.deberta.encoder, 'rel_embeddings'):
            for p in self.deberta.encoder.rel_embeddings.parameters():
                p.requires_grad = True

        self.deb_proj = nn.Sequential(nn.Linear(deb_dim, dim), nn.LayerNorm(dim))
        self.word = nn.Embedding(vocab_size, dim, padding_idx=0)
        self.shape = nn.Embedding(r8_model.SHAPE_BUCKETS, dim, padding_idx=0)
        self.pos = nn.Embedding(LIMIT + 1, dim)
        self.ac = nn.Linear(academy_dim, dim, bias=False)
        self.enc_norm = nn.LayerNorm(dim)
        self.dec_norm = nn.LayerNorm(dim)

        # Lightweight 1-layer contextual adapter over fused [DeBERTa + word + shape + academy]
        enc_layer = nn.TransformerEncoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.adapter = nn.TransformerEncoder(enc_layer, 1, enable_nested_tensor=False)

        dec_layer = nn.TransformerDecoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.decoder = nn.TransformerDecoder(dec_layer, num_layers)

        # R6 Latent Soft Feedback refinement layer
        self.fb_proj = nn.Linear(dim, dim)
        self.fb_norm = nn.LayerNorm(dim)
        self.drop = nn.Dropout(dropout)
        refine_layer = nn.TransformerDecoderLayer(
            dim, nhead, ff_dim, dropout, batch_first=True, norm_first=True
        )
        self.refine_decoder = nn.TransformerDecoder(refine_layer, 1)

        self.out = nn.Linear(dim, vocab_size)
        self.ptrq = nn.Linear(dim, dim, bias=False)
        self.ptrk = nn.Linear(dim, dim, bias=False)

    def encode(self, s, sh, ac, deb_pack):
        B, L = s.shape
        pad = s.eq(0)
        pos = self.pos(torch.arange(L, device=s.device))[None]
        raw = self.word(s) + self.shape(sh) + pos + self.ac(ac)[:, None]

        if deb_pack is not None:
            out = self.deberta(
                input_ids=deb_pack['input_ids'],
                attention_mask=deb_pack['attention_mask'],
            ).last_hidden_state  # (B_fwd, L_sub, 768)
            proj = self.deb_proj(out)  # (B_fwd, L_sub, dim)
            wmap = deb_pack['word_map']  # (B_fwd, L_sub) in 0..L-1
            B_fwd = proj.shape[0]
            pooled = torch.zeros(B_fwd, L, self.dim, device=s.device, dtype=proj.dtype)
            counts = torch.zeros(B_fwd, L, 1, device=s.device, dtype=proj.dtype)
            valid = wmap.gt(0)
            idx_exp = wmap.unsqueeze(-1).expand(-1, -1, self.dim)
            pooled.scatter_add_(1, idx_exp, proj * valid.unsqueeze(-1))
            counts.scatter_add_(1, wmap.unsqueeze(-1), valid.unsqueeze(-1).to(proj.dtype))
            pooled = pooled / counts.clamp_min(1.0)
            for bi, orig_i in enumerate(deb_pack['fwd_indices']):
                raw[orig_i] = raw[orig_i] + pooled[bi]

        mem = self.adapter(self.enc_norm(raw), src_key_padding_mask=pad)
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

        d2_in = self.fb_norm(d1 + self.drop(F.gelu(self.fb_proj(soft_fb))))
        d2 = self.refine_decoder(d2_in, mem, tgt_mask=mask, tgt_key_padding_mask=tgt_pad, memory_key_padding_mask=pad)
        logits2 = self._project_logits(d2, mem, pad)
        return logits2, logits1

    def decode(self, mem, pad, y, corrupt_prob=0.0):
        logits2, _ = self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)
        return logits2

    def forward(self, s, sh, ac, deb_pack, y, corrupt_prob=0.0):
        mem, pad = self.encode(s, sh, ac, deb_pack)
        return self.decode_both(mem, pad, y, corrupt_prob=corrupt_prob)


def pack_batch_r14(vocab, rows, ac, device):
    sources = [r['source'] for r in rows]
    parsed = [r13_model._target_with_occ_r13(vocab, r) if r.get('target') else ([2], [None]) for r in rows]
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
        for pos, tok in enumerate(src):
            s[i, pos] = vocab.sid(tok)
            sh[i, pos] = r8_model.token_shape(tok)
        y[i, :len(tf_ids)] = torch.tensor([1] + tf_ids[:-1], dtype=torch.long)
        for t, (tid, matches) in enumerate(zip(tf_ids, cpos)):
            if matches is None:
                gold_vocab[i, t] = tid
            else:
                is_copy[i, t] = True
                for m in matches:
                    copy_mask[i, t, m] = True

    deb_pack = encode_deberta_words(sources, L, device)
    return (
        s.to(device), sh.to(device), ac.to(device), deb_pack,
        y.to(device), gold_vocab.to(device), is_copy.to(device), copy_mask.to(device),
    )


@torch.no_grad()
def greedy_batch_r14(model, vocab, rows, ac, device, maxlen=MAX_DECODE_TOKENS, corrupt_prob=0.0):
    model.eval()
    out = []
    for i in range(0, len(rows), 16):
        chunk = rows[i:i + 16]
        dummy = [dict(r, target=[]) for r in chunk]
        s, sh, aa, deb_pack, _, _, _, _ = pack_batch_r14(vocab, dummy, ac[i:i + 16], device)
        mem, pad = model.encode(s, sh, aa, deb_pack)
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
def beam_decode_r14(model, vocab, source, ac_vec, device, constrained_forward=False,
                    beam_size=4, maxlen=MAX_DECODE_TOKENS, use_coarse=False, corrupt_prob=0.0):
    model.eval()
    if len(source) > LIMIT:
        return {'tokens': [], 'terminated': False, 'reason': 'sequence exceeds bound', 'confidence': 0.0}
    row = {'source': source, 'target': [], 'mode': source[0], 'group': 'runtime'}
    s, sh, aa, deb_pack, _, _, _, _ = pack_batch_r14(vocab, [row], ac_vec, device)
    mem, pad = model.encode(s, sh, aa, deb_pack)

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
                r13r5.forward_admissible_v5(prefix, ids, source, vocab)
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
