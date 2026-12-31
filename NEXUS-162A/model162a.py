"""NEXUS-162A concept-grounded math model (136R4 Factor136-style).

Word-token TransformerEncoder + ConceptMemory operation prototypes + left/right
quantity pointer queries; NO seq2seq decoder. Trained on single binary-operation
real teacher-language rows (labels derived from curriculum equations only for
training; runtime never sees evaluator gold). Prediction composes a slot
program from predicted op + transparently mapped quantity pointers, then frozen
151 slot verification + native stepwise execution + active abstention.
"""

import math

import torch
from torch import nn
from torch.nn import functional as F

import quantities151 as q151
import slot_runtime151 as slot_runtime
import audit161a as audit161

OPS = ('add', 'sub', 'mul', 'div')
OP_INDEX = {op: i for i, op in enumerate(OPS)}
PAD, UNK, NUM = 0, 1, 2
SPECIAL_TOKENS = ['<pad>', '<unk>', '<num>']
MAX_LEN = 96


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    from fractions import Fraction
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def question_tokens(question):
    spans, _normalized = audit161.token_spans(question)
    tokens = []
    for token, _start, _end in spans:
        if token[0].isdigit() or token in q151.NUMBER_WORDS:
            tokens.append('<num>')
        else:
            tokens.append(token)
    details = q151.extract_quantity_details(question)
    token_slots = []
    for detail in details:
        matches = [index for index, (token, start, end) in enumerate(spans)
                   if start == detail['start'] and end == detail['end']]
        if len(matches) != 1:
            matches = [index for index, (token, start, end) in enumerate(spans)
                       if start < detail['end'] and end > detail['start']]
        token_slots.append(matches[0] if len(matches) == 1 else None)
    return tokens, token_slots


def build_vocab(questions):
    words = set()
    for question in questions:
        tokens, _slots = question_tokens(question)
        for token in tokens:
            if token != '<num>':
                words.add(token)
    vocab = list(SPECIAL_TOKENS) + sorted(words)
    return vocab, {token: i for i, token in enumerate(vocab)}


def encode_question(question, vocab_index, max_len=MAX_LEN):
    tokens, token_slots = question_tokens(question)
    ids = [vocab_index.get(token, UNK) for token in tokens[:max_len]]
    numeric_mask = [False] * len(ids)
    pos_to_slot = {}
    for slot, pos in enumerate(token_slots):
        if pos is not None and pos < len(ids):
            numeric_mask[pos] = True
            pos_to_slot[pos] = slot
    return ids, numeric_mask, pos_to_slot, len(tokens)


def single_op_features(row, vocab_index):
    audited = audit161.audit_row(row)
    if not audited.get('pointer_ready'):
        return None
    ids, numeric_mask, _pos_to_slot, _length = encode_question(
        row['question'], vocab_index)
    if (audited['left_token'] >= len(ids)
            or audited['right_token'] >= len(ids)):
        return None
    if (not numeric_mask[audited['left_token']]
            or not numeric_mask[audited['right_token']]):
        return None
    return dict(
        ids=ids, numeric_mask=numeric_mask,
        op=OP_INDEX[audited['operation']],
        left=audited['left_token'], right=audited['right_token'])


def collate(features):
    width = max(1, max(len(item['ids']) for item in features))
    batch = len(features)
    ids = torch.zeros((batch, width), dtype=torch.long)
    numeric_mask = torch.zeros((batch, width), dtype=torch.bool)
    valid_mask = torch.zeros((batch, width), dtype=torch.bool)
    op = torch.zeros(batch, dtype=torch.long)
    left = torch.zeros(batch, dtype=torch.long)
    right = torch.zeros(batch, dtype=torch.long)
    for index, item in enumerate(features):
        length = len(item['ids'])
        ids[index, :length] = torch.tensor(item['ids'], dtype=torch.long)
        numeric_mask[index, :length] = torch.tensor(
            item['numeric_mask'], dtype=torch.bool)
        valid_mask[index, :length] = True
        op[index] = item['op']
        left[index] = item['left']
        right[index] = item['right']
    return dict(ids=ids, numeric_mask=numeric_mask, valid_mask=valid_mask,
                op=op, left=left, right=right)


class ConceptMemory(nn.Module):
    def __init__(self, num_concepts, dim):
        super().__init__()
        self.prototypes = nn.Parameter(
            torch.randn(num_concepts, dim) * 0.02)


