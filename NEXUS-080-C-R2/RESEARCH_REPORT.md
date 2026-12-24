# NEXUS-080-C-R2 pre-execution report

**Status: NOT RUN.** The owner runs the baseline, training and evaluation. No optimizer step, model execution or competence evaluation was performed while preparing this version. No learned improvement is reported.

## Owner commands

Paired historical diagnostic:

~~~powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R2un.py --device cuda --mode baseline
~~~

Actual neural pilot, up to 512 total optimizer updates, with the original historical retention drivers after the learning/examination sessions:

~~~powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R2un.py --device cuda --mode pilot --updates 512 --retention
~~~

Fresh independent review. Supply an actual checkpoint and new JSONL path when prompted:

~~~powershell
..venv-neuralScriptspython.exe -B .NEXUS-080-C-R2un.py --device cuda --mode independent --candidate (Read-Host 'Calea checkpointului candidat .pt') --accept-file (Read-Host 'Calea examenului independent JSONL')
~~~

JSONL lines use `question` and `expected_integer`, where the answer may be null for intentionally insufficient evidence. The 24 historical questions and known synthetic exam duplicates are refused. No independent human-authored file was provided for this implementation.

## Required interpretation after running

- Start with the typed floor. A blocked or wrong typed case cannot be blamed solely on English. Inspect the native binding, formal execution and replay.
- Compare step-zero, memory-only, supervised, consequence-trained and integrated on the same sealed generated cases. Measure paired wins/regressions. A raw answer coincidence, memorized phrase or typed-only success does not establish learned language competence.
- A consequence-trained result requires actual informative contrasts and nonzero recurrent gradients. The code records FAIL if the pilot misses its binding, execution or neural-improvement gates. Acquisition from memory alone is insufficient.
- For fresh review, rerun with the separately supplied owner exam using the selected checkpoint. The selected checkpoint is chosen on fixed development, not the held-out results.
- If the generated and owner-authored results diverge, preserve both. Recovery diagnostics receive distinguishing study witnesses and must stay separate from raw results. No relearning from the examination is included.

Runs are preserved in new `NEXUS-080-C-R2/runs/<id>` folders with curves, checkpoint snapshots, raw hypotheses, native traces, feedback contrasts, integrity and the report archive.

