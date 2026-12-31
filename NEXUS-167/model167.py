"""NEXUS-167 staged real-language models.

Stage L: CharOrthography — character encoder trained on real train word spellings
         (masked-character denoising), frozen as a reusable competence.
Stage W: WordConceptModel — real-word token embeddings + frozen letter features
         -> learned token-state -> ConceptMemory (prototype) projection; learns
         silver equation-derived evidence-concept sets on real train questions.
Stage P/C: PhraseConceptSeq2Seq — frozen Stage W word encoder supplies memory to
         a trainable decoder; Stage P learns simple real phrases, Stage C learns
         composed phrases from Stage P with Academy-style safe-step/rollback,
         replay and KL/cosine distillation.

No raw text is stored in logs/artifacts; checkpoints contain model parameters
and tokenizer vocabularies only. No historical checkpoints are modified.
"""

import copy
import hashlib
import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

import charmodel149fr1 as charbase
import extractor157a as extractor157
import tokenizer155a as tokmod
import curriculum167 as curriculum

PAD, BOS, EOS, UNK = charbase.PAD, charbase.BOS, charbase.EOS, charbase.UNK
CHAR_PAD = 0
CHAR_MASK = 1
CHAR_SPECIALS = ['<pad>', '<mask>']


def build_char_vocab():
    chars = sorted(set(charbase.CHAR_SET))
    vocab = CHAR_SPECIALS + [ch for ch in chars if ch not in CHAR_SPECIALS]
    return vocab, {ch: index for index, ch in enumerate(vocab)}


def _normalize_word(word):
    return ''.join(ch for ch in str(word).casefold() if ch in charbase.CHAR_SET)


def _encode_chars(words, char_index, max_len=32):
    sequences = []
    for word in words:
        normalized = _normalize_word(word)
        sequence = [char_index.get(ch, 0) for ch in normalized][:max_len]
        sequences.append(sequence or [0])
    width = max(1, max(len(seq) for seq in sequences))
    ids = torch.zeros((len(sequences), width), dtype=torch.long)
    mask = torch.ones((len(sequences), width), dtype=torch.bool)
    for index, sequence in enumerate(sequences):
        ids[index, :len(sequence)] = torch.tensor(sequence, dtype=torch.long)
        mask[index, :len(sequence)] = False
    return ids, mask


class CharOrthography(nn.Module):
    def __init__(self, char_vocab_size, char_dim=64, hidden=64, emb_dim=32):
        super().__init__()
        self.char_dim = char_dim
        self.hidden = hidden
        self.embed = nn.Embedding(char_vocab_size, emb_dim, padding_idx=CHAR_PAD)
        self.gru = nn.GRU(emb_dim, hidden, batch_first=True, bidirectional=True)
        self.out = nn.Linear(2 * hidden, char_vocab_size)
        self.proj = nn.Linear(2 * hidden, char_dim)

    def forward(self, ids):
        mask = ids.ne(CHAR_PAD)
        hidden, _ = self.gru(self.embed(ids))
        logits = self.out(hidden)
        return logits, hidden, mask

    def encode_word_ids(self, ids):
        _logits, hidden, mask = self.forward(ids)
        weight = mask.unsqueeze(-1).to(hidden.dtype)
        pooled = (hidden * weight).sum(dim=1) / weight.sum(dim=1).clamp_min(1.0)
        return torch.tanh(self.proj(pooled))


def encode_word_strings(model, char_index, strings, device, batch_size=256):
    model.eval()
    vectors = []
    with torch.no_grad():
        for start in range(0, len(strings), batch_size):
            batch = strings[start:start + batch_size]
            ids, _mask = _encode_chars(batch, char_index)
            ids = ids.to(device)
            vectors.append(model.encode_word_ids(ids).detach().cpu())
    if not vectors:
        return torch.zeros((0, model.char_dim))
    return torch.cat(vectors, dim=0)


def token_string_for_char(key):
    if key.startswith('w:') or key.startswith('c:'):
        return key[2:]
    if key == '<num>':
        return '0'
    if key in ('<pad>', '<start>', '<end>', '<unk>'):
        return ''
    return key


def char_feature_table(char_model, char_index, token_vocab, device,
                       batch_size=256):
    strings = [token_string_for_char(key) for key in token_vocab]
    vectors = encode_word_strings(
        char_model, char_index, strings, device, batch_size=batch_size)
    # Empty strings (special tokens) stay zero vectors.
    for index, key in enumerate(token_vocab):
        if not _normalize_word(token_string_for_char(key)):
            vectors[index].zero_()
    return vectors


def _mask_batch(words, char_index, generator, mask_prob=0.25):
    ids, mask = _encode_chars(words, char_index)
    targets = torch.full_like(ids, -100)
    for row in range(ids.size(0)):
        length = int((~mask[row]).sum().item())
        if length <= 0:
            continue
        positions = [pos for pos in range(length)
                     if torch.rand(1, generator=generator).item() < mask_prob]
        if not positions:
            positions = [int(torch.randint(length, (1,), generator=generator).item())]
        for pos in positions:
            targets[row, pos] = ids[row, pos]
            ids[row, pos] = CHAR_MASK
    return ids, targets


