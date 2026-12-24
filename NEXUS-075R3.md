# TRIL-Nexus NEXUS-075R3

Unpromoted development candidate. Parent runtime 015IR3 run 1797421359369708400 and 021R1 run 1797440035396950500. R2 remains rejected. No training or new parameters. Frozen 071R4R13 Academy graph, 005R7 via 021R1, 019R1 via frozen R6, 008 local verifier, 012R6 premise verifier and 015G VM. The runtime manifest in each summary records consumed artifacts and the selected local input integrity checks. No full archive scan.

## Execution

PowerShell validation

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus075r3_validate.py --device cuda
~~~

PowerShell console

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus075r3_chat.py --device cuda
~~~

Both call Nexus075R3Core.handle_turn. Use /trace to inspect contract decisions, bindings and rejected computations, /memory for verified state history and /scope to change conversations. Session memory is in process. Validation writes a fresh runs/NEXUS-075R3-TRUNK/<run_id>/summary.json. A partial result exits with code 1.

## Evidence and limits

Run 1797693272612126400 on CUDA, 14.92 seconds inside validation and 196.3 MiB peak allocated. 60/63 development checks. Inputs and runtime weights checked in the summary. Earlier development runs remain in separate directories. Final acceptance awaits independent owner problems.

- 19/20 quantitative outputs with semantic inference, 17/20 with the same machinery and the neural representation removed. Both wins are explicit coreference. Removing only COREF_OF loses the Reservoir Delta binding. The unchanged R2 regex control emitted 49 with no executed steps versus 37 from three verified losses. The comparison array stores raw baseline states separately since the baseline lacks requested-property projection.
- Five natural revisions on the 20 quantitative inputs. The no-graph arm also solves those five. These are repairs of neural errors, not additional gains. Four injected recovery checks are separate. Twelve negative tests produced no verified answer or committed history.
- 5/6 historical probes, retained arithmetic, multi-objective state, isolation, memory, quarantine and cartography checks. Selected reachable contracts on the five-prompt comparison were 100% for HRL and 47.83% for random selection. This is relevance, not accuracy.
- Unresolved are the ungrounded consumption in “Orla eats 3 apples”, the conditional alarm objective and the third historical 012R6 window with no consensus after four observations. The latter is a safe abstention counted against coverage. No general retention or independent exam claim.

## Implementation boundary

nexus075r3_semantics.py uses an occurrence ledger and R2 literal witnesses alongside learned token types, directed edges, contextual affinity and typed 071R3 slots and transitions. Context vectors are captured for single-window documents. Long documents use the merged graph. Explicit source conflicts can override the proposal via a diagnostic edit. The historical literal extractor is still a substantial source of initial states and signs. This is bounded hybrid composition. It does not demonstrate general English understanding.

nexus075r3_core.py retains HRL contract selection and exposes a separate revision contract. Verified state and source turns are scoped. nexus075r3_verify.py checks raw numeric occurrences, identities, units, guards, temporal steps, VM replay and requested outputs. Free-form 073A steps cannot authorize answers. The historical 055 partition route requires separate VM replay. 008 scores event-to-slot relations only within its native symbol capacity. 019R1 rectangle similarity is diagnostic, not a truth certificate. 012R6 uses its actual witness-window contract through extra_state and historical public data, never numeric inventory values as graph distances.

Supported inventory scope is bounded to 32 sentences, 100 tokens per sentence and 64 periods. Multiple independent operations in one clause, general feedback laws, arbitrary observation conflicts and compound questions can remain unresolved. Surface constraints and the existing literal witness can still miss unsupported meanings. No new learned weights, external services or general-purpose language model.

