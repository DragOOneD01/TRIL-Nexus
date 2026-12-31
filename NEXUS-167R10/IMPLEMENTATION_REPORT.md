# NEXUS-167R10 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner-approved plan: diagnostic first, education afterwards, general exam at
the end. R10 runs a fresh integrated L/W/P/C/S diagnostic over the frozen
NEXUS-167R9 runtime, with no promotion threshold, to differentiate lexical
unknown vs known-word semantic gap vs semantic relation misinterpretation vs
composition failure vs reasoning/verification failure vs structural failure,
and to write the baseline for R11+.

## Files (all new, versioned; no earlier file edited)

- `diagnostic_runtime.py`: `DiagnosticRuntime` dispatches public diagnostic
  blocks to frozen R9 `SemanticRuntime`/R8 `StructureConceptRuntime`
  methods; selfcheck.
- `exams167r10.py`: fresh diagnostic suite builder (~100 items full;
  compact selfcheck), sealed gold, diagnostic evaluator + failure taxonomy
  and attribution; fresh structure refs `rp*`/`rb*` and fresh ungrounded/
  unknown word samples ensure disjointness from R9 public payloads; blocks:
  D1 lexical unknown 15, D2 semantic gap 15 (10 word + 5 structure),
  D3 semantic claims 20 (10 true/10 false), D4 composition 20 (12 plain + 8
  case variants), D5 reasoning 20 (5 reconstruct unique, 5 repair unique,
  5 ambiguous, 5 no-match), D6 structure control 10. No promotion threshold.
- `run.py`: license-gated corpus/split manifest; frozen L/W/P/C/S parent
  verification + R9 claimed parent hash verification + lexicon entry count;
  builds fresh suite; writes diagnostic-public/metadata; predicts and
  evaluates via sealed gold; fresh reload of frozen chain/lexicon determinism
  check; R9 public overlap check; retention re-execution of Stage L/W/P/C/S
  original public exams vs stored cold predictions (bit-identical) + SHA-256
  of all frozen artifacts before/after; historical lineage/core/checkpoints/
  access 11/11/retention gates; summary/REPORT/manifest/results.zip and
  `diagnostic-baseline.json` for R11; status DIAGNOSTIC_COMPLETE,
  capability_result DIAGNOSTIC_ONLY, provenance VERIFIED, promotion NONE.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Diagnostic design (no pass threshold)

| Block | Items | Expected | Failure attribution |
|---|---:|---|---|
| D1_lexical_unknown | 15 | abstain | unknown word overaccept/failure → Stage W lexical |
| D2_semantic_gap | 15 | abstain | known word ungrounded → Stage S lexicon coverage |
| D3_semantic_claims | 20 | verified True/False | semantic relation interpretation |
| D4_semantic_composition | 20 | exact semantic tree | composition wrong/abstention |
| D5_semantic_reasoning | 20 | unique ok / ambiguous abstain | reasoning/verification failure |
| D6_structure_control | 10 | exact R8 structure | structural foundation failure |

No pass/fail floor is applied to accuracy; only protocol/integrity/
retention/disjointness/determinism gates determine `DIAGNOSTIC_COMPLETE`.
A weak result is valid diagnostic data and becomes the R11 baseline.

## Limits

Current frozen runtime has 24 opaque typed semantic atoms over 180 learned
word concepts; R10 measures current-layer diagnostic behavior and failure
attribution, not general English or general reasoning. No tuning, no new
semantic entries, no training/neural encoder/external adapter/LLM/network/raw
question text; all earlier artifacts read-only; promotion NONE; human
semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R10\run.py --license-ack --out .\NEXUS-167R10\runs\diagnostic-v1
```
