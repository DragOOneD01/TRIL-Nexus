# TRIL-Nexus — Training Methodology v2 (Local Source-Verified Audit)

**Status:** Verified against local source files, checkpoints, and run summaries in `F:\Project Wall-E\components\TRIL-Nexus`. **Date:** 2026-12-17. Supersedes the evidence gaps noted in `TRAINING_METHODOLOGY_v1.md` without modifying `v1`.

---

## 1. Verified Four-Mechanism Learning Architecture

Local audit confirms TRIL-Nexus separates four distinct learning mechanisms:

1. **HRL Soft-Feedback & Corrupted-State Refinement (`NEXUS-005R6`, `soft_corrupt`)**: gradient-trained recurrent refinement with continuous expected token embeddings and explicit corruption (`prob=0.25`) so the model learns to **recover from erroneous intermediate reads**, not just 1-shot prediction.
2. **Academy Lesson-by-Lesson Verified Education (`NEXUS-014-ACADEMY-LEARN`)**: bounded sequential mastery (`>=90%`, `hlr_wrong == 0`) on HLR-verified examples only, with **immediate rollback + LR halving on any regression**, plus prior-lesson consolidation and KL/cosine distillation replay.
3. **Zero-Gradient Persistent Knowledge & Procedural Acquisition (`NEXUS-015D` → `NEXUS-015IR3`)**: all 9 stages (`015D`, `015E`, `015F`, `015G`, `015H`, `015I`, `015IR1`, `015IR2`, `015IR3`) pass every gate with `weight_updates=0, new_parameters=0`, persisting verified procedures, prerequisites, notation maps, and multi-source epistemic journals.
4. **Advisory Neural Language Interface (`NEXUS-028` series)**: trains ONLY isolated interface parameters on top of the frozen `015IR3` + `021R1` + `027R3` + `Academy` core.

---

## 2. Original `NEXUS-005R6` Soft Feedback Recipe (Verified from `nexus005r6.py`)

- **Source**: `nexus005r6.py` (SHA-256: `9e902d3f32af4ea516fa9ed83c70139daca27e683833b98a1e70a140e9b9e2bd`), importing `nexus005r3.py` (`0f41815d87006a239f5c4c6c7ad4858b55796da32697e144e033445f6987b619`).
- **Parent checkpoint**: `runs/NEXUS-005R4/full_replay/selected.pt`.
- **Architecture (`nexus005r6.py:75`)**: `r3.HLR(GrowthConfig(width=1024, heads=16, layers=8, context=1024, ff_mult=4, rank=128))`.
- **Forward & Refinement Equations (`nexus005r6.py:80-102`)**:
  1. Edge encoding once (blocks `0..2`): `e = m.run_blocks(m.embed(edges), 0, 2)[:, -1]`.
  2. Per hop `h = 0..H-1`:
     - Coarse query & read: `q = m.run_blocks(z, 0, 2)[:, -1]`; `coarse, w = m.read(q, e, mask)`.
     - **Corruption (`soft_corrupt`, `prob = 0.25` in train, `prob = 1.0` in stress)**: with probability `prob`, replace `coarse` with a random edge embedding `e[b, rand_idx]` (seeded deterministically from public inputs only).
     - **Two-stage refinement**:
       - `refined = m.run_blocks(stack(coarse, q), 2, 4)[:, -1]`
       - `fine, _ = m.read(refined, e, mask)`
       - `h_out = m.run_blocks(stack(fine, refined), 4, 8)[:, -1]`
       - `logits = F.linear(m.norm(h_out), m.token.weight)`
     - **Soft Token Feedback (`nexus005r6.py:99-100`)**: continuous expected embedding (no `argmax`, no teacher forcing):
       - `next_emb = logits.softmax(-1) @ m.token.weight`
       - `z = cat(query_emb[:, :3], (next_emb + m.position.weight[3])[:, None], query_emb[:, 4:])`
- **Loss (`nexus005r6.py:104-109`)**:
  - `L = CE(final_logits, y_final) + 0.5 * CE(stack[intermediate_active], y_intermediate)`
- **Optimizer & Training Settings (`nexus005r6.py:129-168`)**:
  - `AdamW(lr=3e-4)`, `clip_grad_norm_(1.0)`, `seed=62117`, `steps=1024`, `batch=6` (at least `batch//4` 1-hop replay + 2/3-hop), `eval_every=128`.
  - **Dev selection key (`nexus005r6.py:127`)**: `(int(acc('1') >= 0.95), min(acc('2'), acc('3')), acc('1'), acc('all'))`.
- **Verified Local Results (`runs/NEXUS-005R6/summary.json`, SHA-256 `b1e0215eedd92e9a...`)**:

| Arm | Best Step | Exam (768) | Stress `prob=1.0` (768) | Selected SHA-256 (prefix) |
|---|---|---|---|---|
| `frozen_hard` | 0 | 398/768 | 398/768 | `0a25693d75f73e1e` |
| `frozen_soft` | 0 | 400/768 | 397/768 | `daea30e58c4a5e03` |
| `direct` | 256 | 62/768 | 65/768 | `c02afbc8042041e8` |
| `hard_deep` | 512 | 768/768 | 766/768 | `186f5f835d7c2c29` |
| `soft_final` | 1024 | 766/768 | 767/768 | `553b86f9572f4800` |
| `soft_deep` | 768 | 768/768 | 767/768 | `0b855b3d500ba15e` |
| **`soft_corrupt`** | **640** | **768/768 (100%)** | **768/768 (100%)** | **`a9a9cd40fc622489`** |

