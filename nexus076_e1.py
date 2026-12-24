"""E1 learned binding, frozen native geometry and executable inventory contract."""
from pathlib import Path
import hashlib

import torch
from torch import nn
from torch.nn import functional as F

import nexus019r1 as geometry
import nexus021r1 as hrl
import nexus071r4r3_growth_grounder as academy
import nexus075r3_core as trunk
import nexus075r3_semantics as sem
import nexus075r3_verify as audit
from nexus.checkpoint import file_hash

ROOT = Path(__file__).resolve().parent
LIMIT = 64
TOKENS = 40
ACADEMY = ROOT / 'runs/NEXUS-071R4R13-ACADEMY/selected.pt'
ACADEMY_SHA = '5d5ce40e5674f4d32cd2c7a064f32c305d84e4d78b6ddf399665dc9e6de798cd'


class Context:
    def __init__(self, device):
        if file_hash(ACADEMY) != ACADEMY_SHA:
            raise ValueError('Academy checkpoint mismatch')
        self.interface = academy.NeuralGrowthRelationalInterfaceR3(ACADEMY, str(device))
        self.model = self.interface.model.eval().requires_grad_(False)
        self.device = device

    @torch.no_grad()
    def encode(self, texts):
        rows = [sem.words(text) for text in texts]
        if any(not 1 <= len(tokens) <= TOKENS for tokens in rows):
            raise ValueError(f'E1 accepts up to {TOKENS} tokens per assertion')
        size = max(map(len, rows))
        features = torch.zeros(len(rows), size, 5, dtype=torch.long)
        pad = torch.ones(len(rows), size, dtype=torch.bool)
        for i, tokens in enumerate(rows):
            features[i, :len(tokens)] = torch.tensor([academy.gr71r3.token_features(word) for word in tokens])
            pad[i, :len(tokens)] = False
        features, pad = features.to(self.device), pad.to(self.device)
        captured = []
        hook = self.model.norm2.register_forward_hook(lambda _m, _a, h: captured.append(h))
        try:
            self.model(features[..., 0], features[..., 1], features[..., 2],
                       features[..., 3:].float(), torch.zeros_like(features[..., 0]), pad, 1)
        finally:
            hook.remove()
        return rows, captured[0], pad


class Binding(nn.Module):
    """Two reads using native continuous feedback over the frozen 005R6 memory geometry."""
    def __init__(self, width, native):
        super().__init__()
        native_width = native.token.weight.shape[-1]
        self.features = nn.Linear(width, native_width)
        self.query = nn.Linear(width, native_width)
        self.feedback = nn.Linear(native_width, native_width)
        self.owner = nn.Linear(native_width, native_width, bias=False)
        self.item = nn.Linear(native_width, native_width, bias=False)
        self.quantity = nn.Linear(native_width, LIMIT + 1)
        self.kind = nn.Linear(native_width, 2)
        self.geometry = nn.Linear(native_width, native_width)

    def forward(self, contexts, pad, native):
        memory = F.normalize(self.features(contexts), dim=-1)
        pooled = contexts.masked_fill(pad[..., None], 0).sum(1) / (~pad).sum(1, keepdim=True)
        query = self.query(pooled)
        # Native R6 read returns a continuous expectation over relation entries.
        coarse, _ = native.read(query, memory, ~pad)
        refined = native.run_blocks(torch.stack((coarse, query), dim=1), 2, 4)[:, -1]
        evidence, _ = native.read(refined, memory, ~pad)
        state = native.run_blocks(torch.stack((evidence, refined), dim=1), 4, 8)[:, -1]
        symbols = native.token.weight[[ord(letter) for letter in geometry.SYMS]]
        soft_symbol = (self.geometry(state) @ symbols.T / symbols.shape[-1]**0.5).softmax(-1) @ symbols
        revisited, _ = native.read(query + self.feedback(soft_symbol), memory, ~pad)
        final = state + revisited
        owner = torch.einsum('bd,btd->bt', self.owner(final), memory).masked_fill(pad, -torch.inf)
        item = torch.einsum('bd,btd->bt', self.item(final), memory).masked_fill(pad, -torch.inf)
        return owner, item, self.quantity(final), self.kind(final), self.geometry(final)


