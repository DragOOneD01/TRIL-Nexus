"""NEXUS-033 Cognitive Experience Bank (procedural / meta-cognitive, zero encyclopedic storage).

Tracks per-reasoning-pattern error rates and predictive entropy on a disjoint diagnostic split
and dynamically prioritizes hard / uncertain reasoning patterns for the next growth branch,
while preserving a floor weight on mastered patterns to prevent regression.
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


class CognitiveExperienceBank:
    """Stores compact procedural experience profiles (error rate & entropy per reasoning spec)."""

    def __init__(self, specs: tuple[str, ...] = TRAIN_SPECS, floor_weight: float = 0.15):
        self.specs = tuple(specs)
        self.floor_weight = float(floor_weight)
        self.weights: dict[str, float] = {s: 1.0 / len(self.specs) for s in self.specs}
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

        raw_scores: dict[str, float] = {}
        profile: dict[str, dict[str, float]] = {}
        for spec in self.specs:
            st = stats.get(spec)
            if not st or st["total"] <= 0:
                acc = 0.0
                mean_ent = 1.0
            else:
                acc = st["correct"] / st["total"]
                mean_ent = st["entropy_sum"] / st["total"]
            err = 1.0 - acc
            # Purely data-driven priority: high error + high uncertainty get more focus,
            # while mastered specs keep `floor_weight` as retention anchors.
            score = self.floor_weight + (err ** 1.5) * 2.5 + 0.35 * mean_ent
            raw_scores[spec] = score
            profile[spec] = {
                "accuracy": round(acc, 4),
                "error_rate": round(err, 4),
                "mean_norm_entropy": round(mean_ent, 4),
            }

        total_score = sum(raw_scores.values())
        self.weights = {s: raw_scores[s] / total_score for s in self.specs}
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
            rows.append(EpistemicTask(spec, facts, src, dst, verdict, "train_exp"))
        return rows

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "nexus033_cognitive_experience_bank_v1",
            "specs": list(self.specs),
            "floor_weight": self.floor_weight,
            "weights": dict(self.weights),
            "snapshots": list(self.snapshots),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CognitiveExperienceBank":
        bank = cls(specs=tuple(data["specs"]), floor_weight=float(data["floor_weight"]))
        bank.weights = {str(k): float(v) for k, v in data["weights"].items()}
        bank.snapshots = list(data.get("snapshots", []))
        return bank

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
