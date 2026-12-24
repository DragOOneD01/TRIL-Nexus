# NEXUS-083R2-D · Sealed relational evaluation package

Phase D releases a dataset and evaluator for the two-hop relation domain validated in phases A–B. It addresses the limitations measured in C. No Academy or cognitive model ran during development. Academy and historical checkpoints remain frozen. No translator or alignment module was added.

| Partition | Texts | Matched groups |
|---|---:|---:|
| Study | 512 | 64 |
| Development | 128 | 16 |
| Examination | 256 | 32 |

Each group has two different meanings, two phrasings and two clause orders. Within a fixed phrasing and order, the two meanings have identical token multisets. Phrasing changes source and destination mention order. Clause order is an independent factor. Where there are multiple edges, their presentation order changes while the graph stays fixed for that meaning.

The eight axes are source, destination, direction reversal, a broken two-hop bridge, reversal of one edge in a two-hop path, repeated bindings across three edges, changed query objective, and incomplete information. Repeated names keep distinct zero-based Academy token positions for each edge endpoint and query mention. The examination crosses known versus new names with known versus new constructions, 64 texts per cell. Graph signatures are disjoint across D partitions. No normalized D input matches a Phase C diagnostic input. These are synthetic inputs. An independent human exam is still unavailable.

## Custody and comparison

The development and examination input bundles are separate. They include only IDs, raw text, public manifests and the frozen input-feature extractor. Give the candidate the examination input bundle only after freezing the selected artifact. The evaluator's private directory holds graphs, expected behaviors, role occurrences, oracle spans and authoring material. The seal is a SHA-256 integrity record. For actual autonomous examination, run the candidate in a workspace that contains only the examination input bundle and its approved checkpoint dependencies. The evaluator stays with the custodian.

Run the oracle-role condition separately. The custodian can supply the corresponding position-only file for that condition. Keep it outside autonomous runs. Oracle results measure what alignment can do with the roles supplied. Autonomous results measure the ability to discover those roles from raw text and available native evidence.

The extractor exposes ordered word embeddings and ordered final contextual states at the same token positions. Play both arms through the same candidate interface and scoring conditions. Mean pooling is an optional control. Report the two meanings under the same form and order before discussing paraphrase agreement. The evaluator reports the number of pairs where both meanings were correct, together with paraphrase and clause-order consistency. Consistency by itself gives no correctness credit. Report candidate coverage, selected semantic graph, exact occurrences, native behavior and unsupported answers separately.

## Follow-up alignment investigation

Start with the paired ordered lexical and Academy contextual controls. For an oracle-role control, provide the recorded occurrence positions and ask whether a minimal alignment produces the expected native behavior after injection. For autonomous discovery, use local token representations and the Academy heads as observations. Preserve uncertain alternatives and provenance. The later Frontier exploration pilot may expose up to three candidates per unresolved correspondence. The autonomous candidate must receive only the utterance and independently grounded context.

- **007 Native Binding** accepts typed edges, a relation, a direction and a query address. Test whether it can validate candidate bindings built from local linguistic evidence. Its interface requires native candidate inputs. An English-token role classifier would require separate evidence and is outside this phase.
- **019R1** supplies relation-memory anchors, displacement comparisons and reconstruction for held-out pairs. Test whether local linguistic candidates match these correspondences and preserve the same-form contrasts and counterfactual behavior.
- **R7/006 Frontier** tests the cognitive consequences of the candidate relation and objective. Compare matched, incorrect-role and no-injection controls. Measure candidate coverage before selection, behavior after selection, uncertainty on incomplete maps, and any degradation of correct readings. Supplying the expected graph or objective to the autonomous arm would invalidate the result.

The Phase D evaluator is a separate process. It accepts a sealed predictions file and the identified frozen artifact. Use study and development data to choose the candidate and then freeze it before the custodian scores examination predictions. The evaluator checks the submitted artifact digest and records the prediction and reference digests. Execution isolation and the candidate freeze procedure are requirements for the later experiment, beyond the file seal implemented here.

The examination contains 128 reachable cases, 112 unreachable cases on complete maps, and 16 unresolved cases on incomplete maps. We verified all case and occurrence seals, graph disjointness and same-form token balance. A fabricated development-only submission exercised the evaluator, including one wrong occurrence with the right entity names and eight unsupported unreachable claims on incomplete maps. No examination predictions were produced.
