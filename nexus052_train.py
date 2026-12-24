"""NEXUS-052C: 2-Stage Bounded GPU Trainer & Honest Unseen Evaluator for TRIL-Native-Decoder-v1.

Strictly aligned with AGENTS.md (zero external LLMs, zero prior files modified, bounded GTX 1060 6GB budget):
  - Stage 1: Causal LM pre-training on public-domain philosophy + Wikipedia prose (~10-12 min on GTX 1060).
  - Stage 2: Grounded Synthesis, Dialectical Philosophy & Epistemic Explanation SFT (loss strictly on
             `[ANSWER] ... <|eos|>` tokens; ~3-4 min on GTX 1060).
  - Honest evaluation on strictly disjoint `val` & `exam` splits + raw generated samples on unseen
    philosophical & evidence-grounded prompts (measuring 3-gram repetition & evidence overlap).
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

ROOT = Path(__file__).resolve().parent


def _cosine_lr(step: int, total_steps: int, base_lr: float, warmup: int) -> float:
    if step < warmup:
        return base_lr * (step + 1) / max(1, warmup)
    prog = (step - warmup) / max(1, total_steps - warmup)
    return base_lr * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * min(1.0, prog))))


def _encode_corpus_flat(tok, path: Path, bos_id: int, eos_id: int) -> torch.Tensor:
    text = path.read_text(encoding="utf-8", errors="ignore")
    ids: list[int] = []
    for para in text.split("\n\n"):
        p = para.strip()
        if not p:
            continue
        ids.append(bos_id)
        ids.extend(tok.encode(p).ids)
        ids.append(eos_id)
    return torch.tensor(ids, dtype=torch.long)


def _sample_lm_batch(flat_ids: torch.Tensor, batch_size: int, seq_len: int, device: torch.device) -> tuple[torch.Tensor, torch.Tensor]:
    max_start = max(1, flat_ids.numel() - seq_len - 1)
    starts = torch.randint(0, max_start, (batch_size,))
    x = torch.stack([flat_ids[s: s + seq_len] for s in starts]).to(device)
    return x, x.clone()


@torch.no_grad()
def _eval_lm_ppl(model: dec52.TRILNativeDecoder, flat_ids: torch.Tensor, seq_len: int, device: torch.device, batches: int = 24) -> float:
    model.eval()
    losses: list[float] = []
    rng_state = torch.get_rng_state()
    torch.manual_seed(52)
    for _ in range(batches):
        x, y = _sample_lm_batch(flat_ids, 16, seq_len, device)
        with torch.amp.autocast(device_type=device.type, enabled=(device.type == "cuda")):
            _, loss = model(x, y)
        losses.append(float(loss.item()))
    torch.set_rng_state(rng_state)
    mean_loss = sum(losses) / max(1, len(losses))
    return float(math.exp(min(20.0, mean_loss)))


def _load_sft_encoded(tok, jsonl_path: Path, cfg: dec52.DecoderConfig) -> list[tuple[list[int], list[int]]]:
    rows: list[tuple[list[int], list[int]]] = []
    for line in jsonl_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        p_ids = [cfg.bos_id] + tok.encode(rec["prompt"]).ids
        t_ids = tok.encode(rec["target"]).ids + [cfg.eos_id]
        # Keep full target and trim prompt from left only if needed
        max_p = cfg.max_seq_len - min(len(t_ids), 180)
        if len(p_ids) > max_p:
            p_ids = p_ids[:1] + p_ids[-(max_p - 1):]
        seq = (p_ids + t_ids)[: cfg.max_seq_len]
        labels = ([-100] * len(p_ids) + t_ids)[: cfg.max_seq_len]
        if any(lb != -100 for lb in labels[1:]):
            rows.append((seq, labels))
    return rows


def _make_sft_batch(
    rows: list[tuple[list[int], list[int]]],
    batch_size: int,
    pad_id: int,
    device: torch.device,
    rng: random.Random,
) -> tuple[torch.Tensor, torch.Tensor]:
    picked = [rng.choice(rows) for _ in range(batch_size)]
    max_len = max(len(x) for x, _ in picked)
    xs = [x + [pad_id] * (max_len - len(x)) for x, _ in picked]
    ys = [y + [-100] * (max_len - len(y)) for _, y in picked]
    return torch.tensor(xs, dtype=torch.long, device=device), torch.tensor(ys, dtype=torch.long, device=device)


@torch.no_grad()
def _eval_sft_ppl(model: dec52.TRILNativeDecoder, rows: list[tuple[list[int], list[int]]], pad_id: int, device: torch.device, batches: int = 20) -> float:
    model.eval()
    rng = random.Random(52)
    losses: list[float] = []
    for _ in range(min(batches, max(1, len(rows) // 8))):
        x, y = _make_sft_batch(rows, min(16, len(rows)), pad_id, device, rng)
        with torch.amp.autocast(device_type=device.type, enabled=(device.type == "cuda")):
            _, loss = model(x, y)
        losses.append(float(loss.item()))
    mean_loss = sum(losses) / max(1, len(losses))
    return float(math.exp(min(20.0, mean_loss)))


def _trigram_repeat_ratio(text: str) -> float:
    toks = re.findall(r"[a-z0-9]+", text.lower())
    if len(toks) < 6:
        return 0.0
    grams = [tuple(toks[i: i + 3]) for i in range(len(toks) - 2)]
    return round(1.0 - (len(set(grams)) / len(grams)), 3)


def _evidence_grounding_ratio(answer: str, evidence: str) -> float:
    ev_words = {w for w in re.findall(r"[a-z]{4,}", evidence.lower())}
    ans_words = {w for w in re.findall(r"[a-z]{4,}", answer.lower())}
    if not ev_words or not ans_words:
        return 0.0
    return round(len(ev_words & ans_words) / max(1, min(len(ans_words), 18)), 3)


def train_tril_decoder(
    out_root: Path = ROOT / "runs" / "NEXUS-052-DECODER",
    corpus_dir: Path = corp52.DEFAULT_CORPUS_DIR,
    device_str: str = "cuda",
    stage1_steps: int = 3500,
    stage2_steps: int = 1200,
    batch_size: int = 24,
    seq_len: int = 256,
    fast_smoke: bool = False,
) -> Path:
    t0 = time.perf_counter()
    if fast_smoke:
        stage1_steps = 40
        stage2_steps = 20
        batch_size = 8
        seq_len = 128

    device = torch.device(device_str if (device_str != "cuda" or torch.cuda.is_available()) else "cpu")
    run_dir = out_root / str(time.time_ns())
    run_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build or load public-domain corpus (isolated smoke dir so smoke test never pollutes full corpus!)
    actual_corpus_dir = (out_root / "corpus_smoke") if fast_smoke else corpus_dir
    manifest = corp52.build_or_load_corpus(
        out_dir=actual_corpus_dir,
        max_books=2 if fast_smoke else 7,
        max_wiki=8 if fast_smoke else 40,
    )
    pretrain_train_path = Path(manifest["files"]["pretrain_train"])
    pretrain_val_path = Path(manifest["files"]["pretrain_val"])
    sft_train_path = Path(manifest["files"]["sft_train"])
    sft_val_path = Path(manifest["files"]["sft_val"])
    sft_exam_path = Path(manifest["files"]["sft_exam"])

    # 2. Train 100% native 4,096-token BPE tokenizer
    tok_path = run_dir / "tokenizer.json"
    tok = dec52.train_native_bpe_tokenizer([pretrain_train_path, sft_train_path], tok_path, vocab_size=4096)

    cfg = dec52.DecoderConfig(
        vocab_size=tok.get_vocab_size(),
        d_model=256 if fast_smoke else 384,
        n_heads=4 if fast_smoke else 6,
        n_layers=4 if fast_smoke else 8,
        d_ff=768 if fast_smoke else 1024,
        max_seq_len=384,
        dropout=0.08,
        pad_id=tok.token_to_id("<|pad|>"),
        bos_id=tok.token_to_id("<|bos|>"),
        eos_id=tok.token_to_id("<|eos|>"),
    )
    torch.manual_seed(52)
    model = dec52.TRILNativeDecoder(cfg).to(device)
    n_params = model.count_parameters()
    print(f"\n=== NEXUS-052 TRIL-Native-Decoder-v1 ({n_params/1e6:.2f}M params | vocab={cfg.vocab_size} | device={device}) ===", flush=True)

    train_ids = _encode_corpus_flat(tok, pretrain_train_path, cfg.bos_id, cfg.eos_id)
    val_ids = _encode_corpus_flat(tok, pretrain_val_path, cfg.bos_id, cfg.eos_id)
    print(f"Stage 1 tokens: train={train_ids.numel():,} | val={val_ids.numel():,}", flush=True)

    # --- STAGE 1: Causal LM Pre-training ---
    opt = torch.optim.AdamW(model.parameters(), lr=6e-4, weight_decay=0.05, betas=(0.9, 0.95))
    scaler = torch.amp.GradScaler(enabled=(device.type == "cuda"))
    best_s1_ppl = float("inf")
    s1_ckpt = run_dir / "tril_decoder_stage1.pt"
    eval_every = 20 if fast_smoke else 250
    stale = 0

    for step in range(1, stage1_steps + 1):
        model.train()
        lr = _cosine_lr(step - 1, stage1_steps, 6e-4, warmup=min(150, stage1_steps // 10))
        for g in opt.param_groups:
            g["lr"] = lr
        x, y = _sample_lm_batch(train_ids, batch_size, seq_len, device)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast(device_type=device.type, enabled=(device.type == "cuda")):
            _, loss = model(x, y)
        scaler.scale(loss).backward()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()

        if step % eval_every == 0 or step == stage1_steps:
            vppl = _eval_lm_ppl(model, val_ids, seq_len, device, batches=8 if fast_smoke else 24)
            el = round(time.perf_counter() - t0, 1)
            print(f"  [Stage 1] step {step}/{stage1_steps} | loss={loss.item():.3f} | val_ppl={vppl:.2f} | lr={lr:.1e} | {el}s", flush=True)
            if vppl < best_s1_ppl:
                best_s1_ppl = vppl
                stale = 0
                dec52.save_decoder_checkpoint(model, s1_ckpt, {"stage": 1, "step": step, "val_ppl": vppl})
            else:
                stale += 1
                if not fast_smoke and stale >= 4:
                    print(f"  [Stage 1] early stopping at step {step} (best val_ppl={best_s1_ppl:.2f})", flush=True)
                    break

    # Reload best Stage 1 checkpoint before Stage 2
    model, _ = dec52.load_decoder_checkpoint(s1_ckpt, device)

    # --- STAGE 2: Grounded Synthesis & Dialectical Philosophy SFT ---
    sft_train_rows = _load_sft_encoded(tok, sft_train_path, cfg)
    sft_val_rows = _load_sft_encoded(tok, sft_val_path, cfg)
    sft_exam_rows = _load_sft_encoded(tok, sft_exam_path, cfg)
    print(f"Stage 2 SFT examples: train={len(sft_train_rows)} | val={len(sft_val_rows)} | exam={len(sft_exam_rows)}", flush=True)

    opt2 = torch.optim.AdamW(model.parameters(), lr=1.8e-4, weight_decay=0.02, betas=(0.9, 0.95))
    scaler2 = torch.amp.GradScaler(enabled=(device.type == "cuda"))
    rng = random.Random(52)
    best_s2_ppl = float("inf")
    final_ckpt = run_dir / "tril_decoder_final.pt"
    eval2_every = 10 if fast_smoke else 150

    for step in range(1, stage2_steps + 1):
        model.train()
        lr = _cosine_lr(step - 1, stage2_steps, 1.8e-4, warmup=min(60, stage2_steps // 10))
        for g in opt2.param_groups:
            g["lr"] = lr
        x, y = _make_sft_batch(sft_train_rows, min(16, batch_size), cfg.pad_id, device, rng)
        opt2.zero_grad(set_to_none=True)
        with torch.amp.autocast(device_type=device.type, enabled=(device.type == "cuda")):
            _, loss = model(x, y)
        scaler2.scale(loss).backward()
        scaler2.unscale_(opt2)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler2.step(opt2)
        scaler2.update()

        if step % eval2_every == 0 or step == stage2_steps:
            vppl = _eval_sft_ppl(model, sft_val_rows, cfg.pad_id, device)
            el = round(time.perf_counter() - t0, 1)
            print(f"  [Stage 2] step {step}/{stage2_steps} | loss={loss.item():.3f} | val_ppl={vppl:.2f} | {el}s", flush=True)
            if vppl < best_s2_ppl:
                best_s2_ppl = vppl
                dec52.save_decoder_checkpoint(model, final_ckpt, {"stage": 2, "step": step, "val_ppl": vppl})

    model, _ = dec52.load_decoder_checkpoint(final_ckpt, device)
    exam_ppl = _eval_sft_ppl(model, sft_exam_rows, cfg.pad_id, device, batches=24)

    # --- Unseen Generation Inspection (printed raw for honest evaluation!) ---
    probes = [
        (
            "P1_philosophy_machine_think",
            "[MODE: PHILOSOPHY]\n[QUESTION] Can a machine truly think or have consciousness?\n"
            "[EVIDENCE] Functionalism argues that mental states are defined by computational roles rather than biological material. | "
            "Critics like John Searle argue that syntax manipulation alone does not produce genuine understanding or subjective experience. | "
            "Evaluating machine intelligence therefore requires distinguishing observable problem solving from inner phenomenal awareness.\n[ANSWER] ",
            "Functionalism computational roles syntax manipulation understanding subjective experience problem solving awareness",
        ),
        (
            "P2_philosophy_free_will",
            "[MODE: PHILOSOPHY]\n[QUESTION] Does free will exist in a deterministic universe?\n"
            "[EVIDENCE] Hard determinism holds that every human choice is fixed by prior physical causes and natural laws. | "
            "Compatibilism argues that freedom means acting according to one's own reasoned desires without external coercion. | "
            "The debate hinges on whether moral responsibility requires uncaused choices or rational self-governance.\n[ANSWER] ",
            "determinism physical causes natural laws compatibilism freedom desires coercion moral responsibility rational",
        ),
        (
            "P3_synthesis_epistemology",
            "[MODE: SYNTHESIS]\n[QUESTION] What is real knowledge according to epistemology?\n"
            "[EVIDENCE] Epistemology distinguishes true belief from justified knowledge grounded in reliable evidence and sound reasoning. "
            "Even strong empirical beliefs remain open to revision when counterfactual observations contradict earlier assumptions.\n[ANSWER] ",
            "epistemology justified knowledge reliable evidence reasoning empirical revision counterfactual observations",
        ),
    ]

    print("\n=== UNSEEN GENERATION PROBES (RAW OUTPUT) ===", flush=True)
    probe_results: list[dict[str, Any]] = []
    for pid, prm, ev_ref in probes:
        gen = model.generate(tok, prm, max_new_tokens=110, temperature=0.68, top_k=40, top_p=0.90, repetition_penalty=1.18, device=device)
        rep_r = _trigram_repeat_ratio(gen)
        grd_r = _evidence_grounding_ratio(gen, ev_ref)
        probe_results.append({"id": pid, "repeat_3gram": rep_r, "grounding_overlap": grd_r, "output": gen})
        print(f"\n[{pid}] (rep3={rep_r}, ground={grd_r}):\n  {gen}", flush=True)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-052-TRIL-NATIVE-DECODER-v1",
        "fast_smoke": fast_smoke,
        "device": str(device),
        "params": n_params,
        "vocab_size": cfg.vocab_size,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "stage1_best_val_ppl": round(best_s1_ppl, 3),
        "stage2_best_val_ppl": round(best_s2_ppl, 3),
        "stage2_unseen_exam_ppl": round(exam_ppl, 3),
        "checkpoint": str(final_ckpt),
        "tokenizer": str(tok_path),
        "checkpoint_sha256": file_hash(final_ckpt),
        "tokenizer_sha256": file_hash(tok_path),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus052_corpus.py", "nexus052_decoder_model.py", "nexus052_train.py")},
        "probes": probe_results,
    }
    summary_path = run_dir / "summary.json"
    write_json(summary_path, summary)
    print(
        f"\n=== NEXUS-052 COMPLETE ({summary['elapsed_seconds']}s | peak VRAM={peak_vram_mb} MB) ===\n"
        f"Stage1 val_ppl={summary['stage1_best_val_ppl']} | Stage2 val_ppl={summary['stage2_best_val_ppl']} | Unseen exam_ppl={summary['stage2_unseen_exam_ppl']}\n"
        f"Checkpoint: {final_ckpt}\nSummary: {summary_path}",
        flush=True,
    )
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--stage1-steps", type=int, default=3500)
    ap.add_argument("--stage2-steps", type=int, default=1200)
    ap.add_argument("--batch-size", type=int, default=24)
    ap.add_argument("--seq-len", type=int, default=256)
    ap.add_argument("--fast-smoke", action="store_true")
    args = ap.parse_args()
    train_tril_decoder(
        device_str=args.device,
        stage1_steps=args.stage1_steps,
        stage2_steps=args.stage2_steps,
        batch_size=args.batch_size,
        seq_len=args.seq_len,
        fast_smoke=args.fast_smoke,
    )


if __name__ == "__main__":
    main()