def char_heldout_accuracy(model, char_index, words, device, max_words=256):
    if not words:
        return dict(total=0, correct=0, accuracy=None)
    selected = list(words[:max_words])
    ids, _mask = _encode_chars(selected, char_index)
    targets = torch.full_like(ids, -100)
    for row, word in enumerate(selected):
        normalized = _normalize_word(word)
        if not normalized:
            continue
        digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
        position = int(digest[:8], 16) % len(normalized)
        targets[row, position] = char_index.get(normalized[position], 0)
        ids[row, position] = CHAR_MASK
    model.eval()
    with torch.no_grad():
        logits, _hidden, _live = model(ids.to(device))
        predictions = logits.argmax(dim=-1).cpu()
    correct = 0
    total = 0
    for row in range(len(selected)):
        positions = (targets[row] >= 0).nonzero(as_tuple=False).flatten()
        for position in positions.tolist():
            total += 1
            correct += int(int(predictions[row, position])
                           == int(targets[row, position]))
    return dict(total=total, correct=correct,
                accuracy=(correct / total if total else None))


def train_char_stage(train_words, heldout_words, device, checkpoint_path,
                     steps=400, eval_every=50, seed=167001, batch=64,
                     char_dim=64, hidden=64, emb_dim=32, lr=0.002,
                     weight_decay=0.001, mask_prob=0.25, patience=4,
                     lr_floor=1e-4):
    torch.manual_seed(seed)
    char_vocab, char_index = build_char_vocab()
    model = CharOrthography(len(char_vocab), char_dim=char_dim,
                            hidden=hidden, emb_dim=emb_dim).to(device)
    initial_embed = model.embed.weight.detach().cpu().clone()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    generator = torch.Generator().manual_seed(seed)
    logs = []
    best_accuracy = None
    best_state = None
    best_optimizer = None
    best_step = None
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    stopped_early = False
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(len(train_words), (batch,),
                                generator=generator).tolist()
        words = [train_words[index] for index in indices]
        ids, targets = _mask_batch(
            words, char_index, generator, mask_prob=mask_prob)
        optimizer.zero_grad(set_to_none=True)
        logits, _hidden, _live = model(ids.to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            targets.to(device).reshape(-1), ignore_index=-100)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(words)
        running_count += len(words)
        if step % eval_every == 0 or step == steps:
            evaluated = char_heldout_accuracy(
                model, char_index, heldout_words, device)
            accuracy = evaluated['accuracy']
            improved = bool(
                best_accuracy is None or accuracy > best_accuracy + 1e-9)
            rollback = False
            if improved:
                best_accuracy = accuracy
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if (accuracy is not None and best_accuracy is not None
                        and accuracy < best_accuracy - 0.01
                        and best_state is not None
                        and current_lr * 0.5 >= lr_floor):
                    model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
            stop = bool(no_improve >= patience and step >= max(2 * eval_every, 100))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                heldout_char_accuracy=accuracy, rollback=rollback,
                stopped=stop))
            print(f'167 stage L step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'heldout_char_accuracy={accuracy} '
                  f'rollback={rollback} stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    final_eval = char_heldout_accuracy(
        model, char_index, heldout_words, device)
    early_stop = dict(
        metric='heldout_char_accuracy', best_score=best_accuracy,
        best_step=best_step, configured_steps=steps,
        observed_evaluations=len(logs), stopped_early=stopped_early,
        rollback_count=rollback_count, lr_halvings=lr_halvings,
        final_lr=current_lr)
    checkpoint_path = Path(checkpoint_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        version='NEXUS-167', stage='L',
        architecture='NEXUS-167 CharOrthography',
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()},
        char_vocab=char_vocab, char_dim=char_dim, hidden=hidden,
        emb_dim=emb_dim, training=early_stop, seed=seed,
        metrics=final_eval), checkpoint_path)
    delta = float((model.embed.weight.detach().cpu()
                   - initial_embed).norm().item())
    return dict(
        model=model, char_vocab=char_vocab, char_index=char_index,
        logs=logs, early_stop=early_stop, checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()),
        metrics=final_eval, embedding_delta_l2=delta)


def load_char_stage(path, device):
    payload = torch.load(Path(path), map_location='cpu', weights_only=True)
    if payload.get('version') != 'NEXUS-167' or payload.get('stage') != 'L':
        raise ValueError('Unexpected char checkpoint ancestry')
    model = CharOrthography(
        len(payload['char_vocab']), char_dim=payload['char_dim'],
        hidden=payload['hidden'], emb_dim=payload['emb_dim']).to(device)
    model.load_state_dict(payload['model'], strict=True)
    model.eval()
    return model, payload


class WordConceptMemory(nn.Module):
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
        raw_scores = torch.matmul(query, prototypes.t()) / self.temperature()
        masked_scores = raw_scores.masked_fill(mask.unsqueeze(-1), -1e9)
        attention = F.softmax(masked_scores, dim=-1)
        live = (~mask).unsqueeze(-1).to(attention.dtype)
        attention = attention * live
        context = torch.matmul(attention, prototypes)
        projected = torch.tanh(self.context_proj(context))
        fused = hidden + self.residual_scale * projected
        return fused, attention, masked_scores

    def diversity_loss(self):
        prototypes = self.normalized_prototypes()
        gram = prototypes @ prototypes.t()
        count = prototypes.size(0)
        eye = torch.eye(count, device=prototypes.device,
                        dtype=prototypes.dtype)
        return ((gram - eye) ** 2).mean()


