"""NEXUS-152C raw-language -> evidence-graph extractor (learned, isolated).

New character-encoder / evidence-token-decoder model trained on independent
evidence-annotated math curriculum. Given a raw question it predicts the
structured evidence graph (quantity roles, relation chain, goal, distractors)
that is then checked by NEXUS-152B's J1-J8 justification layer. No hand-coded
language parser, no benchmark-specific rules, no external LLM, no gold labels
at inference.
"""

import copy

import torch
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import charmodel149fr1 as charbase
import quantities151 as q151

PAD, BOS, EOS, UNK = 0, 1, 2, 3

ROLES = (
    'initial_quantity', 'added_change', 'initial_whole', 'removed_change',
    'group_count', 'per_group', 'total_whole', 'whole_quantity',
    'fraction_part_numerator', 'fraction_whole_denominator', 'added_extra',
    'distractor',
)
RELATION_KINDS = ('add', 'sub', 'mul', 'div', 'frac_of')
SLOT_TOKENS = tuple(f'q{index}' for index in range(12))
RESULT_TOKENS = tuple(f'v{index}' for index in range(6))
ASKED = (
    'total_now', 'remaining', 'total_groups', 'per_group',
    'remaining_after_fraction', 'total_combined',
)
MARKERS = ('ROLES', 'SEP', 'REL', 'GOAL')


def build_evidence_vocab():
    words = sorted(set(MARKERS + ROLES + RELATION_KINDS + SLOT_TOKENS
                       + RESULT_TOKENS + ASKED))
    vocab = ['<pad>', '<start>', '<end>', '<unk>'] + words
    return vocab, {token: index for index, token in enumerate(vocab)}


def linearize_evidence(evidence):
    tokens = ['ROLES']
    for quantity in evidence['quantities']:
        tokens.append(quantity['role'])
    tokens.append('SEP')
    for relation in evidence['relations']:
        tokens.append('REL')
        tokens.append(relation['kind'])
        tokens.extend(relation['args'])
        tokens.append(relation['result'])
    tokens.append('GOAL')
    tokens.append(evidence['goal']['target'])
    tokens.append(evidence['goal']['asked'])
    return tokens


def _arity(kind):
    return 3 if kind == 'frac_of' else 2


