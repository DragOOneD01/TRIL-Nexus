# NEXUS-112 owner run guide

Evaluation-only audit of the frozen NEXUS-111R1-recovered checkpoint. No
training is performed and the checkpoint is not modified.

It measures:

- lexical generalization with fresh unseen owner/container/item/quantity words across all 16 templates, including the held-out combination;
- in-domain retention on study vocabulary;
- semantic contrast pairs, including the `which_container` container-type contract gap;
- unseen predicate/paraphrase probes;
- out-of-contract utterances and whether the model abstains (it has no abstention path);
- two-frame / multi-claim utterances (single-frame architecture capacity);
- context follow-up probes (no multi-turn/anaphora interface).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-112\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-111R1\runs\recovered-beam-v1 --out .\NEXUS-112\runs\audit-v1
```

If the output folder exists, use a fresh name such as `audit-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