class WordConceptModel(nn.Module):
    def __init__(self, vocab_size, char_dim, num_concepts, dim=192, heads=4,
                 layers=2, ff=384, dropout=0.15, max_len=160,
                 use_char_features=True):
        super().__init__()
        self.dim = dim
        self.char_dim = char_dim
        self.num_concepts = num_concepts
        self.max_len = max_len
        self.use_char_features = use_char_features
        self.token_embed = nn.Embedding(vocab_size, dim, padding_idx=PAD)
        self.char_proj = nn.Linear(char_dim, dim)
        self.char_scale = nn.Parameter(torch.tensor(0.2))
        self.register_buffer('char_features',
                             torch.zeros(vocab_size, char_dim))
        self.pos_embed = nn.Embedding(max_len, dim)
        self.dropout = nn.Dropout(dropout)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(enc_layer, layers)
        self.concept_memory = WordConceptMemory(dim, num_concepts)
        self.concept_bias = nn.Parameter(torch.zeros(num_concepts))

    def set_char_features(self, features):
        with torch.no_grad():
            if features.shape != self.char_features.shape:
                raise ValueError('char feature table shape mismatch')
            self.char_features.copy_(features.to(self.char_features.device))

    def _embed_source(self, src):
        embedding = self.token_embed(src)
        if self.use_char_features:
            chars = self.char_features[src]
        else:
            chars = torch.zeros_like(self.char_features[src])
        embedding = embedding + self.char_scale * self.char_proj(chars)
        positions = torch.arange(
            src.size(1), device=src.device).clamp_max(self.max_len - 1)
        return self.dropout(embedding + self.pos_embed(positions)[None])

    def encode_memory(self, src):
        mask = src.eq(PAD)
        hidden = self.encoder(
            self._embed_source(src), src_key_padding_mask=mask)
        fused, attention, _scores = self.concept_memory(hidden, mask)
        return fused, mask, attention

    def forward(self, src, return_details=False):
        mask = src.eq(PAD)
        hidden = self.encoder(
            self._embed_source(src), src_key_padding_mask=mask)
        fused, attention, scores = self.concept_memory(hidden, mask)
        pooled = scores.masked_fill(mask.unsqueeze(-1), -1e9).max(dim=1).values
        logits = pooled + self.concept_bias
        if return_details:
            return logits, dict(fused=fused, attention=attention,
                                scores=scores, mask=mask)
        return logits


def encode_source_rows(rows, token_index, max_src=160):
    sequences = [tokmod.encode_tokens(row['question'], token_index,
                                      max_src=max_src) for row in rows]
    width = max(1, max(len(sequence) for sequence in sequences))
    ids = torch.full((len(sequences), width), PAD, dtype=torch.long)
    for index, sequence in enumerate(sequences):
        ids[index, :len(sequence)] = torch.tensor(sequence, dtype=torch.long)
    return ids


def _concept_probabilities(model, src, device, batch_size=128):
    model.eval()
    outputs = []
    with torch.no_grad():
        for start in range(0, src.size(0), batch_size):
            chunk = src[start:start + batch_size].to(device)
            logits = model(chunk)
            outputs.append(torch.sigmoid(logits).cpu())
    return torch.cat(outputs, dim=0).tolist() if outputs else []


def evaluate_word_concepts(model, rows, token_index, device):
    src = encode_source_rows(rows, token_index)
    probabilities = _concept_probabilities(model, src, device)
    gold = [curriculum.concept_vector(row) for row in rows]
    metrics = curriculum.concept_metrics(gold, probabilities)
    attention_stats = _word_attention_stats(model, src, device)
    return dict(metrics=metrics, attention=attention_stats)


def _word_attention_stats(model, src, device, max_rows=128):
    model.eval()
    selected = src[:min(max_rows, src.size(0))].to(device)
    with torch.no_grad():
        _logits, details = model(selected, return_details=True)
        mask = details['mask']
        probabilities = details['attention'][~mask]
        count = model.num_concepts
        if probabilities.numel() == 0:
            attention_stats = dict(tokens=0, mean_entropy=None,
                                   normalized_entropy=None,
                                   mean_max_weight=None,
                                   active_concepts_gt_uniform=0)
        else:
            safe = probabilities.clamp_min(1e-12)
            entropy = -(safe * safe.log()).sum(dim=-1)
            usage = probabilities.mean(dim=0)
            uniform = 1.0 / count
            attention_stats = dict(
                tokens=int((~mask).sum().item()),
                mean_entropy=float(entropy.mean().item()),
                normalized_entropy=float(
                    entropy.mean().item() / math.log(max(2, count))),
                mean_max_weight=float(
                    probabilities.max(dim=-1).values.mean().item()),
                active_concepts_gt_uniform=int(
                    (usage > uniform).sum().item()),
                max_concept_usage=float(usage.max().item()))
        prototypes = F.normalize(
            model.concept_memory.prototypes.detach().cpu().float(), dim=-1)
        gram = prototypes @ prototypes.t()
        off = gram[~torch.eye(count, dtype=torch.bool)]
        return dict(
            attention=attention_stats,
            prototypes=dict(
                shape=list(prototypes.shape),
                effective_rank=float(
                    torch.linalg.matrix_rank(prototypes).item()),
                mean_off_diagonal_cosine=float(off.mean().item())
                if off.numel() else None,
                temperature=float(model.concept_memory.temperature().item()),
                residual_scale=float(model.concept_memory.residual_scale.item())))


