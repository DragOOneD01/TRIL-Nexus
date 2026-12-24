"""NEXUS-073BR2: Strict Per-Stage Consolidation Gate (`--resume-from` + `--stages`, NEVER advances before consolidating).

Extends `NEXUS-073BR1` (zero edits to prior versions) with a strict per-stage consolidation gate:
  - Stage `S(k)` MUST reach unseen-vocabulary mastery (`unseen_rel_f1 >= --mastery`,
    `cf_wrong_entity_err <= --max-cf-err`, and `prior_min >= --prior-floor`) before advancing to `S(k+1)`.
  - When `S(k)` passes, it saves `<stage>_consolidated.pt` atomically (with SHA-256) and advances.
  - If `S(k)` does NOT reach consolidation within `--epochs-per-stage`, training stops cleanly at `S(k)`
    (saves `<stage>_partial.pt` so you can resume directly on `S(k)` via `--resume-from` + `--stages S<k>`),
    writes `summary_073br2.json`, and NEVER advances to `S(k+1)`!
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import random
import time
from typing import Any

import torch

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r1_academy_trainer as ac1
import nexus071r4r3_academy_english as ac3
import nexus071r4r3_growth_grounder as g3
import nexus071r4r5_academy_english as ac5
import nexus073b_identity_trainer as tr73b
import nexus073br1_identity_trainer as tr73br1

ROOT = Path(__file__).resolve().parent
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-073BR2-IDENTITY"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected_073br2.pt"
STAGES_073B = tr73b.STAGES_073B


def run_nexus073br2(
    stages: list[int],
    resume_from: Path | None = None,
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs_per_stage: int = 15,
    mastery: float = 0.90,
    max_cf_err: float = 0.05,
    prior_floor: float = 0.85,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 64,
    entity_drop: float = 0.45,
    final_consolidate: bool = True,
    seed: int = 732201,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    data: dict[str, dict[str, list[dict[str, Any]]]] = {}
    counts = {"train": 640, "dev": 80, "exam": 80, "transfer": 80}
    rng_data = random.Random(732001)
    for s_idx, s_name in enumerate(STAGES_073B, 1):
        data[s_name] = {
            sp: [tr73b.sample_stage_doc(rng_data, tr73b.VOCABS_073B[sp], s_idx) for _ in range(cnt)]
            for sp, cnt in counts.items()
        }

    seen_set: set[int] = set()
    seen_mask = torch.zeros(g3.HASH_BUCKETS, dtype=torch.bool, device=device)
    grew_from_frozen = False
    updates = 0

    if resume_from is not None:
        if not resume_from.exists():
            raise FileNotFoundError(f"Resume checkpoint not found: `{resume_from}`")
        ckpt = torch.load(resume_from, map_location=device, weights_only=False)
        topo = ckpt["topology"]
        cfg = ckpt["model_cfg"]
        model = g3.NativeGrowthRelationalGrounderR3(
            width=cfg["width"], heads=cfg["heads"], layers1=cfg["layers1"], layers2=cfg["layers2"],
            ff_mult=cfg["ff_mult"], rank=cfg["rank"],
            frozen=int(topo["frozen_branches"]), active=bool(topo["active_plastic"]),
        ).to(device)
        model.load_state_dict(ckpt["state_dict"])
        for hw in ckpt.get("seen_hashes", []):
            seen_set.add(hw)
            seen_mask[hw] = True
        updates = int(ckpt.get("updates", 0))
        if not model.active:
            model.grow(init_gate=0.05)
            model.to(device)
            grew_from_frozen = True
        print(
            f"[NEXUS-073BR2 RESUME] Loaded `{resume_from.name}` | grew_new_plastic={grew_from_frozen} | "
            f"stages={[STAGES_073B[i - 1] for i in stages]} | gate: rel_F1>={mastery}, cf_err<={max_cf_err}",
            flush=True,
        )
    else:
        model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
        for p in model.parameters():
            p.requires_grad_(True)
        print(
            f"[NEXUS-073BR2 FRESH] stages={[STAGES_073B[i - 1] for i in stages]} | "
            f"gate: rel_F1>={mastery}, cf_err<={max_cf_err}",
            flush=True,
        )

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.30
    rel_weights[1:] = 2.0

    ent_id = r4.ROLE2ID["ENTITY"]
    prop_id = r4.ROLE2ID["PROPERTY"]
    unit_id = r4.ROLE2ID["UNIT"]

    stage_reports: list[dict[str, Any]] = []
    consolidated_stages: list[str] = []
    stopped_at_stage: str | None = None
    latest_ckpt: Path | None = None

    for s_idx in stages:
        s_name = STAGES_073B[s_idx - 1]
        for doc in data[s_name]["train"]:
            for tk in doc["toks"]:
                hw, _, _, _, _ = gr71r3.token_features(tk)
                seen_set.add(hw)
                seen_mask[hw] = True

        prior_stage_names = [STAGES_073B[k - 1] for k in range(1, s_idx)]
        active_eval_names = [*prior_stage_names, s_name]

        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)

        stage_lr = lr if (s_idx == 1 and resume_from is None) else lr * 0.75
        opt, params = tr73br1._make_opt(model, stage_lr, grew_from_frozen)
        best_state = ac3._snapshot(model)
        best_score = -1.0
        best_dev: dict[str, float] = {}
        best_prior_min = 1.0
        stage_consolidated = False

        train_docs = list(data[s_name]["train"])
        prior_pool = [d for st in prior_stage_names for d in data[st]["train"]]

        for ep in range(1, epochs_per_stage + 1):
            cos_m = 0.20 + 0.80 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs_per_stage)))
            opt.param_groups[0]["lr"] = stage_lr * cos_m
            if len(opt.param_groups) > 1:
                opt.param_groups[1]["lr"] = stage_lr * cos_m * 0.20

            rng.shuffle(train_docs)
            for i in range(0, len(train_docs), batch_size):
                grp = train_docs[i:i + batch_size]
                model.train()
                opt.zero_grad(set_to_none=True)
                b = r4._collate_docs(grp, model.max_len, device)
                w_in = ac5._apply_unk_gating(b["w"], seen_mask, drop_prob=0.0)
                is_content = (b["y_tok"] == ent_id) | (b["y_tok"] == prop_id) | (b["y_tok"] == unit_id)
                drop = is_content & (torch.rand_like(w_in.float()) < entity_drop)
                w_in = torch.where(drop, torch.zeros_like(w_in), w_in)

                out = model(w_in, b["p"], b["s"], b["ortho"], b["sids"], b["pm"], b["max_s"], corrupt_prob=0.25)
                loss = (
                    ac1._doc_rel_loss(out, b, rel_weights)
                    + 1.5 * tr73b._counterfactual_discrimination_loss(out["f_rel"], grp, model.max_len)
                )

                if prior_pool:
                    rep_docs = rng.sample(prior_pool, min(len(grp), len(prior_pool)))
                    rb = r4._collate_docs(rep_docs, model.max_len, device)
                    rw_eval = ac5._apply_unk_gating(rb["w"], seen_mask, drop_prob=0.0)
                    r_content = (rb["y_tok"] == ent_id) | (rb["y_tok"] == prop_id) | (rb["y_tok"] == unit_id)
                    rw_tr = torch.where(r_content & (torch.rand_like(rw_eval.float()) < entity_drop), torch.zeros_like(rw_eval), rw_eval)
                    with torch.no_grad():
                        t_out = teacher(rw_eval, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.0)
                    s_out = model(rw_tr, rb["p"], rb["s"], rb["ortho"], rb["sids"], rb["pm"], rb["max_s"], corrupt_prob=0.20)
                    loss = (
                        loss
                        + 0.9 * ac1._doc_rel_loss(s_out, rb, rel_weights)
                        + 0.5 * ac1._distill_loss(s_out, t_out, rb)
                        + 1.0 * tr73b._counterfactual_discrimination_loss(s_out["f_rel"], rep_docs, model.max_len)
                    )

                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                updates += 1

            dev_cur = tr73b.evaluate_complete_relations(model, data[s_name]["dev"], seen_mask, device, batch_size)
            prior_f1s = [tr73b.evaluate_complete_relations(model, data[st]["dev"], seen_mask, device, batch_size)["rel_f1"] for st in prior_stage_names]
            prior_min = min(prior_f1s) if prior_f1s else 1.0
            avg_all = (sum(prior_f1s) + dev_cur["rel_f1"]) / len(active_eval_names)

            gate_ok = (
                dev_cur["rel_f1"] >= mastery
                and dev_cur["cf_wrong_entity_err"] <= max_cf_err
                and prior_min >= prior_floor
            )
            if avg_all > best_score:
                best_score = avg_all
                best_dev = dict(dev_cur)
                best_prior_min = prior_min
                best_state = ac3._snapshot(model)

            print(
                f"[NEXUS-073BR2 {s_name} | ep {ep}/{epochs_per_stage}] "
                f"unseen_rel_F1={dev_cur['rel_f1']:.4f} exact={dev_cur['complete_graph_exact']:.4f} "
                f"cf_err={dev_cur['cf_wrong_entity_err']:.4f} prior_min={prior_min:.4f} gate={gate_ok}",
                flush=True,
            )
            if gate_ok:
                best_state = ac3._snapshot(model)
                best_dev = dict(dev_cur)
                best_prior_min = prior_min
                stage_consolidated = True
                break

        model.load_state_dict(best_state)
        if stage_consolidated:
            consolidated_stages.append(s_name)
            ckpt_s = run_dir / f"{s_name}_consolidated.pt"
            sha_s = ac5._save_atomic_ckpt_r5(ckpt_s, model, sorted(seen_set), s_name, True, best_dev, updates)
            latest_ckpt = ckpt_s
            stage_reports.append({"stage": s_name, "status": "CONSOLIDATED", "dev": best_dev, "prior_min": round(best_prior_min, 4), "ckpt": str(ckpt_s), "sha256": sha_s})
            print(f"[NEXUS-073BR2 CONSOLIDATED] {s_name} passed gate -> advancing to next stage.", flush=True)
        else:
            stopped_at_stage = s_name
            ckpt_p = run_dir / f"{s_name}_partial.pt"
            sha_p = ac5._save_atomic_ckpt_r5(ckpt_p, model, sorted(seen_set), s_name, False, best_dev, updates)
            latest_ckpt = ckpt_p
            stage_reports.append({"stage": s_name, "status": "NOT_CONSOLIDATED_STOPPED", "dev": best_dev, "prior_min": round(best_prior_min, 4), "ckpt": str(ckpt_p), "sha256": sha_p})
            print(
                f"[NEXUS-073BR2 GATE HOLD] {s_name} did NOT consolidate (rel_F1={best_dev.get('rel_f1', 0):.4f}, "
                f"cf_err={best_dev.get('cf_wrong_entity_err', 1):.4f}, prior_min={best_prior_min:.4f}). "
                f"Stopping BEFORE next stage! Resume with: --resume-from \"{ckpt_p}\" --stages S{s_idx}",
                flush=True,
            )
            break

    all_requested_consolidated = (stopped_at_stage is None) and (len(consolidated_stages) == len(stages))
    eval_summary = {
        st: {
            "exam": tr73b.evaluate_complete_relations(model, data[st]["exam"], seen_mask, device, batch_size),
            "transfer": tr73b.evaluate_complete_relations(model, data[st]["transfer"], seen_mask, device, batch_size),
        }
        for st in STAGES_073B
    }

    selected_sha = None
    if all_requested_consolidated:
        if final_consolidate and model.active:
            model.consolidate()
        avg_exam_f1 = round(sum(eval_summary[st]["exam"]["rel_f1"] for st in STAGES_073B) / 5, 4)
        avg_tr_f1 = round(sum(eval_summary[st]["transfer"]["rel_f1"] for st in STAGES_073B) / 5, 4)
        avg_cf_err = round(sum(eval_summary[st]["transfer"]["cf_wrong_entity_err"] for st in STAGES_073B) / 5, 4)
        selected_sha = ac5._save_atomic_ckpt_r5(
            DEFAULT_CKPT, model, sorted(seen_set), "NEXUS_073BR2_CONSOLIDATED", True,
            {"avg_exam_rel_f1": avg_exam_f1, "avg_transfer_rel_f1": avg_tr_f1, "avg_transfer_cf_err": avg_cf_err}, updates,
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-073BR2-IDENTITY",
        "resume_from": str(resume_from) if resume_from else None,
        "stages_requested": [STAGES_073B[i - 1] for i in stages],
        "stages_consolidated": consolidated_stages,
        "stopped_at_stage": stopped_at_stage,
        "all_requested_consolidated": all_requested_consolidated,
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "selected_ckpt": str(DEFAULT_CKPT) if all_requested_consolidated else None,
        "selected_sha256": selected_sha,
        "latest_stage_ckpt": str(latest_ckpt) if latest_ckpt else None,
        "stage_reports": stage_reports,
        "exam_and_transfer": eval_summary,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_073br2.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "stage_reports"}, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-073BR2 Strict Per-Stage Consolidation Gate Identity Trainer")
    ap.add_argument("--resume-from", type=Path, default=None)
    ap.add_argument("--stages", type=str, default="all", help="e.g. `S1`, `S4`, `S3,S4,S5`, or `all`")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=15)
    ap.add_argument("--mastery", type=float, default=0.90)
    ap.add_argument("--max-cf-err", type=float, default=0.05)
    ap.add_argument("--prior-floor", type=float, default=0.85)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--no-final-consolidate", action="store_true")
    ap.add_argument("--seed", type=int, default=732201)
    args = ap.parse_args()

    selected = tr73br1.parse_stage_selection(args.stages)
    rep = run_nexus073br2(
        stages=selected,
        resume_from=args.resume_from,
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        mastery=args.mastery,
        max_cf_err=args.max_cf_err,
        prior_floor=args.prior_floor,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        final_consolidate=not args.no_final_consolidate,
        seed=args.seed,
    )
    return 0 if rep.get("all_requested_consolidated") else 1


if __name__ == "__main__":
    raise SystemExit(main())
