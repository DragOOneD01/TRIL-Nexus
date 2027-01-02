# NEXUS-173-D — Owner Run Instructions

**Author did not execute anything below.** All commands are single-line PowerShell commands. Outputs use exclusive creation; use fresh versioned paths and do not overwrite existing runs. No command modifies NEXUS-173-B/C/R1/R2 or frozen checkpoints.

Environment:
- stdlib Python: `D:\Installed Programs\Python314t\python.exe`
- torch venv for HRL control B: `F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe`
- checkpoints: `F:\Project Wall-E\components\TRIL-Nexus\runs`
- repository root: `F:\Project Wall-E\components\TRIL-Nexus`

## 1. Development tests (stdlib; controls A/C/D/E/F, H1–H12, learning, cold reload; B fail-closed)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\test_dev.py'
```

Expected completion: exit 0, all tests OK. Failure: traceback/assertion in any category/test; do not edit delivered files, record failure and prepare revision.

## 2. Native self-evaluation dev request sequence (control C, no HRL checkpoints)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\native_evaluation_interface.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\dev_evaluation_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\dev-self-eval-C-v1.jsonl' --control C --state 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\state-C-v1.json' --provenance 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\decision_provenance-C-v1.json' --evaluation-store 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\evaluation_assessments-C-v1.json'
```

Outputs: request responses with assessments, separate state/provenance/evaluation-store artifacts. Completion: JSONL generated, evaluation result validation errors absent, assessment codes grounded. Failure: non-zero/exception/changed original state.

## 3. Matched controls A,C,D,E,F (stdlib; no HRL)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\controls_173d.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\public_development_cases.json' --case-id case_01_justified --controls 'A,C,D,E,F' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\controls-ACDEF-v1.json'
```

Completion: JSON contains target, all requested control results and comparison metrics; output exclusive. Failure: non-zero/exception/missing metric.

## 4. Matched controls A–F including HRL control B (torch venv + frozen checkpoints)

```powershell
& 'F:\Project Wall-E\components\TRIL-Nexus\.venv-neural\Scripts\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\controls_173d.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\public_development_cases.json' --case-id case_01_justified --controls 'A,B,C,D,E,F' --checkpoints 'F:\Project Wall-E\components\TRIL-Nexus\runs' --device cpu --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\controls-ABCDEF-v1.json'
```

Completion: all controls present; B assessment completed (or explicitly UNABLE/BLOCKED if HRL unavailable—no simulated HRL); comparison metrics recorded. Failure/blocker: HRL init failure recorded fail-closed, non-zero/missing output.

## 5. Learning self-evaluation demos (stdlib)

Single example (H2 insufficient/partial corroboration):

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\native_evaluation_interface.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\learning_demo_single_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\learning-demo-single-v1.jsonl' --control C --evaluation-store 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\learning-assessments-single-v1.json'
```

Two examples + transfer observation:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\native_evaluation_interface.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\learning_demo_transfer_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\learning-demo-transfer-v1.jsonl' --control C --evaluation-store 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\learning-assessments-transfer-v1.json'
```

Completion: acquired-knowledge evaluations present, schema validation ok, read-only integrity true, assessment store separate. Failure: non-zero/missing assessment/integrity false.

## 6. Cold-reload assessment retrieval (stdlib; fresh process)

Use an existing evaluation store from command 2/5 and a fresh state/provenance pair; run a short list/status request file (create a versioned JSONL with `{"action":"list_assessments"}` and `{"action":"status"}`), for example:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\native_evaluation_interface.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\dev_reload_requests.jsonl' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\cold-reload-C-v1.jsonl' --control C --load-state --state 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\state-C-v1.json' --provenance 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\decision_provenance-C-v1.json' --evaluation-store 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\evaluation_assessments-C-v1.json'
```

Completion: existing assessment ids returned unchanged; state/provenance/eval store hashes unchanged; original state/provenance preserved. Failure: missing store/exception/assessment lost.

## 7. Part K isolated intervention demo (stdlib)

Different current evidence on `case_04_historical_current` (removes later observation in isolated variant; E1 should remain justified while E2 changes):

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\intervention_173d.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\public_development_cases.json' --case-id case_04_historical_current --mode remove-later --remove-ids 'c4-later-old-direction' --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\intervention-current-evidence-v1.json'
```

Cold-reload self-evaluation (isolated temporary state/provenance/evaluation store): 

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B 'D:\TRIL-Storage\Staging\NEXUS-173-D\intervention_173d.py' --repo-root 'F:\Project Wall-E\components\TRIL-Nexus' --input 'D:\TRIL-Storage\Staging\NEXUS-173-D\fixtures\public_development_cases.json' --case-id case_01_justified --mode cold-reload --output 'D:\TRIL-Storage\Staging\NEXUS-173-D\runs\intervention-cold-reload-v1.json'
```

Completion: JSON reports historical assessment equal/current changed appropriately and isolation true; cold reload reports assessment store reloaded/equal. Failure: mutation/exception/missing fields.

## 8. Safe restart and integrity

- Every command creates new output/state/provenance/evaluation paths; rerun with `-v2`/new timestamp names, never overwrite old artifacts.
- If outputs exist, scripts fail exclusive-create; choose fresh names.
- Preserve `NEXUS-173-B`, `NEXUS-173-C`, `NEXUS-173-C-R1`, `NEXUS-173-C-R2`, their runs and frozen checkpoints; do not delete/rename prior artifacts.
- HRL control B requires existing torch venv/checkpoints; failure is fail-closed/blocker, not permission to substitute Python as HRL.
- New runtime validation remains `NOT_RUN` by author; `experimental_pass=NOT_CLAIMED`; `cognitive_capability_promotion=NONE`; independent runtime evidence requires owner execution and review.