def train_word_stage(train_rows, dev_rows, token_index, char_features,
                     char_dim, device, checkpoint_path, steps=700,
                     eval_every=100, seed=167101, batch=32, lr=0.001,
                     weight_decay=0.01, patience=5, dim=192, heads=4,
                     layers=2, ff=384, dropout=0.15, max_len=160,
                     num_concepts=len(curriculum.CONCEPT_LABELS),
                     use_char_features=True, char_checkpoint_sha=None,
                     lr_floor=1e-4):
    torch.manual_seed(seed)
    model = WordConceptModel(
        len(token_index), char_dim, num_concepts, dim=dim, heads=heads,
        layers=layers, ff=ff, dropout=dropout, max_len=max_len,
        use_char_features=use_char_features).to(device)
    model.set_char_features(char_features.to(device))
    initial_proto = model.concept_memory.prototypes.detach().cpu().clone()
    initial_query = (
        model.concept_memory.token_query.weight.detach().cpu().clone())
    initial_src = model.token_embed.weight.detach().cpu().clone()
    train_src = encode_source_rows(train_rows, token_index, max_src=max_len)
    dev_src = encode_source_rows(dev_rows, token_index, max_src=max_len)
    train_targets = torch.tensor(
        [curriculum.concept_vector(row) for row in train_rows],
        dtype=torch.float)
    dev_gold = [curriculum.concept_vector(row) for row in dev_rows]
    positives = train_targets.sum(dim=0)
    negatives = train_targets.size(0) - positives
    pos_weight = torch.clamp(
        negatives / positives.clamp_min(1.0), 1.0, 10.0).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    generator = torch.Generator().manual_seed(seed)
    logs = []
    best_score = None
    best_loss = None
    best_step = None
    best_state = None
    best_optimizer = None
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    stopped_early = False
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(
            len(train_rows), (min(batch, len(train_rows)),),
            generator=generator)
        src = train_src[indices].to(device)
        targets = train_targets[indices].to(device)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src)
        loss = criterion(logits, targets) + 0.001 * (
            model.concept_memory.diversity_loss())
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(indices)
        running_count += len(indices)
        if step % eval_every == 0 or step == steps:
            probabilities = _concept_probabilities(model, dev_src, device)
            dev_metrics = curriculum.concept_metrics(dev_gold, probabilities)
            score = dev_metrics['micro_f1'] or 0.0
            with torch.no_grad():
                dev_loss = float(criterion(
                    model(dev_src.to(device)),
                    torch.tensor(dev_gold, dtype=torch.float).to(device)
                ).item())
            improved = bool(
                best_score is None or score > best_score + 1e-9
                or (abs(score - best_score) <= 1e-9
                    and dev_loss < best_loss - 1e-9))
            rollback = False
            if improved:
                best_score = score
                best_loss = dev_loss
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if (best_state is not None
                        and (score < best_score - 0.01
                             or dev_loss > best_loss + 0.05)
                        and current_lr * 0.5 >= lr_floor):
                    model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
            stop = bool(no_improve >= patience and step >= max(2 * eval_every, 200))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                dev_loss=dev_loss, dev_micro_f1=score,
                dev_macro_f1=dev_metrics['macro_f1'],
                dev_exact_set=dev_metrics['exact_set_rate'],
                rollback=rollback, stopped=stop))
            print(f'167 stage W step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_loss={dev_loss:.4f} dev_micro_f1={score:.4f} '
                  f'rollback={rollback} stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    final_eval = evaluate_word_concepts(model, dev_rows, token_index, device)
    early_stop = dict(
        metric='dev_concept_micro_f1', best_score=best_score,
        best_loss=best_loss, best_step=best_step,
        configured_steps=steps, observed_evaluations=len(logs),
        stopped_early=stopped_early, rollback_count=rollback_count,
        lr_halvings=lr_halvings, final_lr=current_lr)
    checkpoint_path = Path(checkpoint_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        version='NEXUS-167', stage='W',
        architecture='NEXUS-167 WordConceptModel',
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()},
        token_vocab=extractor157.token_vocab_from_index(token_index),
        concept_labels=list(curriculum.CONCEPT_LABELS),
        char_dim=char_dim, dim=dim, heads=heads, layers=layers, ff=ff,
        dropout=dropout, max_len=max_len, num_concepts=num_concepts,
        use_char_features=bool(use_char_features),
        char_checkpoint_sha=char_checkpoint_sha,
        training=early_stop, seed=seed, metrics=final_eval), checkpoint_path)
    deltas = dict(
        prototypes_l2=float(
            (model.concept_memory.prototypes.detach().cpu()
             - initial_proto).norm().item()),
        token_query_weight_l2=float(
            (model.concept_memory.token_query.weight.detach().cpu()
             - initial_query).norm().item()),
        token_embed_weight_l2=float(
            (model.token_embed.weight.detach().cpu()
             - initial_src).norm().item()))
    return dict(
        model=model, logs=logs, early_stop=early_stop,
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()),
        metrics=final_eval, parameter_deltas=deltas)


def load_word_stage(path, device):
    payload = torch.load(Path(path), map_location='cpu', weights_only=True)
    if payload.get('version') != 'NEXUS-167' or payload.get('stage') != 'W':
        raise ValueError('Unexpected word checkpoint ancestry')
    model = WordConceptModel(
        len(payload['token_vocab']), payload['char_dim'],
        payload['num_concepts'], dim=payload['dim'],
        heads=payload['heads'], layers=payload['layers'],
        ff=payload['ff'], dropout=payload['dropout'],
        max_len=payload['max_len'],
        use_char_features=payload['use_char_features']).to(device)
    model.load_state_dict(payload['model'], strict=True)
    model.eval()
    return model, payload


