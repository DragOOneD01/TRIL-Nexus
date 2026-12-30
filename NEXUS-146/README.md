# NEXUS-146 owner run guide

**Natural Language Evidence Acquisition — comparative arms A–D.**

## Arms

- **A — Reference**: structured observations identical to NEXUS-145B-R1
  (`vora` attribute, `shen` item, `frin` action, `flarg`/`beside` unknown).
- **B — Natural**: the same evidence written as natural-language paragraphs
  (e.g. `Aster has five red apples. Aster frin three red apples. Aster now has
  eight red apples.`).
- **C — Conversational**: the same evidence split across turns with pronouns
  (`Aster had five red apples.` / `He frin three red apples.` / `Now he has
  eight red apples.`).
- **D — Epistemic**: incomplete, ambiguous, contradictory or unsupported
  natural evidence; expected fail-closed (`category_unknown`, no commit).

Same downstream cognitive mechanism for A/B/C: NEXUS-145B category/hypothesis
loop, HRL planner and frozen HRL Frontier selection, frozen direct-frozen
model + native VM verification; no extra training.

Natural/conversational extraction uses a documented transparent bounded
language-to-evidence parser (`language146.py`), not an LLM and not an answer
lookup; extraction failures are reported separately. Arm D fails closed.

Taxonomy fields `capability_result`, `provenance_status`, `promotion` are
included; `promotion = NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus` (single line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146\run.py --device cuda --out .\NEXUS-146\runs\language-v1
```

If the folder exists, use a fresh name such as `language-v2`.

Outputs: `inventory.json`, `INVENTORY_STEP_A.md`, `probes.json`,
`arm-results.json`, `evidence-journal-A/B/C.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.
