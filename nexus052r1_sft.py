"""NEXUS-052R1: Balanced 1:1:1 Induction-Head Copy-Grounding & Dialectical Philosophy SFT.

Reuses the read-only Stage-1 checkpoint from NEXUS-052 (`tril_decoder_stage1.pt`) without modifying
any prior delivered files (zero external LLMs, ~4 minutes on GTX 1060 6GB):
  1. Trains explicit induction-head grounding from anchored `[EVIDENCE]` slots `(A)/(B)/(C)` and
     `(1)/(2)` to `[ANSWER]` (`Thesis / Antithesis / Counterfactual / Synthesis`, `Key finding`,
     and `Epistemic` explanations) with exact 1:1:1 class balance.
  2. Eliminates the repetitive memorized topic prefix ('Based on the available evidence on Artificial
     intelligence...') from NEXUS-052.
  3. Applies strict quantitative promotion gates (`mean_grounding >= 0.45`, `max_rep3 <= 0.25`,
     structural compliance on unseen philosophy + C++ synthesis probes).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import random
import re
import time
from typing import Any

import torch

from nexus.checkpoint import file_hash, write_json
import nexus052_corpus as corp52
import nexus052_decoder_model as dec52
import nexus052_train as tr52

ROOT = Path(__file__).resolve().parent
DEFAULT_STAGE1_RUN = ROOT / "runs" / "NEXUS-052-DECODER" / "1797609487307646100"


def _split_clean_sents(para: str) -> list[str]:
    sents = [re.sub(r"\s+", " ", s).strip() for s in re.split(r"(?<=[.!?])\s+", para)]
    return [s for s in sents if 30 <= len(s) <= 185]


def _lower_first(s: str) -> str:
    if not s:
        return s
    # Keep acronyms/I capitalized
    if len(s) >= 2 and (s[0] == "I" and s[1] in (" ", "'")) or (s[:2].isupper()):
        return s
    return s[0].lower() + s[1:]


def build_balanced_grounding_rows(text_path: Path, seed: int = 521) -> list[dict[str, str]]:
    """Construct balanced 1:1:1 induction-head copy-grounding examples from real public paragraphs."""
    rng = random.Random(seed)
    paras = [p.strip() for p in text_path.read_text(encoding="utf-8", errors="ignore").split("\n\n") if len(p.strip()) >= 90]

    phil_rows: list[dict[str, str]] = []
    synth_rows: list[dict[str, str]] = []
    epist_rows: list[dict[str, str]] = []

    q_phil = [
        "Analyze the philosophical tension in these views.",
        "Reflect dialectically on this question.",
        "Weigh the competing arguments carefully.",
    ]
    q_synth = [
        "Summarize the key points from the retrieved evidence.",
        "What does the evidence establish?",
        "Synthesize the main conclusion from these findings.",
    ]
    verdicts = ["YES", "NO", "CONTRADICTION", "UNCERTAIN"]

    for idx, p in enumerate(paras):
        sents = _split_clean_sents(p)
        if len(sents) < 2:
            continue

        # 1. SYNTHESIS (2 anchored slots)
        s1, s2 = sents[0], sents[1]
        synth_rows.append({
            "mode": "SYNTHESIS",
            "prompt": (
                f"[MODE: SYNTHESIS]\n"
                f"[QUESTION] {q_synth[idx % len(q_synth)]}\n"
                f"[EVIDENCE]\n(1) {s1}\n(2) {s2}\n"
                f"[ANSWER] "
            ),
            "target": f"Key finding: {s1} Furthermore, {_lower_first(s2)}",
        })

        # 2. EPISTEMIC (1 anchored slot + verdict)
        v = verdicts[idx % len(verdicts)]
        if v == "YES":
            tgt_e = f"Yes - supported by the evidence: {s1}"
        elif v == "NO":
            tgt_e = f"No - refuted by the evidence: {s1}"
        elif v == "CONTRADICTION":
            tgt_e = f"The sources conflict: {s1}"
        else:
            tgt_e = f"Insufficient evidence for certainty; what is known is: {s1}"
        epist_rows.append({
            "mode": "EPISTEMIC",
            "prompt": f"[MODE: EPISTEMIC]\n[VERDICT] {v}\n[EVIDENCE]\n(1) {s1}\n[ANSWER] ",
            "target": tgt_e,
        })

        # 3. PHILOSOPHY (3 anchored slots: A=Thesis, B=Antithesis, C=Synthesis)
        if len(sents) >= 3:
            sa, sb, sc = sents[0], sents[1], sents[2]
            phil_rows.append({
                "mode": "PHILOSOPHY",
                "prompt": (
                    f"[MODE: PHILOSOPHY]\n"
                    f"[QUESTION] {q_phil[idx % len(q_phil)]}\n"
                    f"[EVIDENCE]\n(A) {sa}\n(B) {sb}\n(C) {sc}\n"
                    f"[ANSWER] "
                ),
                "target": (
                    f"Thesis: {sa} "
                    f"Antithesis: However, {_lower_first(sb)} "
                    f"Counterfactual: If premise (A) is altered, the conclusion shifts toward (B). "
                    f"Synthesis: {sc}"
                ),
            })

    # Enforce strict 1:1:1 balance across all 3 modes!
    n_bal = min(len(phil_rows), len(synth_rows), len(epist_rows))
    rng.shuffle(phil_rows)
    rng.shuffle(synth_rows)
    rng.shuffle(epist_rows)
    combined = phil_rows[:n_bal] + synth_rows[:n_bal] + epist_rows[:n_bal]
    rng.shuffle(combined)
    return combined


def _encode_rows(tok, rows: list[dict[str, str]], cfg: dec52.DecoderConfig) -> list[tuple[list[int], list[int]]]:
    out: list[tuple[list[int], list[int]]] = []
    for rec in rows:
        p_ids = [cfg.bos_id] + tok.encode(rec["prompt"]).ids
        t_ids = tok.encode(rec["target"]).ids + [cfg.eos_id]
        if len(p_ids) + len(t_ids) > cfg.max_seq_len:
            continue
        seq = p_ids + t_ids
        labels = [-100] * len(p_ids) + t_ids
        out.append((seq, labels))
    return out


def run_grounded_sft(
    parent_run: Path = DEFAULT_STAGE1_RUN,
    corpus_dir: Path = corp52.DEFAULT_CORPUS_DIR,
    out_root: Path = ROOT / "runs" / "NEXUS-052R1-GROUNDED-SFT",
    device_str: str = "cuda",
    steps: int = 2400,
    batch_size: int = 16,
) -> Path:
    t0 = time.perf_counter()
    device = torch.device(device_str if (device_str != "cuda" or torch.cuda.is_available()) else "cpu")
    run_dir = out_root / str(time.time_ns())
    run_dir.mkdir(parents=True, exist_ok=True)

    s1_ckpt = parent_run / "tril_decoder_stage1.pt"
    tok_path = parent_run / "tokenizer.json"
    if not s1_ckpt.exists() or not tok_path.exists():
        raise FileNotFoundError(f"Missing parent Stage-1 artifacts in {parent_run}")

    tok = dec52.load_native_tokenizer(tok_path)
    model, s1_meta = dec52.load_decoder_checkpoint(s1_ckpt, device)
    cfg = model.cfg

    train_raw = build_balanced_grounding_rows(corpus_dir / "pretrain_train.txt", seed=521)
    val_all = build_balanced_grounding_rows(corpus_dir / "pretrain_val.txt", seed=522)
    mid = len(val_all) // 2
    val_raw, exam_raw = val_all[:mid], val_all[mid:]

    train_rows = _encode_rows(tok, train_raw, cfg)
    val_rows = _encode_rows(tok, val_raw, cfg)
    exam_rows = _encode_rows(tok, exam_raw, cfg)
    print(
        f"=== NEXUS-052R1 Grounded SFT (parent={s1_ckpt.name} | 1:1:1 balanced) ===\n"
        f"Encoded rows: train={len(train_rows)} | val={len(val_rows)} | unseen_exam={len(exam_rows)}",
        flush=True,
    )

    opt = torch.optim.AdamW(model.parameters(), lr=3.0e-4, weight_decay=0.02, betas=(0.9, 0.95))
    scaler = torch.amp.GradScaler(enabled=(device.type == "cuda"))
    rng = random.Random(521)
    best_val_ppl = float("inf")
    final_ckpt = run_dir / "tril_decoder_grounded_r1.pt"

    for step in range(1, steps + 1):
        model.train()
        lr = tr52._cosine_lr(step - 1, steps, 3.0e-4, warmup=100)
        for g in opt.param_groups:
            g["lr"] = lr
        x, y = tr52._make_sft_batch(train_rows, batch_size, cfg.pad_id, device, rng)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast(device_type=device.type, enabled=(device.type == "cuda")):
            _, loss = model(x, y)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()

        if step % 200 == 0 or step == steps:
            vppl = tr52._eval_sft_ppl(model, val_rows, cfg.pad_id, device)
            el = round(time.perf_counter() - t0, 1)
            print(f"  [Grounded SFT] step {step}/{steps} | loss={loss.item():.3f} | val_ppl={vppl:.2f} | lr={lr:.1e} | {el}s", flush=True)
            if vppl < best_val_ppl:
                best_val_ppl = vppl
                dec52.save_decoder_checkpoint(
                    model,
                    final_ckpt,
                    {"stage": "2_grounded_r1", "step": step, "val_ppl": vppl, "parent_sha256": file_hash(s1_ckpt)},
                )

    model, _ = dec52.load_decoder_checkpoint(final_ckpt, device)
    exam_ppl = tr52._eval_sft_ppl(model, exam_rows, cfg.pad_id, device, batches=24)

    # 4 strictly unseen cross-domain generation probes (low temperature = crisp grounded decoding!)
    probes = [
        (
            "P1_philosophy_machine_think",
            "[MODE: PHILOSOPHY]\n[QUESTION] Can a machine truly think or have consciousness?\n"
            "[EVIDENCE]\n"
            "(A) Functionalism argues that mental states are defined by computational roles rather than biological material.\n"
            "(B) Critics like John Searle argue that syntax manipulation alone does not produce genuine understanding.\n"
            "(C) Evaluating machine intelligence requires distinguishing observable reasoning from inner subjective awareness.\n"
            "[ANSWER] ",
            "Functionalism computational roles syntax manipulation understanding subjective awareness reasoning",
            True,
        ),
        (
            "P2_philosophy_free_will",
            "[MODE: PHILOSOPHY]\n[QUESTION] Does free will exist in a deterministic universe?\n"
            "[EVIDENCE]\n"
            "(A) Hard determinism holds that every human choice is fixed by prior physical causes and natural laws.\n"
            "(B) Compatibilism argues that freedom means acting on reasoned desires without external coercion.\n"
            "(C) The debate hinges on whether moral responsibility requires uncaused choices or rational self-governance.\n"
            "[ANSWER] ",
            "determinism physical causes compatibilism freedom reasoned desires coercion moral responsibility",
            True,
        ),
        (
            "P3_synthesis_epistemology",
            "[MODE: SYNTHESIS]\n[QUESTION] What is real knowledge according to epistemology?\n"
            "[EVIDENCE]\n"
            "(1) Epistemology distinguishes true belief from justified knowledge grounded in reliable evidence.\n"
            "(2) Even strong empirical beliefs remain open to revision when counterfactual observations contradict them.\n"
            "[ANSWER] ",
            "epistemology justified knowledge reliable evidence empirical revision counterfactual observations",
            False,
        ),
        (
            "P4_unseen_cpp_audio_synthesis",
            "[MODE: SYNTHESIS]\n[QUESTION] Why must VST3 audio callbacks avoid mutex locks and heap allocation?\n"
            "[EVIDENCE]\n"
            "(1) Real-time audio threads have strict millisecond deadlines where blocking on a mutex causes audible clicks.\n"
            "(2) Lock-free ring buffers let the GUI thread pass parameter updates safely without allocating memory.\n"
            "[ANSWER] ",
            "real-time audio threads millisecond deadlines mutex audible clicks lock-free ring buffers parameter updates",
            False,
        ),
    ]

    print("\n=== NEXUS-052R1 UNSEEN GENERATION PROBES (RAW OUTPUT) ===", flush=True)
    probe_results: list[dict[str, Any]] = []
    for pid, prm, ev_ref, is_phil in probes:
        gen = model.generate(
            tok, prm, max_new_tokens=135, temperature=0.32, top_k=25, top_p=0.85, repetition_penalty=1.12, device=device
        )
        rep_r = tr52._trigram_repeat_ratio(gen)
        grd_r = tr52._evidence_grounding_ratio(gen, ev_ref)
        struct_ok = (all(k in gen for k in ("Thesis:", "Antithesis:", "Synthesis:")) if is_phil else ("Key finding:" in gen))
        probe_results.append({
            "id": pid,
            "repeat_3gram": rep_r,
            "grounding_overlap": grd_r,
            "structure_ok": struct_ok,
            "output": gen,
        })
        print(f"\n[{pid}] (rep3={rep_r}, ground={grd_r}, struct={struct_ok}):\n  {gen}", flush=True)

    mean_ground = round(sum(p["grounding_overlap"] for p in probe_results) / len(probe_results), 3)
    max_rep3 = round(max(p["repeat_3gram"] for p in probe_results), 3)
    all_struct = all(p["structure_ok"] for p in probe_results)
    promoted = bool(mean_ground >= 0.45 and max_rep3 <= 0.25 and all_struct and exam_ppl <= 4.0)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-052R1-GROUNDED-SFT",
        "status": "PROMOTED" if promoted else "HOLD_FOR_REVIEW",
        "gates": {
            "mean_grounding_ge_045": mean_ground >= 0.45,
            "max_rep3_le_025": max_rep3 <= 0.25,
            "all_structure_ok": all_struct,
            "unseen_exam_ppl_le_4": exam_ppl <= 4.0,
        },
        "mean_grounding_overlap": mean_ground,
        "max_repeat_3gram": max_rep3,
        "best_val_ppl": round(best_val_ppl, 3),
        "unseen_exam_ppl": round(exam_ppl, 3),
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "parent_stage1_ckpt": str(s1_ckpt),
        "parent_stage1_sha256": file_hash(s1_ckpt),
        "checkpoint": str(final_ckpt),
        "checkpoint_sha256": file_hash(final_ckpt),
        "tokenizer": str(tok_path),
        "source_hashes": {"nexus052r1_sft.py": file_hash(ROOT / "nexus052r1_sft.py")},
        "probes": probe_results,
    }
    summary_path = run_dir / "summary.json"
    write_json(summary_path, summary)
    print(
        f"\n=== NEXUS-052R1 COMPLETE ({summary['elapsed_seconds']}s | status={summary['status']}) ===\n"
        f"val_ppl={summary['best_val_ppl']} | exam_ppl={summary['unseen_exam_ppl']} | mean_ground={mean_ground} | max_rep3={max_rep3}\n"
        f"Checkpoint: {final_ckpt}\nSummary: {summary_path}",
        flush=True,
    )
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--steps", type=int, default=2400)
    ap.add_argument("--batch-size", type=int, default=16)
    args = ap.parse_args()
    run_grounded_sft(device_str=args.device, steps=args.steps, batch_size=args.batch_size)


if __name__ == "__main__":
    main()
