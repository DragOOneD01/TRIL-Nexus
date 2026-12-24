# NEXUS-106 owner run guide

NEXUS-106 adapts VHRL's utterance-level policy-gradient idea to TRIL's
grounded setting without growing the transformer:

- **worker**: 128x2 plan-context reverse realizer initialized from NEXUS-105
  stage A (plan-memory);
- **rollout**: stochastic utterance decoding at temperature 0.8;
- **verifiable reward**: parser round-trip frame coverage + exact frame
  verification of the sampled utterance;
- **policy gradient**: REINFORCE-style utterance-level loss with batch baseline;
- **anchors**: supervised reverse NLL on study + legacy replay loss;
- **manager/authority**: HRL/Frontier verification objective and frozen parser
  critic remain the authority; no reward LLM.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-106\run.py --mode all --device cuda --updates 2048 --seed 106031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --prior-fit .\NEXUS-105\runs\plan-memory-v1 --out .\NEXUS-106\runs\policy-v1
```

If the folder exists, use a fresh name such as `policy-v2`.

## Inspect

- `NEXUS-106\runs\policy-v1\baseline.json`
- `NEXUS-106\runs\policy-v1\diagnostics.jsonl` (`reward_mean`, `reward_exact`, `policy`, `supervised`)
- `NEXUS-106\runs\policy-v1\training.json`
- `NEXUS-106\runs\policy-v1\summary.json`
- `NEXUS-106\runs\policy-v1\cold-exam\summary.json`

Compare `reverse`, `realized`, `meaning`, `grounded`, and false positives with
NEXUS-105 stage A and NEXUS-100R1. Promotion remains `NONE`.
