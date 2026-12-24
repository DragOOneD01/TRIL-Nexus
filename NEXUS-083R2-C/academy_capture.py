"""Batch capture of frozen Academy activations from raw text alone."""

from contextlib import ExitStack

import torch


@torch.no_grad()
def capture(context, texts):
    model = context.model
    stages = {'academy.word': model.word_emb, 'academy.pass1.norm': model.norm1,
              'academy.pass2.norm': model.norm2}
    for pass_id, blocks in ((1, model.blocks1), (2, model.blocks2)):
        stages.update({f'academy.pass{pass_id}.block{i}': block for i, block in enumerate(blocks)})
    heads = {'coarse_roles': model.coarse_tok_head, 'fine_roles': model.fine_tok_head,
             'fine_relations': model.fine_rel_head}
    captured = {}

    def remember(name, tensor):
        if name in captured:
            raise RuntimeError(f'Academy emitted {name} twice in one batch')
        # CPU float32 preserves small differences during geometry computation.
        captured[name] = tensor.detach().to(device='cpu', dtype=torch.float32)

    def observe(name):
        def hook(_module, _args, tensor):
            remember(name, tensor)
        return hook

    def read_input(_module, args):
        remember('academy.input', args[0])

    with ExitStack() as stack:
        for name, module in {**stages, **heads}.items():
            stack.enter_context(module.register_forward_hook(observe(name)))
        stack.enter_context(model.blocks1[0].register_forward_pre_hook(read_input))
        tokens, hidden, pad = context.encode(texts)
    if set(captured) != {*stages, *heads, 'academy.input'}:
        raise RuntimeError('One or more Academy activation stages were not captured')
    if not all(torch.isfinite(value).all().item() for value in captured.values()):
        raise FloatingPointError('Nonfinite Academy activations')
    if not torch.equal(captured['academy.pass2.norm'], hidden.detach().cpu().float()):
        raise RuntimeError('Final capture differs from historical Academy context')
    if [int(v) for v in (~pad).sum(1)] != [len(text) for text in tokens]:
        raise RuntimeError('Academy token mask differs from recorded text positions')
    records = []
    for i, row in enumerate(tokens):
        size = len(row)
        token_states = {name: captured[name][i, :size].clone() for name in (*stages, 'academy.input')}
        records.append(dict(tokens=row, stages=token_states, pooled=token_states['academy.pass2.norm'].mean(0),
                            coarse_roles=captured['coarse_roles'][i, :size].argmax(-1),
                            fine_roles=captured['fine_roles'][i, :size].argmax(-1),
                            fine_relations=captured['fine_relations'][i, :size, :size].clone()))
    return records
