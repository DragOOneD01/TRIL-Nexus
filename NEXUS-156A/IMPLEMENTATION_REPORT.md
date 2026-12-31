# NEXUS-156A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/dependency install executed by
coding agent.

## Purpose

Owner approved preparing both directions after repeated transformer-only
failures: Arm A native-only symbolic synthesis; Arm B hybrid with explicit
cvc5/Stitch tools (René-style direction), each with honest attribution and
separated from raw-language grounding.

## Files

- `synthesis156a.py`:
  - `synthesize_native(evidence)`: transparent backtracking over public 152B
    evidence relations (quantities -> relation DAG -> goal target), parses to
    slot tokens, runs frozen 152B `grounding.justify` J1-J8 (which only
    certifies + executes natively); handles conflict/missing goal/missing
    quantity/missing relation with active `evidence_need`; selfcheck.
  - `external_status()`: detects optional cvc5 / stitch_core dependencies.
  - `cvc5_verify(evidence, program)`: explicit formal equivalence check of
    synthesized term vs relation-defined goal term; returns available/checked/
    equivalent honestly; errors recorded, not hidden.
  - `stitch_discover(programs)`: explicit Stitch compression/abstraction
    discovery on separate library corpus; records abstractions/rewrite_check;
    no eval leakage; failures recorded honestly.
- `run.py`:
  - fresh structured public evidence eval (seed 156101, 64 cases) + gap probes
    (seed 156102) + separate library corpus (seed 156100, 32 cases), all
    disjoint from prior nlsynth and each other;
  - Arm A native-only synthesis; Arm B same + cvc5 verification + Stitch
    discovery when available; contrast rejection via 152B; gap active
    abstention gates;
  - raw-language regression via frozen 152C extractor on observed SVAMP,
    exposed-50 and salted split (same salt `NEXUS-153CR3`), reported separately
    from spec-given synthesis; no training;
  - historical lineage 149fr1/150/151, core, checkpoint integrity, native
    access 11/11, native retention gates; extractor checkpoint SHA verified;
  - honest reporting: `protocol_gates_all_true` separate from
    `capability_result` (`PARTIAL`/`FAIL`), `promotion = NONE`; if cvc5/Stitch
    missing, arm B incomplete and provenance UNKNOWN, not fake success.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Arm A/B structured evaluate synthesis from public structured evidence graphs
(specification given), not raw-language grounding; raw-language regression is
frozen 152C extractor + J1-J8, explicitly separate. cvc5/Stitch are external
explicit tools (BSD-3/MIT), not hidden runtime solvers or native cognition.
SVAMP/exposed-50/salted split are observed regression, not unseen; official
GSM8K test remains sealed. No Colab/cloud/LLM.

## Owner command (both arms; installs optional deps first)

```powershell
.\.venv-neural\Scripts\python.exe -m pip install --only-binary=:all: cvc5==1.5.0 stitch-core==0.1.25; .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156A\run.py --device cuda --license-ack --out .\NEXUS-156A\runs\hybrid-pilot-v1
```

If dependencies are not desired, run only the script (arm B reported
incomplete):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156A\run.py --device cuda --license-ack --out .\NEXUS-156A\runs\hybrid-pilot-v1
```