class FactorMath162a(nn.Module):
    def __init__(self, vocab_size, dim=128, layers=2, heads=4, ff_dim=256,
                 dropout=0.15, max_len=MAX_LEN):
        super().__init__()
        self.dim = dim
        self.max_len = max_len
        self.token_embed = nn.Embedding(vocab_size, dim, padding_idx=PAD)
        self.pos_embed = nn.Embedding(max_len, dim)
        encoder_layer = nn.TransformerEncoderLayer(
            dim, heads, ff_dim, dropout=dropout, batch_first=True,
            norm_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=layers)
        self.concept_memory = ConceptMemory(len(OPS), dim)
        self.op_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.left_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.right_query = nn.Parameter(torch.randn(dim) * 0.02)

    def _encode(self, ids, valid_mask):
        positions = torch.arange(ids.size(1), device=ids.device)
        state = (self.token_embed(ids)
                 + self.pos_embed(positions)[None, :, :])
        return self.encoder(state, src_key_padding_mask=~valid_mask)

    def _pool(self, query, state, valid_mask):
        logits = torch.matmul(state, query) / math.sqrt(self.dim)
        logits = logits.masked_fill(~valid_mask, -1e9)
        attention = F.softmax(logits, dim=-1)
        return (attention.unsqueeze(-1) * state).sum(dim=1)

    def forward(self, ids, numeric_mask, valid_mask):
        state = self._encode(ids, valid_mask)
        op_pool = self._pool(self.op_query, state, valid_mask)
        op_logits = (op_pool @ self.concept_memory.prototypes.T) \
            / math.sqrt(self.dim)
        pointer_valid = valid_mask & numeric_mask
        left_logits = torch.matmul(
            state, self.left_query) / math.sqrt(self.dim)
        left_logits = left_logits.masked_fill(~pointer_valid, -1e9)
        right_logits = torch.matmul(
            state, self.right_query) / math.sqrt(self.dim)
        right_logits = right_logits.masked_fill(~pointer_valid, -1e9)
        return op_logits, left_logits, right_logits


def _eval_metrics(model, batch, device):
    model.eval()
    with torch.no_grad():
        op_logits, left_logits, right_logits = model(
            batch['ids'].to(device), batch['numeric_mask'].to(device),
            batch['valid_mask'].to(device))
        op_pred = op_logits.argmax(-1).cpu()
        left_pred = left_logits.argmax(-1).cpu()
        right_pred = right_logits.argmax(-1).cpu()
        op_acc = float((op_pred == batch['op']).float().mean().item())
        left_acc = float((left_pred == batch['left']).float().mean().item())
        right_acc = float((right_pred == batch['right']).float().mean().item())
        exact = ((op_pred == batch['op'])
                 & (left_pred == batch['left'])
                 & (right_pred == batch['right'])).float().mean().item()
        return dict(op_acc=op_acc, left_acc=left_acc, right_acc=right_acc,
                    program_exact=float(exact))


