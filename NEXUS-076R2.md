# NEXUS-076R2 A/B — Frozen cognitive reconsideration

R2 evaluates whether a verified intermediate state can change the next native R6 decision. Parent artifacts are the integrated 075R3 runtime with frozen 005R6, 007, 008, 005R7/006, 021R1 and 015G, and the historical E1 adapter from run 1797693895415101000. R2 creates neither neural parameters nor optimizer updates. Its VM uses the hash-verified formal memory inherited by 015IR3 from 015IR2. This memory extends the seven compatible 015H definitions to 21 definitions. The first retention run with 015H alone surfaced 132 missing formerly correct answers, which is why R2 checks this dependency explicitly.

## Run on PowerShell

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076r2_validate.py --device cuda
~~~

For an independent JSONL exam, add --exam-file and its path. Every line supplies id, text, observations and expected. Each typed observation specifies field, value and source, with field drawn from owner, item, quantity and ownership. An expected binding is an array containing owner, item, quantity and 1, an array containing "non_ownership", or null for an unresolved case. The expected field stays in the grader. Observations are public contextual evidence with episode-specific scope and must originate independently of the grading key. Built-in episodes simulate typed account, catalogue, physical count and ownership records. They test a mechanism under controlled evidence. Their outcomes do not establish free-form English understanding.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076r2_validate.py --device cuda --exam-file '<full path to exam.jsonl>'
~~~

## Cognitive cycle

- The frozen Academy and E1 expose token-grounded role scores and a shortlist bounded to one alternate coordinate per proposal. Raw English remains in cognitive state even when there is no complete E1 proposal. No exhaustive candidate product is generated.
- 021R1 constructs the contract graph and uses native Frontier and 006 reachability to select ready actions. The host declares typed contracts and evidence boundaries. 010 exact lookup via 015IR3 retrieves episode observations and quarantines conflicting records.
- Each contextual relation is encoded as a functional graph from role to witness to candidate value. Semantic symbols are local to the episode, without E1 hash buckets. The host records explicit mismatch and coverage diagnostics. An uncertified value cannot be committed simply because the VM can execute it.
- Original R6 runs both hops. Native 007/008/009 verify and if necessary repair the intermediate hop. The feedback arm conditions the recurrent state on the verified survivor and reinjects its expected token embedding into the second query. The original R6 continuation selects the next symbol. The 008 verifier scores that edge and explicit public source coverage is required. The report stores the two R6 input state hashes, distribution mass, candidate logits, selected symbol, verification logit and rollback trace.
- 015G executes the natural-number inventory value when all roles are supported. Missing, contradictory or unreachable evidence yields uncertainty. The system tests whether the public observations allow construction of a missing interpretation, without assuming that partial context will always suffice.

## Controls and interpretation

The unperturbed pair shares the same utterance, evidence, E1 proposals and contract routes. Disabling feedback keeps the original R6 distribution. The controlled perturbation replaces the first recurrent state with a distractor before verification in both paired arms. It is an intermediate-state intervention, not an E1 training experiment. The no-memory arm withholds contextual retrieval, so its difference measures availability of retrieved evidence. It does not isolate a memory algorithm advantage under equal evidence.

The graded report separates initially available hypotheses, interpretations requiring construction, and insufficient/equivocal evidence. It measures changes in R6 choices, correct turns, recoveries, regressions of initially correct readings and unsafe decisions. Controlled perturbations are tabulated separately from spontaneous E1 errors. Conditioning on a single certified intermediate witness in this experiment produces a point distribution. There is no claim of learning the feedback transformation or transfer to a multi-witness posterior.

R2 uses a different task from final English acquisition. Typed records can collectively determine the semantic reading, so recovery demonstrates binding and adoption of contextual evidence. It does not demonstrate that the model found the same meaning in an isolated utterance. The original 069 solver is exercised only by the unchanged historical retention probe, outside the semantic inference loop.

The comparison to 015H concerns evidence and readiness. Mathematics acquisition discovered formal definitions, diagnosed missing prerequisites, checked execution, then committed useful definitions to persistent formal memory. R2-A/B retrieves existing contextual evidence and revises an ephemeral hypothesis. Acquiring durable linguistic knowledge through verified episodes requires a subsequent experiment.

Reports are saved to a fresh directory under runs/NEXUS-076R2-FROZEN-REVISION. P6 remains visible. Retention uses original native probes where accessible, with any failure or omitted coverage reported separately. R2-C requires owner approval.

## Measured result

CUDA run 1797696787827046500 completed in 111.0 seconds with about 305 MiB peak allocated VRAM. All six scoped gates passed and native and E1 weights retained their hashes. Status remains PARTIAL because these are generated episodes with certified evidence and a controlled intervention, without independent English acceptance.

- Unperturbed, each arm recovered 8/8 initially wrong or missing readings, preserved 5/5 initial correct readings and abstained on both insufficient episodes. Six episodes had the correct interpretation on the initial shortlist, seven required constructing it, and two provided insufficient evidence. The two arms selected the same R6 output symbols in all 52 comparable routes.
- With the first hop perturbed, the arm with verified reinjection resolved 13/13 and the control abstained in 13/13. The intervention changed the next selected symbol on all 46 comparable routes and preserved the five initially correct readings. These are controlled causal effects of replacing a perturbed recurrent state, separate from the spontaneous E1 errors.
- Historical replay reproduced 021R1 at 32/32, 640/640 historical world predictions, DR2 at 82/82, the 015D/E/F replay suites at 176/176, 160/160 and 112/112, and mathematics at 310/312 with zero losses and zero wrong answers. The 075R3 six-probe set kept 5/6 and the three native 012R6 windows kept two consensus outcomes and one abstention. Live acquisition was outside this replay.

