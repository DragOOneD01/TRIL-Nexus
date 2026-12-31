"""NEXUS-166B real-language ConceptMemory projection model.

A fresh isolated token-level seq2seq model (same bounded scale as 164B) with a
learned TokenConceptProjection: contextual source token states are projected by
cosine attention into a learnable ConceptMemory of concept prototypes; the
concept context is fused as a residual into encoder memory before the decoder.
Source tokens are real ASDiv/MAWPS words/hybrid tokens (155A tokenizer); target
tokens are silver evidence-graph tokens (157A). All embeddings, projection and
concept prototypes are trained from scratch on the real train split only.
No historical checkpoint is modified.
"""

import copy
import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

import charmodel149fr1 as charbase
import extractor157a as extractor157
import tokenizer155a as tokmod

PAD, BOS, EOS, UNK = charbase.PAD, charbase.BOS, charbase.EOS, charbase.UNK


class TokenConceptProjection(nn.Module):
    """Learned token-state -> ConceptMemory projection + fused context."""

    def __init__(self, dim, num_concepts):
        super().__init__()
        self.dim = dim
        self.num_concepts = num_concepts
        self.prototypes = nn.Parameter(torch.randn(num_concepts, dim) * 0.1)
        self.token_query = nn.Linear(dim, dim)
        self.context_proj = nn.Linear(dim, dim)
        self.residual_scale = nn.Parameter(torch.tensor(0.2))
        self.log_temperature = nn.Parameter(torch.tensor(math.log(0.1)))

    def temperature(self):
        return torch.exp(self.log_temperature).clamp(min=0.02, max=5.0)

    def normalized_prototypes(self):
        return F.normalize(self.prototypes, dim=-1)

    def forward(self, hidden, mask):
        query = F.normalize(torch.tanh(self.token_query(hidden)), dim=-1)
        prototypes = self.normalized_prototypes()
        logits = torch.matmul(query, prototypes.t()) / self.temperature()
        logits = logits.masked_fill(mask.unsqueeze(-1), -1e9)
        attention = F.softmax(logits, dim=-1)
        live = (~mask).unsqueeze(-1).to(attention.dtype)
        attention = attention * live
        context = torch.matmul(attention, prototypes)
        projected = torch.tanh(self.context_proj(context))
        fused = hidden + self.residual_scale * projected
        return fused, attention

    def diversity_loss(self):
        prototypes = self.normalized_prototypes()
        gram = prototypes @ prototypes.t()
        count = prototypes.size(0)
        eye = torch.eye(count, device=prototypes.device,
                        dtype=prototypes.dtype)
        return ((gram - eye) ** 2).mean()


class ConceptMemorySeq2Seq(nn.Module):
    """Token-level seq2seq with learned token -> ConceptMemory projection."""

    def __init__(self, src_vocab_size, tgt_vocab_size, dim=192, heads=4,
                 layers=3, ff=512, dropout=0.2, max_len=256,
                 num_concepts=48):
        super().__init__()
        self.dim = dim
        self.num_concepts = num_concepts
        self.src_embed = nn.Embedding(src_vocab_size, dim, padding_idx=PAD)
        self.tgt_embed = nn.Embedding(tgt_vocab_size, dim, padding_idx=PAD)
        self.pos = nn.Embedding(max_len, dim)
        self.dropout = nn.Dropout(dropout)
        self.concept_memory = TokenConceptProjection(dim, num_concepts)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        dec_layer = nn.TransformerDecoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, layers)
        self.decoder = nn.TransformerDecoder(dec_layer, layers)
        self.out = nn.Linear(dim, tgt_vocab_size)

    def _embed(self, tokens, embed):
        length = tokens.size(1)
        positions = torch.arange(length, device=tokens.device)
        return self.dropout(embed(tokens) + self.pos(positions)[None])

    def encode(self, src):
        src_mask = src.eq(PAD)
        hidden = self.encoder(
            self._embed(src, self.src_embed),
            src_key_padding_mask=src_mask)
        memory, attention = self.concept_memory(hidden, src_mask)
        return memory, src_mask, attention

    def forward(self, src, tgt_in, return_concepts=False):
        memory, src_mask, attention = self.encode(src)
        tgt_mask = tgt_in.eq(PAD)
        tgt_len = tgt_in.size(1)
        causal = torch.triu(
            torch.ones(tgt_len, tgt_len, device=src.device,
                       dtype=torch.bool), diagonal=1)
        decoded = self.decoder(
            self._embed(tgt_in, self.tgt_embed), memory,
            tgt_mask=causal, tgt_key_padding_mask=tgt_mask,
            memory_key_padding_mask=src_mask)
        logits = self.out(decoded)
        if return_concepts:
            return logits, attention
        return logits

    @torch.no_grad()
    def generate_with_confidence(self, src, max_new=20):
        self.eval()
        memory, src_mask, _attention = self.encode(src)
        batch = src.size(0)
        current = torch.full((batch, 1), BOS, dtype=torch.long,
                             device=src.device)
        finished = torch.zeros(batch, dtype=torch.bool, device=src.device)
        logsum = torch.zeros(batch, dtype=torch.float, device=src.device)
        count = torch.zeros(batch, dtype=torch.float, device=src.device)
        for _ in range(max_new):
            length = current.size(1)
            causal = torch.triu(
                torch.ones(length, length, device=src.device,
                           dtype=torch.bool), diagonal=1)
            decoded = self.decoder(
                self._embed(current, self.tgt_embed), memory,
                tgt_mask=causal, memory_key_padding_mask=src_mask)
            logits = self.out(decoded[:, -1])
            log_probs = F.log_softmax(logits, dim=-1)
            nxt = logits.argmax(-1)
            active = ~finished
            chosen = log_probs.gather(1, nxt[:, None]).squeeze(1)
            logsum = torch.where(active, logsum + chosen, logsum)
            count = torch.where(active, count + 1.0, count)
            nxt = torch.where(finished, torch.full_like(nxt, EOS), nxt)
            current = torch.cat([current, nxt[:, None]], dim=1)
            finished = finished | nxt.eq(EOS)
            if bool(finished.all()):
                break
        confidence = torch.exp(logsum / count.clamp(min=1.0))
        return (current[:, 1:].cpu().tolist(),
                confidence.cpu().tolist())

    def generate(self, src, max_new=20):
        ids, _confidence = self.generate_with_confidence(src, max_new=max_new)
        return ids


