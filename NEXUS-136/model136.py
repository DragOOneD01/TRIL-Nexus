"""NEXUS-136 concept-grounded language model.

A fresh 128x2 transducer with an explicit learned concept memory:

- lexical tokens are encoded contextually;
- a learned lexicon maps token states to concept prototypes;
- concept facts train category/property/contrast/inverse relations in memory;
- action/item/attribute slots use concept prototypes (not a fixed answer table);
- owner/quantity use copy pointers;
- a trainable HRL grounding adapter (optional) reranks candidate objectives;
- the historical native HRL/Frontier core remains read-only and is used as the
  external execution/verification authority.
"""

import math

import torch
from torch import nn
from torch.nn import functional as F

from corpus136 import (
    ACTIONS, ATTRIBUTES, OBJECTS, RELATIONS, RELATION_INDEX, CONCEPT_INDEX,
    CONCEPT_IDS, OBJECT_SURFACE, ATTRIBUTE_SURFACE, ACTION_OP, TOKEN_RE,
    CONTROL_TOKENS,
)


TOKEN_RE_LOCAL = TOKEN_RE
ACTION_CONCEPTS = tuple(row[0] for row in ACTIONS)
OBJECT_CONCEPTS = tuple(row[0] for row in OBJECTS)
ATTRIBUTE_CONCEPTS = tuple(row[0] for row in ATTRIBUTES)
ACTION_IDS = tuple(CONCEPT_INDEX[item] for item in ACTION_CONCEPTS)
OBJECT_IDS = tuple(CONCEPT_INDEX[item] for item in OBJECT_CONCEPTS)
ATTRIBUTE_IDS = tuple(CONCEPT_INDEX[item] for item in ATTRIBUTE_CONCEPTS)
ACTION_LOCAL = {concept: index for index, concept in enumerate(ACTION_CONCEPTS)}
OBJECT_LOCAL = {concept: index for index, concept in enumerate(OBJECT_CONCEPTS)}
ATTRIBUTE_LOCAL = {concept: index for index, concept in enumerate(ATTRIBUTE_CONCEPTS)}


def tokenize(text):
    return TOKEN_RE_LOCAL.findall(str(text).casefold())


def build_vocabulary(rows):
    words = set()
    for row in rows:
        if row.get('kind') == 'sentence':
            words.update(row.get('tokens') or tokenize(row['text']))
    controls = list(CONTROL_TOKENS)
    return [*controls, *sorted(words - set(controls))]


class ConceptMemory(nn.Module):
    def __init__(self, num_concepts, dim):
        super().__init__()
        self.dim = dim
        self.prototypes = nn.Parameter(torch.randn(num_concepts, dim) * 0.02)
        self.relation_embed = nn.Embedding(len(RELATIONS), dim)
        self.fact_head = nn.Sequential(
            nn.Linear(dim, dim),
            nn.Tanh(),
            nn.Linear(dim, num_concepts),
        )

    def embed(self, ids):
        return self.prototypes[ids]

    def fact_logits(self, concept_ids, relation_ids):
        vector = self.prototypes[concept_ids] + self.relation_embed(relation_ids)
        return self.fact_head(vector)


class HRLAdapter(nn.Module):
    """Trainable HRL grounding/selection adapter (new NEXUS-136 parameters)."""

    def __init__(self, input_dim, hidden=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden),
            nn.Tanh(),
            nn.Linear(hidden, 1),
        )

    def forward(self, features):
        return self.net(features).squeeze(-1)


