"""NEXUS-071R5R1A: Fixed Entity/Item-Only Word-Dropout 1-Bit Conservation Trainer.

Fixes the exact bug from NEXUS-071R5:
  - Applies `word_dropout=0.50` STRICTLY on `ENTITY` and `ITEM` tokens (never dropping pronouns
    `She/he/him/her/it`, prepositions `from/to`, or transfer verbs `gives/receives/transferred`!).
  - Trains on `1..3` transfer chains (matching 3-step `transfer` complexity) with 1-bit `GrowingLinear`
    + `005R6` Soft Feedback + `005R7` Biaffine Binding, followed by a single final 1-bit `consolidate()`.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import random
import time
from typing import Any

import torch
import torch.nn.functional as F

import nexus071r5_conservation_grounder as c5

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R5R1-CONSERVATION"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected.pt"


def train_conservation_r5r1(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs: int = 18,
    batch_size: int = 32,
    lr: float = 2.2e-3,
    rank: int = 64,
    entity_drop: float = 0.50,
    seed: int = 715101,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    # Train on 1..3 transfer chains so 3-step unseen transfer generalizes cleanly!
    train_docs = [c5.sample_conservation_example(rng, c5.SPLIT_VOCABS_R5["train"], max_transfers=3) for _ in range(1600)]
    dev_docs = [c5.sample_conservation_example(rng, c5.SPLIT_VOCABS_R5["dev"], max_transfers=3) for _ in range(120)]
    exam_docs = [c5.sample_conservation_example(rng, c5.SPLIT_VOCABS_R5["exam"], max_transfers=2) for _ in range(120)]
    transfer_docs = [c5.sample_conservation_example(rng, c5.SPLIT_VOCABS_R5["transfer"], max_transfers=3) for _ in range(120)]

    seen_set: set[int] = set()
    seen_mask = torch.zeros(c5.HASH_BUCKETS, dtype=torch.bool, device=device)
    for d in train_docs:
        for tk in d["toks"]:
            hw, _, _, _, _, _, _ = c5.token_features_r5(tk)
            seen_set.add(hw)
            seen_mask[hw] = True

    model = c5.NativeConservationGrounderR5(rank=rank, frozen=0, active=True).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-2)
    rel_w = torch.ones(len(c5.REL_TYPES_R5), device=device)
    rel_w[0] = 0.25
    rel_w[1:] = 2.0

    ent_id = c5.TROLE2ID["ENTITY"]
    item_id = c5.TROLE2ID["ITEM"]

    best_exact = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    updates = 0

    for ep in range(1, epochs + 1):
        cos_m = 0.12 + 0.88 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs)))
        ep_lr = lr * cos_m
        for pg in opt.param_groups:
            pg["lr"] = ep_lr

        rng.shuffle(train_docs)
        for i in range(0, len(train_docs), batch_size):
            grp = train_docs[i:i + batch_size]
            model.train()
            opt.zero_grad(set_to_none=True)
            b = c5._collate_r5(grp, model.max_len, device)
            w_in = torch.where(seen_mask[b["w"]], b["w"], torch.zeros_like(b["w"]))

            # CRITICAL FIX: drop ONLY ENTITY & ITEM hashes — NEVER pronouns, prepositions, or verbs!
            is_content = (b["y_tok"] == ent_id) | (b["y_tok"] == item_id)
            drop = is_content & (torch.rand_like(w_in.float()) < entity_drop)
            w_in = torch.where(drop, torch.zeros_like(w_in), w_in)

            out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], corrupt_prob=0.25)
            l_tok = (
                F.cross_entropy(out["c_tok"].reshape(-1, len(c5.TOK_ROLES_R5)), b["y_tok"].reshape(-1), ignore_index=-100)
                + F.cross_entropy(out["f_tok"].reshape(-1, len(c5.TOK_ROLES_R5)), b["y_tok"].reshape(-1), ignore_index=-100)
            )
            l_rel = (
                F.cross_entropy(out["c_rel"].reshape(-1, len(c5.REL_TYPES_R5)), b["y_rel"].reshape(-1), weight=rel_w, ignore_index=-100)
                + F.cross_entropy(out["f_rel"].reshape(-1, len(c5.REL_TYPES_R5)), b["y_rel"].reshape(-1), weight=rel_w, ignore_index=-100)
            )
            loss = l_tok + 1.5 * l_rel
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            updates += 1

        dev_m = c5.evaluate_conservation_split(model, dev_docs, seen_mask, device, batch_size)
        print(
            f"[NEXUS-071R5R1 ep {ep}/{epochs} | lr={ep_lr:.5f}] "
            f"dev_exact={dev_m['final_state_exact']:.4f} | dev_rel_F1={dev_m['rel_f1']:.4f} | "
            f"conserved={dev_m['conserved_rate']:.4f}",
            flush=True,
        )
        if dev_m["final_state_exact"] > best_exact + 1e-4:
            best_exact = dev_m["final_state_exact"]
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if dev_m["final_state_exact"] >= 0.98 and ep >= 8:
            break

    model.load_state_dict(best_state)
    exam_m = c5.evaluate_conservation_split(model, exam_docs, seen_mask, device, batch_size)
    transfer_m = c5.evaluate_conservation_split(model, transfer_docs, seen_mask, device, batch_size)

    model.consolidate()
    ckpt_path = run_dir / "selected.pt"
    tmp = ckpt_path.with_suffix(".tmp")
    torch.save({
        "stage": "NEXUS-071R5R1-CONSERVATION",
        "updates": updates,
        "seen_hashes": sorted(seen_set),
        "topology": model.topology(),
        "model_cfg": {
            "width": model.width, "heads": model.heads, "layers1": model.layers1,
            "layers2": model.layers2, "ff_mult": model.ff_mult, "rank": model.rank,
        },
        "metrics": {"dev_exact": best_exact, "exam": exam_m, "transfer": transfer_m},
        "state_dict": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
    }, tmp)
    os.replace(tmp, ckpt_path)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R5R1-CONSERVATION",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "selected_ckpt": str(ckpt_path),
        "selected_sha256": c5._sha256_file(ckpt_path),
        "dev_best_exact": best_exact,
        "exam": exam_m,
        "transfer_3step_unseen": transfer_m,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Train NEXUS-071R5R1 Entity-Only Dropout Identity-Conservation Competence")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs", type=int, default=18)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.2e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--seed", type=int, default=715101)
    args = ap.parse_args()
    train_conservation_r5r1(
        device_str=args.device, epochs=args.epochs, batch_size=args.batch_size,
        lr=args.lr, rank=args.rank, seed=args.seed,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
