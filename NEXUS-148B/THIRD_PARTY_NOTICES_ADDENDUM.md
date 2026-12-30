# Third-Party Notices Addendum — NEXUS-148B

## GSM8K (Grade School Math 8K)

- Source referenced: `openai/grade-school-math`, file
  `grade_school_math/data/train.jsonl` (official repository).
- Reported upstream license: MIT (verify the pinned upstream `LICENSE` and
  `README`/citation before redistributing dataset bytes; preserve attribution).
- Citation: Cobbe et al., "Training Verifiers to Solve Math Word Problems"
  (GSM8K), 2021, arXiv:2110.14168.
- Use here: read-only benchmark diagnostic; only the official train split is
  used for a fixed diagnostic subset; the official test split is not accessed
  or redistributed by the script. Owner-run downloads/caches stay under the run
  output folder and should be handled per upstream license.