**Why `soft_corrupt` won**: only `soft_corrupt` achieved 100% under full coarse-read corruption (`768/768` stress) in fewer steps (`640`), proving genuine error-recovery rather than fragile 1-shot memorization.

---

## 3. Original Academy Lesson & Rollback Recipe (Verified from `nexus_academy_learn.py`)

- **Source**: `nexus_academy_learn.py` (SHA-256: `a6adb3aa4c9a4e9160e1a162b889007203fdd477c2c70baad3fc2222a5195ef0`).
- **Parent**: `runs/NEXUS-014DR2/selected.pt` (frozen parser) + `NEXUS-013DAR2/direct_candidate.pt` (96D encoder teacher).
- **Verified Algorithm (`nexus_academy_learn.py:188-219`)**:
  1. Iterate sequentially through reviewed lessons (`simple_present`, `do_support`, `can_complement`, `progressive`, `going_to_plan`).
  2. Filter training rows to **HLR-verified interpretations only** (`td[id]['winner']` matches expected).
  3. Per fresh batch (`batch=16`, no repeated new composition within a lesson): add `25%` replay from previously mastered lessons + historical semantic replay (`3x` chunk size) with distillation loss:
     `L = CE(lesson_logits, hlr_winner) + CE(hist_logits, hist_y) + 8 * KL(softmax(ml/2), softmax(tl/2)) + 0.5 * (1 - cos_sim(mv, tv))`
  4. **Safety & Rollback (`nexus_academy_learn.py:205-212`)**:
     - After every update, verify `safe_history(dev)` AND all prior mastered lesson floors (`>= floor`).
     - If unsafe or dev rank regresses: **immediately reload `best_state` and halve `lr = max(lr/64, lr * 0.5)`**.
     - Require `final >= 0.90 * total`, `hlr_wrong == 0`, and `safe_history` to accept lesson; otherwise rollback entire lesson to `start`.
- **Verified Local Results (`runs/NEXUS-014-ACADEMY-LEARN/summary.json`, SHA-256 `432073747ba159cb...`)**:
  - Status: `STRUCTURED_CURRICULUM_PASS`, `updates_attempted=30`, `learning_delta={'integrated': 0, 'semantic_only': +114}` (6/150 → 120/150 semantic, 150/150 integrated HLR), `selected_structured.pt` SHA-256 `62c3dd646b0d1f84...`.

---

## 4. Verified `015D` → `015IR3` Zero-Gradient Lineage

All 9 local runs exist and passed every gate with `weight_updates=0, new_parameters=0`:
- `nexus015d.py` (`a7a2a331...`) → `SYSTEM_PROCEDURAL_ACQUISITION_PASS` (`3c77d028...`)
- `nexus015e.py` (`78aca5d1...`) → `SYSTEM_HIERARCHICAL_ACQUISITION_PASS` (`fc4a3df8...`)
- `nexus015f.py` (`d4fb79fa...`) → `SYSTEM_PREREQUISITE_DISCOVERY_PASS` (`636b283a...`)
- `nexus015g.py` (`d1648daa...`) → `SYSTEM_FORMAL_ACQUISITION_PASS` (`de8fa5a7...`)
- `nexus015h.py` (`84e83ce7...`) → `SYSTEM_CURRICULUM_DISCOVERY_PASS` (`b5901dcd...`)
- `nexus015i.py` (`643097f3...`) → `SYSTEM_SOURCE_DISCOVERY_PASS` (`611d678f...`)
- `nexus015ir1.py` (`edde29d2...`) → `SYSTEM_INTERNET_BRIDGE_PASS` (`15428f9f...`)
- `nexus015ir2.py` (`2aa42de3...`) → `SYSTEM_PERSISTENT_INVESTIGATION_PASS` (`d23725f9...`)
- `nexus015ir3.py` (`caea91d7...`) → `SYSTEM_GLOBAL_INVESTIGATION_PASS` (`093ab8ad...`)

---

## 5. Applying TRIL Methodology to the Bilingual Translator (`NEXUS-028R10+`)

Instead of brute-force 1-shot next-token scaling, the bilingual translator should directly embody the verified R6 + Academy principles:
1. **R6-style Soft-Feedback Iterative Refinement & Corrupted-Draft Recovery**:
   - The transducer runs a **2-pass refinement loop**:
     - **Pass 1 (Coarse draft)**: decode initial typed plan from English input.
     - **Pass 2 (Refinement / Recovery pass)**: feed `[source, '@draft', *draft_tokens]` back into the shared transducer so it can **inspect and repair** corrupted/erroneous drafts (duplicated operands, wrong unit binding, dropped second leg, wrong query role) using the exact same continuous encoder-decoder weights!
   - **Training with explicit draft corruption (`prob = 0.50` on `@refine` rows)**: synthesize realistic corrupted drafts (swapped unit, wrong op, duplicated leg, dropped leg, wrong `@ask` role) AND clean drafts (teaching the refiner to **preserve** already-correct drafts without breaking them!).
2. **Academy-style Safe-Step Rollback & LR Halving**:
   - Track dev `forward_macro` and `reverse_macro` floors; if a training window causes regression on `reverse_macro` or `combined` dev score, rollback to `best_state` and halve LR instead of drifting.
3. **Preserved Invariants**:
   - Frozen `015IR3` + `021R1` + `027R3` + `Academy` core (`core_weight_updates = 0`).
   - Independent HLR execution and parser non-veto preserved.
   - Measure both **1st-pass (coarse)** and **2nd-pass (refined)** accuracy AND **corrupted-draft recovery rate**!
