# NEXUS-092 — Compositional Linguistic Acquisition

The shared initialization is **NEXUS-091R4 B, step 256**. The previous cold exam measured 32/32 declarations, 19/32 transitions in B, 62/62 objectives, and 0/32 exact compositions. Historical retention gates passed in that run. The new run verifies the pinned checkpoint, historical source manifest, and the 2,014 certified lessons from 091R3.

1. Audit the original typed representation, serialization, copy vocabulary, and Frontier round trip. Compare next-operation prediction with the correct prefix against free decoding. If any required representation witness cannot be verified, record the missing witness and stop before optimization.
2. Seal the 72 development and 144 synthetic cold-exam utterances. Train A on the original mixed corpus, B on progressive composition with replay, and C on B's exact sample schedule with a pointer loss on clause-local occurrences. The old decoder, vocabulary and historical cognitive checkpoints are retained. The common base loss is the historical mixed bidirectional loss, with explicit antecedent wording as the reverse target of a contextual question. B versus A includes both scheduling and exposure to recomposed material. C versus B isolates the additional binding objective in this paired run.
3. Use repeated development readings to advance the shared B/C curriculum. Save at 128, 256, 512, 1024 and 2048 updates. A 4096-update continuation needs explicit invocation and continuing development gains. Track matched examples and actual target tokens separately. Checkpoints include the AdamW state and random state.
4. Reload the development-selected checkpoint of each arm in a fresh Python process. Score the translator alone, translator with typed Frontier execution, the historical interface, and the guarded integrated route. Native execution of a hypothesis is diagnostic until independently verified. Known warehouse and apple probes, the historical 091R4 exam, and new thematic box and bird controls stay outside the unseen exam. The original box and bird transcripts were unavailable. Independent human generalization remains unmeasured.
5. In interactive mode, native gives provisional Frontier diagnostics and preserves the verified world. Integrated mode uses historical adjudication, permits reconsideration of learned hypotheses and persists verified dialogue state in the session directory. The journal and verified user statements can provide evidence for follow-ups. Greetings and other unsupported intent are measured separately from inventory operations.

The results.zip archive contains NEXUS-092 source, the generated research report, staged measurements, sealed data and checkpoint files. Historical dependencies remain referenced by the manifests. The held exam checks generalization to chosen synthetic forms and compositions. Shared operation families are recorded in the split manifest.

## PowerShell

Run from the TRIL-Nexus repository root. Choose a fresh output directory for each run. These modes perform research work only when invoked locally by the owner.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode all --device cuda --updates 2048 --out .\NEXUS-092\runs\pilot-v1
~~~

Audit and seal the data before deciding when to train.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode prepare --device cuda --out .\NEXUS-092\runs\phase-a-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode all --device cuda --updates 2048 --prepared .\NEXUS-092\runs\phase-a-v1\prepared --out .\NEXUS-092\runs\pilot-v1
~~~

Interactive contact after the experiment.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode interactive --route native --device cuda --fit-dir .\NEXUS-092\runs\pilot-v1 --out .\NEXUS-092\runs\contact-native-v1
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode interactive --route integrated --device cuda --fit-dir .\NEXUS-092\runs\pilot-v1 --out .\NEXUS-092\runs\contact-integrated-v1
~~~

Optional continuation using the original optimizer and data. Development results still determine whether step 2048 may be exceeded.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-092\run.py --mode all --device cuda --updates 4096 --resume .\NEXUS-092\runs\pilot-v1 --prepared .\NEXUS-092\runs\pilot-v1\prepared --out .\NEXUS-092\runs\continuation-v1
~~~
