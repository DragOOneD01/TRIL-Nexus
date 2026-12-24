# NEXUS-079 native semantic memory addressing

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-079\run.py --device cuda
~~~

The baseline replay is in ../NEXUS-078/runs/1797698915681534700. The runner compares its score groups to the original 1797698244973044400 before using its committed journal. 079 adds two matched pairs obtained through the unchanged 078 acquisition API. It performs zero optimizer updates.

## Addressing and application

1. Roots in a 078 journal record connect an opaque expression to a verified action and scoped supporting observations. The journal's own IDs and evidence remain immutable. A 079 index is reconstructed in a fresh process from those committed records.
2. Academy encodes the whole submitted utterance. Frozen word, prefix and suffix embedding outputs provide 96 binary cue coordinates. The final contextual representation provides 32. The cue uses fixed slices and sign, with no optimized projection. For each native token position, the original 010 Index returns a nearest cue and margin. Both similarity and margin gates are applied through Index.choose. No input spelling is matched with a record string. No expression key, candidate span or target binding enters the autonomous API.
3. 021R1 evaluates capability readiness for associative recall, context authorization, semantic resolution and native application. The host declares contract dependencies and the observation protocol. It does not select action meanings by looking up evaluator outcomes. The original utterance and retrieved cue diagnostics remain in the trace.
4. An admitted cue links to all committed contextual variants of the same expression. With a trusted public session scope, authorize accepts only records with that scope. Without a trusted scope, differently grounded action hypotheses remain unresolved until the original 012R6 observation policy discriminates them. Identical unresolved predictions do not authorize a choice.
5. Native 007/008/009 predict and verify the action's public consequences in the current scene. In the E arm, the 076R2 splice feeds verified native intermediate symbols back into 005R6 while forming prospective consequences. Those consequences feed 012R6 before semantic resolution. The E control computes consequences without verifier reinjection, with the same evidence interface and budget. A contradiction is still represented by 012R6's surviving worlds. There is no direct R6 representation of that semantic contradiction. This is a mechanistic control, not a substitute for one.
6. If an injected retrieval record conflicts with the original associative evidence, the verification contract reruns 010 retrieval and rechecks scope. This demonstrates detection and replay for a corrupted proposal. The symbolic graph is always the publicly known action dynamics, never a graph linking a phrase to its hidden expected meaning.
7. Reload runs in a fresh process with committed memory or an empty journal. It receives fresh scenes and original utterances only, plus the same trusted session metadata for scoped C2–C4. The full learner has no supplied expression key. Only the explicit C1 baseline accepts that field.

## Boundaries

The original 010 nearest-neighbor method compares context-derived cues against a small enrolled memory. This is not a learned sentence grammar or an arbitrary program enumerator. The 96 lexical coordinates mean that recognizing a familiar opaque word in a changed structure cannot be equated to recognizing a paraphrase without that word. An enrolled expression with multiple token positions requires an address composition mechanism that this version does not claim.

015H contributes the trial/commit boundary via the unchanged 078 acquisition lifecycle. The 019R1 activation geometry remains a retained cognitive probe. It provides no validated reduction from Academy utterance activations to semantic scope or command order. No handwritten ordering or lexical fallback is added to make C6 appear solved.

Independent acceptance support is optional via a separately held JSONL file. The isolated evaluator accepts fields utterance, scope, scene, start and expected. Expected is a scene symbol or null, and remains evaluator-only until sealing. This protocol supports human-authored utterances. The built-in generated evaluation is not human independent acceptance.

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-079\run.py --device cuda --accept-file '<sealed JSONL path>'
~~~