def train_model(train_features, dev_features, vocab, device,
                checkpoint_path, steps=3500, seed=162151, batch=32,
                eval_every=200, lr=0.0008, warmup=200, min_lr=1e-5,
                weight_decay=0.01, patience_evals=6, min_steps=400,
                dim=128, layers=2, heads=4, ff_dim=256, dropout=0.15):
    torch.manual_seed(seed)
    model = FactorMath162a(
        len(vocab), dim=dim, layers=layers, heads=heads, ff_dim=ff_dim,
        dropout=dropout).to(device)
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
    train_batch = collate(train_features)
    dev_batch = collate(dev_features)
    logs = []
    best_score = best_step = best_state = None
    no_improve = 0
    stopped_early = False
    stop_step = None
    stop_reason = None
    generator = torch.Generator().manual_seed(seed)
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_features), (batch,),
                            generator=generator)
        ids = train_batch['ids'][idx].to(device)
        numeric_mask = train_batch['numeric_mask'][idx].to(device)
        valid_mask = train_batch['valid_mask'][idx].to(device)
        op_target = train_batch['op'][idx].to(device)
        left_target = train_batch['left'][idx].to(device)
        right_target = train_batch['right'][idx].to(device)
        optimizer.zero_grad(set_to_none=True)
        op_logits, left_logits, right_logits = model(
            ids, numeric_mask, valid_mask)
        loss = (F.cross_entropy(op_logits, op_target)
                + F.cross_entropy(left_logits, left_target)
                + F.cross_entropy(right_logits, right_target)) / 3.0
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        if step % eval_every == 0 or step == steps:
            metrics = _eval_metrics(model, dev_batch, device)
            score = metrics['program_exact']
            if best_score is None or score > best_score + 1e-9:
                best_score = score
                best_step = step
                best_state = {key: value.detach().cpu().clone()
                              for key, value in model.state_dict().items()}
                no_improve = 0
            else:
                no_improve += 1
            stop = bool(step >= min_steps
                        and no_improve >= patience_evals)
            if stop and stop_step is None:
                stop_step = step
                stopped_early = True
                stop_reason = (
                    f'dev_program_exact no improvement for {no_improve} evals')
            log = dict(step=step, lr=optimizer.param_groups[0]['lr'],
                       train_loss=float(loss.item()),
                       dev_op_acc=metrics['op_acc'],
                       dev_left_acc=metrics['left_acc'],
                       dev_right_acc=metrics['right_acc'],
                       dev_program_exact=metrics['program_exact'],
                       stopped=stop)
            logs.append(log)
            print(f'162A step={step} train_loss={loss.item():.4f} '
                  f'dev_op={metrics["op_acc"]:.4f} '
                  f'dev_left={metrics["left_acc"]:.4f} '
                  f'dev_right={metrics["right_acc"]:.4f} '
                  f'dev_program={metrics["program_exact"]:.4f} '
                  f'stopped={stop}', flush=True)
            if stop:
                break
    model.load_state_dict(best_state)
    model.to(device)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    early_stop = dict(
        metric='dev_program_exact', target_score=1.0,
        patience=patience_evals, min_steps=min_steps,
        configured_steps=steps, observed_evaluations=len(logs),
        best_step=best_step, best_score=best_score,
        stopped_early=stopped_early, stop_step=stop_step,
        stop_reason=stop_reason,
        steps_saved=(steps - stop_step if stop_step is not None else 0))
    torch.save(dict(
        model=model.state_dict(), token_vocab=vocab,
        architecture=dict(dim=dim, layers=layers, heads=heads,
                          ff_dim=ff_dim, dropout=dropout, max_len=MAX_LEN),
        training=early_stop, seed=seed), checkpoint_path)
    return dict(model=model, vocab=vocab, logs=logs,
                early_stop=early_stop,
                parameters=sum(p.numel() for p in model.parameters()),
                checkpoint=str(checkpoint_path))


def propose(model, row, vocab_index, device, covered, max_len=MAX_LEN):
    question = row['question']
    quantities = q151.extract_quantities(question)
    if not quantities:
        return dict(ok=False, status='abstained', answer=None,
                    confidence=None, predicted_tokens=[],
                    verification=dict(ok=False, issues=['missing_quantities']),
                    detail='missing_quantities', op=None,
                    left_slot=None, right_slot=None)
    ids, numeric_mask, pos_to_slot, _length = encode_question(
        question, vocab_index, max_len=max_len)
    if not pos_to_slot:
        return dict(ok=False, status='abstained', answer=None,
                    confidence=None, predicted_tokens=[],
                    verification=dict(ok=False, issues=['no_quantity_tokens']),
                    detail='no_quantity_tokens', op=None,
                    left_slot=None, right_slot=None)
    ids_t = torch.tensor([ids], dtype=torch.long, device=device)
    numeric_t = torch.tensor([numeric_mask], dtype=torch.bool, device=device)
    valid_t = torch.ones_like(numeric_t)
    model.eval()
    with torch.no_grad():
        op_logits, left_logits, right_logits = model(
            ids_t, numeric_t, valid_t)
        op_probs = F.softmax(op_logits[0], dim=-1)
        left_probs = F.softmax(left_logits[0], dim=-1)
        right_probs = F.softmax(right_logits[0], dim=-1)
        op_idx = int(op_probs.argmax().item())
        left_pos = int(left_probs.argmax().item())
        right_pos = int(right_probs.argmax().item())
        confidence = float((op_probs[op_idx] + left_probs[left_pos]
                            + right_probs[right_pos]).item() / 3.0)
    if left_pos not in pos_to_slot or right_pos not in pos_to_slot:
        return dict(ok=False, status='abstained', answer=None,
                    confidence=confidence, predicted_tokens=[],
                    verification=dict(ok=False,
                                      issues=['pointer_not_quantity_token']),
                    detail='pointer_not_quantity_token', op=None,
                    left_slot=None, right_slot=None)
    left_slot = pos_to_slot[left_pos]
    right_slot = pos_to_slot[right_pos]
    program = dict(op=OPS[op_idx], a=left_slot, b=right_slot)
    tokens = q151.slot_program_tokens(program)
    check = slot_runtime.verify_slot_program(quantities, program, covered)
    if not check.get('ok'):
        return dict(ok=False, status='abstained', answer=None,
                    confidence=confidence, predicted_tokens=tokens,
                    verification=check,
                    detail='verification_failed:' + ';'.join(
                        check.get('issues') or []),
                    op=OPS[op_idx], left_slot=left_slot,
                    right_slot=right_slot)
    try:
        bound = q151.bind_slot_program(program, quantities)
        execution = slot_runtime.execute_bound_stepwise(bound)
    except Exception as exc:
        execution = dict(ok=False, issues=[f'{type(exc).__name__}: {exc}'])
    if not execution.get('ok'):
        return dict(ok=False, status='abstained', answer=None,
                    confidence=confidence, predicted_tokens=tokens,
                    verification=dict(ok=False,
                                      issues=list(execution.get('issues') or [])),
                    detail='execution_failed', op=OPS[op_idx],
                    left_slot=left_slot, right_slot=right_slot)
    answer = execution.get('answer')
    exact = _numeric_equal(answer, row.get('expected_answer'))
    return dict(ok=True, status='verified_answer', answer=answer,
                confidence=confidence, predicted_tokens=tokens,
                verification=dict(ok=True, issues=[]),
                detail=None, op=OPS[op_idx], left_slot=left_slot,
                right_slot=right_slot, answer_correct=exact,
                program_exact=bool(tokens == row.get('slot_tokens')
                                   if row.get('slot_tokens') is not None
                                   else False))