def parse_evidence_tokens(tokens, question):
    """Parse predicted evidence tokens and reconstruct evidence graph using
    transparent quantity extraction from the question. Fail closed on any
    malformed/unresolved token or role/quantity-count mismatch."""
    tokens = [str(token) for token in tokens]
    issues = []
    quantities_values = q151.extract_quantities(question)
    position = [0]

    def take():
        if position[0] >= len(tokens):
            issues.append('unexpected_end_of_evidence_tokens')
            return None
        value = tokens[position[0]]
        position[0] += 1
        return value

    if take() != 'ROLES':
        issues.append('missing_ROLES_marker')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    roles = []
    while position[0] < len(tokens) and tokens[position[0]] != 'SEP':
        role = take()
        if role not in ROLES:
            issues.append(f'unknown_role:{role}')
            return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
        roles.append(role)
    if take() != 'SEP':
        issues.append('missing_SEP_marker')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    if len(roles) != len(quantities_values):
        issues.append(
            f'role_quantity_count_mismatch:{len(roles)}!={len(quantities_values)}')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)

    relations = []
    produced = set()
    result_index = 0
    while position[0] < len(tokens) and tokens[position[0]] == 'REL':
        take()
        kind = take()
        if kind not in RELATION_KINDS:
            issues.append(f'unknown_relation_kind:{kind}')
            return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
        args = []
        for _ in range(_arity(kind)):
            arg = take()
            if arg is None:
                issues.append('truncated_relation_args')
                return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
            if arg.startswith('q') and arg[1:].isdigit():
                index = int(arg[1:])
                if index >= len(quantities_values):
                    issues.append(f'relation_arg_slot_out_of_range:{arg}')
                    return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
                args.append(f'q{index}')
            elif arg in RESULT_TOKENS:
                if arg not in produced:
                    issues.append(f'relation_arg_unproduced:{arg}')
                    return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
                args.append(arg)
            else:
                issues.append(f'unknown_relation_arg:{arg}')
                return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
        result = take()
        if result is None or result not in RESULT_TOKENS:
            issues.append(f'invalid_relation_result:{result}')
            return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
        if result != f'v{result_index}':
            issues.append(
                f'nonsequential_result:{result}:expected=v{result_index}')
            return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
        result_index += 1
        produced.add(result)
        relations.append(dict(
            id=f'r{len(relations)}', kind=kind, args=args, result=result,
            semantic=f'{kind}_relation', status='asserted',
            support='predicted_by_evidence_extractor',
            provenance=dict(source='predicted_evidence_tokens')))
    if take() != 'GOAL':
        issues.append('missing_GOAL_marker')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    target = take()
    asked = take()
    if position[0] != len(tokens):
        issues.append('trailing_evidence_tokens')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    if target is None or (target not in produced
                          and target not in {f'q{i}' for i in range(len(quantities_values))}):
        issues.append(f'goal_target_unresolved:{target}')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    if asked not in ASKED:
        issues.append(f'unknown_goal_asked:{asked}')
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)
    if issues:
        return dict(ok=False, issues=issues, evidence=None, tokens=tokens)

    quantities = []
    for index, (value, role) in enumerate(zip(quantities_values, roles)):
        quantities.append(dict(
            id=f'q{index}', value=value, role=role,
            entity=None if role == 'distractor' else 'e_owner',
            item='e_item', surface=str(value),
            is_distractor=bool(role == 'distractor'),
            status='asserted',
            provenance=dict(source='predicted_evidence_extractor',
                            extraction='transparent_quantity_extractor')))
    evidence = dict(
        case_id=f"pred-{hashlib_hex(question)[:12]}",
        utterance=question,
        utterance_sha256=hashlib_hex(question),
        entities=[],
        quantities=quantities,
        relations=relations,
        goal=dict(id='g0', target=target, asked=asked,
                  unit='e_item', participants=[]),
        conflicts=[],
        provenance=dict(
            schema_version='152c.predicted_evidence.v1',
            extractor='learned_char_to_evidence_tokens',
            includes_evaluator_gold=False,
            uses_gold_labels=False),
    )
    return dict(
        ok=True, issues=[], evidence=evidence, tokens=tokens,
        quantities_values=quantities_values,
        roles=roles, relations=relations,
        goal=dict(target=target, asked=asked))


def hashlib_hex(text):
    from hashlib import sha256
    return sha256(str(text).encode('utf-8')).hexdigest()


def evidence_compare(predicted, gold):
    pred_roles = [q['role'] for q in predicted['quantities']]
    gold_roles = [q['role'] for q in gold['quantities']]
    pred_rels = [(r['kind'], tuple(r['args']), r['result'])
                 for r in predicted['relations']]
    gold_rels = [(r['kind'], tuple(r['args']), r['result'])
                 for r in gold['relations']]
    pred_goal = (predicted['goal']['target'], predicted['goal']['asked'])
    gold_goal = (gold['goal']['target'], gold['goal']['asked'])
    roles_ok = pred_roles == gold_roles
    relations_ok = pred_rels == gold_rels
    goal_ok = pred_goal == gold_goal
    quantities_count_ok = len(predicted['quantities']) == len(
        gold['quantities'])
    return dict(
        roles_exact=roles_ok,
        relations_exact=relations_ok,
        goal_exact=goal_ok,
        quantities_count_ok=quantities_count_ok,
        exact=bool(roles_ok and relations_ok and goal_ok
                   and quantities_count_ok))


def encode_batch(rows, char_index, evidence_index, max_src=240, max_tgt=48):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src.append(charbase.encode_question(row['question'], char_index,
                                            max_src))
        target_tokens = linearize_evidence(row['evidence'])
        out_tokens = [evidence_index.get(token, UNK)
                      for token in target_tokens][:max_tgt - 1]
        tgt_in.append([BOS] + out_tokens)
        tgt_out.append(out_tokens + [EOS])

    def pad(sequences, value):
        width = max(1, max(len(seq) for seq in sequences))
        out = torch.full((len(sequences), width), value, dtype=torch.long)
        for index, seq in enumerate(sequences):
            out[index, :len(seq)] = torch.tensor(seq, dtype=torch.long)
        return out

    return pad(src, PAD), pad(tgt_in, PAD), pad(tgt_out, PAD)


