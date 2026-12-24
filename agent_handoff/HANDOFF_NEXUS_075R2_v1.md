# TRIL-Nexus Agent Handoff — `NEXUS-075R2` (v1)

**Date:** 2026-12-19  
**Workspace:** `f:\Project Wall-E\components\TRIL-Nexus`  
**Environment:** Windows PowerShell 5.1, i7-6700K, 16 GB RAM, NVIDIA GeForce GTX 1060 6 GB, Python venv `.\.venv-neural\Scripts\python.exe` (PyTorch `2.7.1+cu118` CUDA).  
**Owner:** Dragos (prefers concise Romanian communication, clickable `file:///` links, single-line PowerShell 5.1 commands without `&&`/`||`).

---

## 1. Non-Negotiable Rules & Owner Strategic Direction

Read `AGENTS.md` + `agent_handoff/VERSIONING_v1.md` + `agent_handoff/VALIDATION_v1.md` before any change:
1. **Strict Immutability:** NEVER edit or overwrite any previously delivered file, config, checkpoint, report, or handoff document. Every fix or extension MUST receive a new version identifier (e.g., `NEXUS-075R3` or `NEXUS-076`).
2. **Main Trunk Direction (Owner-Approved Pivot):**
   - The main trunk is rebuilt **AROUND `NEXUS-015IR3`** (persistent `010` Journal/Index `EvidenceMemory`, contradiction quarantine, `POS/NEG/UNKNOWN`, `015G`/`015IR3` Formal VM) with **`NEXUS-021R1`** (Autonomous Contract Composer over Frozen `006/007/008/009` HRL Frontier, `size <= 16`) and **`NEXUS-019R1`** (Compositional Cartography over Frozen `005R6`) as core extensions.
   - Later nuclei (`050`, `069`, `073A`, `060R2`, `064`, `065`, advisory grounders) are wrapped **AROUND** `015IR3 + 021R1 + 019R1` as declarative `021R1` contracts — NEVER the other way around.
3. **Explicitly Rejected / Prohibited:**
   - **Ignore the `013` language architecture** (owner explicitly rejected it as poor quality).
   - **No external LLM / Qwen / Ollama / remote inference**, no hardcoded benchmark answers, no web search on self-contained analytical problems, no parser veto, no brute-force search pretending to be reasoning.
   - **Do NOT execute neural training automatically** without explicit owner authorization — the owner runs training locally to conserve quota.

---

## 2. Current Validated Baseline & Parallel Experimental Branch

