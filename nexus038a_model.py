"""NEXUS-038A model: 3-Branch 1-Bit GrowthNexus HLR (005R6 + 033R1 Epistemic + 038A Multi-Axis).

Reuses HLRGrowth32 (`frozen=2`) read-only and grows Branch 2 (`rank=128`, `gate=0.0`) for
multi-axis dominance, trade-off detection, and scalar interpolation (`between A and B`).
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import torch
from torch import nn

from nexus.checkpoint import load as ckpt_load, save as ckpt_save
from nexus.data import TOK
from nexus.growth.model import GrowthConfig
from nexus032_model import HLRGrowth32
from nexus038a_data import AxisTask, COMPARE_VERDICTS, INTERP_VERDICTS


def pack_axis(rows: list[AxisTask], device: torch.device) -> tuple[torch.Tensor, torch.Tensor, list[str]]:
    """Pack multi-axis facts ('V' / 'B') and query ('I' / 'C') into exact 7-token byte slots."""
    slots = max(len(q.facts) for q in rows)
    seq: list[list[list[int]]] = []
    masks: list[list[bool]] = []
    kinds: list[str] = []
    for q in rows:
        encoded = [
            TOK.prompt(f"V:{f[1]}{f[2]}{f[3]}" if f[0] == "V" else f"B:{f[1]}{f[2]}{f[3]}")
            for f in q.facts
        ]
        qs = TOK.prompt(f"I:{q.q1}{q.q2}?" if q.query_kind == "I" else f"C:{q.q1}?{q.q2}")
        assert len(qs) == len(encoded[0]) == 7, f"Expected 7-byte slot, got {len(qs)} / {len(encoded[0])}"
        pad_count = slots - len(encoded)
        seq.append(encoded + [encoded[0]] * pad_count + [qs])
        masks.append([True] * len(encoded) + [False] * pad_count)
        kinds.append(q.query_kind)
    return (
        torch.tensor(seq, device=device, dtype=torch.long),
        torch.tensor(masks, device=device, dtype=torch.bool),
        kinds,
    )


class HLRGrowth38A(HLRGrowth32):
    def __init__(self, config: GrowthConfig, frozen: int = 2, active: bool = False):
        super().__init__(config, frozen=frozen, active=active)
        self.interp_head = nn.Linear(config.width, len(INTERP_VERDICTS))
        self.compare_head = nn.Linear(config.width, len(COMPARE_VERDICTS))

    def freeze_for_branch2(self) -> None:
        """Freeze ALL prior branches (0 & 1), embeddings, norms, and epistemic_head; train ONLY Branch 2 + axis heads."""
        for p in self.parameters():
            p.requires_grad_(False)
        for m in self.linears():
            if m.plastic is not None:
                m.plastic.requires_grad_(True)
        for p in self.interp_head.parameters():
            p.requires_grad_(True)
        for p in self.compare_head.parameters():
            p.requires_grad_(True)

    def consolidate_branch2(self) -> None:
        self.consolidate()
        for p in self.parameters():
            p.requires_grad_(False)

    def forward_axis(
        self,
        inputs: tuple[torch.Tensor, torch.Tensor, list[str]],
        rounds: int = 4,
    ) -> torch.Tensor:
        x, mask, kinds = inputs
        b, s, t = x.shape
        e = self.run_blocks(self.embed(x[:, :-1].reshape(b * (s - 1), t)), 0, 2)[:, -1].reshape(b, s - 1, -1)
        q0 = self.run_blocks(self.embed(x[:, -1]), 0, 2)[:, -1]
        state = q0
        for _ in range(rounds):
            coarse, _ = self.read(state, e, mask)
            refined = self.run_blocks(torch.stack((state, coarse, q0), dim=1), 2, 4)[:, -1]
            fine, _ = self.read(refined, e, mask)
            state = self.run_blocks(torch.stack((state, fine, refined), dim=1), 4, 8)[:, -1]
        normed = self.norm(state)
        interp_logits = self.interp_head(normed)
        compare_logits = self.compare_head(normed)
        is_interp = torch.tensor([k == "I" for k in kinds], device=x.device, dtype=torch.bool)[:, None]
        return torch.where(is_interp, interp_logits, compare_logits)


def load_from_promoted_b2(path: Path | str, device: torch.device) -> tuple[HLRGrowth38A, dict]:
    ck = ckpt_load(Path(path))
    cfg = GrowthConfig(**ck["config"])
    topo = ck["topology"]
    if topo != {"frozen": 2, "active": False}:
        raise RuntimeError(f"Expected promoted b2 topology frozen=2/active=False, got {topo}")
    model = HLRGrowth38A(cfg, frozen=2, active=False)
    missing, unexpected = model.load_state_dict(ck["model"], strict=False)
    expected_missing = {"interp_head.weight", "interp_head.bias", "compare_head.weight", "compare_head.bias"}
    if set(missing) != expected_missing or unexpected:
        raise RuntimeError(f"Unexpected checkpoint key mismatch: missing={missing}, unexpected={unexpected}")
    return model.to(device).eval(), ck


def save_b3_checkpoint(model: HLRGrowth38A, path: Path | str, meta: dict | None = None) -> None:
    payload = {
        "schema": "nexus038a_hlr_growth_b3_v1",
        "config": asdict(model.config),
        "topology": model.topology(),
        "model": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
        "storage": model.storage_report(),
        "meta": meta or {},
    }
    ckpt_save(Path(path), payload)


def load_b3_checkpoint(path: Path | str, device: torch.device) -> tuple[HLRGrowth38A, dict]:
    ck = ckpt_load(Path(path))
    cfg = GrowthConfig(**ck["config"])
    topo = ck["topology"]
    model = HLRGrowth38A(cfg, frozen=topo["frozen"], active=topo["active"])
    model.load_state_dict(ck["model"], strict=True)
    return model.to(device).eval(), ck
