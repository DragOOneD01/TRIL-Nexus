# NEXUS-134 owner run guide

**Real HRL Frontier handoff with frozen NEXUS-132 contract-v3 language.**

## Important expectation

NEXUS-134 does **not** retrain the language model and will not change the
NEXUS-133 parser transfer rates by itself.  It tests the authority/access
boundary: when the language model is wrong, empty, ambiguous or out-of-contract,
does real HRL Frontier still receive the raw utterance, independent evidence
and the unresolved objective, and execute native evidence safely?

## What runs

1. **Frozen language checkpoint**
   `NEXUS-132/runs/contract-v3-v1/reverse-step-0512.pt`, read-only with
   sidecar integrity check.  Its parser frame is advisory only.
2. **NEXUS-134 handoff probes** with real `core.interpret` / `request_access`
   / `try_native` / `run_plan` paths:
   - contract-v3 ownership `ask_count` bridge probe;
   - unseen-lexeme, keeping, containment, multi-relation and out-of-contract
     advisory probes;
   - native empty-parser, parser-exception and high-confidence wrong-collector
     fault probes.
3. **NEXUS-090R1 permanent access regressions** — all 11 real native gates,
   not mocks.
4. **Existing native retention** — inventory, relational, conversation, math
   and transformation retention counts checked against the validated expected
   counts.
5. Frozen historical core and language checkpoint checked unchanged.

No training, no optimizer updates, no external LLM, no mock Frontier.
`promotion` remains `NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-134\run.py --device cuda --out .\NEXUS-134\runs\frontier-handoff-v1
```

If the output folder exists, use a fresh name such as `frontier-handoff-v2`.
Outputs include `summary.json`, `handoff.json`, `probes.json`,
`native-access.json`, `retention.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json` and `results.zip`.