### A. Active Validated Main Trunk: **`NEXUS-075R2`** (`NEXUS_075R2_PASS` — **12/12 gates `True`**)
- **Zero new neural parameters, zero training, zero `074` mandatory imports.**
- **Hardware footprint:** `196.5 MB VRAM`, `8.18s` full validation runtime on GTX 1060 6 GB.
- **Core components:**
  - `nexus075r2_binding_verifier.py`:
    - `TypedQuantitativeBinding` + `execute_binding_via_015g_vm()` — compiles grounded entity/property/quantity/unit/signed-transition/temporal/observation relations into native expressions executed strictly by the **original `015G`/`015IR3` Formal VM** (`add, sub, mul, div, pow, modulo`) driven by Frozen HRL Frontier (`rt.select`).
    - `CognitiveVerifier075R2` — genuine evidence-based verification (no superficial shape checks): re-verifies every `015G` Formal VM step, audits premise coverage (`MISSING_TRANSITION`, `QUANTITY_MISMATCH`, `INCOMPLETE_TEMPORAL_HORIZON`, `ENTITY_BINDING_MISMATCH`, `COMPUTATION_MISMATCH`, `missing_initial_state`), objective coverage, actual-vs-observed contradictions, and honest `008`/`012R6` native applicability.
    - `ScopedCognitiveMemory075R2` — stores only verified conclusions, verified entity values, intermediate `015G` results, and unresolved objectives per isolated scope.
  - `nexus075r2_core.py`:
    - 12 bounded declarative `021R1` contracts (`12 + 2 = 14 <= 16` -> native `021R1` HRL Frontier capacity with zero silent truncation).
    - Representation-reconsideration recovery (`revision_round=0 -> 1`) returning verifier diagnostics to HRL composition without blindly blacklisting `formal_world_vm_015g`.
    - Unified interactive entry point `handle_turn(prompt, scope=...)`.
  - `nexus075r2_validate.py` & `runs/NEXUS-075R2-TRUNK/validation_report_075r2.json`:
    - All validation runs strictly through `handle_turn(prompt)` (no preselected goals or hidden expressions).
    - **12/12 gates PASS:**
      - `core_015ir3_memory_pass`: `True` (7/7 `EvidenceMemory` invariants + `010` Journal roundtrip)
      - `ext_019r1_cartography_pass`: `True` (`mean_rectangle_cosine = 0.891` on 12 held-out `005R6` pairs)
      - `math_composed_015g_vm_pass`: `True` (`"(7 + 5) * 3" -> 36` via `015G` VM)
      - **4 substantive 4-step recovery tests (faulty-but-valid VM execution → real error detection → HRL reconsideration → corrected verified VM output):**
        - `recovery_1_missing_operation_4step`: `True` (`MISSING_TRANSITION` -> `{"Tank Alpha": 120}`)
        - `recovery_2_incorrect_quantity_4step`: `True` (`QUANTITY_MISMATCH` -> `{"Tank Beta": 150}`)
        - `recovery_3_incomplete_temporal_4step`: `True` (`INCOMPLETE_TEMPORAL_HORIZON` -> `{"Depot North": 50}`)
        - `recovery_4_incorrect_entity_binding_4step`: `True` (`ENTITY_BINDING_MISMATCH` -> `{"Alice": 9, "Bob": 11}`)
      - `conversational_entity_memory_pass`: `True` (`Tank Orion=130 -> -45 = 85` across turns)
      - `conversational_scope_isolation_pass`: `True` (`mem_B` rejects transition without initial state)
      - `multi_objective_retention_across_turns`: `True` (`PARTIALLY_RESOLVED (1/2)`, retains Xylar objective after `6*7`)
      - `hrl_beats_random_relevance`: `True` (**Neural HRL:** `5/5`, `100%` relevance `7/7`, `75` calls vs **Random:** `3/5`, `26.23%` relevance `16/61`, `465` calls)
      - `retention_6probe_ge_5`: `True` (`5/6` on unmodified 6-probe benchmark: `P1, P2, P3, P5, P6 = PASS`)
  - `nexus075r2_chat.py`: interactive console (`/scope <name>`, `/memory`, `/abandon`, `/trace`, `/cartography`).

### B. Frozen Immutability Guard (`MILESTONE_NATIVE_TRIL_070BR2_FROZEN`)
- Manifest: `runs\MILESTONE_NATIVE_TRIL_070BR2_FROZEN\guard_manifest.json`
- Status: **`Checked 116; changed/missing 0`** (verified after `NEXUS-075R2`).

### C. Separate Experimental Branch (Neural Semantic Graph Recovery): **`NEXUS-074R5` / `074R6`**
- **Not a mandatory dependency of `NEXUS-075R2`.**
- Restores actual frozen `005R7`, `006`, `008`, `012R6` checkpoints via explicit trainable adapters + typed directional relational feedback + calibrated corruption logits + 10-stage elementary curriculum (`R0, R1A..R1E, R2..R5`) + complete `073B` Pass-1+Pass-2 teacher.
- Owner ran `R0` locally (`ep 1/12`, `F1=0.9281`, `cf=0.0031`, `clean_reg=0.0011`, `gate=True` -> saved in `runs\NEXUS-074R5-RECOVERY\R0_preserve_clean_graphs_best_eval.pt`).
- `NEXUS-074R6` (`nexus074r6_eval.py`, `nexus074r6_train.py`) fixed multi-batch early-halt step carry-forward and is ready if the owner chooses to continue local `R1..R5` training later.

---

## 3. Exact Cryptographic Provenance (SHA-256)

