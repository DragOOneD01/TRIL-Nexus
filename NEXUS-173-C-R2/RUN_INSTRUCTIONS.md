# NEXUS-173-C-R2 — Owner Execution Plan

**Author status:** no command below was executed by the author (static preparation only).  
**No command modifies NEXUS-173-B, NEXUS-173-C, NEXUS-173-C-R1, existing runs, frozen checkpoints or active repository.** Each invocation creates a fresh unique run directory under `D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs\` with exclusive logs/results. Do not reuse/rename old run directories; safe restart = run the same stage again and use the new unique directory.

## Stage overview

| Stage | Purpose | Interpreter / environment | Required inputs | Output directory | Expected resources | Completion / failure |
|---|---|---|---|---|---|---|
| 1 | Fast functional validation: B regression + R1 corrected tests + R2 static tests | `D:\Installed Programs\Python314t\python.exe`; stdlib only, no torch/checkpoint load | staged B/C/R1/R2, public fixtures | `runs\stage1-<timestamp>-<id>\` | seconds–minutes CPU; low RAM | return code 0 and `status=PASS`; failure = non-zero test/log or `FAIL` |
| 2 | Complete matched A–F comparison including control C + decision-level agreement analysis | `F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe`; torch venv + frozen checkpoints | `NEXUS-173-C\fixtures\dev_public_case.json`, checkpoints `...\runs`, B/C/R1/R2 staging | `runs\stage2-<timestamp>-<id>\` with `comparison-ABCDEF.json`, `decision_agreement_analysis.json` | CPU by default; checkpoint lazy load dominates; minutes; bounded RAM | return code 0, all A–F `COMPLETED`, control C completed, analysis parses; failure = C/missing checkpoint error or incomplete controls |
| 3 | HRL validation: focused F7 C-vs-D isolated intervention | torch venv (`\.venv-neural\Scripts\python.exe`) + frozen checkpoints | public dev case, checkpoints `...\runs` | `runs\stage3-<timestamp>-<id>\hrl_f7_result.json` | CPU default; lazy checkpoint load; minutes; bounded RAM/GPU unused | return code 0 and `execution_status=COMPLETED`, `hrl_available=true`, isolation false-mutation; `BLOCKED` if HRL unavailable; no difference required |
| 4 | Counterfactual gap audit of existing F1–F10 D result (no repeat of expensive experiment) | Python314t; stdlib | existing `NEXUS-173-C\runs\counterfactual-D-v1.json` | `runs\stage4-<timestamp>-<id>\counterfactual_audit.json` | < seconds–tens seconds CPU | return code 0, `audit_status=AUDIT_COMPLETED`, source unchanged + integrity flags true; failure = missing/mutated/invalid source |
| 5 | Persistence/regression: fresh-process historical D-v2/C-v1 cold-reload/integrity + mode-D non-interference | Python314t; stdlib; no HRL init | existing `state-D-v2.json`, `decision_provenance-D-v2.json`, `state-C-v1.json`, `decision_provenance-C-v1.json`, public dev case | `runs\stage5-<timestamp>-<id>\persistence_regression.json` | seconds–minutes CPU; low RAM | return code 0, `status=PASS`, D/C reload PASS, hashes unchanged, non-interference PASS; failure = integrity/ID/reference/history mismatch or mutation |
| 6 | Consolidated validation report collector | Python314t; stdlib | existing `NEXUS-173-C\runs`, R2 stage runs | `runs\stage6-<timestamp>-<id>\CONSOLIDATED_VALIDATION_REPORT.{json,md}` | seconds–tens seconds CPU | return code 0, report JSON/MD exist, stage status recorded; failure = missing/unparseable source artifact |

## Stage 1 — Fast functional validation

**Command (single line):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 1
```

**Required environment/dependencies:** Python314t standard library; preserved `D:\TRIL-Storage\Staging\NEXUS-173-B\test_dev.py`, `D:\TRIL-Storage\Staging\NEXUS-173-C\test_dev.py` (imported by R1), `D:\TRIL-Storage\Staging\NEXUS-173-C-R1\test_dev_r1.py`, R2 static tests/fixtures. No checkpoints/torch.
**Inputs:** public fixtures under `NEXUS-173-C\fixtures`; existing implementations read-only.
**Output:** unique `runs\stage1-...\` with `b_regression.log`, `r1_corrected.log`, `r2_static.log`, `stage_result.json`.
**Completion:** runner prints `status: PASS` and returns 0; all three test logs return code 0. **Failure:** any log non-zero, `status: FAIL`, return code 2.
**Restart:** rerun same command; new unique directory; old logs preserved.

## Stage 2 — Complete matched A–F comparison (including C)

**Command (single line):**

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 2
```

