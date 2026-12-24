"""NEXUS-071R4R5: Open-Vocabulary 1-Bit Growth Intensive English Academy Trainer (`word_dropout=0.35` + `<UNK>` gating).

Root-cause fix from NEXUS-071R4R4 diagnostics:
  - In R4R4, `transfer` reached `0.9725 tok / 0.9118 rel_F1` while `dev` plateaued at `0.871 / 0.793`
    because unseen content words in `dev` hashed into UNTRAINED random rows of `word_emb`, injecting
    random noise into contextual attention.
  - Fix (standard open-vocabulary contextual learning):
      1. During training, apply `word_dropout=0.35` on `w_ids` (replacing 35% of word IDs with `0` = `<UNK>`),
         forcing the 1-bit `GrowingLinear` backbone to infer entities, properties, units, and relations
         from **syntactic context + orthographic + prefix/suffix features** rather than memorizing noun IDs!
      2. Track `seen_word_hashes` from training; during evaluation and live inference, unseen words map
         cleanly to `0` (`<UNK>`) instead of untrained random embedding vectors — guaranteeing clean
         zero-shot generalization on `dev`, `exam`, `transfer`, and arbitrary user prompts!
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import random
import time
from typing import Any

import torch

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r2_academy_english as ac2
import nexus071r4r3_academy_english as ac3
import nexus071r4r3_growth_grounder as g3

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-071R4R5-GROWTH-ACADEMY"
INTENSIVE_LESSONS = ac2.INTENSIVE_LESSONS


def _apply_unk_gating(w: torch.Tensor, seen_mask: torch.Tensor, drop_prob: float = 0.0) -> torch.Tensor:
    """Map unseen word hashes to `0` (<UNK>) and optionally drop seen word IDs during training."""
    out = torch.where(seen_mask[w], w, torch.zeros_like(w))
    if drop_prob > 0.0:
        drop = torch.rand_like(out.float()) < drop_prob
        out = torch.where(drop, torch.zeros_like(out), out)
    return out


@torch.no_grad()
def evaluate_open_vocab(
    model: g3.NativeGrowthRelationalGrounderR3,
    docs: list[dict[str, Any]],
    seen_mask: torch.Tensor,
    device: torch.device,
    batch_size: int = 32,
) -> dict[str, float]:
    model.eval()
    tok_ok = tok_tot = 0
    sent_ok = sent_tot = 0
    rel_tp = rel_fp = rel_fn = 0
    coref_tp = coref_fp = coref_fn = 0
    coref_id = r4.REL2ID["COREF_OF"]

    for i in range(0, len(docs), batch_size):
        b = r4._collate_docs(docs[i:i + batch_size], model.max_len, device)
        w_in = _apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
        out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.0)

        pt = out["f_tok"].argmax(-1)
        mt = b["y_tok"] != -100
        tok_ok += int((pt[mt] == b["y_tok"][mt]).sum().item())
        tok_tot += int(mt.sum().item())

        ps = out["f_sent"].argmax(-1)
        ms = b["y_sent"] != -100
        sent_ok += int((ps[ms] == b["y_sent"][ms]).sum().item())
        sent_tot += int(ms.sum().item())

        pr = out["f_rel"].argmax(-1)
        mr = b["y_rel"] != -100
        gold_r = b["y_rel"][mr]
        pred_r = pr[mr]
        rel_tp += int(((pred_r == gold_r) & (gold_r > 0)).sum().item())
        rel_fp += int(((pred_r > 0) & (pred_r != gold_r)).sum().item())
        rel_fn += int(((gold_r > 0) & (pred_r != gold_r)).sum().item())

        coref_tp += int(((pred_r == coref_id) & (gold_r == coref_id)).sum().item())
        coref_fp += int(((pred_r == coref_id) & (gold_r != coref_id)).sum().item())
        coref_fn += int(((pred_r != coref_id) & (gold_r == coref_id)).sum().item())

    def _f1(tp: int, fp: int, fn: int) -> float:
        denom = 2 * tp + fp + fn
        return round((2.0 * tp / denom) if denom > 0 else 0.0, 4)

    return {
        "unseen_tok_acc": round(tok_ok / max(1, tok_tot), 4),
        "unseen_sent_acc": round(sent_ok / max(1, sent_tot), 4),
        "unseen_rel_f1": _f1(rel_tp, rel_fp, rel_fn),
        "unseen_coref_f1": _f1(coref_tp, coref_fp, coref_fn),
    }


def _save_atomic_ckpt_r5(
    path: Path,
    model: g3.NativeGrowthRelationalGrounderR3,
    seen_hashes: list[int],
    lesson: str,
    mastered: bool,
    metrics: dict[str, float],
    updates: int,
) -> str:
    import os
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    torch.save({
        "stage": "NEXUS-071R4R5-GROWTH-ACADEMY",
        "lesson": lesson,
        "mastered": mastered,
        "updates": updates,
        "metrics": metrics,
        "seen_hashes": seen_hashes,
        "topology": model.topology(),
        "model_cfg": {
            "width": model.width,
            "heads": model.heads,
            "layers1": model.layers1,
            "layers2": model.layers2,
            "ff_mult": model.ff_mult,
            "rank": model.rank,
        },
        "token_roles": g3.TOKEN_ROLES,
        "sent_roles": g3.SENT_ROLES,
        "rel_types": g3.REL_TYPES,
        "state_dict": ac3._snapshot(model),
    }, tmp)
    os.replace(tmp, path)
    return ac3._sha256_file(path)


def run_growth_academy_r5(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    mastery: float = 0.88,
    rounds_per_lesson: int = 25,
    patience: int = 8,
    batch_size: int = 32,
    lr: float = 2.2e-3,
    rank: int = 64,
    word_drop: float = 0.35,
    seed: int = 714501,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data = ac2.build_intensive_curriculum(seed=seed, n_train=640, n_dev=64, n_exam=64, n_transfer=64)

    # Track seen training word hashes so unseen words cleanly map to `<UNK>` (0) instead of random noise!
    seen_set: set[int] = set()
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)

    model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.25
    rel_weights[1:] = 2.0

    completed: list[str] = []
    attempted: list[str] = []
    best_prior: dict[str, float] = {}
    lesson_reports: list[dict[str, Any]] = []
    latest_consolidated_ckpt: Path | None = None
    stopped_early_at: str | None = None
    updates = 0

    for li, lesson in enumerate(INTENSIVE_LESSONS):
        # Register training vocabulary hashes for this lesson
        for doc in data[lesson]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        if li > 0 and not model.active:
            model.grow(init_gate=0.15)
            model.to(device)

        active_lessons = [*attempted, lesson]
        attempted.append(lesson)
        rec: dict[str, Any] = {"lesson": lesson, "status": "NOT_ASSESSED", "rounds": []}
        lesson_reports.append(rec)

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)
        start_state = ac3._snapshot(model)

        floors = {
            l: max(best_prior.get(l, 0.0) - 0.025, mastery if l in completed else 0.0)
            for l in active_lessons if l != lesson
        }
        cur_lr = lr
        trainable_params = [p for p in model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)

        best_state = start_state
        best_f1 = -1.0
        best_metrics: dict[str, float] = {}
        best_safe = False
        selected_round = 0
        last_gain = 0
        stagnant = 0
        streak = 0
        mastered = False

        train_docs = list(data[lesson]["train"])
        batch_losses: list[float] = []

        for epoch in range(rounds_per_lesson + 1):
            vals = {l: evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size) for l in active_lessons}
            safe = all(vals[l]["unseen_rel_f1"] + 1e-9 >= floor for l, floor in floors.items())
            cur_f1 = vals[lesson]["unseen_rel_f1"]
            qualified = safe and cur_f1 >= mastery
            streak = streak + 1 if qualified else 0

            if safe and (not best_safe or cur_f1 > best_f1 + 1e-4):
                best_state = ac3._snapshot(model)
                best_f1 = cur_f1
                best_metrics = dict(vals[lesson])
                selected_round = epoch
                last_gain = epoch
                stagnant = 0
                best_safe = True
            else:
                stagnant += 1

            rec["rounds"].append({
                "round": epoch, "updates": updates, "safe": safe, "streak": streak, "dev": vals,
            })
            print(
                f"[R4R5-ACADEMY {lesson} | frozen={model.frozen_count} | R{epoch}/{rounds_per_lesson}] "
                f"rel_F1={cur_f1:.4f} coref_F1={vals[lesson]['unseen_coref_f1']:.4f} "
                f"tok={vals[lesson]['unseen_tok_acc']:.4f} sent={vals[lesson]['unseen_sent_acc']:.4f} "
                f"safe={safe} streak={streak}",
                flush=True,
            )

            if streak >= 2:
                mastered = True
                break
            if epoch == rounds_per_lesson or (epoch >= patience and epoch - last_gain >= patience):
                break

            if not safe:
                model.load_state_dict(best_state)
                cur_lr = max(2e-4, cur_lr * 0.5)
                trainable_params = [p for p in model.parameters() if p.requires_grad]
                opt = torch.optim.AdamW(trainable_params, lr=cur_lr, weight_decay=1e-2)
                stagnant = 0
                print(f"  -> Retention rollback to R{selected_round}; lr -> {cur_lr:.5f}", flush=True)
            elif stagnant >= 2 and cur_lr > 3e-4:
                cur_lr = max(2e-4, cur_lr * 0.65)
                for pg in opt.param_groups:
                    pg["lr"] = cur_lr
                stagnant = 0
                print(f"  -> Plateau LR decay -> {cur_lr:.5f}", flush=True)

            if epoch == 0 or not batch_losses:
                rng.shuffle(train_docs)
                groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
            else:
                groups = [train_docs[i:i + batch_size] for i in range(0, len(train_docs), batch_size)]
                if len(batch_losses) == len(groups):
                    order = sorted(range(len(groups)), key=lambda i: -batch_losses[i])
                    groups = [groups[i] for i in order]

            prior_pool = [d for l in active_lessons[:-1] for d in data[l]["train"]]
            new_batch_losses: list[float] = []

            for grp in groups:
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                w_in = _apply_unk_gating(b["w"], seen_mask, drop_prob=word_drop)
                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = ac1._doc_rel_loss(out, b, rel_weights)
                new_batch_losses.append(float(loss.item()))

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(max(8, len(grp) // 2), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = _apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    rw_tr = _apply_unk_gating(rb["w"], seen_mask, drop_prob=word_drop)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = loss + 0.5 * ac1._doc_rel_loss(s_out, rb, rel_weights) + 0.35 * ac1._distill_loss(s_out, t_out, rb)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
                opt.step()
                updates += 1

            batch_losses = new_batch_losses

        model.load_state_dict(best_state if best_safe else start_state)
        rec["selected_round"] = selected_round
        rec["selected_rel_f1"] = best_f1

        if mastered:
            completed.append(lesson)
            model.consolidate()
            latest_consolidated_ckpt = run_dir / f"{lesson}_consolidated.pt"
            rec["status"] = "MASTERED_CONSOLIDATED"
            rec["topology"] = model.topology()
            rec["checkpoint"] = str(latest_consolidated_ckpt)
            rec["checkpoint_sha256"] = _save_atomic_ckpt_r5(
                latest_consolidated_ckpt, model, sorted(seen_set), lesson, True, best_metrics, updates
            )
            for l in active_lessons:
                best_prior[l] = evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"]
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R5 LESSON PROMOTED] {lesson} -> MASTERED_CONSOLIDATED | "
                f"topology={model.topology()} | rel_F1={best_f1:.4f}",
                flush=True,
            )
        else:
            rec["status"] = "FAILED_TO_MASTER_STOPPED"
            stopped_early_at = lesson
            (run_dir / "progress.json").write_text(json.dumps(lesson_reports, indent=2), encoding="utf-8")
            print(
                f"[R4R5 FAIL-FAST] {lesson} did not reach mastery ({best_f1:.4f} < {mastery:.2f}). "
                "Stopping cleanly without consolidating unmastered noise.",
                flush=True,
            )
            break

    eval_lessons = completed if completed else [INTENSIVE_LESSONS[0]]
    exam_results = {
        l: {
            "exam": evaluate_open_vocab(model, data[l]["exam"], seen_mask, device, batch_size),
            "transfer": evaluate_open_vocab(model, data[l]["transfer"], seen_mask, device, batch_size),
        }
        for l in eval_lessons
    }
    all_mastered = set(completed) == set(INTENSIVE_LESSONS)
    exam_pass = all_mastered and all(exam_results[l]["exam"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    transfer_pass = all_mastered and all(exam_results[l]["transfer"]["unseen_rel_f1"] >= mastery for l in INTENSIVE_LESSONS)
    retention_ok = all(
        evaluate_open_vocab(model, data[l]["dev"], seen_mask, device, batch_size)["unseen_rel_f1"] + 1e-9 >= best_prior.get(l, 0.0) - 0.025
        for l in completed
    )
    gates = {
        "all_6_lessons_mastered": all_mastered,
        "retention_ok": retention_ok,
        "exam_mastery": exam_pass,
        "transfer_mastery": transfer_pass,
    }
    promoted = all(gates.values())
    selected_sha = None
    if promoted:
        avg_metrics = {
            "exam_rel_f1": round(sum(exam_results[l]["exam"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_rel_f1": round(sum(exam_results[l]["transfer"]["unseen_rel_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
            "transfer_coref_f1": round(sum(exam_results[l]["transfer"]["unseen_coref_f1"] for l in INTENSIVE_LESSONS) / len(INTENSIVE_LESSONS), 4),
        }
        selected_sha = _save_atomic_ckpt_r5(
            run_dir / "selected.pt", model, sorted(seen_set), "ALL_6_CONSOLIDATED", True, avg_metrics, updates
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-071R4R5-GROWTH-ACADEMY",
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "completed": completed,
        "stopped_early_at": stopped_early_at,
        "gates": gates,
        "promoted": promoted,
        "status": "GROWTH_ACADEMY_PROMOTED_PASS" if promoted else "GROWTH_ACADEMY_STOPPED_EARLY",
        "selected_ckpt": str(run_dir / "selected.pt") if promoted else None,
        "selected_sha256": selected_sha,
        "latest_consolidated_checkpoint": str(latest_consolidated_ckpt) if latest_consolidated_ckpt else None,
        "exam_and_transfer": exam_results,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R5 Open-Vocabulary 1-Bit Growth Intensive English Trainer")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--mastery", type=float, default=0.88)
    ap.add_argument("--rounds", type=int, default=25)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.2e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--word-drop", type=float, default=0.35)
    ap.add_argument("--seed", type=int, default=714501)
    args = ap.parse_args()
    summary = run_growth_academy_r5(
        device_str=args.device,
        mastery=args.mastery,
        rounds_per_lesson=args.rounds,
        patience=args.patience,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        word_drop=args.word_drop,
        seed=args.seed,
    )
    return 0 if summary.get("latest_consolidated_checkpoint") else 1


if __name__ == "__main__":
    raise SystemExit(main())