| Artifact | SHA-256 |
|---|---|
| `nexus075r2_binding_verifier.py` | `0c4d9a000cda648d0a1db12259fce4c7ed2001fb92e32ebf809f2caddf5b9484` |
| `nexus075r2_core.py` | `72f6a39bad498f43e04d35d3dcd79464373bef153e6396586c5786d2f7a3ef3d` |
| `nexus075r2_validate.py` | `8754fdadf5d3a11203577d98d8b7b36ab511295df6f53e3820be2b13ff1ccd58` |
| `nexus075r2_chat.py` | `38c19c0f898e19c2eab52d4ae73bb53a203c32d8e95f4734eacc12f18219d7cc` |
| `runs/NEXUS-075R2-TRUNK/validation_report_075r2.json` | `6f5e884a464d80c25268a2d1097627f860f83dcbf7157e9cc6258246f83b41ec` |
| `nexus075r1_core.py` | `d0f997346ed4afd9f4ea377322572555d4f04852ff1d1441060995466d982075` |
| `nexus075_core_trunk.py` | `0fd9a4976e481bb9fc9f75411895d63189b575187a4c9b9a5af7671de83ba1c6` |
| `nexus074r5_recovery_model.py` | `58ae9b6670e3554a57760cfdc98709f525de3d24cf81a6e7ca9b2bd218bb74aa` |
| `nexus074r6_train.py` | `c0a58e13faac6d8e0cb3ef523ee95b24868c8cfed11230939500e2cdebd44a54` |
| `nexus074r6_eval.py` | `71c1d6c09b384cdcd8aeee7822ecbfc218e5f0097c2ef6affe2ba5952e8291da` |
| `runs/NEXUS-073B-IDENTITY/selected_073b.pt` | `7f67b8655f764cf111e90d952efe68a0dd560491ca672ce38630f0bddcddf22a` |
| `runs/NEXUS-071R4R13-ACADEMY/selected.pt` | `5d5ce40e5674f4d32cd2c7a064f32c305d84e4d78b6ddf399665dc9e6de798cd` |

---

## 4. Honest Known Limitations & Next Priorities

1. **Independent Acceptance Testing:** `NEXUS-075R2` is ready for the owner's independently supplied natural-language acceptance problems via `nexus075r2_chat.py`. Do not promote or freeze a new milestone until the owner evaluates it on unseen acceptance problems.
2. **Dynamic Causal / Feedback Reasoning (`Factory` / `Aquatic Ecosystem`):** Static/multi-cause SCM (`069`) and signed action transitions (`015L`) exist, but a unified dynamic feedback/equilibrium + temporal `do()`-intervention + unreliable-sensor counterfactual contract over `015IR3` + `021R1` is not yet built.
3. **Complex Natural-Language Semantic Binding (`Elvar`-class multi-paragraph problems):** `extract_typed_quantitative_binding()` handles explicit entity initial values, signed transfers, and periodic horizons cleanly, but multi-paragraph conditional rules (`"when warehouse > 180, council orders Norin to produce half"`) + observed-vs-actual discrepancy reasoning will require extending semantic-to-formal binding cleanly (without benchmark-specific hardcoding) as `NEXUS-075R3+`.

---

## 5. Single-Line PowerShell Commands

**Verify Immutability Guard (`116` protected files):**
```powershell
.\.venv-neural\Scripts\python.exe agent_handoff\version_guard_v1.py verify runs\MILESTONE_NATIVE_TRIL_070BR2_FROZEN\guard_manifest.json --root .
```

**Run `NEXUS-075R2` Integrated Validation (`12/12` gates on CUDA):**
```powershell
.\.venv-neural\Scripts\python.exe nexus075r2_validate.py --device cuda
```

**Launch `NEXUS-075R2` Interactive Console:**
```powershell
.\.venv-neural\Scripts\python.exe nexus075r2_chat.py --device cuda
```

**Optional — Continue Experimental `NEXUS-074R6` Recovery Training Locally (from `R0` to `R1A..R1E`):**
```powershell
.\.venv-neural\Scripts\python.exe nexus074r6_train.py --resume-from runs\NEXUS-074R5-RECOVERY\R0_preserve_clean_graphs_best_eval.pt --teacher-ckpt runs\NEXUS-073B-IDENTITY\selected_073b.pt --stages R1 --recovery-steps 3 --max-updates 1200 --device cuda
```