def diagnose_concepts(model, src, device):
    """Aggregate ConceptMemory attention/prototype diagnostics (no raw text)."""
    model.eval()
    src = src.to(device)
    with torch.no_grad():
        _memory, mask, attention = model.encode(src)
        live = ~mask
        probabilities = attention[live]
        count = model.concept_memory.num_concepts
        if probabilities.numel() == 0:
            attention_stats = dict(tokens=0, mean_entropy=None,
                                   normalized_entropy=None,
                                   mean_max_weight=None,
                                   active_concepts_gt_uniform=0,
                                   usage_entropy=None)
        else:
            safe = probabilities.clamp_min(1e-12)
            entropy = -(safe * safe.log()).sum(dim=-1)
            usage = probabilities.mean(dim=0)
            usage_safe = usage.clamp_min(1e-12)
            usage_entropy = float(-(usage_safe * usage_safe.log()).sum().item())
            uniform = 1.0 / count
            attention_stats = dict(
                tokens=int(live.sum().item()),
                mean_entropy=float(entropy.mean().item()),
                normalized_entropy=float(
                    entropy.mean().item() / math.log(max(2, count))),
                mean_max_weight=float(
                    probabilities.max(dim=-1).values.mean().item()),
                active_concepts_gt_uniform=int(
                    (usage > uniform).sum().item()),
                active_concepts_gt_half_uniform=int(
                    (usage > 0.5 * uniform).sum().item()),
                max_concept_usage=float(usage.max().item()),
                usage_entropy=usage_entropy,
                usage_entropy_normalized=float(
                    usage_entropy / math.log(max(2, count))))
        prototypes = F.normalize(
            model.concept_memory.prototypes.detach().cpu().float(), dim=-1)
        gram = prototypes @ prototypes.t()
        off = gram[~torch.eye(count, dtype=torch.bool)]
        prototype_stats = dict(
            shape=list(prototypes.shape),
            effective_rank=float(
                torch.linalg.matrix_rank(prototypes).item()),
            mean_off_diagonal_cosine=float(off.mean().item()) if off.numel() else None,
            max_off_diagonal_cosine=float(off.max().item()) if off.numel() else None,
            temperature=float(model.concept_memory.temperature().item()),
            residual_scale=float(
                model.concept_memory.residual_scale.item()))
        return dict(attention=attention_stats, prototypes=prototype_stats,
                    num_concepts=count)


def concept_diagnostics(model, rows, token_index, device, max_rows=128):
    selected = list(rows[:max_rows])
    sequences = [tokmod.encode_tokens(row['question'], token_index)
                 for row in selected]
    width = max(1, max(len(sequence) for sequence in sequences))
    src = torch.full((len(sequences), width), PAD, dtype=torch.long)
    for index, sequence in enumerate(sequences):
        src[index, :len(sequence)] = torch.tensor(sequence, dtype=torch.long)
    result = diagnose_concepts(model, src, device)
    result['rows_used'] = len(selected)
    return result


