# Validation and acceptance v1

The experiment must evaluate the integrated cognitive system, not just a parser, training classifier or wrapper. No claims beyond measured evidence.

## 0. Preflight
- Verify actual parent checkpoint/summary identities, dependency versions, device, memory limit and source.
- Freeze or isolate all pre-existing artifacts including native memory.
- Reproduce known historical integrated competence on the exact selected parent. If this fails, stop and investigate in a new revision. Do not select a weaker parent just because it executes.
- Document hypotheses, test scope, independent controls and acceptance criteria before implementation. Define bounded budget, deterministic seeds, runtime limits, evidence of failure/uncertainty.
- Establish exact prior baseline numbers from real reports and reruns; never invent baseline numbers. For retained skills require no regressions on protected baseline task results; where baseline has nondeterminism, agree a statistically justified retention criterion in advance with owner.

## 1. Required capability tests
| Capability | Essential evidence |
|---|---|
| Retention | Same known-good integrated HLR/HRL, binding, Frontier/compositional, verification, recovery, epistemic, and math/Academy exercises as accepted parent. Also genuinely new tasks. |
| Native execution | Neural language proposal is distinct from native reasoning output. Prove native controller/HLR/memory invocation and inspect execution trace. Direct independently grounded inputs still work when parser errors, abstains or is disabled. |
| Forward language | Held-out paraphrases, permuted entities/roles, unfamiliar words/names, altered numerical values, new compositions; score exact meaning/program, not just string or nearest vector. |
| Reverse language | Generate from actual native answer/record alone; preserve meaning, values, relations, source qualifiers, uncertainty and unresolved items. String/copy similarity is insufficient. Verify against original native result using independent tests. |
| Composition | Multiple clauses, new operation sequences, variable-length plans, multi-hop relations and cross-domain reuse. No hidden oracle/planning teacher during inference. |
| Counterfactual | Same question & vocabulary with swapped premises, negations, changed facts and contexts; require BOTH answers correct in paired tests. Test irrelevant context and unsupported claims. |
| Recovery | Incomplete/wrong parser output, wrong initial hypothesis, contradictory sources or corrupted intermediate proposal: independent evidence, reconsideration, actual revised result or justified abstention. Report the recovery sequence and bounded budget. |
| Missing inputs | Identify what is known and missing, ask for values/details, don't fabricate a result. E.g. recognize mathematical procedure but request absent operands. |
| Autonomous evidence discovery | Unknown term/concept, actual source selection and retrieval from multiple diverse accessible providers, source attribution and independent evidence comparison; provenance/cache vs live must be explicit. Offline and provider failure controls. Source text is untrusted data, never executable instruction. |
| Persistence | New validated knowledge survives reload in new journal/checkpoint, is reusable and does not erase older knowledge. Confirm no cross-exam leakage or accidental source promotion. |
| Generalization | Disjoint train/dev/exam splits by problem family/context as appropriate, holdout combinations and unseen user prompts. Repeated prompt strings or fixed examples cannot alone justify mastery. |
| Resource constraints | GPU memory/CPU time and latency on target-class hardware, bounded updates, no external LLM. |

User-facing illustrations (not curriculum answers or fixed routing rules):
- "A is human, B is robot. Who is human and who is robot?" then reverse premises while keeping question identical; add novel arbitrary labels, more entities, ambiguity and unrelated facts.
- Ask about an operation without providing the value. Then give the missing value, verify that it is bound to the previous goal, and that actual computation comes from native execution.
- Ask about unfamiliar terms or facts, verify actual retrieval, test conflicting/weak sources, ask the same concept in another context and after restarting.
- Test direct native graph/math input after deliberately corrupting a language hypothesis.
Do not train on these explicit evaluation cases. Generate additional hidden cases and different structures. Real user prompts must not become a hidden runtime answer map.

## 2. Controls
- Compare integrated baseline vs new version under the same test protocol.
- Compare permitted ablations of auxiliary representations, cognitive memory/relevance/control and language interface, without altering original weights or claiming an ablation is a deployable model.
- Record separate counts for pure replay, synthetic/fixture diagnostic, live evidence acquisition, native integrated inference and mock tests.
- Fail if there is target leakage or answer-generating oracle in runtime. Explicit teacher/oracle is educational/test-only with separated inputs. Do not use prompt matching to select expected answers.
- No brute-force enumeration as a substitute for the learned reasoning path. If a native verified execution mechanism uses bounded search internally, disclose and trace it rather than mislabeling.
- Preserve uncertainty: unsupported inference, timeout, ambiguity, acquisition failure and parse failures must not be hidden. Distinguish correct abstentions from unattempted cases.

## 3. Report and gates
Record version/parent/run ID, content hashes, configuration, seed, resource budget, checkpoint selection criterion (dev only), before/after retention, exam cases and actual/expected results, forward/reverse/paired counterfactual and recovery scores, live evidence/source trace, abstention outcomes, protected integrity before/after, known limitations.

Owner's desired epistemic/linguistic target is at least 90% in meaningful independent exams, with no regression in protected retained competence. Treat it as a minimum experimental target, not a way to average away critical gates. Specify denominators and separate critical groups. No empty-group PASS. Failure, unavailable or untested gates must remain false or UNKNOWN, not vacuous true. Do not claim general competence from a narrow curriculum. Promotion requires owner approval and all essential gates for the declared scope, including real integrated retention. A successful scoped smoke is SMOKE_ONLY, not acceptance.

Save a uniquely named report regardless of result, including diagnostics. Preserve the selected checkpoint locally if produced. Do not repeat costly experiments until a documented cause or new research hypothesis warrants it.
