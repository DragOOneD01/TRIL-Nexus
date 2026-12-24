# NEXUS-083R2-E · Frozen native semantic alignment

Phase E reuses the accepted Phase D partitions in place. The fit reads only the 512 study cases and their references. It solves fixed-penalty affine fits on CPU and stores a study receipt and checkpoint. There are no optimizer steps and historical weights are frozen. The development and examination data play no part in fitting. Arms are preregistered. The exam assessment does not choose an arm, checkpoint or hyperparameter.

## E1 · Oracle-role feasibility

Oracle prediction receives position-only files. It obtains query direction from those explicit token positions and retains the same learned hop bound and map scope across its controls. The exact native reference is evaluated separately by the custodian using the labelled scope and objective after the predictions have been saved.

The native target is the 128-dimensional slot captured at the output of the original R7 edge encoder. The training targets come from the original 019R1 memory representation of the study edges followed by that encoder. The positional oracle conditions compare ordered lexical, contextual, context without addresses, address-only, global pooled, shuffled correspondence, random projection and injection disabled. Address channels are temporary case-local IDs allocated by token equality. They do not give a new word a globally known native meaning. The address-only arm tests how much the positions and those addresses already explain.

## E2 · Autonomous occurrence-aware alignment

The runtime reads raw text and keeps positional token vectors. A shared affine readout proposes source, destination and objective occurrences; a bounded pair scorer links them into up to three candidate graphs. It predicts the number of edges, hop bound and map coverage from study examples. A native 007 query examines each candidate's typed incidence. The original R7 endpoint head measures compatibility between the aligned slots and the candidate addresses. Both contribute small advisory scores without vetoing a hypothesis. The run preserves the candidates, selected occurrence indices and support. This tests access via native competencies. 007 has no direct knowledge of the English role names and its evidence alone cannot certify semantic correctness.

The R7/006 controller uses the learned slot vectors. Its public scaffold contains the proposed start, goal and slot count. Dummy edges all lead to a reserved address outside the candidate's address space. Replacing all slot activations leaves no candidate relation in the scaffold for the native runtime to recover independently. The 006 controller and transition dynamics remain in use. Incomplete scope retains native uncertainty. No exhaustive graph search, new translator, or Phase G exploration controller is used. A separate 081 checkpoint is measured for directed-edge coverage; its historical transport has no equivalent reachability contract for this examination.

## E3 · Transformation consistency and decision

The assessor calculates reconstruction cosine and projected versus native displacement for same-form contrasts, paraphrases and clause order. It reports exact bound occurrence coverage, pairs excluded because their temporary aliases changed, and zero-target movements separately. The repeated-entity cohort tests contrasts involving changes to multiple edge slots. Metrics include candidate coverage before selection, occurrence fidelity, correct semantic and native behavior, and unsupported answers. A matched pair earns causal contrast credit only when both native results are correct and change as expected.

The held-out oracle acceptance check requires a native reference of at least 95%, at least 85% oracle behavior, at least 85% same-form behavioral contrast accuracy, and a preregistered 10 percentage-point advantage over each of the random and shuffled controls. Address-only, ordered lexical and pooled results remain explicit in the report. An advantage over random and shuffled controls does not establish that contextual features add signal beyond the address-only arm. The autonomous track remains diagnostic in Phase E. Formal Phase F acceptance and nonlinear training are separate.

## Run order

Run the following single-line commands from TRIL-Nexus in order. The output directories must be new. After inspecting development results, preserve the frozen artifact before making the examination inputs available. In a separated operator environment, release raw examination inputs only to the autonomous worker and keep the position-only oracle release with the oracle worker. The supplied both mode launches them as separate processes. The autonomous implementation never calls the private reader. Process separation and file custody are used here; this is not an operating-system sandbox.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E\run.py --device cuda --mode fit --out .\NEXUS-083R2-E\runs\study-v1
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E\run.py --device cuda --mode predict --split dev --fit-dir .\NEXUS-083R2-E\runs\study-v1 --out .\NEXUS-083R2-E\runs\dev-pred-v1
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E\run.py --device cuda --mode assess --split dev --fit-dir .\NEXUS-083R2-E\runs\study-v1 --pred-dir .\NEXUS-083R2-E\runs\dev-pred-v1 --out .\NEXUS-083R2-E\runs\dev-score-v1
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E\run.py --device cuda --mode predict --split exam --fit-dir .\NEXUS-083R2-E\runs\study-v1 --out .\NEXUS-083R2-E\runs\exam-pred-v1
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-E\run.py --device cuda --mode assess --split exam --fit-dir .\NEXUS-083R2-E\runs\study-v1 --pred-dir .\NEXUS-083R2-E\runs\exam-pred-v1 --out .\NEXUS-083R2-E\runs\exam-score-v1
~~~

Each process saves a receipt, integrity record, summary and report archive. Prediction receipts contain hashes of the outputs, traces and slot tensors. The assessor verifies the checkpoint and prediction receipts before reading the references and writes the E3 report separately. The development and examination receipts remain distinct.