class PhraseConceptSeq2Seq(nn.Module):
    def __init__(self, word_model, tgt_vocab_size, dim=192, heads=4,
                 layers=3, ff=512, dropout=0.2, max_len=64):
        super().__init__()
        self.word_model = word_model
        for parameter in self.word_model.parameters():
            parameter.requires_grad_(False)
        self.word_model.eval()
        self.dim = dim
        self.max_len = max_len
        self.tgt_embed = nn.Embedding(tgt_vocab_size, dim, padding_idx=PAD)
        self.pos = nn.Embedding(max_len, dim)
        self.dropout = nn.Dropout(dropout)
        dec_layer = nn.TransformerDecoderLayer(
            d_model=dim, nhead=heads, dim_feedforward=ff,
            dropout=dropout, batch_first=True, norm_first=True)
        self.decoder = nn.TransformerDecoder(dec_layer, layers)
        self.out = nn.Linear(dim, tgt_vocab_size)

    def _embed(self, tokens, embed):
        length = tokens.size(1)
        positions = torch.arange(length, device=tokens.device)
        return self.dropout(embed(tokens) + self.pos(positions)[None])

    def encode_memory(self, src):
        with torch.no_grad():
            memory, mask, _attention = self.word_model.encode_memory(src)
        return memory.detach(), mask

    def forward(self, src, tgt_in, return_hidden=False):
        memory, src_mask = self.encode_memory(src)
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
        if return_hidden:
            return logits, decoded
        return logits

    @torch.no_grad()
    def generate_with_confidence(self, src, max_new=64):
        self.eval()
        memory, src_mask = self.encode_memory(src)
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

    def generate(self, src, max_new=64):
        ids, _confidence = self.generate_with_confidence(
            src, max_new=max_new)
        return ids


def phrase_config_from_word(word_payload, evidence_vocab_size, dim=192,
                            heads=4, layers=3, ff=512, dropout=0.2,
                            max_len=64):
    return dict(
        word=dict(
            token_vocab=word_payload['token_vocab'],
            char_dim=word_payload['char_dim'],
            dim=word_payload['dim'], heads=word_payload['heads'],
            layers=word_payload['layers'], ff=word_payload['ff'],
            dropout=word_payload['dropout'],
            max_len=word_payload['max_len'],
            num_concepts=word_payload['num_concepts'],
            use_char_features=word_payload['use_char_features']),
        tgt_vocab_size=int(evidence_vocab_size),
        dim=dim, heads=heads, layers=layers, ff=ff, dropout=dropout,
        max_len=max_len)


def save_phrase_checkpoint(path, model, stage, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = dict(payload)
    record.update(
        version='NEXUS-167', stage=stage,
        architecture='NEXUS-167 PhraseConceptSeq2Seq',
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()})
    torch.save(record, path)


def load_phrase_checkpoint(path, device):
    payload = torch.load(Path(path), map_location='cpu', weights_only=True)
    if payload.get('version') != 'NEXUS-167':
        raise ValueError('Unexpected phrase checkpoint ancestry')
    word_payload = payload['word_config']
    word_model = WordConceptModel(
        len(word_payload['token_vocab']), word_payload['char_dim'],
        word_payload['num_concepts'], dim=word_payload['dim'],
        heads=word_payload['heads'], layers=word_payload['layers'],
        ff=word_payload['ff'], dropout=word_payload['dropout'],
        max_len=word_payload['max_len'],
        use_char_features=word_payload['use_char_features']).to(device)
    phrase_payload = payload['phrase_config']
    model = PhraseConceptSeq2Seq(
        word_model, phrase_payload['tgt_vocab_size'],
        dim=phrase_payload['dim'], heads=phrase_payload['heads'],
        layers=phrase_payload['layers'], ff=phrase_payload['ff'],
        dropout=phrase_payload['dropout'],
        max_len=phrase_payload['max_len']).to(device)
    model.load_state_dict(payload['model'], strict=True)
    model.eval()
    for parameter in model.word_model.parameters():
        parameter.requires_grad_(False)
    return model, payload


def make_phrase_model_from_word(word_model, evidence_vocab_size,
                                dim=192, heads=4, layers=3, ff=512,
                                dropout=0.2, max_len=64):
    device = next(word_model.parameters()).device
    model = PhraseConceptSeq2Seq(
        word_model, evidence_vocab_size, dim=dim, heads=heads,
        layers=layers, ff=ff, dropout=dropout, max_len=max_len).to(device)
    model.eval()
    return model


def _dev_loss(model, src, tgt_in, tgt_out, device, batch_size=64):
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, src.size(0), batch_size):
            chunk_src = src[start:start + batch_size].to(device)
            chunk_in = tgt_in[start:start + batch_size].to(device)
            chunk_out = tgt_out[start:start + batch_size].to(device)
            logits = model(chunk_src, chunk_in)
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                chunk_out.reshape(-1), ignore_index=PAD)
            total += float(loss.item()) * chunk_src.size(0)
            count += chunk_src.size(0)
    return total / max(1, count)


