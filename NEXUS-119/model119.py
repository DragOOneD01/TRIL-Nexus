"""NEXUS-119 language model adapter: Factor115 + hybrid structural masking."""

import torch
from model110 import ROLES
from model113 import tokenize
from model115 import Factor115
from dynamic118 import encode_with_mask, mask_positions


class Factor119(Factor115):
    """Factor115 whose parse encoder always uses the hybrid structural mask."""

    def parse_parts(self, text):
        raw = tokenize(text) or ['@none']
        mask_set = mask_positions(raw, model=self, mode='hybrid_structural')
        words, memory, pad = encode_with_mask(self, raw, mask_set)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words],
            dtype=torch.bool, device=self.device)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, memory, pad, pooled, ptr
