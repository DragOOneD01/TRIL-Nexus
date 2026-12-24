# NEXUS-114 owner run guide

NEXUS-114 is an evaluation-only layered epistemic audit after NEXUS-113R1.
It does not train a binary abstain head and does not modify checkpoints.

It separates:

1. **Translator unresolved** — out-of-contract input where forced parses fail surface support;
2. **Evidence insufficient** — translator understands, then the frozen native TRIL core reports missing world knowledge from its actual `try_native` / `explore` path;
3. **Multiple competing hypotheses** — active and frozen Stage-A parsers disagree (e.g. held-out `there_in` negative vs `there_with`);
4. **Knowledge/parse available but realizer failed** — active parser parses the novel target exact, while greedy/beam realization produces no faithful candidate;
5. **Verifier exploit detection** — the NEXUS-113R1 verifier arm's malformed candidates (`which locker does not the 24 shells`) are flagged by frame mismatch and reverse-score gap instead of being counted as realization success.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-114\run.py --device cuda --beam 16 --split-fit-dir .\NEXUS-113R1\runs\split-v1 --adversarial-fit-dir .\NEXUS-113R1\runs\verifier-v1 --out .\NEXUS-114\runs\epistemic-v1
```

If the output folder exists, use a fresh name such as `epistemic-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
