"""NEXUS-032 model: Progressive Neural Growth + LittleBit-2 packed consolidation on HLR.

Reuses r3.HLR (which inherits nexus.growth.model.GrowthNexus) with zero modifications to prior modules.
Adds a native multi-round HLR forward path (`forward_epistemic`) for multi-hop epistemic, negation,
and contradiction reasoning using only raw 7-byte relation slots and HLR's own attention/blocks.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import torch
from torch import nn

from nexus.checkpoint import load as ckpt_load, save as ckpt_save
from nexus.data import TOK
from nexus.growth.model import Consolidated, GrowthConfig, GrowingLinear, Plastic
import nexus005r3 as r3
from nexus032_data import EpistemicTask, VERDICTS


def pack_epistemic(rows: list[EpistemicTask], device: torch.device) -> tuple[torch.Tensor, torch.Tensor]:
    """Pack typed facts ('P'/'N') and query ('E') into fixed 7-token byte slots.

    No answer or oracle path is ever supplied to the model.
    """
    slots = max(len(q.facts) for q in rows)
    seq: list[list[list[int]]] = []
    masks: list[list[bool]] = []
    for q in rows:
        encoded = [
            TOK.prompt(f"P:{u}>{v}" if kind == "P" else f"N:{u}!{v}")
            for kind, u, v in q.facts
        ]
        qs = TOK.prompt(f"E:{q.src}?{q.dst}")
        assert len(qs) == len(encoded[0]) == 7, f"Expected 7-byte slot, got {len(qs)} / {len(encoded[0])}"
        pad_count = slots - len(encoded)
        seq.append(encoded + [encoded[0]] * pad_count + [qs])
        masks.append([True] * len(encoded) + [False] * pad_count)
    return (
        torch.tensor(seq, device=device, dtype=torch.long),
        torch.tensor(masks, device=device, dtype=torch.bool),
    )


class HLRGrowth32(r3.HLR):
    def __init__(self, config: GrowthConfig, frozen: int = 0, active: bool = True):
        super().__init__(config, frozen=frozen, active=active)
        self.epistemic_head = nn.Linear(config.width, len(VERDICTS))

    def freeze_for_new_branch(self) -> None:
        """Freeze all base/consolidated parameters; train ONLY the active Plastic branch + epistemic_head."""
        for p in self.parameters():
            p.requires_grad_(False)
        for m in self.linears():
            if m.plastic is not None:
                m.plastic.requires_grad_(True)
        for p in self.epistemic_head.parameters():
            p.requires_grad_(True)

    def consolidate_all(self) -> None:
        """Pack active Plastic branch into 1-bit uint8 Consolidated buffers and freeze everything."""
        self.consolidate()
        for p in self.epistemic_head.parameters():
            p.requires_grad_(False)

    def forward_epistemic(
        self,
        inputs: tuple[torch.Tensor, torch.Tensor],
        rounds: int = 4,
    ) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor]]:
        x, mask = inputs
        b, s, t = x.shape
        e = self.run_blocks(self.embed(x[:, :-1].reshape(b * (s - 1), t)), 0, 2)[:, -1].reshape(b, s - 1, -1)
        q0 = self.run_blocks(self.embed(x[:, -1]), 0, 2)[:, -1]
        state = q0
        w1 = w2 = None
        for _ in range(rounds):
            coarse, w1 = self.read(state, e, mask)
            # Causal order: [state, coarse, q0] -> last token attends to all three.
            refined = self.run_blocks(torch.stack((state, coarse, q0), dim=1), 2, 4)[:, -1]
            fine, w2 = self.read(refined, e, mask)
            # Causal order: [state, fine, refined] -> last token attends to all three.
            state = self.run_blocks(torch.stack((state, fine, refined), dim=1), 4, 8)[:, -1]
        logits = self.epistemic_head(self.norm(state))
        return logits, (w1, w2)

    def storage_report(self) -> dict[str, int | float]:
        packed_bit_bytes = 0
        packed_meta_bytes = 0
        plastic_fp32_bytes = 0
        dense_equiv_bytes = 0
        other_fp32_bytes = 0
        n_growing = 0

        growing_param_ids: set[int] = set()
        for m in self.linears():
            n_growing += 1
            dense_equiv_bytes += m.no * m.ni * 4
            growing_param_ids.add(id(m.bias))
            other_fp32_bytes += m.bias.numel() * m.bias.element_size()
            for fmod in m.frozen:
                assert isinstance(fmod, Consolidated)
                packed_bit_bytes += fmod.left.numel() * fmod.left.element_size()
                packed_bit_bytes += fmod.right.numel() * fmod.right.element_size()
                packed_meta_bytes += (
                    fmod.row.numel() * fmod.row.element_size()
                    + fmod.col.numel() * fmod.col.element_size()
                    + fmod.scale.numel() * fmod.scale.element_size()
                    + fmod.gate.numel() * fmod.gate.element_size()
                )
            if m.plastic is not None:
                assert isinstance(m.plastic, Plastic)
                for p in m.plastic.parameters():
                    growing_param_ids.add(id(p))
                    plastic_fp32_bytes += p.numel() * p.element_size()

        for p in self.parameters():
            if id(p) not in growing_param_ids:
                other_fp32_bytes += p.numel() * p.element_size()

        total_bytes = packed_bit_bytes + packed_meta_bytes + plastic_fp32_bytes + other_fp32_bytes
        total_dense_equiv = dense_equiv_bytes + other_fp32_bytes
        return {
            "growing_linears": n_growing,
            "frozen_branches": self.frozen_count,
            "active_plastic": int(self.active),
            "packed_1bit_bytes": packed_bit_bytes,
            "packed_scales_bytes": packed_meta_bytes,
            "plastic_fp32_bytes": plastic_fp32_bytes,
            "other_fp32_bytes": other_fp32_bytes,
            "total_model_bytes": total_bytes,
            "dense_fp32_equivalent_bytes": total_dense_equiv,
            "linear_compression_ratio_vs_dense": round(
                dense_equiv_bytes / max(1, packed_bit_bytes + packed_meta_bytes + plastic_fp32_bytes),
                3,
            ),
            "trainable_params": sum(p.numel() for p in self.parameters() if p.requires_grad),
            "total_params": sum(p.numel() for p in self.parameters()),
        }


def load_from_r6_checkpoint(path: Path | str, device: torch.device) -> tuple[HLRGrowth32, dict]:
    """Load the frozen NEXUS-005R6 HLR checkpoint strictly (read-only) into HLRGrowth32."""
    ck = ckpt_load(Path(path))
    cfg = GrowthConfig(**ck["config"])
    model = HLRGrowth32(cfg, frozen=0, active=True)
    missing, unexpected = model.load_state_dict(ck["model"], strict=False)
    expected_missing = {"epistemic_head.weight", "epistemic_head.bias"}
    if set(missing) != expected_missing or unexpected:
        raise RuntimeError(f"Unexpected checkpoint key mismatch: missing={missing}, unexpected={unexpected}")
    return model.to(device), ck


def save_grown_checkpoint(model: HLRGrowth32, path: Path | str, meta: dict | None = None) -> None:
    payload = {
        "schema": "nexus032_hlr_growth_v1",
        "config": asdict(model.config),
        "topology": model.topology(),
        "model": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
        "storage": model.storage_report(),
        "meta": meta or {},
    }
    ckpt_save(Path(path), payload)


def load_grown_checkpoint(path: Path | str, device: torch.device) -> tuple[HLRGrowth32, dict]:
    ck = ckpt_load(Path(path))
    cfg = GrowthConfig(**ck["config"])
    topo = ck["topology"]
    model = HLRGrowth32(cfg, frozen=topo["frozen"], active=topo["active"])
    model.load_state_dict(ck["model"], strict=True)
    return model.to(device).eval(), ck
