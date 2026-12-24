"""Versioned fix for token activation transplants in NEXUS-083."""

import torch

from bridge081 import effect, words
from cognition081r4 import compose
from intervene083 import donor


def transplant(state, positions, vector):
    """Replace only the selected tokens of a batch-first activation."""
    if state.ndim != 3 or vector.shape != (state.size(-1),):
        raise ValueError(f'Unexpected transplant shapes: state={state.shape}, donor={vector.shape}')
    if not positions or any(position < 0 or position >= state.size(1) for position in positions):
        raise ValueError(f'Transplant positions {positions} outside sequence length {state.size(1)}')
    patched = state.clone()
    value = vector.to(device=state.device, dtype=state.dtype).unsqueeze(0)
    batch_value = value.expand(state.size(0), state.size(-1))
    for position in positions:
        patched.select(1, position).copy_(batch_value)
    return patched


def forward_with_transplant(model, text, module, positions, vector):
    calls = 0

    def splice(_module, _args, state):
        nonlocal calls
        calls += 1
        return transplant(state, positions, vector)

    with module.register_forward_hook(splice):
        proposal = model.forward_proposal(text)
    if calls != 1:
        raise RuntimeError(f'Expected one forward activation transplant, observed {calls}')
    return proposal


def describe(model, cognitive, row, proposal):
    output, _, dispatch = compose(cognitive, proposal['frames'], (), (), row['id'])
    return dict(frames=proposal['frames'], tokens=proposal.get('tokens', []), native=output,
                frontier=dispatch, answer=model.reverse(output['outputs']).get('text'))


@torch.no_grad()
def semantic_patches(model, cognitive, rows):
    axes = {'entity': 'owner', 'object': 'item', 'quantity': 'quantity',
            'direction': 'source', 'negation': 'quantity', 'query': 'owner'}
    indexed = {row['id']: row for row in rows}
    pairs = [row for row in rows if row['split'] == 'exam'
             and row['axis'] in axes and row['view'] == 0]
    results = []
    for base in pairs:
        stem = base['triplet']
        equivalent, contrast = (indexed[f'{stem}-{view}'] for view in (1, 2))
        shuffled = next(row for row in pairs if row['axis'] == base['axis'] and row['id'] != base['id'])
        role = axes[base['axis']]
        swapped = {'source': 'target', 'owner': 'item'}.get(role, 'owner')
        baseline = describe(model, cognitive, base, model.forward_proposal(base['text']))
        for space, module in [('Academy', model.academy.model.norm2), ('Translator', model.net.encoder)]:
            _, positions = donor(model, base, space)
            conditions = [
                ('same_meaning_transfer', equivalent, role, role),
                ('semantic_contrast', contrast, role, role),
                ('shuffled', shuffled, role, role),
                ('swapped_roles', equivalent, role, swapped),
            ]
            if base['axis'] == 'query':
                conditions.append(('within_question_quantity_swap', base, 'quantity', 'quantity_second'))
            for condition, other, target_role, donor_role in conditions:
                vectors, donor_positions = donor(model, other, space)
                origin = positions.get(target_role, [])
                replacement = donor_positions.get(donor_role, [])
                if not origin or not replacement:
                    continue
                indices = torch.tensor(replacement, device=vectors.device, dtype=torch.long)
                vector = vectors.index_select(0, indices).mean(0)
                proposal = forward_with_transplant(model, base['text'], module, origin, vector)
                output = describe(model, cognitive, base, proposal)
                results.append(dict(id=base['id'], donor=other['id'], axis=base['axis'], space=space,
                                    condition=condition, role=target_role, donor_role=donor_role,
                                    destination_positions=origin, donor_positions=replacement,
                                    donor_value_in_recipient=str(other['roles'].get(donor_role, '')).casefold() in
                                    {token.casefold() for token in words(base['text'])},
                                    baseline=baseline, patched=output,
                                    frames_changed=output['frames'] != baseline['frames'],
                                    native_outputs_changed=output['native']['outputs'] != baseline['native']['outputs'],
                                    native_decisions_changed=effect(output['native']) != effect(baseline['native'])))
    return results
