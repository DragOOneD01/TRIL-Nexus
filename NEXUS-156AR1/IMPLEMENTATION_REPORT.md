# NEXUS-156AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/dependency install executed by
coding agent.

## Bug fixed

NEXUS-156A failed at import with `SyntaxError: unmatched ')'` at
`synthesis156a.py` line 356 (old line 355 selfcheck `sexpr_roundtrip`): the
string literal `'(+ q0 q1'` was missing its inner closing `)` and the line had
an extra closing `)` after the quote. R1 copies all 156A files into
`NEXUS-156AR1`, fixes the literal/call to
`program_to_sexpr(result['program']) == '(+ q0 q1)')`, updates version/folder
provenance assertions to `NEXUS-156AR1`, and requires a fresh output folder.
No logic/protocol changed; failed 156A folder preserved untouched.

## Purpose

Owner approved both hybrid directions after repeated transformer-only
failures: Arm A native-only symbolic synthesis; Arm B hybrid with explicit
cvc5/Stitch tools, each with honest attribution and separated from
raw-language grounding.

## Files

- `synthesis156a.py`: native evidence-graph synthesis (`synthesize_native`),
  `external_status`, optional `cvc5_verify`, `stitch_discover`,
  `program_to_sexpr`, selfcheck.
- `run.py`: fresh public structured evidence eval (seed 156101, 64 cases),
  gap probes (seed 156102), separate library corpus (seed 156100, 32 cases);
  Arm A/B evaluation; contrast rejection; gap active abstention; raw-language
  regression via frozen 152C extractor on observed SVAMP/exposed-50/salted
  split; historical lineage/core/checkpoint/access/retention gates; honest
  `protocol_gates_all_true` separate from `capability_result`, `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Arm A/B structured evaluate synthesis from public structured evidence graphs
(specification given), not raw-language grounding; raw-language regression uses
frozen 152C extractor and is reported separately. cvc5/Stitch are explicit
external tools (BSD-3/MIT), not hidden runtime solvers or native cognition.
SVAMP/exposed-50/salted split are observed regression, not unseen; official
GSM8K test remains sealed. No Colab/cloud/LLM.

## Owner command (both arms; installs optional deps first)

```powershell
.\.venv-neural\Scripts\python.exe -m pip install --only-binary=:all: cvc5==1.5.0 stitch-core==0.1.25; .\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156AR1\run.py --device cuda --license-ack --out .\NEXUS-156AR1\runs\hybrid-pilot-v1
```

If dependencies are not desired, run only the script (arm B reported
incomplete):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-156AR1\run.py --device cuda --license-ack --out .\NEXUS-156AR1\runs\hybrid-pilot-v1
```
