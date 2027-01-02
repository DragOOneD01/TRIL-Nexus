# NEXUS-173-B — Owner Run Instructions (Prepared, Not Executed)

**Execution authorization:** NOT granted. These commands are prepared for later manual owner execution after review/installation authorization. The author did not run Python, tests, inference, checkpoint loading, training or the experiment. No command below creates sealed/gold data or writes to the active repository; outputs go under the staging `runs\` directory unless owner installs to repository `NEXUS-173-B\`.

## 0. Paths

- Staging implementation: `D:\TRIL-Storage\Staging\NEXUS-173-B\`
- Intended repository-relative install path: `NEXUS-173-B\` under `F:\Project Wall-E\components\TRIL-Nexus\` (not installed).
- Frozen repository root for dependency references: `F:\Project Wall-E\components\TRIL-Nexus\`
- Output directory: use a fresh `runs\<name>-v1` path; use `v2` if `v1` exists. Output paths must not already exist for evaluation CLI output.

## 1. Development test suite (no HRL checkpoints required for modes tested here)

Single physical line, system Python:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-B\test_dev.py'
```

Mode D/bootstrap in these tests uses the existing R12 compatibility bootstrap path; no model load. HRL missing-checkpoint test only verifies fail-closed initialization error without loading a model.

## 2. Development public request run — control D (no HRL selection)

Single physical line:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-B\evaluation_interface.py' --control D --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-B\fixtures\dev_public_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\dev-control-D-v1.jsonl' --state 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\state-D-v1.json'
```

## 3. Development public request run — control C (frozen HRL/Frontier hooks)

Requires existing venv with torch and frozen checkpoints present at repository `runs\` (or pass `--checkpoints`). Single physical line:

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-B\evaluation_interface.py' --control C --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --checkpoints 'F:\Project Wall-E\components\TRIL-Nexus\runs' --device cpu --input 'D:\TRIL-Storage\Staging\NEXUS-173-B\fixtures\dev_public_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\dev-control-C-v1.jsonl' --state 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\state-C-v1.json' --bootstrap-use-hrl
```

If checkpoints are absent/incompatible, this must fail closed/report HRL unavailable; do not substitute a Python selection fallback.

## 4. Cold-reload retention check after control-D state

Requires the control-D state file from §2 (or a fresh unique state/output path). Single physical line:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-B\evaluation_interface.py' --control D --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-B\fixtures\dev_query_after_reload.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\dev-reload-D-v1.jsonl' --state 'D:\TRIL-Storage\Staging\NEXUS-173-B\runs\state-D-v1.json' --load-state
```

## 5. Evaluation preparation commands (later, independent evaluator custody)

Independent sealed examination fixtures and gold are not included. Evaluation protocol (categories C1–C8, controls A–F, matched public evidence, evaluator custody) is in `D:\TRIL-Storage\Audits\NEXUS-173-A-DESIGN\JOINT-EVALUATION-PROTOCOL.md`. Owner/evaluator can drive `evaluation_interface.py --control A|B|C|D|F` on public JSONL, or call `controls.run_control('A'...'F', public_case, repo_root, ...)` in an evaluator-side runner for matched cases. Control E (`classical_reference.py`) is evaluator-side only; never pass it into the native learner runtime.

## 6. Boundaries

- No active repository modification, Git commit/push/merge, checkpoint/LFS download or training is authorized by these commands.
- Do not run sealed examination/gold optimization against implementation.
- Before installation, preserve staging directory and intended mapping in `DEPENDENCY_MANIFEST.json`.