def _sample_exact(model, src, targets, evidence_vocab, device,
                  batch_size=64):
    if src.size(0) == 0:
        return 0, 0
    model.eval()
    exact = 0
    with torch.no_grad():
        for start in range(0, src.size(0), batch_size):
            chunk = src[start:start + batch_size].to(device)
            generated = model.generate(chunk, max_new=64)
            for ids, target in zip(generated, targets[start:start + batch_size]):
                if charbase.decode_program_ids(ids, evidence_vocab) == target:
                    exact += 1
    return exact, src.size(0)


def train_phrase_stage(model, train_rows, dev_rows, token_index,
                       evidence_index, evidence_vocab, device,
                       checkpoint_path, stage='P', steps=700, eval_every=100,
                       seed=167201, batch=32, lr=0.001, weight_decay=0.01,
                       label_smoothing=0.05, patience=5, max_src=160,
                       max_tgt=64, sample_exact_rows=32, lr_floor=1e-4,
                       checkpoint_extra=None):
    torch.manual_seed(seed)
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters()
         if parameter.requires_grad],
        lr=lr, weight_decay=weight_decay)
    train_src, train_in, train_out = extractor157.encode_batch(
        train_rows, token_index, evidence_index, max_src=max_src,
        max_tgt=max_tgt)
    dev_src, dev_in, dev_out = extractor157.encode_batch(
        dev_rows, token_index, evidence_index, max_src=max_src,
        max_tgt=max_tgt)
    dev_targets = [list(row['evidence_tokens']) for row in dev_rows]
    sample_n = min(sample_exact_rows, len(dev_rows))
    generator = torch.Generator().manual_seed(seed)
    logs = []
    best_exact = None
    best_loss = None
    best_step = None
    best_state = None
    best_optimizer = None
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    stopped_early = False
    for step in range(1, steps + 1):
        model.train()
        for parameter in model.word_model.parameters():
            parameter.requires_grad_(False)
        model.word_model.eval()
        indices = torch.randint(
            len(train_rows), (min(batch, len(train_rows)),),
            generator=generator)
        src = train_src[indices].to(device)
        tgt_in = train_in[indices].to(device)
        tgt_out = train_out[indices].to(device)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src, tgt_in)
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out.reshape(-1), ignore_index=PAD,
            label_smoothing=label_smoothing)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            [parameter for parameter in model.parameters()
             if parameter.requires_grad], 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(indices)
        running_count += len(indices)
        if step % eval_every == 0 or step == steps:
            dev_loss = _dev_loss(
                model, dev_src, dev_in, dev_out, device)
            exact, total = _sample_exact(
                model, dev_src[:sample_n], dev_targets[:sample_n],
                evidence_vocab, device)
            sample_exact = exact / total if total else 0.0
            improved = bool(
                best_exact is None or exact > best_exact
                or (exact == best_exact and dev_loss < best_loss - 1e-9))
            rollback = False
            if improved:
                best_exact = exact
                best_loss = dev_loss
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if (best_state is not None
                        and (exact < best_exact
                             or dev_loss > best_loss + 0.03)
                        and current_lr * 0.5 >= lr_floor):
                    model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
            stop = bool(no_improve >= patience and step >= max(2 * eval_every, 200))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                dev_loss=dev_loss, dev_sample_exact=sample_exact,
                dev_sample_correct=exact, dev_sample_total=total,
                rollback=rollback, stopped=stop))
            print(f'167 stage {stage} step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_loss={dev_loss:.4f} '
                  f'dev_sample_exact={sample_exact:.4f} '
                  f'rollback={rollback} stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    early_stop = dict(
        metric='dev_sample_evidence_exact', best_exact=best_exact,
        best_loss=best_loss, best_step=best_step,
        configured_steps=steps, observed_evaluations=len(logs),
        stopped_early=stopped_early, rollback_count=rollback_count,
        lr_halvings=lr_halvings, final_lr=current_lr)
    payload = dict(
        token_vocab=extractor157.token_vocab_from_index(token_index),
        evidence_vocab=list(evidence_vocab),
        training=early_stop, seed=seed)
    if checkpoint_extra:
        payload.update(checkpoint_extra)
    save_phrase_checkpoint(
        checkpoint_path, model, stage, payload)
    return dict(
        model=model, logs=logs, early_stop=early_stop,
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()
                       if p.requires_grad),
        total_parameters=sum(p.numel() for p in model.parameters()))