class Factor136(nn.Module):
    def __init__(self, vocabulary, dim=128, layers=2, heads=4, ff_dim=256,
                 dropout=0.10, max_len=32):
        super().__init__()
        self.vocab = list(vocabulary)
        self.ids = {word: index for index, word in enumerate(self.vocab)}
        self.dim = dim
        self.max_len = max_len
        self.token_embed = nn.Embedding(len(self.vocab), dim)
        self.pos_embed = nn.Embedding(max_len, dim)
        encoder_layer = nn.TransformerEncoderLayer(
            dim, heads, ff_dim, dropout=dropout, batch_first=True,
            norm_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=layers)
        self.concept_memory = ConceptMemory(len(CONCEPT_IDS), dim)
        self.action_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.item_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.attribute_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.owner_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.quantity_query = nn.Parameter(torch.randn(dim) * 0.02)
        self.quantity_none = nn.Parameter(torch.tensor(0.0))

    @property
    def device(self):
        return self.token_embed.weight.device

    def _encode_ids(self, ids, mask):
        length = ids.shape[1]
        positions = torch.arange(length, device=ids.device)
        state = self.token_embed(ids) + self.pos_embed(positions)[None]
        state = self.encoder(state, src_key_padding_mask=mask)
        return state

    def _pool(self, query, state, mask):
        logits = (query @ state.transpose(-1, -2)) / math.sqrt(self.dim)
        logits = logits.masked_fill(mask, -1e9)
        attention = F.softmax(logits, dim=-1)
        return attention @ state

    def _prepare_batch(self, rows):
        device = self.device
        tokens = [row['tokens'] for row in rows]
        max_len = max(1, min(self.max_len, max(len(item) for item in tokens)))
        ids = torch.zeros((len(rows), max_len), dtype=torch.long, device=device)
        mask = torch.ones((len(rows), max_len), dtype=torch.bool, device=device)
        for index, row_tokens in enumerate(tokens):
            row_tokens = row_tokens[:max_len]
            for pos, token in enumerate(row_tokens):
                ids[index, pos] = self.ids.get(token, 1)
                mask[index, pos] = False
        return tokens, ids, mask, max_len

    def forward_batch(self, rows):
        tokens, ids, mask, max_len = self._prepare_batch(rows)
        state = self._encode_ids(ids, mask)
        prototypes = self.concept_memory.prototypes
        scale = math.sqrt(self.dim)
        action_pool = self._pool(self.action_query, state, mask)
        item_pool = self._pool(self.item_query, state, mask)
        attribute_pool = self._pool(self.attribute_query, state, mask)
        action_logits = (action_pool @ prototypes[list(ACTION_IDS)].T) / scale
        item_logits = (item_pool @ prototypes[list(OBJECT_IDS)].T) / scale
        attribute_logits = (
            attribute_pool @ prototypes[list(ATTRIBUTE_IDS)].T) / scale
        owner_logits = (self.owner_query[None] @ state.transpose(-1, -2))
        owner_logits = owner_logits / scale
        owner_logits = owner_logits.masked_fill(mask, -1e9)
        quantity_token = (self.quantity_query[None] @ state.transpose(-1, -2))
        quantity_token = quantity_token / scale
        quantity_token = quantity_token.masked_fill(mask, -1e9)
        quantity_logits = torch.cat(
            [quantity_token, self.quantity_none.expand(len(rows), 1)], dim=1)
        lexicon_logits = (
            state @ prototypes.T) / scale
        targets = dict(
            action=[],
            item=[],
            attribute=[],
            owner=[],
            quantity=[],
            lexicon=[],
        )
        device = self.device
        for row_index, row in enumerate(rows):
            row_tokens = tokens[row_index][:max_len]
            targets['action'].append(ACTION_LOCAL[row['action_concept']])
            targets['item'].append(OBJECT_LOCAL[row['item_concept']])
            targets['attribute'].append(
                ATTRIBUTE_LOCAL[row['attribute_concept']])
            owner_position = next(
                (pos for pos, token in enumerate(row_tokens)
                 if token == row['owner']), 0)
            targets['owner'].append(owner_position)
            if row.get('quantity') is None:
                quantity_position = max_len
            else:
                quantity_token_text = str(row['quantity'])
                quantity_position = next(
                    (pos for pos, token in enumerate(row_tokens)
                     if token == quantity_token_text), max_len)
            targets['quantity'].append(quantity_position)
            concept_targets = list(row.get('token_concepts') or [])
            concept_targets = concept_targets[:max_len]
            concept_targets += [None] * (max_len - len(concept_targets))
            targets['lexicon'].append(
                [CONCEPT_INDEX[item] if item is not None else -100
                 for item in concept_targets])
        target = {key: torch.tensor(value, dtype=torch.long, device=device)
                  for key, value in targets.items()}
        losses = {}
        losses['action'] = F.cross_entropy(action_logits, target['action'])
        losses['item'] = F.cross_entropy(item_logits, target['item'])
        losses['attribute'] = F.cross_entropy(
            attribute_logits, target['attribute'])
        losses['owner'] = F.cross_entropy(owner_logits, target['owner'])
        losses['quantity'] = F.cross_entropy(
            quantity_logits, target['quantity'])
        losses['lexicon'] = F.cross_entropy(
            lexicon_logits.reshape(-1, len(CONCEPT_IDS)),
            target['lexicon'].reshape(-1), ignore_index=-100)
        return dict(
            state=state, mask=mask, tokens=tokens, max_len=max_len,
            action_logits=action_logits, item_logits=item_logits,
            attribute_logits=attribute_logits,
            owner_logits=owner_logits, quantity_logits=quantity_logits,
            lexicon_logits=lexicon_logits, target=target, losses=losses)

    def concept_loss_batch(self, rows):
        device = self.device
        concept_ids = torch.tensor(
            [CONCEPT_INDEX[row['concept']] for row in rows],
            dtype=torch.long, device=device)
        relation_ids = torch.tensor(
            [RELATION_INDEX[row['relation']] for row in rows],
            dtype=torch.long, device=device)
        target_ids = torch.tensor(
            [CONCEPT_INDEX[row['target']] for row in rows],
            dtype=torch.long, device=device)
        logits = self.concept_memory.fact_logits(concept_ids, relation_ids)
        return F.cross_entropy(logits, target_ids)

    def feature_batch(self, out, action_idx, item_idx, attribute_idx,
                      owner_idx, quantity_idx):
        """Build detached candidate features from a forward_batch output."""
        device = self.device
        batch = out['action_logits'].shape[0]
        rows = torch.arange(batch, device=device)
        action_lp = F.log_softmax(out['action_logits'], dim=-1)[rows, action_idx]
        item_lp = F.log_softmax(out['item_logits'], dim=-1)[rows, item_idx]
        attribute_lp = F.log_softmax(
            out['attribute_logits'], dim=-1)[rows, attribute_idx]
        owner_lp = F.log_softmax(
            out['owner_logits'], dim=-1)[rows, owner_idx]
        quantity_lp = F.log_softmax(
            out['quantity_logits'], dim=-1)[rows, quantity_idx]
        prototypes = self.concept_memory.prototypes
        action_ids = torch.tensor(ACTION_IDS, dtype=torch.long, device=device)
        object_ids = torch.tensor(OBJECT_IDS, dtype=torch.long, device=device)
        attribute_ids = torch.tensor(
            ATTRIBUTE_IDS, dtype=torch.long, device=device)
        action_proto = prototypes[action_ids[action_idx]]
        item_proto = prototypes[object_ids[item_idx]]
        attribute_proto = prototypes[attribute_ids[attribute_idx]]
        mask = out['mask']
        state = out['state']
        pooled = state.masked_fill(mask.unsqueeze(-1), 0).sum(dim=1)
        pooled = pooled / mask.logical_not().sum(dim=1, keepdim=True).clamp(min=1)
        evidence = torch.stack(
            [action_lp, item_lp, attribute_lp, owner_lp, quantity_lp], dim=-1)
        return torch.cat(
            [action_proto.detach(), item_proto.detach(),
             attribute_proto.detach(), pooled.detach(), evidence.detach()],
            dim=-1)

    def encode_text(self, text):
        tokens = tokenize(text)[:self.max_len]
        ids = torch.tensor(
            [[self.ids.get(token, 1) for token in tokens]],
            dtype=torch.long, device=self.device)
        mask = torch.zeros((1, len(tokens)), dtype=torch.bool, device=self.device)
        state = self._encode_ids(ids, mask)
        return tokens, state, mask

    def analyse_text(self, text):
        tokens, state, mask = self.encode_text(text)
        prototypes = self.concept_memory.prototypes
        scale = math.sqrt(self.dim)
        action_pool = self._pool(self.action_query, state, mask)
        item_pool = self._pool(self.item_query, state, mask)
        attribute_pool = self._pool(self.attribute_query, state, mask)
        action_logits = (action_pool @ prototypes[list(ACTION_IDS)].T) / scale
        item_logits = (item_pool @ prototypes[list(OBJECT_IDS)].T) / scale
        attribute_logits = (
            attribute_pool @ prototypes[list(ATTRIBUTE_IDS)].T) / scale
        owner_logits = (self.owner_query[None] @ state.transpose(-1, -2))
        owner_logits = owner_logits / scale
        owner_logits = owner_logits.masked_fill(mask, -1e9)
        quantity_token = (self.quantity_query[None] @ state.transpose(-1, -2))
        quantity_token = quantity_token / scale
        quantity_token = quantity_token.masked_fill(mask, -1e9)
        quantity_logits = torch.cat(
            [quantity_token, self.quantity_none.expand(1, 1)], dim=1)
        return dict(
            tokens=tokens, state=state, mask=mask,
            action_logits=action_logits, item_logits=item_logits,
            attribute_logits=attribute_logits, owner_logits=owner_logits,
            quantity_logits=quantity_logits)

    @staticmethod
    def _objective(action_concept, item_concept, attribute_concept,
                   owner, quantity, tokens):
        op = ACTION_OP[action_concept]
        objective = dict(
            op=op, owner=owner,
            item=OBJECT_SURFACE[item_concept],
            attribute=ATTRIBUTE_SURFACE[attribute_concept])
        quantity_value = None
        if op in ('add', 'sub'):
            if quantity is None:
                return None, None
            objective['quantity'] = quantity
            quantity_value = quantity
        return objective, quantity_value

    def candidate_features(self, analysis, action_local, item_local,
                           attribute_local, owner_position, quantity_position):
        state = analysis['state']
        mask = analysis['mask']
        prototypes = self.concept_memory.prototypes
        device = self.device
        action_logp = F.log_softmax(analysis['action_logits'], dim=-1)
        item_logp = F.log_softmax(analysis['item_logits'], dim=-1)
        attribute_logp = F.log_softmax(analysis['attribute_logits'], dim=-1)
        owner_logp = F.log_softmax(analysis['owner_logits'], dim=-1)
        quantity_logp = F.log_softmax(analysis['quantity_logits'], dim=-1)
        action_proto = prototypes[list(ACTION_IDS)[action_local]]
        item_proto = prototypes[list(OBJECT_IDS)[item_local]]
        attribute_proto = prototypes[list(ATTRIBUTE_IDS)[attribute_local]]
        pooled = state.masked_fill(mask.unsqueeze(-1), 0).sum(dim=1)
        pooled = pooled / mask.logical_not().sum(dim=1, keepdim=True).clamp(min=1)
        probs = torch.tensor(
            [[float(action_logp[0, action_local]),
              float(item_logp[0, item_local]),
              float(attribute_logp[0, attribute_local]),
              float(owner_logp[0, owner_position]),
              float(quantity_logp[0, quantity_position])]],
            dtype=pooled.dtype, device=device)
        return torch.cat([action_proto, item_proto, attribute_proto, pooled[0],
                          probs[0]], dim=-1)

    def top_candidates(self, text, top_k=6):
        analysis = self.analyse_text(text)
        tokens = analysis['tokens']
        length = len(tokens)
        if length == 0:
            return []
        action_logp = F.log_softmax(analysis['action_logits'], dim=-1)[0]
        item_logp = F.log_softmax(analysis['item_logits'], dim=-1)[0]
        attribute_logp = F.log_softmax(analysis['attribute_logits'], dim=-1)[0]
        owner_logp = F.log_softmax(analysis['owner_logits'], dim=-1)[0]
        quantity_logp = F.log_softmax(analysis['quantity_logits'], dim=-1)[0]
        top_action = torch.topk(action_logp, k=min(2, action_logp.numel())).indices.tolist()
        top_item = torch.topk(item_logp, k=min(2, item_logp.numel())).indices.tolist()
        top_attribute = torch.topk(
            attribute_logp, k=min(2, attribute_logp.numel())).indices.tolist()
        top_owner = torch.topk(owner_logp, k=min(2, owner_logp.numel())).indices.tolist()
        top_quantity = torch.topk(
            quantity_logp, k=min(2, quantity_logp.numel())).indices.tolist()
        combos = []
        for action_local in top_action:
            for item_local in top_item:
                for attribute_local in top_attribute:
                    for owner_pos in top_owner:
                        for quantity_pos in top_quantity:
                            score = float(
                                action_logp[action_local]
                                + item_logp[item_local]
                                + attribute_logp[attribute_local]
                                + owner_logp[owner_pos]
                                + quantity_logp[quantity_pos])
                            combos.append((score, action_local, item_local,
                                           attribute_local, owner_pos,
                                           quantity_pos))
        combos.sort(key=lambda item: item[0], reverse=True)
        candidates, seen = [], set()
        for score, action_local, item_local, attribute_local, owner_pos, \
                quantity_pos in combos:
            action_concept = ACTION_CONCEPTS[action_local]
            item_concept = OBJECT_CONCEPTS[item_local]
            attribute_concept = ATTRIBUTE_CONCEPTS[attribute_local]
            owner = tokens[owner_pos] if owner_pos < length else None
            quantity = None
            if quantity_pos < length:
                token = tokens[quantity_pos]
                if token.isdigit():
                    quantity = int(token)
            objective, quantity_value = self._objective(
                action_concept, item_concept, attribute_concept,
                owner, quantity, tokens)
            if objective is None or owner is None:
                continue
            key = tuple(sorted(objective.items()))
            if key in seen:
                continue
            seen.add(key)
            feature = self.candidate_features(
                analysis, action_local, item_local, attribute_local,
                owner_pos, quantity_pos)
            frame = dict(
                action_concept=action_concept,
                item_concept=item_concept,
                attribute_concept=attribute_concept,
                owner=owner, item=OBJECT_SURFACE[item_concept],
                attribute=ATTRIBUTE_SURFACE[attribute_concept],
                quantity=quantity_value, op=ACTION_OP[action_concept],
                objective=objective, score=score)
            candidates.append(dict(frame=frame, feature=feature, score=score))
            if len(candidates) >= top_k:
                break
        return candidates