def train_concept_extractor(train_rows, dev_rows, token_index, evidence_vocab,
                            evidence_index, device, checkpoint_path, steps=5000,
                            seed=166251, batch=32, eval_every=250, lr=0.0008,
                            warmup=300, min_lr=1e-5, weight_decay=0.01,
                            label_smoothing=0.05, patience_evals=6,
                            min_steps=500, dim=192, heads=4, layers=3,
                            ff=512, dropout=0.2, num_concepts=48,
                            diversity_weight=0.001):
    torch.manual_seed(seed)
    model = ConceptMemorySeq2Seq(
        len(token_index), len(evidence_vocab), dim=dim, heads=heads,
        layers=layers, ff=ff, dropout=dropout, max_len=256,
        num_concepts=num_concepts).to(device)
    initial_prototypes = model.concept_memory.prototypes.detach().cpu().clone()
    initial_query = model.concept_memory.token_query.weight.detach().cpu().clone()
    initial_src = model.src_embed.weight.detach().cpu().clone()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    min_lr_ratio = min_lr / max(lr, 1e-12)

    def lr_factor(step):
        if step <= warmup:
            return max(1e-3, step / float(max(1, warmup)))
        progress = (step - warmup) / float(max(1, steps - warmup))
        progress = min(1.0, max(0.0, progress))
        cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
        return min_lr_ratio + (1.0 - min_lr_ratio) * cosine

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_factor)
    src, tgt_in, tgt_out = extractor157.encode_batch(
        train_rows, token_index, evidence_index)
    dev_src, dev_tin, dev_tout = extractor157.encode_batch(
        dev_rows, token_index, evidence_index)
    dev_targets = [list(row['evidence_tokens']) for row in dev_rows]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    running_loss = 0.0
    running_count = 0
    best_score = best_loss = best_step = best_state = None
    no_improve = 0
    stopped_early = False
    stop_step = None
    stop_reason = None
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits, _attention = model(
            src[idx].to(device), tgt_in[idx].to(device),
            return_concepts=True)
        ce_loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=PAD, label_smoothing=label_smoothing)
        diversity = model.concept_memory.diversity_loss()
        loss = ce_loss + diversity_weight * diversity
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        running_loss += float(loss.item()) * len(idx)
        running_count += len(idx)
        if step % eval_every == 0 or step == steps:
            exact = extractor157._dev_exact(
                model, dev_src, dev_targets, evidence_vocab, device)
            score = exact / len(dev_targets)
            dev_loss = extractor157._dev_loss(
                model, dev_src, dev_tin, dev_tout, device)
            stats = diagnose_concepts(
                model, dev_src[:min(64, dev_src.size(0))], device)
            improved = (
                best_score is None
                or score > best_score + 1e-9
                or (abs(score - best_score) <= 1e-9
                    and dev_loss < best_loss - 1e-9))
            if improved:
                best_score = score
                best_loss = dev_loss
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                no_improve = 0
            else:
                no_improve += 1
            stop = bool(step >= min_steps
                        and no_improve >= patience_evals)
            if stop and stop_step is None:
                stop_step = step
                stopped_early = True
                stop_reason = (
                    f'dev_exact no improvement for {no_improve} evals')
            logs.append(dict(
                step=step, lr=optimizer.param_groups[0]['lr'],
                train_loss=running_loss / max(1, running_count),
                dev_exact=score, dev_loss=dev_loss, stopped=stop,
                concept_mean_entropy=stats['attention']['mean_entropy'],
                concept_mean_max_weight=stats['attention']['mean_max_weight'],
                concept_active_gt_uniform=stats['attention'][
                    'active_concepts_gt_uniform']))
            print(f'166B concept extractor step={step} '
                  f'lr={optimizer.param_groups[0]["lr"]:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_exact={score:.4f} dev_loss={dev_loss:.4f} '
                  f'concept_entropy={stats["attention"]["mean_entropy"]} '
                  f'concept_active={stats["attention"]["active_concepts_gt_uniform"]} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    checkpoint_path = Path(checkpoint_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        version='NEXUS-166B',
        architecture='NEXUS-166B ConceptMemorySeq2Seq',
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()},
        token_vocab=extractor157.token_vocab_from_index(token_index),
        evidence_vocab=list(evidence_vocab),
        dim=dim, heads=heads, layers=layers, ff=ff, dropout=dropout,
        max_len=256, num_concepts=num_concepts,
        training=dict(
            metric='dev_evidence_exact', target_score=1.0,
            patience=patience_evals, min_steps=min_steps,
            configured_steps=steps, observed_evaluations=len(logs),
            best_step=best_step, best_score=best_score, best_loss=best_loss,
            stopped_early=stopped_early, stop_step=stop_step,
            stop_reason=stop_reason,
            steps_saved=(steps - stop_step if stop_step is not None else 0)),
        seed=seed,
        diversity_weight=diversity_weight,
        concept_memory=dict(
            num_concepts=num_concepts,
            temperature=float(model.concept_memory.temperature().item()),
            residual_scale=float(
                model.concept_memory.residual_scale.item()),
            projection='normalized tanh(token_query(hidden)) cosine-attends to '
                       'normalized prototypes; context tanh(context_proj) fused '
                       'as residual into encoder memory'),
    ), checkpoint_path)
    deltas = dict(
        prototypes_l2=float(
            (model.concept_memory.prototypes.detach().cpu()
             - initial_prototypes).norm().item()),
        token_query_weight_l2=float(
            (model.concept_memory.token_query.weight.detach().cpu()
             - initial_query).norm().item()),
        src_embed_weight_l2=float(
            (model.src_embed.weight.detach().cpu()
             - initial_src).norm().item()))
    return dict(
        model=model, token_index=token_index,
        evidence_vocab=evidence_vocab, evidence_index=evidence_index,
        logs=logs, early_stop=dict(
            metric='dev_evidence_exact', target_score=1.0,
            patience=patience_evals, min_steps=min_steps,
            configured_steps=steps, observed_evaluations=len(logs),
            best_step=best_step, best_score=best_score, best_loss=best_loss,
            stopped_early=stopped_early, stop_step=stop_step,
            stop_reason=stop_reason,
            steps_saved=(steps - stop_step if stop_step is not None else 0)),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path),
        concept_memory_delta=deltas)


