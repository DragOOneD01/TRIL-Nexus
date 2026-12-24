# NEXUS-090 — Cumulative Neural Semantic Recovery

The functional baseline is the NEXUS-088 BOUNDED_PASS run 1797871399427487700, including its validated transformations, the NEXUS-086R1 inventory journal and the NEXUS-087 dialogue. NEXUS-089R1 motivates the narrow residual design. No code or weights are taken from its learned graph encoder.

## What changes

NEXUS-088 still interprets and executes first. A resolved interpretation keeps its existing behavior. The residual head is a compact contextual role pointer with one attention block of width 96. It receives frozen Academy token states, proposed or preserved bindings, unmatched positions, retrieved lexical anchors and scoped entities. It predicts missing role occurrences within bounded typed shells. It does not emit a new translation or a numerical answer.

The shell procedure reuses acquired 088 fragments and 086R1 role bindings. A bounded lattice accounts for lexical fragments and argument occurrences. Within a contiguous argument block it can reconsider order, including alternative attribute ordering or placing a recipient after an item. Independently grounded lexical types and scope check those proposals. Omission of a lexical anchor remains explicit and permits conditional reasoning only. Repeated or competing role types, uncovered material and polarity are not silently reclassified. Newly discovered arbitrary grammar and new directed operations remain outside this pilot's residual coverage.

Eligible plans go through the 087/021R1 cognitive agenda, 008/009 binding verification and recovery, the original 015G VM and 012R6 checks. A successful native computation does not certify uncertain English. Verified repairs also carry the original R6 Soft Feedback receipt as advisory evidence. The 085 and 088 relational paths, including 019R1 native geometry, run through unchanged historical interfaces. The 087 conversation and its 010 journals remain in place. They can commit uniquely grounded and natively executed updates. Provisional states do not replace verified session knowledge.

## Supervision and controls

The training loader admits 085 educational witnesses, 086R1 accepted quantitative witness receipts and 088 educational cases with successful native verification. Withdrawn 086 examples are excluded. Educational signs from 085 can supervise route roles, while runtime recovery is restricted to the inventory-related role contracts and defers routes to the historical interface. NEXUS-087 is reused at runtime and in retention. Its sealed conversational validation answers do not enter training. The pilot also uses explicit role swaps, corrupted quantity and attribute hints and synthetic argument-occurrence perturbations derived from witnessed examples. These perturbations train pointer recovery and are not introduced into historical grammatical memory.

B uses the same untrained initialization as C. D keeps the original 088 capability while removing retrieval and lexical certification from the residual lane. Its trained head can still try a typed reading when the baseline already exposes an objective, and records the native probe separately. This control measures the combined contribution of acquired evidence to residual proposal and verification. It does not isolate a single learned feature.

Development is separate from the sealed examination. The default budget is 128 updates. The optional 256-update budget proceeds past step 128 only if measured development recoveries improved over step 96 without regression or unsupported conclusions. Checkpoint selection uses development only. Per-update logs contain the losses and gradient norms.

The focused examination contains 14 independent cases, plus the warehouse interaction reported separately as a known regression. The custodian measures preserved results, recoveries, wrong recoveries, unsupported answers and world-state changes. It also checks the historical 088, 087, 086R1, 085 and mathematics outcomes. The pilot does not establish conversational readiness by itself.

## Owner execution

The owner run creates sealed checkpoints and results under NEXUS-090. No model workload, evaluation or interactive session was launched in delivery.

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-090\run.py --mode train --device cuda --max-updates 128
~~~

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-090\run.py --mode evaluate --device cuda
~~~

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-090\run.py --mode interactive --device cuda
~~~

Evaluation and conversation use the latest completed training run by default. Use **--fit** to select a different run, **--verbose** for live conversational diagnostics, or **--session** to reopen a session with the same checkpoint.