def fingerprint(value, offset):
    return geometry.SYMS[offset + hashlib.sha256(value.casefold().encode()).digest()[0] % 8]


@torch.no_grad()
def rectangles(runtime):
    pairs = [(a, b) for a in geometry.SYMS[:8] for b in geometry.SYMS[8:]]
    donors = {
        (a, b): (next(x for x in geometry.SYMS[:8] if x != a),
                 next(x for x in geometry.SYMS[8:] if x != b))
        for a, b in pairs
    }
    bank = geometry.encode(runtime.r6, pairs, runtime.d, 8)['last']
    return {pair: vector.to(runtime.d) for pair, vector in geometry.rectangles(bank, pairs, donors).items()}


def cognitive_table(runtime):
    # Fixed independent interventions. Outcomes originate from the native VM.
    return [[sem.vm(runtime, f'{n}+3'), sem.vm(runtime, f'modulo({n})(5)')] for n in range(LIMIT + 1)]


@torch.no_grad()
def infer(model, context, native, texts):
    rows, hidden, pad = context.encode(texts)
    owner, item, quantity, kind, _ = model(hidden, pad, native)
    result = []
    for i, tokens in enumerate(rows):
        if kind[i].argmax().item() == 0:
            result.append(None)
            continue
        a, b = owner[i].argmax().item(), item[i].argmax().item()
        if a == b or not tokens[a].isalpha() or not tokens[b].isalpha():
            result.append(None)
            continue
        result.append((tokens[a].casefold(), tokens[b].casefold(), quantity[i].argmax().item()))
    return result


CATALOG = (
    ('bind_learned_e1', ('hypothesis',), 'binding'),
    ('inventory_015g', ('binding',), 'inventory'),
)


def cognitively_execute(core, text, hypothesis, intervention=None, seed=761):
    """Typed hypothesis enters 021R1 and the same inventory VM and replay as 075R3."""
    state = {'hypothesis': hypothesis}
    calls = 0
    selected = []
    for step in range(3):
        if 'inventory' in state:
            return dict(inventory=state['inventory'], controller_calls=calls, selected=selected)
        ready, ids, goal, edges, size = hrl.graph(CATALOG, state, set(), 'inventory', seed + step)
        if not ready:
            break
        scores, count = core.composer.paths(edges, [ids[c[0]] for c in ready], goal, size, '076-E1')
        calls += count
        reachable = [(score['distance'], i) for i, score in enumerate(scores) if 0 < score['distance'] < 16]
        if not reachable:
            break
        name = ready[min(reachable)[1]][0]
        selected.append(name)
        if name == 'bind_learned_e1':
            if hypothesis is None:
                break
            entity, item, quantity = hypothesis
            row = dict(id='0.0', entity=entity, property=item, unit=item, op='=', amount=quantity,
                       mult=1, period=None, guard=None, turn=1, span=text)
            slot = sem.key_of(row)
            state['binding'] = dict(prior={}, slots={slot: dict(entity=entity, property=item, unit=item)},
                                    rows=[row], horizon=1, period=None, turn=1, requests=[])
            if intervention:
                target, unit, addition = intervention
                if target == entity and unit == item:
                    state['binding']['rows'].append(dict(row, id='1.0', op='+', amount=addition,
                                                         span='Independent typed intervention', turn=2))
        else:
            out = sem.execute(core.rt, state['binding'])
            if out.get('error'):
                break
            audit.replay(core.rt, out)
            state['inventory'] = out['final']
    return dict(inventory=None, controller_calls=calls, selected=selected)

