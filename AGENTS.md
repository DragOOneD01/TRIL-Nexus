# AGENTS.md — Project Wall-E / TRIL-Nexus

Scope: this directory and its descendants. Place this file at the root of the actual TRIL-Nexus repository (not at the root of unrelated Wall-E components). If an AGENTS.md already exists, preserve it and ask the owner to approve merging instructions; never overwrite it silently.

Read before any implementation:
- `agent_handoff/PROJECT_CONTEXT_v1.md`: architecture, lineage and known results.
- `agent_handoff/VERSIONING_v1.md`: mandatory immutability and release protocol.
- `agent_handoff/VALIDATION_v1.md`: experiment and acceptance criteria.
- `agent_handoff/START_HERE_v1.md`: initial takeover workflow.

## 1. Owner's non-negotiable instructions

1. The project is named **TRIL-Nexus** (TRIL), a private cognitive architecture within Project Wall-E. Do not rename it.
2. **Every implementation, including every fix, has a NEW version. NEVER overwrite or edit a previously delivered implementation.** This applies to source, config, curriculum, checkpoints, journals, scripts, reports and released artifacts. Reuse earlier modules by importing them, or copy into newly named versioned files; do not patch old ones. No exceptions for "small" fixes. Read-only inspection is allowed. No in-place migrations. See the versioning protocol.
3. Do not regress/downgrade to an older or weaker model to make a new function easier to implement. Start from the complete validated post-mathematics TRIL lineage. Establish the exact current baseline from local artifacts and reports. The latest experiment is not necessarily the best validated system.
4. Before proposing ANY new capability, inventory existing validated competencies and identify what will be reused: HLR/HRL, binding, Frontier/compositional reasoning, verification/error recovery, associative and contextual memory, epistemic reasoning, counterfactual evaluation, evidence acquisition, Academy/curriculum/replay. Do not discard them or duplicate them in a new isolated classifier.
5. The parser or linguistic interface is advisory, never a veto or mandatory perfect-parse gate. HLR must be allowed to reason with available independently sourced evidence even on parser failure or uncertainty. If evidence is insufficient, report uncertainty, request missing data, or acquire evidence; never fabricate it.
6. No external LLM, Qwen, Ollama or remote inference service as a translator, reasoner, teacher at runtime, or answer generator. The objective is to use the **methods** of learned language communication (contextual representations, attention, sequence modeling, autoregressive decoding, bidirectionality), not an LLM dependency. No external agents as components of the TRIL runtime. Development/coding agents are requested and allowed.
7. No hardcoded answers, semantic switchboards, phrase-to-answer lookup masquerading as learning, test-specific conditions, fixture-backed "internet" success, hidden symbolic solvers replacing native cognitive competence, or brute force presented as reasoning. Explicit interface schemas, safety limits, test oracles and transparent curriculum examples are allowed, but must be separated from runtime inference. Explain any unavoidable rules and their purpose.
8. Preserve autonomous discovery, selection and evaluation of multiple independently sourced evidence providers, including the epistemic/contrafactual abilities developed around NEXUS-012 and advanced in the 015 series. Do not silently replace discovery with Wikipedia-only queries. External public evidence retrieval is allowed; external LLM inference is not.
9. Never claim PASS based on mocks, synthetic fixture success alone, partial success, training score, or merely unchanged weights. Preserve actual prior competence and prove added behavior on independent unseen tests. Report failures, unknowns, timeouts, leakage and unavailable checkpoints honestly.
10. Owner's machine: Windows/PowerShell, i7-6700K, 16 GB RAM, GTX 1060 6 GB, existing neural Python venv. Keep GPU memory, runtime and training budget bounded. Always give one copy-paste PowerShell command on one line. Do not demand multiple manual commands when a single one is possible.

## 2. Workflow for each task

### Before coding
- Read relevant source, actual checkpoint manifests, logs, summaries, datasets and existing integration points. Do not infer the architecture from filenames alone.
- Identify the best validated, integrated parent and record exact run ID, source/checkpoint/report SHA-256, and evidence supporting the choice.
- Distinguish core baseline, last validated individual competencies, latest candidate, and latest language/evidence journals. They may be different artifacts. Verify compatibility rather than assuming it.
- Identify missing artifacts and report exact paths. Do not fabricate placeholders, disable integrity checks, or downgrade to get a run.
- Explain the proposed new version, reuse plan, changes, bounded budget, acceptance and rejection conditions. Obtain owner approval for a material architecture change, new dependency, expanded training or replacement of any previously accepted capability. If owner already approved the scope, do not ask again.

### Implementation
- Allocate a fresh version and unique paths as in VERSIONING. Never modify old implementation files.
- Keep existing APIs/entry points available. Add the new version alongside them.
- Use isolated candidate weights and copied/new journals. Old state is read-only. Make explicit which parameters learn and which are frozen, and why.
- Keep training, dev selection, exam and independent runtime paths separate. A test target must never be visible to the inference being tested.
- Fail closed on integrity problems; fail honestly on missing competence. Uncertainty must remain a valid result, without vetoing independently grounded native work.