**Required environment/dependencies:** existing torch venv; frozen HRL checkpoints at `F:\Project Wall-E\components\TRIL-Nexus\runs`; B/C/R1/R2 staging; no new dependencies. Default `--device cpu` keeps GPU memory bounded/unused.
**Inputs:** `D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_public_case.json`, preserved `decision_comparison.py`/runtime/provenance/classical reference.
**Output:** unique `runs\stage2-...\` with `comparison-ABCDEF.json`, `decision_agreement_analysis.json`, command logs, `stage_result.json`.
**Completion:** runner `status: PASS`, return code 0; `comparison-ABCDEF.json` has controls A,B,C,D,E,F all `execution_status=COMPLETED`, C actually completed with frozen HRL, analyzer output exists and parses. **Failure:** return code 2 or `FAIL`; inspect `comparison_ABCDEF.log` / `stage_result.json.checks`; missing torch/checkpoints or missing C is a blocker, not fallback success.
**Restart:** rerun same command; unique new stage dir; never overwrite existing `comparison-ABDEF-v1.json` or prior stage2 dirs. To change device/checkpoint path pass `--device ... --checkpoints ...` on the same line; avoid repeated HRL runs when a completed stage2 artifact already exists.

## Stage 3 — HRL validation / F7 intervention

**Command (single line):**

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 3
```

**Required environment/dependencies:** torch venv + frozen checkpoints; existing B/C/R1/R2 staging; public dev case. No training; no new model.
**Inputs:** `NEXUS-173-C\fixtures\dev_public_case.json`, checkpoints `F:\Project Wall-E\components\TRIL-Nexus\runs`.
**Output:** unique `runs\stage3-...\` with `hrl_f7_result.json`, logs, `stage_result.json`; includes `contribution_assessment` (invoked/meaningful/intermediate/final/causal-unresolved).
**Completion:** return code 0, `status: PASS`, `execution_status=COMPLETED`, `hrl_available=true`, original history not mutated, no HRL superiority claim; **no outcome difference is required**. **Blocked:** `status: BLOCKED` / `execution_status=HRL_UNAVAILABLE`; do not treat as completed HRL intervention. **Failure:** other status/error.
**Restart:** rerun same command (unique new dir); ensure checkpoints path exists; do not reuse partial output; preserve prior blocked stage artifacts for audit.

## Stage 4 — Counterfactual fidelity gap audit

**Command (single line):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 4
```

**Required environment/dependencies:** Python314t stdlib; existing `counterfactual-D-v1.json`; no torch.
**Inputs:** `D:\TRIL-Storage\Staging\NEXUS-173-C\runs\counterfactual-D-v1.json`.
**Output:** unique `runs\stage4-...\counterfactual_audit.json` listing existing F1–F10 coverage, gaps, hashes.
**Completion:** return code 0, `status: PASS_AUDIT`, `audit_status=AUDIT_COMPLETED`, source unchanged, existing integrity flags true. **Failure:** missing/invalid/mutated source or `FAIL`/`ERROR`.
**Restart:** rerun; no experiment repeated; old source untouched.

## Stage 5 — Persistence and regression

**Command (single line):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 5
```

**Required environment/dependencies:** Python314t stdlib; existing historical artifacts (read-only): `state-D-v2.json`, `decision_provenance-D-v2.json`, `state-C-v1.json`, `decision_provenance-C-v1.json` under `NEXUS-173-C\runs`; public dev case. No HRL init/checkpoint load required.
**Inputs:** those four historical artifacts and `fixtures\dev_public_case.json`.
**Output:** unique `runs\stage5-...\persistence_regression.json` with reloaded D/C decision checks, cold-reload origin, hash-before/after equality, non-interference mode D result, logs.
**Completion:** return code 0, `status: PASS`, historical D and C reload `PASS`, original file hashes unchanged, non-interference mode D `PASS`. **Failure:** any integrity/validation/ID/reference/history error, file mutation, non-interference FAIL, or missing artifact.
**Restart:** rerun; creates fresh dir; originals are copied to temporary inputs and never overwritten.

## Stage 6 — Consolidated result collector

**Command (single line; preferred through runner):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\validation_runner.py' --stage 6
```

**Direct collector alternative (single line; creates a new consolidated directory automatically):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\consolidate_results.py' --base-runs 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs' --r2-runs 'D:\TRIL-Storage\Staging\NEXUS-173-C-R2\runs'
```

**Required environment/dependencies:** Python314t stdlib; existing C runs + R2 stage runs; no torch.
**Output:** `CONSOLIDATED_VALIDATION_REPORT.json` and `.md` with artifact hashes, existing/new results, stage status, remaining requirements, blockers, acceptance-matrix summary. Stage runner writes them into unique `runs\stage6-...` plus `stage_result.json`.
**Completion:** return code 0, both report files exist; read report status fields. **Failure:** missing/unparseable artifacts or collector error; report indicates blockers/remaining requirements.
**Restart:** rerun; collector never overwrites existing reports/artifacts; unique directory each time.

## General safety and reporting

- Run stages in order when possible: 1 -> 2/3 (HRL env) -> 4/5 -> 6. Stages 4 and 5 can run independently of Stage 2/3 when their inputs exist.
- Every stage command is exactly one physical PowerShell line; copy-paste one at a time.
- If a stage fails, do not edit NEXUS-173-B/C/R1 or existing runs; inspect its unique log/`stage_result.json`, fix environment/dependency issue, rerun the same stage command.
- New R2 author runtime status remains `NOT_RUN`; `experimental_pass=NOT_CLAIMED`; `cognitive_capability_promotion=NONE`; `independent_evaluation=PENDING`. Owner-run reports are evidence only after actual execution and review.
