# NEXUS-124 owner run guide

**Evidence-Grounded Intermediate Competency Discovery** — isolated symbolic
experiment testing whether TRIL can identify a missing intermediate procedure
from available evidence, acquire and verify it, return to the failed target,
and demonstrate causal contribution plus transfer.

## Design summary

1. **Seed library:** solve `shift2`, `double`, `triple` with the whole-root
   native library; these are the initial competencies.
2. **Gap attempt:** run each target with the seed library.
3. **Intermediate hypothesis pool:** if the target fails, enumerate bounded
   new unary procedures up to `AUX_MAX_SIZE = 3` over current library + base
   grammar; evaluate each on public probe inputs `0..4` with the native VM;
   discard constants, identity and behaviors already in the library.
4. **Evidence-grounded decision:**
   - one new behavioral class enables target visible synthesis within size 5:
     commit `learned_<case>_aux(a)`, retry target, run without-`h` ablation and
     optional independent transfer;
   - multiple distinct behavioral classes enable target: `AMBIGUOUS_HYPOTHESES`,
     no commitment, uncertainty preserved;
   - zero enabling classes: `ABSTAIN_NO_HYPOTHESIS`, no fabricated competence.
5. **Causal checks:** utility requires the target to fail without `h`, succeed
   with `h`, and the final target AST to call `h`. Transfer checks an
   independent target with vs without `h`.

## Cases

- `identifiable_fourteen_x` (`fourteen_x`, transfer target `twelve_x_transfer`);
- `ambiguous_ten_x` (`ten_x` — multiple intermediate procedures should enable
  it);
- `unsolvable_square` (`square` — non-affine; no grounded affine hypothesis);
- `unreachable_twenty_x` (`twenty_x` — outside the bounded auxiliary pool).

Holdout examples `5..8` are scoring-only. No HRL integration; `promotion` stays
`NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-124\run.py --out .\NEXUS-124\runs\discovery-v1
```

If the output folder exists, use a fresh name such as `discovery-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `seed/library.json`,
`cases/<case>/library.json` and `results.zip`. Promotion remains `NONE`.
