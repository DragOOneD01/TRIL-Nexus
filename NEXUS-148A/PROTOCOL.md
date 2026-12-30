# NEXUS-148A — External Evaluation Protocol (development-stage, honest)

## Non-negotiable principle

**We do not fine-tune TRIL to pass tests.** We train general competencies from
independent curriculum/materials and measure them with unmodified external
benchmarks. Results are published honestly as a development-stage snapshot,
including zero/low scores, abstentions, parse failures, missing capabilities and
negative findings. No benchmark-specific rules, answer lookup, hidden solver,
LLM or internet oracle in the evaluation path.

## GSM8K first

- Source: official `openai/grade-school-math` JSONL; verify and record upstream
  LICENSE (reported MIT) and file SHA-256; add third-party notice before
  redistribution.
- Splits:
  - diagnostic: deterministic hash-ordered subset of official `train` (default
    50 rows), fixed before running; excluded from any future training;
  - Academy material: independent curriculum; official `train` is NOT used
    automatically (if ever used, declare it as benchmark-aware separately);
  - final exam: official `test` (1319 rows), sealed until model freeze; not
    opened during diagnostic.
- Phase A baseline: no extra training/architecture changes; raw question text
  only; no hints/gold/tools/LLM/internet; fresh state per problem; existing
  TRIL routes only; numeric answer only when natively verified, otherwise
  recorded abstention with reason.
- Scoring: evaluator-only extraction of final `#### <number>` gold; exact
  numeric match; no LLM judge. Save per-case prompt hash, route, status,
  response, evaluator gold, exact match, latency, peak RAM/VRAM, reason.
- Metrics: exact solve rate, abstention rate, parse/unsupported breakdown,
  Wilson interval, resources; not just percentage correct.
- Integrity gates for Phase A: dataset hash/provenance, sealed test untouched,
  no leakage into runtime, deterministic replay; no performance promotion
  threshold fixed before seeing results.

## ARC-AGI / LARC later

- ARC-AGI numeric grids (no vision model required initially); no task-specific
  solver; first inventory mapping of existing HRL/Frontier capabilities and
  admission that no grid/DSL search is integrated yet.
- LARC = Language-complete ARC (Acquaviva et al., 2022; `samacqua/LARC`):
  natural-language instructions + ARC tasks; verify upstream licence/citation.
- `larscore.com` search points to LocalScore (localscore.ai), a local AI
  hardware-speed benchmark, not a reasoning benchmark; deleted-comment name
  remains unconfirmed and is not conflated with LARC/ARC.

## Phases

- **A — zero-shot baseline**: current TRIL, no training; establish authentic
  starting point and failure taxonomy.
- **B — Academy**: learn deficient general competencies from independent
  material, with dev validation and retention checks; no exam answers.
- **C — sealed exam**: frozen model, one pass, no teacher/LLM/network/adjustment
  during evaluation; report all outcomes.

## Advancement rule

A capability improvement is claimed only if the same frozen external protocol
shows it after independent learning, without benchmark-specific tuning and
without test leakage. `promotion` remains `NONE` until independent human/
semantic audit.
