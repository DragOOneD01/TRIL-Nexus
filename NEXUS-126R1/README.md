# NEXUS-126R1 owner run guide

**Causal HRL Utility Audit** — tests whether frozen HRL Frontier contributes
beyond deterministic counting of direct candidate→evidence edges, without
changing NEXUS-126's estimator, checkpoints, or selection.

## Controls

1. **Duplicate-safe direct-edge witness** (audit only): counts direct evidence
   edges per candidate; compares with HRL reachable counts and selected index.
2. **Identifier/symbol permutation**: reruns actual multi-candidate graphs with
   different symbol permutations; checks reachable counts and selection are
   invariant.
3. **Duplicate evidence**: duplicates all evidence items for each candidate in
   turn; records whether HRL selection flips, testing sensitivity to artificial
   redundancy.
4. **Contradictory evidence**: probes reachability graph with opposing evidence
   goals; records that HRL reachability has no contradiction semantics.
5. **Decisive-evidence removal**: removes one evidence item from the selected
   candidate; checks whether HRL reconsideration changes choice or yields tie.
6. **Multi-hop indirect evidence**: synthetic graph with paths of length 1, 2,
   and 3 to the goal; compares HRL distances with direct-edge witness.
7. **Historical NEXUS-125 transfer evaluation**: loads frozen NEXUS-125 selected
   `h` ASTs read-only and evaluates them on the fresh NEXUS-126 transfer tasks;
   no ranking is recomputed and no historical selection is changed.

The deterministic witness is audit-only and is never used as a production
fallback.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-126R1\run.py --device cuda --out .\NEXUS-126R1\runs\audit-v1
```

If the output folder exists, use a fresh name such as `audit-v2`. HRL
checkpoints default to `runs/`; `--hrl-seed` defaults to `126011`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json` and `results.zip`.
Promotion remains `NONE`.
