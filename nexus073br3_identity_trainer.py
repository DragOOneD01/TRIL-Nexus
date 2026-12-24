"""NEXUS-073BR3: True Competence Acquisition Gate Before 1-Bit Consolidation (`--resume-from` + `--stages`).

Enforces the strict distinction between competence acquisition and 1-bit consolidation:
  1. Per-stage Acquisition Gate (NEVER advances to S(k+1) until S(k) is genuinely acquired):
       - `complete_graph_exact >= --min-exact` (default `0.85` on unseen vocab — zero missing/spurious edges!)
       - `rel_f1 >= --mastery` (default `0.95`)
       - `cf_wrong_entity_err <= --max-cf-err` (default `0.02`)
       - `prior_min_exact >= --prior-exact-floor` (default `0.75` across earlier stages)
  2. Strict 1-Bit Consolidation Gate (NEVER packs unmastered errors into 1-bit!):
       - Calls `model.consolidate()` -> `selected_073br3.pt` ONLY when ALL requested stages pass
         the acquisition gate AND held-out `exam` + `transfer` both achieve `avg_complete_graph_exact >= 0.80`!
       - If any stage or exam falls short, saves an UNCONSOLIDATED `<stage>_in_progress.pt` (Plastic
         branch kept open for resumption) and stops cleanly without packing errors into 1-bit!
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
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-073BR3-IDENTITY"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected_073br3.pt"
STAGES_073B = tr73b.STAGES_073B


def run_nexus073br3(
    stages: list[int],
    resume_from: Path | None = None,
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs_per_stage: int = 20,
    min_exact: float = 0.85,
    mastery: float = 0.95,
    max_cf_err: float = 0.02,
    prior_exact_floor: float = 0.75,
    exam_exact_gate: float = 0.80,
    batch_size: int = 32,
    lr: float = 2.0e-3,
    rank: int = 64,
    entity_drop: float = 0.45,
    seed: int = 732301,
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
            f"[NEXUS-073BR3 RESUME] `{resume_from.name}` | stages={[STAGES_073B[i - 1] for i in stages]} | "
            f"gate: exact>={min_exact}, rel_F1>={mastery}, cf_err<={max_cf_err}",
            flush=True,
        )
    else:
        model = g3.NativeGrowthRelationalGrounderR3(rank=rank, frozen=0, active=True).to(device)
        for p in model.parameters():
            p.requires_grad_(True)
        print(
            f"[NEXUS-073BR3 FRESH] stages={[STAGES_073B[i - 1] for i in stages]} | "
            f"gate: exact>={min_exact}, rel_F1>={mastery}, cf_err<={max_cf_err}",
            flush=True,
        )

    rel_weights = torch.ones(len(g3.REL_TYPES), device=device)
    rel_weights[0] = 0.30
    rel_weights[1:] = 2.0

    ent_id = r4.ROLE2ID["ENTITY"]
    prop_id = r4.ROLE2ID["PROPERTY"]
    unit_id = r4.ROLE2ID["UNIT"]

    stage_reports: list[dict[str, Any]] = []
    acquired_stages: list[str] = []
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
        teacher = copy.deepcopy(model).eval()
        for p in teacher.parameters():
            p.requires_grad_(False)

        stage_lr = lr if (s_idx == 1 and resume_from is None) else lr * 0.75
        opt, params = tr73br1._make_opt(model, stage_lr, grew_from_frozen)
        best_state = ac3._snapshot(model)
        best_exact = -1.0
        best_dev: dict[str, float] = {}
        best_prior_exact = 1.0
        stage_acquired = False

        train_docs = list(data[s_name]["train"])
        prior_pool = [d for st in prior_stage_names for d in data[st]["train"]]

        for ep in range(1, epochs_per_stage + 1):
            cos_m = 0.15 + 0.85 * 0.5 * (1.0 + math.cos(math.pi * (ep - 1) / max(1, epochs_per_stage)))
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
            prior_exacts = [tr73b.evaluate_complete_relations(model, data[st]["dev"], seen_mask, device, batch_size)["complete_graph_exact"] for st in prior_stage_names]
            prior_min_ex = min(prior_exacts) if prior_exacts else 1.0

            gate_ok = (
                dev_cur["complete_graph_exact"] >= min_exact
                and dev_cur["rel_f1"] >= mastery
                and dev_cur["cf_wrong_entity_err"] <= max_cf_err
                and prior_min_ex >= prior_exact_floor
            )
            if dev_cur["complete_graph_exact"] > best_exact + 1e-4:
                best_exact = dev_cur["complete_graph_exact"]
                best_dev = dict(dev_cur)
                best_prior_exact = prior_min_ex
                best_state = ac3._snapshot(model)

            print(
                f"[NEXUS-073BR3 {s_name} | ep {ep}/{epochs_per_stage}] "
                f"exact={dev_cur['complete_graph_exact']:.4f} rel_F1={dev_cur['rel_f1']:.4f} "
                f"cf_err={dev_cur['cf_wrong_entity_err']:.4f} prior_min_exact={prior_min_ex:.4f} gate={gate_ok}",
                flush=True,
            )
            if gate_ok:
                best_state = ac3._snapshot(model)
                best_dev = dict(dev_cur)
                best_prior_exact = prior_min_ex
                stage_acquired = True
                break

        model.load_state_dict(best_state)
        if stage_acquired:
            acquired_stages.append(s_name)
            ckpt_s = run_dir / f"{s_name}_acquired.pt"
            sha_s = ac5._save_atomic_ckpt_r5(ckpt_s, model, sorted(seen_set), s_name, True, best_dev, updates)
            latest_ckpt = ckpt_s
            stage_reports.append({"stage": s_name, "status": "ACQUIRED", "dev": best_dev, "prior_min_exact": round(best_prior_exact, 4), "ckpt": str(ckpt_s), "sha256": sha_s})
            print(f"[NEXUS-073BR3 ACQUIRED] {s_name} (exact={best_dev['complete_graph_exact']:.4f}) -> advancing.", flush=True)
        else:
            stopped_at_stage = s_name
            ckpt_p = run_dir / f"{s_name}_in_progress.pt"
            sha_p = ac5._save_atomic_ckpt_r5(ckpt_p, model, sorted(seen_set), s_name, False, best_dev, updates)
            latest_ckpt = ckpt_p
            stage_reports.append({"stage": s_name, "status": "NOT_ACQUIRED_STOPPED", "dev": best_dev, "prior_min_exact": round(best_prior_exact, 4), "ckpt": str(ckpt_p), "sha256": sha_p})
            print(
                f"[NEXUS-073BR3 HOLD — NOT PACKED IN 1-BIT] {s_name} did not reach exact>={min_exact} "
                f"(best exact={best_dev.get('complete_graph_exact', 0):.4f}, rel_F1={best_dev.get('rel_f1', 0):.4f}). "
                f"Resume Plastic checkpoint: --resume-from \"{ckpt_p}\" --stages S{s_idx}",
                flush=True,
            )
            break

    eval_summary = {
        st: {
            "exam": tr73b.evaluate_complete_relations(model, data[st]["exam"], seen_mask, device, batch_size),
            "transfer": tr73b.evaluate_complete_relations(model, data[st]["transfer"], seen_mask, device, batch_size),
        }
        for st in STAGES_073B
    }
    avg_exam_exact = round(sum(eval_summary[st]["exam"]["complete_graph_exact"] for st in STAGES_073B) / 5, 4)
    avg_tr_exact = round(sum(eval_summary[st]["transfer"]["complete_graph_exact"] for st in STAGES_073B) / 5, 4)
    avg_exam_f1 = round(sum(eval_summary[st]["exam"]["rel_f1"] for st in STAGES_073B) / 5, 4)
    avg_tr_f1 = round(sum(eval_summary[st]["transfer"]["rel_f1"] for st in STAGES_073B) / 5, 4)

    all_acquired = (stopped_at_stage is None) and (len(acquired_stages) == len(stages))
    exam_gate_ok = (avg_exam_exact >= exam_exact_gate) and (avg_tr_exact >= exam_exact_gate)

    # STRICT 1-BIT CONSOLIDATION GATE: NEVER pack errors into 1-bit!
    packed_1bit = False
    selected_sha = None
    if all_acquired and exam_gate_ok:
        if model.active:
            model.consolidate()
        packed_1bit = True
        selected_sha = ac5._save_atomic_ckpt_r5(
            DEFAULT_CKPT, model, sorted(seen_set), "NEXUS_073BR3_VERIFIED_1BIT", True,
            {"avg_exam_exact": avg_exam_exact, "avg_transfer_exact": avg_tr_exact, "avg_exam_rel_f1": avg_exam_f1, "avg_transfer_rel_f1": avg_tr_f1},
            updates,
        )
        print(f"[NEXUS-073BR3 1-BIT CONSOLIDATED] Verified exam_exact={avg_exam_exact:.4f}, transfer_exact={avg_tr_exact:.4f} -> `{DEFAULT_CKPT}`", flush=True)
    else:
        print(
            f"[NEXUS-073BR3 1-BIT PACK BLOCKED] all_acquired={all_acquired}, exam_exact={avg_exam_exact:.4f}, "
            f"transfer_exact={avg_tr_exact:.4f} (< {exam_exact_gate:.2f}). Model kept UNCONSOLIDATED to avoid freezing errors.",
            flush=True,
        )

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-073BR3-IDENTITY",
        "resume_from": str(resume_from) if resume_from else None,
        "stages_requested": [STAGES_073B[i - 1] for i in stages],
        "stages_acquired": acquired_stages,
        "stopped_at_stage": stopped_at_stage,
        "all_acquired": all_acquired,
        "exam_gate_ok": exam_gate_ok,
        "packed_1bit": packed_1bit,
        "device": str(device),
        "updates": updates,
        "topology": model.topology(),
        "selected_ckpt": str(DEFAULT_CKPT) if packed_1bit else None,
        "selected_sha256": selected_sha,
        "latest_unconsolidated_ckpt": str(latest_ckpt) if latest_ckpt else None,
        "overall": {"avg_exam_exact": avg_exam_exact, "avg_transfer_exact": avg_tr_exact, "avg_exam_rel_f1": avg_exam_f1, "avg_transfer_rel_f1": avg_tr_f1},
        "stage_reports": stage_reports,
        "exam_and_transfer": eval_summary,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "summary_073br3.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "stage_reports"}, indent=2, ensure_ascii=False))
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-073BR3 True Competence Acquisition Gate Before 1-Bit Consolidation")
    ap.add_argument("--resume-from", type=Path, default=None)
    ap.add_argument("--stages", type=str, default="all", help="e.g. `S1`, `S3`, `S3,S4,S5`, or `all`")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs-per-stage", type=int, default=20)
    ap.add_argument("--min-exact", type=float, default=0.85, help="Required unseen complete_graph_exact per stage")
    ap.add_argument("--mastery", type=float, default=0.95, help="Required unseen rel_f1 per stage")
    ap.add_argument("--max-cf-err", type=float, default=0.02)
    ap.add_argument("--prior-exact-floor", type=float, default=0.75)
    ap.add_argument("--exam-exact-gate", type=float, default=0.80, help="Required exam+transfer exact match before 1-bit packing")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2.0e-3)
    ap.add_argument("--rank", type=int, default=64)
    ap.add_argument("--seed", type=int, default=732301)
    args = ap.parse_args()

    selected = tr73br1.parse_stage_selection(args.stages)
    rep = run_nexus073br3(
        stages=selected,
        resume_from=args.resume_from,
        device_str=args.device,
        epochs_per_stage=args.epochs_per_stage,
        min_exact=args.min_exact,
        mastery=args.mastery,
        max_cf_err=args.max_cf_err,
        prior_exact_floor=args.prior_exact_floor,
        exam_exact_gate=args.exam_exact_gate,
        batch_size=args.batch_size,
        lr=args.lr,
        rank=args.rank,
        seed=args.seed,
    )
    return 0 if rep.get("packed_1bit") else 1


if __name__ == "__main__":
    raise SystemExit(main())
