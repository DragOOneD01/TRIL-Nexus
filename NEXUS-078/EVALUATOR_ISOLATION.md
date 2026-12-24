# Evaluator isolation and leakage audit

The driver launches evaluator.py in its own process. The learner module does not import it. The evaluator maps neutral episode IDs to hidden selectors in its local memory. It does not write these mappings to disk during acquisition. Public fields are exactly id, scope, expression, utterance and cards. Acquisition rejects extra top-level fields. Cards contain the available typed action transitions and a starting symbol. These are public action models, the same in both counterfactual worlds. The unknown expression has no edge in the public graph.

The observation RPC accepts only episode, arm and selected card. It returns an observed endpoint and a provenance key. A repeat purchase or a fifth observation is refused. Public scene cards are selected by the original 012R6 query policy. The driver has no means to preview a card's outcome. It schedules matched arms, including the biased-prior condition. That condition uses a predeclared pattern independent of hidden meaning.

The evaluator accepts grade only after seal and rejects all acquisition requests after seal. The driver seals acquisition results to disk and completes the fresh worker's output before it sends seal. It then writes the exact symbolic reference and expected answers to grader_only.json. The reference does not enter any acquisition or recall call. The evaluator can compute the reference from the same observation cards bought by each arm.

The fresh worker receives only semantic_memory.jsonl, the observation-only empty journal and public test requests. Parent and child PIDs are compared. The parent checks that the journal's bytes do not change during application. The original acquisition cards, hidden state and transcript are never supplied to that worker.

Opaque random episode IDs and scopes do not encode labels. Matched utterance/public-card pairs carry different hidden meanings. Test requests for new raw forms omit the public expression cue and do not provide a lexical span. Deliberately ambiguous worlds and withheld discriminative cards provide a check against unsupported confidence.

This is reviewed process and protocol separation in a local research harness. The processes share the computer and interpreter installation. There is no claim of OS isolation against malicious code inspecting another process or the experiment's source. No true world labels are read through the normal learner code path. File and weight digests are recorded in the complete run.

