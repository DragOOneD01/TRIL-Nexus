# NEXUS-126 owner run guide

**Structural Competency Utility** using frozen **HRL Frontier** reachability
over evidence graphs — no Python utility ranking, no path-length answer
encoding, no Python fallback.

## Principle

Python implements the VM/harness and enumerates observable structural evidence:

- **B:** behaviors newly accessible on public probes `0..4` within bounded
  expression space (`SPACE_MAX_SIZE = 4`) when `h` is added to the seed library;
- **C:** behaviors whose minimal expression size strictly decreases when `h`
  is added;
- **D:** tagged union of B and C evidence items.

Candidates are not sorted by Python. For each arm, Python builds evidence
edges from candidates to public evidence goals and asks frozen HRL Frontier
(`FrozenFrontierEngine`, R7/R006) to predict reachability for every
candidate/evidence pair. The candidate with the most HRL-predicted reachable
evidence items is selected. Ties or zero reachable evidence produce no
commitment; there is no Python tie-break or fallback.

## Cases and fresh transfer

Selection cases/seed are reused read-only from NEXUS-125:
`unique_fourteen_x`, `multi_ten_x`, `multi_eleven_x`, `multi_thirteen_x`,
`abstain_twenty_x`.

Independent transfer suite is **fresh for NEXUS-126**:
`ten_x_plus_one`, `twelve_x_plus_one`, `twelve_x_plus_two`. It is never passed
to structural enumeration or HRL selection.

Arms `B`, `C`, `D` are run independently from the same seed library; NEXUS-125
arm A is not rerun because it used the old Python-ranked graph and is kept as
frozen historical baseline.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-126\run.py --device cuda --out .\NEXUS-126\runs\structural-v1
```

If the output folder exists, use a fresh name such as `structural-v2`. HRL
checkpoints default to `runs/`; `--hrl-seed` defaults to `126001`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json`,
`cases/<case>/<arm>/library.json` and `results.zip`. Promotion remains `NONE`.
