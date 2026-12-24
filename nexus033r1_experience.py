"""NEXUS-033R1 Damped Cognitive Experience Bank (70% uniform + 30% EMA error focus).

Prevents ping-pong oscillation by mixing a guaranteed 70% uniform distribution across all
reasoning patterns with a 30% EMA-smoothed priority over high-error patterns (ratio capped <= 2.0x).
Zero encyclopedic / internet knowledge storage.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import random
from typing import Any

import torch
from torch.nn import functional as F

from nexus032_data import EpistemicTask, TRAIN_SPECS, _sample_spec
from nexus032_model import HLRGrowth32, pack_epistemic


class DampedExperienceBank:
    def __init__(
        self,
        specs: tuple[str, ...] = TRAIN_SPECS,
        uniform_mix: float = 0.70,
        ema_alpha: float = 0.30,
        max_ratio: float = 2.0,
    ):
        self.specs = tuple(specs)
        self.uniform_mix = float(uniform_mix)
        self.ema_alpha = float(ema_alpha)
        self.max_ratio = float(max_ratio)
        u = 1.0 / len(self.specs)
        self.weights: dict[str, float] = {s: u for s in self.specs}
        self.snapshots: list[dict[str, Any]] = []

    @torch.no_grad()
    def update_from_model(
        self,
        model: HLRGrowth32,
        diag_rows: list[EpistemicTask],
        device: torch.device,
        batch_size: int,
        rounds: int,
        tag: str,
    ) -> dict[str, Any]:
        model.eval()
        stats: dict[str, dict[str, float]] = defaultdict(
            lambda: {"correct": 0.0, "total": 0.0, "entropy_sum": 0.0}
        )
        for i in range(0, len(diag_rows), batch_size):
            chunk = diag_rows[i : i + batch_size]
            logits, _ = model.forward_epistemic(pack_epistemic(chunk, device), rounds=rounds)
            probs = F.softmax(logits, dim=-1)
            ent = -(probs * probs.clamp_min(1e-9).log()).sum(dim=-1) / torch.log(
                torch.tensor(float(logits.shape[-1]), device=device)
            )
            preds = logits.argmax(dim=-1).cpu().tolist()
            ents = ent.cpu().tolist()
            for row, pred, h in zip(chunk, preds, ents):
                st = stats[row.group]
                st["total"] += 1.0
                st["correct"] += float(pred == row.verdict)
                st["entropy_sum"] += float(h)

        raw_err: dict[str, float] = {}
        profile: dict[str, dict[str, float]] = {}
        for spec in self.specs:
            st = stats.get(spec)
            acc = (st["correct"] / st["total"]) if (st and st["total"] > 0) else 0.0
            mean_ent = (st["entropy_sum"] / st["total"]) if (st and st["total"] > 0) else 1.0
            err = 1.0 - acc
            raw_err[spec] = 0.25 + 1.5 * err + 0.25 * mean_ent
            profile[spec] = {
                "accuracy": round(acc, 4),
                "error_rate": round(err, 4),
                "mean_norm_entropy": round(mean_ent, 4),
            }

        tot_err = sum(raw_err.values())
        u = 1.0 / len(self.specs)
        # 70% uniform + 30% error focus, then EMA-damped with previous weights.
        updated: dict[str, float] = {}
        for spec in self.specs:
            p_err = raw_err[spec] / tot_err
            p_target = self.uniform_mix * u + (1.0 - self.uniform_mix) * p_err
            updated[spec] = (1.0 - self.ema_alpha) * self.weights[spec] + self.ema_alpha * p_target

        # Cap max/min ratio to strictly prevent starvation/oscillation.
        lo = min(updated.values())
        cap = lo * self.max_ratio
        clamped = {s: min(v, cap) for s, v in updated.items()}
        z = sum(clamped.values())
        self.weights = {s: v / z for s, v in clamped.items()}

        snap = {
            "tag": tag,
            "profile": profile,
            "sampling_weights": {s: round(w, 4) for s, w in self.weights.items()},
        }
        self.snapshots.append(snap)
        return snap

    def sample_batch(
        self,
        rng: random.Random,
        batch_size: int,
        banned: set[str],
    ) -> list[EpistemicTask]:
        spec_list = list(self.specs)
        weight_list = [self.weights[s] for s in spec_list]
        chosen_specs = rng.choices(spec_list, weights=weight_list, k=batch_size)
        local_seen = set(banned)
        rows: list[EpistemicTask] = []
        for spec in chosen_specs:
            facts, src, dst, verdict = _sample_spec(rng, spec, local_seen)
            rows.append(EpistemicTask(spec, facts, src, dst, verdict, "train_damped"))
        return rows

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "nexus033r1_damped_experience_bank_v1",
            "specs": list(self.specs),
            "uniform_mix": self.uniform_mix,
            "ema_alpha": self.ema_alpha,
            "max_ratio": self.max_ratio,
            "weights": dict(self.weights),
            "snapshots": list(self.snapshots),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DampedExperienceBank":
        bank = cls(
            specs=tuple(data["specs"]),
            uniform_mix=float(data["uniform_mix"]),
            ema_alpha=float(data["ema_alpha"]),
            max_ratio=float(data["max_ratio"]),
        )
        bank.weights = {str(k): float(v) for k, v in data["weights"].items()}
        bank.snapshots = list(data.get("snapshots", []))
        return bank

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