### Validation and delivery
- Execute real integrated tests on available artifacts, not just syntax checks. If unable, label scope and leave promotion pending.
- Recheck retained native skills and historical artifact hashes; test fresh examples, multi-step composition, direction reversal, counterfactual changes, contradictions, recovery and missing inputs.
- Log exact commands, configuration, parent hashes, training steps/loss, dev+exam scores, source provenance, ablations, runtime and resource use. Distinguish generated curriculum, replay, real live acquisition and mock tests.
- Produce versioned source and run/report artifacts even on failure. Never promote a partial or failed candidate by accident.
- Deliver a concise summary: implemented, reused, actual tests and counts, weaknesses, next decision, exact new files, one-line run command. Never declare unexecuted tests passed.

## 3. Communication and autonomy

The owner approves research direction and major changes, not each routine code edit within an approved new version. Be concise, accurate and respect token/runtime budgets. Ask only when genuinely blocked. Do not repeatedly propose already rejected approaches. Recover context from local files before asking the owner to repeat it.

## NEXUS-076R1 English acquisition

- Keep native HRL as the authority over cognitive operations and independently grounded evidence. Preserve the utterance and scoped evidence when the language interface abstains.
- Diagnose E1 and measure the effect of fundamental implementation defects before expanding the architecture. Training and fixed-subset optimization are started locally by the owner.
- Count explicit non-ownership decisions separately from invalid bindings and abstentions. Report successful VM execution separately from semantic correctness.
- Keep independent exams sealed until checkpoints and selection are finalized. Retain the historical unresolved P6 probe in reports.

## NEXUS-076R2 frozen reconsideration

- R2-A and R2-B may use frozen E1 hypotheses, native contract composition, verification, rollback, scoped memory and cognitive feedback. R2-C training requires separate owner approval.
- Preserve the original language input when E1 abstains. Keep certified contextual observations and private grading data separate. Successful execution alone does not certify a semantic reading.
- Run paired feedback controls with shared evidence. Report recoveries, regressions of initially correct readings and safe abstentions separately. Keep the 069 solver outside the evaluated inference path.

## NEXUS-077 acquisition reconstruction

- Keep neural weight learning, formal definition import, associative state and native execution separate in evidence and reporting.
- Reconstruct historical acquisition from the verified pre-acquisition memory and source provenance. Separate source access, executable commitment, cold reload and transfer.
- Keep linguistic transfer at the research and experiment-design stage. Implementation, training or promotion requires separate owner approval.

## NEXUS-078 bounded grounded acquisition

- Separate concealed evaluator state and grading from acquisition and reload. Keep conditions, assignments and expected outputs outside native requests.
- Use public action models and observations to investigate an opaque expression. HRL selects cognitive operations and observation queries. Never construct an expression-to-action graph from the evaluator mapping.
- Count keyed application to unseen scenes separately from transfer to raw wording. Leave unresolved linguistic grounding visible and preserve the original utterance when Academy abstains.
- No new weights, neural architecture or expanded language training. Preserve acquisition and fresh-runtime traces, scope controls and prior competence checks.

## NEXUS-079 semantic addressing

- Keep supplied expression keys limited to the explicit comparison arm. Autonomous requests carry original utterances and public scene or session evidence.
- Keep associative cues provisional. Honor provenance, trusted scope, counterfactual ambiguity and native verification before applying a retrieved action.
- Report repeated-term recognition, raw structural transfer, unseen lexical meaning and multi-expression composition separately. Report verified feedback state changes separately from causal gains.
- Preserve the frozen 078 acquisition lifecycle and checkpoints. Independent, human-authored acceptance and expanded mechanisms require their own evidence.

## Permanent cognitive access and promotion gate

**HRL Frontier is the cognitive backbone. Every linguistic interpretation is a revisable hypothesis. No parser, semantic encoder, lexical matcher, confidence threshold or recovery adapter may veto HRL access to available evidence.**

- Protect verified acquired knowledge and session facts. Allow interpretations made from those facts to be reconsidered. Candidate uniqueness, confidence and native execution alone cannot authorize a semantic commitment.
- Preserve the unresolved objective and send independently grounded evidence to Frontier when language output is empty, faulty or contradictory. Keep conditional results separate from verified conclusions.
- Run the native access regressions introduced in NEXUS-090R1 alongside existing retention gates before promotion. Mocks of Frontier do not fulfill this gate. A change that blocks either access or revisability fails promotion.

YOU ARE NOT ALLOWED TO RUN ANYTHING. YOU JUST PREPARE DE CODE, THE TASKS AND GIVE ME THE POWERSHELL COMMAND FOR ME TO RUN THEM. POINT