def load_concept_extractor(path, device):
    payload = torch.load(Path(path), map_location='cpu', weights_only=True)
    if (payload.get('version') != 'NEXUS-166B'
            or payload.get('architecture') != 'NEXUS-166B ConceptMemorySeq2Seq'):
        raise ValueError('Unexpected NEXUS-166B checkpoint ancestry')
    model = ConceptMemorySeq2Seq(
        len(payload['token_vocab']), len(payload['evidence_vocab']),
        dim=payload['dim'], heads=payload['heads'],
        layers=payload['layers'], ff=payload['ff'],
        dropout=payload['dropout'], max_len=payload.get('max_len', 256),
        num_concepts=payload['num_concepts']).to(device)
    model.load_state_dict(payload['model'], strict=True)
    model.eval()
    return model, payload


def selfcheck():
    torch.manual_seed(0)
    model = ConceptMemorySeq2Seq(
        12, 8, dim=16, heads=2, layers=1, ff=32, dropout=0.0,
        max_len=16, num_concepts=4)
    src = torch.tensor([[4, 5, 6, 0]], dtype=torch.long)
    tgt_in = torch.tensor([[1, 4, 5]], dtype=torch.long)
    logits, attention = model(src, tgt_in, return_concepts=True)
    loss = logits.mean() + model.concept_memory.diversity_loss()
    loss.backward()
    gradients = dict(
        prototype=bool(model.concept_memory.prototypes.grad is not None),
        query=bool(model.concept_memory.token_query.weight.grad is not None),
        src_embed=bool(model.src_embed.weight.grad is not None),
        context=bool(model.concept_memory.context_proj.weight.grad is not None))
    model.eval()
    ids, confidence = model.generate_with_confidence(src, max_new=4)
    raw = model(src, tgt_in)
    diagnostics = diagnose_concepts(model, src, 'cpu')
    live_sums = attention[0, :3].sum(dim=-1)
    checks = dict(
        forward_shape=bool(logits.shape == (1, 3, 8)),
        raw_forward_shape=bool(raw.shape == (1, 3, 8)),
        attention_shape=bool(attention.shape == (1, 4, 4)),
        attention_live_rows_sum_to_one=bool(
            torch.allclose(live_sums, torch.ones_like(live_sums),
                           atol=1e-5)),
        attention_padding_zero=bool(
            float(attention[0, 3].abs().sum().item()) == 0.0),
        gradients_exist=bool(all(gradients.values())),
        generate_shape=bool(
            isinstance(ids, list) and len(ids) == 1 and len(ids[0]) >= 1
            and isinstance(confidence, list) and len(confidence) == 1),
        diagnostics_ok=bool(
            diagnostics['attention']['tokens'] == 3
            and diagnostics['prototypes']['effective_rank'] <= 4),
        finite_loss=bool(torch.isfinite(loss).item()),
    )
    return dict(checks=checks, all_ok=all(checks.values()),
                gradients=gradients)
