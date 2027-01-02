# NEXUS-173-C — Run Instructions (Owner-Only, Not Executed by Author)

**The author did not run any command below.** All commands are single-line PowerShell commands. Run them only after explicit authorization. Development commands write outputs under `D:\TRIL-Storage\Staging\NEXUS-173-C\runs\` with exclusive-create semantics (output path must not already exist; delete/rename or choose a new version name to rerun).

Environment paths assumed:
- repository: `F:\Project Wall-E\components\TRIL-Nexus`
- NEXUS-173-B staging reference: `D:\TRIL-Storage\Staging\NEXUS-173-B` (resolved automatically as sibling or via `NEXUS_173B_ROOT`/`--nexus173b-root`)
- NEXUS-173-C staging: `D:\TRIL-Storage\Staging\NEXUS-173-C`
- stdlib Python used in earlier owner commands: `D:\Installed Programs\Python314t\python.exe`
- HRL/torch environment: `F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe` (mode C only)
- frozen HRL checkpoints: `F:\Project Wall-E\components\TRIL-Nexus\runs` (mode C only; missing checkpoints fail closed)

## 1. Development tests (no HRL checkpoint load for modes A/B/D/F; F7 may report HRL unavailable)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\test_dev.py'
```

## 2. Native self-justification dev run (mode D, persistent state + provenance)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\native_justification.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --mode D --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_justification_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\dev-justification-D-v1.jsonl' --state 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\state-D-v1.json' --provenance 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\decision_provenance-D-v1.json'
```

## 3. Cold-reload self-justification (loads state + persisted provenance; no new reasoning)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\native_justification.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --mode D --load-state --state 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\state-D-v1.json' --provenance 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\decision_provenance-D-v1.json' --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_cold_reload_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\dev-justification-cold-reload-D-v1.jsonl'
```

## 4. Mode C HRL self-justification dev run (requires existing torch venv + frozen checkpoints)

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\native_justification.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --mode C --checkpoints 'F:\Project Wall-E\components\TRIL-Nexus\runs' --device cpu --bootstrap-use-hrl --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_justification_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\dev-justification-C-v1.jsonl' --state 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\state-C-v1.json' --provenance 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\decision_provenance-C-v1.json'
```

## 5. Comparison A/B/D/E/F (stdlib; E remains evaluator-side)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\decision_comparison.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_public_case.json' --controls 'A,B,D,E,F' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\comparison-ABDEF-v1.json'
```

## 6. Comparison all controls A-F (mode C requires torch venv + frozen checkpoints; C fails closed if unavailable)

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\decision_comparison.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_public_case.json' --controls 'A,B,C,D,E,F' --checkpoints 'F:\Project Wall-E\components\TRIL-Nexus\runs' --device cpu --bootstrap-use-hrl --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\comparison-ABCDEF-v1.json'
```

## 7. Counterfactual/fidelity suite F1-F10 (mode D with public substitute observation)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\counterfactual_evaluation.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --mode D --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_public_case.json' --substitute-observation 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_substitute_observation.json' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\counterfactual-D-v1.json'
```

## 8. Counterfactual/fidelity suite with mode C entry (HRL F7 can use frozen checkpoints when available; otherwise fail-closed report)

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-C\counterfactual_evaluation.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --mode C --checkpoints 'F:\Project Wall-E\components\TRIL-Nexus\runs' --device cpu --bootstrap-use-hrl --input 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_public_case.json' --substitute-observation 'D:\TRIL-Storage\Staging\NEXUS-173-C\fixtures\dev_substitute_observation.json' --output 'D:\TRIL-Storage\Staging\NEXUS-173-C\runs\counterfactual-C-v1.json'
```

## 9. Optional install into active repository — ONLY after explicit owner authorization

Do not run until the storage audit is complete and installation is authorized. This copies the staged NEXUS-173-C directory to the repository-relative install path and fails if that path already exists; it does not copy checkpoints/venv/Git history or modify NEXUS-173-B. Prefer installing before creating a staging `runs\` directory; if `runs\` already exists, copy only the implementation files listed in `DEPENDENCY_MANIFEST.json` (never copy run outputs into the repository).

```powershell
if (Test-Path 'F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-C') { throw 'NEXUS-173-C already exists; refusing overwrite' } else { Copy-Item -Recurse -Path 'D:\TRIL-Storage\Staging\NEXUS-173-C' -Destination 'F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-C' }
```

After installation, point commands at the installed scripts under `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-C\` (and use distinct output paths outside or inside a new run directory); preserve the staged copy and all historical versions. If NEXUS-173-B is also subsequently installed at `F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-B`, NEXUS-173-C resolves it automatically; otherwise it falls back to the staged NEXUS-173-B path or `NEXUS_173B_ROOT`/`--nexus173b-root`.

## 10. Report status expected after commands

Unless the owner actually executes these commands and reports results, the implementation record remains:

- runtime validation: `NOT_RUN`
- experimental PASS: `NOT_CLAIMED`
- cognitive capability promotion: `NONE`