def train_compose_stage(student_model, teacher_model, train_composed_rows,
                        replay_rows, dev_composed_rows, dev_simple_rows,
                        token_index, evidence_index, evidence_vocab, device,
                        checkpoint_path, steps=900, eval_every=100,
                        seed=167301, batch=32, replay_batch=8, lr=0.0008,
                        weight_decay=0.01, label_smoothing=0.05,
                        patience=5, max_src=160, max_tgt=64,
                        sample_exact_rows=32, lr_floor=1e-4,
                        kl_weight=8.0, cos_weight=0.5, replay_weight=1.0,
                        kl_temperature=2.0, checkpoint_extra=None):
    torch.manual_seed(seed)
    for parameter in teacher_model.parameters():
        parameter.requires_grad_(False)
    teacher_model.eval()
    for parameter in student_model.word_model.parameters():
        parameter.requires_grad_(False)
    student_model.word_model.eval()
    optimizer = torch.optim.AdamW(
        [parameter for parameter in student_model.parameters()
         if parameter.requires_grad],
        lr=lr, weight_decay=weight_decay)
    comp_src, comp_in, comp_out = extractor157.encode_batch(
        train_composed_rows, token_index, evidence_index,
        max_src=max_src, max_tgt=max_tgt)
    replay_src, replay_in, replay_out = extractor157.encode_batch(
        replay_rows, token_index, evidence_index,
        max_src=max_src, max_tgt=max_tgt)
    dev_comp_src, dev_comp_in, dev_comp_out = extractor157.encode_batch(
        dev_composed_rows, token_index, evidence_index,
        max_src=max_src, max_tgt=max_tgt)
    dev_simple_src, dev_simple_in, dev_simple_out = extractor157.encode_batch(
        dev_simple_rows, token_index, evidence_index,
        max_src=max_src, max_tgt=max_tgt)
    dev_comp_targets = [list(row['evidence_tokens'])
                        for row in dev_composed_rows]
    dev_simple_targets = [list(row['evidence_tokens'])
                          for row in dev_simple_rows]
    sample_comp_n = min(sample_exact_rows, len(dev_composed_rows))
    sample_simple_n = min(sample_exact_rows, len(dev_simple_rows))
    initial_simple_exact, initial_simple_total = _sample_exact(
        student_model, dev_simple_src[:sample_simple_n],
        dev_simple_targets[:sample_simple_n], evidence_vocab, device)
    initial_simple_rate = (initial_simple_exact / initial_simple_total
                           if initial_simple_total else 0.0)
    simple_floor = max(0.0, initial_simple_rate - 0.05)
    generator = torch.Generator().manual_seed(seed)
    logs = []
    initial_comp_loss = _dev_loss(
        student_model, dev_comp_src, dev_comp_in, dev_comp_out, device)
    initial_comp_exact, initial_comp_total = _sample_exact(
        student_model, dev_comp_src[:sample_comp_n],
        dev_comp_targets[:sample_comp_n], evidence_vocab, device)
    best_composed_exact = initial_comp_exact
    best_comp_loss = initial_comp_loss
    best_step = 0
    best_state = copy.deepcopy(student_model.state_dict())
    best_optimizer = copy.deepcopy(optimizer.state_dict())
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    stopped_early = False
    for step in range(1, steps + 1):
        student_model.train()
        student_model.word_model.eval()
        for parameter in student_model.word_model.parameters():
            parameter.requires_grad_(False)
        comp_indices = torch.randint(
            len(train_composed_rows),
            (min(batch, len(train_composed_rows)),),
            generator=generator)
        replay_indices = torch.randint(
            len(replay_rows), (min(replay_batch, len(replay_rows)),),
            generator=generator)
        comp_src_b = comp_src[comp_indices].to(device)
        comp_in_b = comp_in[comp_indices].to(device)
        comp_out_b = comp_out[comp_indices].to(device)
        replay_src_b = replay_src[replay_indices].to(device)
        replay_in_b = replay_in[replay_indices].to(device)
        replay_out_b = replay_out[replay_indices].to(device)
        optimizer.zero_grad(set_to_none=True)
        comp_logits = student_model(comp_src_b, comp_in_b)
        comp_loss = F.cross_entropy(
            comp_logits.reshape(-1, comp_logits.size(-1)),
            comp_out_b.reshape(-1), ignore_index=PAD,
            label_smoothing=label_smoothing)
        replay_logits, replay_hidden = student_model(
            replay_src_b, replay_in_b, return_hidden=True)
        replay_ce = F.cross_entropy(
            replay_logits.reshape(-1, replay_logits.size(-1)),
            replay_out_b.reshape(-1), ignore_index=PAD,
            label_smoothing=label_smoothing)
        with torch.no_grad():
            teacher_logits, teacher_hidden = teacher_model(
                replay_src_b, replay_in_b, return_hidden=True)
        live = replay_out_b.ne(PAD)
        student_sel = replay_logits[live]
        teacher_sel = teacher_logits.detach()[live]
        if student_sel.numel():
            kl = F.kl_div(
                F.log_softmax(student_sel / kl_temperature, dim=-1),
                F.softmax(teacher_sel / kl_temperature, dim=-1),
                reduction='batchmean')
            student_h = replay_hidden[live]
            teacher_h = teacher_hidden.detach()[live]
            cos_loss = (1.0 - F.cosine_similarity(
                student_h, teacher_h, dim=-1).mean())
        else:
            kl = torch.zeros((), device=device)
            cos_loss = torch.zeros((), device=device)
        loss = (comp_loss + replay_weight * replay_ce
                + kl_weight * kl + cos_weight * cos_loss)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            [parameter for parameter in student_model.parameters()
             if parameter.requires_grad], 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(comp_indices)
        running_count += len(comp_indices)
        if step % eval_every == 0 or step == steps:
            dev_comp_loss = _dev_loss(
                student_model, dev_comp_src, dev_comp_in, dev_comp_out,
                device)
            comp_exact, comp_total = _sample_exact(
                student_model, dev_comp_src[:sample_comp_n],
                dev_comp_targets[:sample_comp_n], evidence_vocab, device)
            simple_exact, simple_total = _sample_exact(
                student_model, dev_simple_src[:sample_simple_n],
                dev_simple_targets[:sample_simple_n],
                evidence_vocab, device)
            simple_rate = (simple_exact / simple_total
                           if simple_total else 0.0)
            improved = bool(
                best_composed_exact is None or comp_exact > best_composed_exact
                or (comp_exact == best_composed_exact
                    and dev_comp_loss < best_comp_loss - 1e-9))
            rollback = False
            rollback_reason = None
            safe_history = bool(simple_rate >= simple_floor - 1e-9)
            if improved and safe_history:
                best_composed_exact = comp_exact
                best_comp_loss = dev_comp_loss
                best_step = step
                best_state = copy.deepcopy(student_model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                regression = bool(
                    best_state is not None
                    and (not safe_history
                         or comp_exact < best_composed_exact
                         or dev_comp_loss > best_comp_loss + 0.03))
                if (regression and current_lr * 0.5 >= lr_floor):
                    student_model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
                    rollback_reason = (
                        'safe_history_floor' if not safe_history
                        else 'composed_regression')
                    simple_exact, simple_total = _sample_exact(
                        student_model, dev_simple_src[:sample_simple_n],
                        dev_simple_targets[:sample_simple_n],
                        evidence_vocab, device)
                    simple_rate = (simple_exact / simple_total
                                   if simple_total else 0.0)
            stop = bool(no_improve >= patience
                        and step >= max(2 * eval_every, 300))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                replay_ce=float(replay_ce.item()),
                kl=float(kl.item()), cos_loss=float(cos_loss.item()),
                dev_composed_loss=dev_comp_loss,
                dev_composed_sample_exact=(comp_exact / comp_total
                                           if comp_total else 0.0),
                dev_composed_sample_correct=comp_exact,
                dev_composed_sample_total=comp_total,
                dev_simple_sample_exact=simple_rate,
                dev_simple_sample_correct=simple_exact,
                dev_simple_sample_total=simple_total,
                simple_floor=simple_floor, safe_history=safe_history,
                rollback=rollback, rollback_reason=rollback_reason,
                stopped=stop))
            print(f'167 stage C step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_composed_loss={dev_comp_loss:.4f} '
                  f'dev_composed_sample_exact={comp_exact}/{comp_total} '
                  f'dev_simple_exact={simple_exact}/{simple_total} '
                  f'rollback={rollback} stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    if best_state is not None:
        student_model.load_state_dict(best_state)
    student_model.eval()
    early_stop = dict(
        metric='dev_composed_sample_evidence_exact',
        best_composed_exact=best_composed_exact,
        best_composed_loss=best_comp_loss, best_step=best_step,
        configured_steps=steps, observed_evaluations=len(logs),
        stopped_early=stopped_early, rollback_count=rollback_count,
        lr_halvings=lr_halvings, final_lr=current_lr,
        simple_floor=simple_floor, initial_simple_rate=initial_simple_rate)
    payload = dict(
        token_vocab=extractor157.token_vocab_from_index(token_index),
        evidence_vocab=list(evidence_vocab),
        training=early_stop, seed=seed)
    if checkpoint_extra:
        payload.update(checkpoint_extra)
    save_phrase_checkpoint(checkpoint_path, student_model, 'C', payload)
    return dict(
        model=student_model, logs=logs, early_stop=early_stop,
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in student_model.parameters()
                       if p.requires_grad),
        total_parameters=sum(p.numel() for p in student_model.parameters()))


