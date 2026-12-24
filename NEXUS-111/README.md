# NEXUS-111 owner run guide

NEXUS-111 implements the staged parse->reverse proposal after NEXUS-110:
parse is already 160/160 including 10/10 novel-combo parse, while novel
realization remained 0/10.

- **Stage A (parse):** parse-only training on the balanced study corpus with entity masking, factor-specific attention, and counterfactual/contrastive objectives.
- **Stage B (reverse):** starts from the selected parse checkpoint; trains reverse with parse replay so the active model does not forget parsing, while a frozen Stage-A parser is the verifier.
- **Decoding:** compares greedy, beam top-reverse, parser-verified beam selection, and beam-oracle existence. `beam_oracle` is diagnostic only, not a deployable policy.
- **Fresh eval:** development and exam use fresh disjoint vocabularies because the NEXUS-110 exam was already opened; the held-out combination is unchanged.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-111\run.py --mode all --device cuda --updates 512 --beam 16 --seed 111031 --out .\NEXUS-111\runs\staged-beam-v1
```

`--updates` applies to each stage. If the output folder exists, use a fresh name such as `staged-beam-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