def summarize(rows, proposals, threshold):
    out_rows = []
    correct = wrong = active = low_conf = 0
    raw_top_correct = raw_top_executable = 0
    status_counts = {}
    per_skill = {}
    for row, proposal in zip(rows, proposals):
        if proposal.get('ok'):
            raw_top_executable += 1
            if _numeric_equal(proposal.get('answer'),
                              row.get('expected_answer')):
                raw_top_correct += 1
        status = 'abstained'
        answer = None
        exact = False
        detail = proposal.get('detail')
        confidence = proposal.get('confidence')
        if proposal.get('ok') and confidence is not None \
                and float(confidence) >= float(threshold):
            status = 'verified_answer'
            answer = proposal.get('answer')
            exact = _numeric_equal(answer, row.get('expected_answer'))
        elif proposal.get('ok'):
            low_conf += 1
            detail = (f'low_confidence:{float(confidence or 0.0):.6f}'
                      f'<{float(threshold):.6f}')
        if status == 'verified_answer':
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        skill = row.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, correct=0, wrong=0, abstained=0))
        bucket['total'] += 1
        if status == 'verified_answer' and exact:
            bucket['correct'] += 1
        elif status == 'verified_answer':
            bucket['wrong'] += 1
        else:
            bucket['abstained'] += 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=skill, status=status, detail=detail,
            predicted_tokens=proposal.get('predicted_tokens'),
            answer=answer, evaluator_gold=row.get('expected_answer'),
            exact_match=exact, confidence=confidence,
            predicted_op=proposal.get('op'),
            left_slot=proposal.get('left_slot'),
            right_slot=proposal.get('right_slot'),
            verification=proposal.get('verification')))
    total = len(rows)
    return dict(rows=out_rows, metrics=dict(
        total=total, correct=correct, wrong=wrong,
        active_abstentions=active, passive_abstentions=0,
        low_confidence_abstentions=low_conf,
        exact_accuracy=(correct / total if total else None),
        answered=correct + wrong,
        answered_accuracy=(correct / (correct + wrong)
                           if (correct + wrong) else None),
        threshold=float(threshold), status_counts=status_counts,
        raw_top_executable=raw_top_executable,
        raw_top_correct=raw_top_correct,
        raw_top_accuracy=(raw_top_correct / total if total else None),
        per_skill=per_skill))


def selfcheck():
    vocab = ['<pad>', '<unk>', '<num>', 'milo', 'has', 'pencils',
             'receives', 'more', 'how', 'many']
    index = {token: i for i, token in enumerate(vocab)}
    row = dict(question='Milo has 10 pencils and receives 4 more.',
               slot_program=dict(op='add', a=0, b=1),
               slot_tokens=['add', 'q0', 'q1'])
    features = single_op_features(row, index)
    batch = collate([features])
    model = FactorMath162a(len(vocab))
    op_logits, left_logits, right_logits = model(
        batch['ids'], batch['numeric_mask'], batch['valid_mask'])
    checks = dict(
        features_ready=bool(features is not None),
        shapes_ok=bool(op_logits.shape == (1, 4)
                       and left_logits.shape == (1, batch['ids'].size(1))
                       and right_logits.shape == (1, batch['ids'].size(1))),
        token_slots_mapped=bool(
            len(question_tokens(row['question'])[1]) == 2),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