def word_state_max_diff(model_a, model_b):
    state_a = model_a.state_dict()
    state_b = model_b.state_dict()
    if set(state_a) != set(state_b):
        return None
    maximum = 0.0
    for key in state_a:
        if state_a[key].shape != state_b[key].shape:
            return None
        diff = float((state_a[key].detach().cpu().float()
                      - state_b[key].detach().cpu().float()).abs().max().item())
        maximum = max(maximum, diff)
    return maximum


def selfcheck():
    torch.manual_seed(0)
    char_vocab, char_index = build_char_vocab()
    char_model = CharOrthography(len(char_vocab), char_dim=8, hidden=8,
                                 emb_dim=4)
    char_ids, _mask = _encode_chars(['apple', 'box'], char_index)
    char_vecs = char_model.encode_word_ids(char_ids)
    word = WordConceptModel(
        12, 8, 4, dim=16, heads=2, layers=1, ff=32, dropout=0.0,
        max_len=16, use_char_features=True)
    features = torch.zeros(12, 8)
    features[2] = torch.ones(8)
    word.set_char_features(features)
    src = torch.tensor([[4, 5, 6, 0]], dtype=torch.long)
    logits, details = word(src, return_details=True)
    loss = logits.mean() + word.concept_memory.diversity_loss()
    loss.backward()
    word.eval()
    phrase = PhraseConceptSeq2Seq(
        word, 8, dim=16, heads=2, layers=1, ff=32, dropout=0.0, max_len=16)
    tgt_in = torch.tensor([[1, 4, 5]], dtype=torch.long)
    logits_p, hidden_p = phrase(src, tgt_in, return_hidden=True)
    ids, confidence = phrase.generate_with_confidence(src, max_new=4)
    curriculum_check = curriculum.selfcheck()
    checks = dict(
        char_encode_shape=bool(char_vecs.shape == (2, 8)),
        word_forward_shape=bool(logits.shape == (1, 4)),
        details_mask=bool(details['mask'].sum().item() == 1),
        word_backward=bool(
            word.token_embed.weight.grad is not None
            and word.concept_memory.prototypes.grad is not None),
        phrase_forward_shape=bool(logits_p.shape == (1, 3, 8)),
        phrase_hidden_shape=bool(hidden_p.shape == (1, 3, 16)),
        phrase_generate=bool(
            isinstance(ids, list) and len(ids) == 1
            and isinstance(confidence, list) and len(confidence) == 1),
        curriculum=bool(curriculum_check.get('all_ok')),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
