# NEXUS-094R2 formal self-probe

Diagnostic-only release: **no training, no optimizer step, no weight update**.
It asks the existing system in its own formal language by sending frame
sequences directly through the oracle entry of `Contact094`, bypassing the
English translator on the request side.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094R2\run.py --mode self-probe --device cuda --fit-dir .\NEXUS-094R1\runs\owner-run-v1 --out .\NEXUS-094R2\runs\self-probe-v1
```

If `self-probe-v1` already exists, use a fresh name such as `self-probe-v2`.
You can also pass `--fit-dir .\NEXUS-094\runs\owner-run-v2` to probe the
NEXUS-094 fit, or omit `--fit-dir` to probe the frozen NEXUS-093 parent.

## What it does

For each formal probe it records:

- the oracle frame sequence sent directly to the runtime;
- what `Contact094` grounded and returned (`response_frames`);
- whether the frozen native inventory path executed;
- whether the selected translator realized the response and whether the
  greedy roundtrip returned the same frames;
- evidence counts, commit mode, world isolation and support NLL.

Probe groups:

1. `self_inventory`: formal `@ask @self @identity`, `@ask @self @skills`,
   `@ask @self @limits`, `@ask @self @turn`, `@contact` open/ack/close, and a
   user `@claim` rejection.
2. `fact_lifecycle`: formal `@assert`, `@ask @user`, `@ask @self @turn`,
   conflicting `@assert`, `@correct`, and follow-up reads in one scoped session.
3. `mutation_all`, `mutation_one`, `mutation_empty`, `mutation_dynamic`:
   formal `@ask @self @skills` under different visible record sets, including a
   diagnostic-only unseen literal `probe-telemetry`.
4. `native_inventory`: direct native `@current @user cups` operation with a
   known world.

## Outputs

- `NEXUS-094R2\runs\self-probe-v1\summary.json`
- `NEXUS-094R2\runs\self-probe-v1\probes.json`
- `NEXUS-094R2\runs\self-probe-v1\REPORT.md`
- `NEXUS-094R2\runs\self-probe-v1\diagnostics.jsonl`
- `NEXUS-094R2\runs\self-probe-v1\manifest.json`
- `NEXUS-094R2\runs\self-probe-v1\competencies.json`

## Interpretation

- `core_grounding_intact=true` means the frozen cognitive/grounding layer
  answered every formal probe as expected when the translator was bypassed.
- A grounding pass with failed realization points at the neural reverse
  translator, not at HRL/Frontier grounding.
- A grounding failure points at the formal grounding/runtime interface.
- This probe cannot explain why a training loss failed; it separates the
  cognitive core from the language interface. It is not a promotion or PASS.

See `SELF_PROBE.md` for the full protocol and limits.