def _dev_exact(model, dev_src, dev_targets, evidence_vocab, device,
               batch_size=64):
    predictions = []
    for start in range(0, dev_src.size(0), batch_size):
        chunk = dev_src[start:start + batch_size].to(device)
        ids = model.generate(chunk, max_new=40)
        predictions.extend(ids)
    exact = 0
    for ids, target in zip(predictions, dev_targets):
        if charbase.decode_program_ids(ids, evidence_vocab) == target:
            exact += 1
    return exact


def train_evidence_extractor(train_rows, dev_rows, device, checkpoint_path,
                             steps=1000, seed=152251, batch=32,
                             eval_every=100, lr=0.0015):
    torch.manual_seed(seed)
    char_vocab, char_index = charbase.build_char_vocab()
    evidence_vocab, evidence_index = build_evidence_vocab()
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(evidence_vocab)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = encode_batch(
        train_rows, char_index, evidence_index)
    dev_src, _dev_tin, dev_tout = encode_batch(
        dev_rows, char_index, evidence_index)
    dev_targets = [charbase.decode_program_ids(row, evidence_vocab)
                   for row in dev_tout.tolist()]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src[idx].to(device), tgt_in[idx].to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            exact = _dev_exact(model, dev_src, dev_targets,
                               evidence_vocab, device)
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'152C step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(),
        char_vocab=char_vocab, program_vocab=evidence_vocab,
        dim=128, heads=4, layers=2,
        training=tracker.summary(steps), seed=seed), checkpoint_path)
    return dict(
        model=model, char_vocab=char_vocab, char_index=char_index,
        evidence_vocab=evidence_vocab, evidence_index=evidence_index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def extract_evidence(model, char_index, evidence_vocab, question, device,
                     max_new=40):
    chars = charbase.char_tokenize(question)[:240]
    src_ids = [char_index.get(char, 1) for char in chars] or [PAD]
    src = torch.tensor([src_ids], dtype=torch.long, device=device)
    with torch.no_grad():
        ids_list, conf_list = model.generate_with_confidence(
            src, max_new=max_new)
    tokens = charbase.decode_program_ids(ids_list[0], evidence_vocab)
    confidence = float(conf_list[0]) if conf_list else None
    parsed = parse_evidence_tokens(tokens, question)
    parsed['confidence'] = confidence
    return parsed


def selfcheck():
    evidence = dict(
        quantities=[
            dict(id='q0', value=10, role='initial_quantity',
                 is_distractor=False),
            dict(id='q1', value=4, role='added_change',
                 is_distractor=False),
        ],
        relations=[
            dict(id='r0', kind='add', args=['q0', 'q1'], result='v0',
                 semantic='combine_initial_and_change'),
        ],
        goal=dict(id='g0', target='v0', asked='total_now'),
        conflicts=[],
    )
    tokens = linearize_evidence(evidence)
    parsed = parse_evidence_tokens(
        tokens, 'Milo has 10 pencils and receives 4 more pencils.')
    reconstructed = parsed.get('evidence')
    compared = evidence_compare(reconstructed, evidence) if reconstructed else {}
    vocab, _index = build_evidence_vocab()
    bad = parse_evidence_tokens(
        ['ROLES', 'initial_quantity', 'SEP', 'REL', 'bogus', 'q0', 'q1',
         'v0', 'GOAL', 'v0', 'total_now'],
        'Milo has 10 pencils and receives 4 more pencils.')
    mismatch = parse_evidence_tokens(
        tokens, 'Milo has 10 pencils.')  # role/quantity count mismatch
    checks = dict(
        vocab_complete=bool(all(token in vocab for token in tokens)),
        linearize_parse_roundtrip=bool(
            parsed['ok'] and compared.get('exact')),
        malformed_rejected=bool(not bad['ok'] and bad['issues']),
        count_mismatch_rejected=bool(
            not mismatch['ok']
            and any('role_quantity_count_mismatch' in issue
                    for issue in mismatch['issues'])),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
