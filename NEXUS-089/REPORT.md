# NEXUS-089 — Native Neural Semantic Grounding

The pilot uses the frozen Academy R13 token states and the historical HRL lineage restored by the 078 engine. It also checks the learned journals from NEXUS-086R1 and NEXUS-088. No historical checkpoint receives optimizer updates. The authorized workload trains one compact semantic head in matched, separate experimental arms.

## Encoder and learning objectives

Each token retains an occurrence index and a contextual vector. Three trainable FP32 attention blocks use latent width 128 and four attention heads. A shared, directed pair representation scores typed edges between occurrences. Its joint graph includes entities, items, attributes, quantities, ownership, containment, directed relations and transfer roles. The ordered lexical comparator uses the Academy lexical embedding and token position without the trainable context blocks. Parameter counts are recorded by the pilot. With the frozen Academy widths, the main heads are approximately 0.7 million parameters each.

- **A** is the frozen untrained initialization. **B** learns balanced node and directed edge supervision.
- **C** adds occurrence-aligned structural equivalence. Positive pairs align local states and edge distributions. Matched counterfactuals add a margin on edges whose typed meaning changes.
- **D** adds a differentiable Huber objective against detached 128-dimensional native R7 slots computed by historical 019R1/R6. It applies to annotated directed edges. There is no gradient through native execution. The examination also injects the learned vectors through the existing 083R2 native bridge in a separate diagnostic.
- **L** trains the simple ordered lexical control with binding supervision and the same updates and educational batches.

B, C and D share initial parameters, batches and optimizer settings. Per-update records include raw and weighted gradient norms for each active loss, total gradient norm and the number of applicable native targets. The native objective has zero contribution in batches without directed targets.

## Curriculum and selection

The deterministic generator publishes 512 study, 128 development and 128 examination inputs. Quartets cross each scene and its matched foil with two realizations. Tests isolate unseen names, attribute/object pairs, quantities and grammatical-component combinations in separate sealed examination strata. Alternative order, reversed roles and repeated entity occurrences are measured within their relevant strata. The study has the component realizations used in the examination recombinations. The generator verifies the relevant holdouts and seals public and custodian data separately. These are generated examples. Natural human-authored generalization is not measured.

Every 32 updates, development compares exact graphs, binding precision and recall, positive equivalence and contrast discrimination. Equivalence and contrast acceptance require the member graphs to be exact. Stage B opens only after all three matched contextual arms reach 0.70 atomic binding F1 on development. Stage C also requires 0.70 directed binding F1 on B while retaining A. Until a gate is met, all trainable arms stay on the same eligible curriculum. Checkpoints are selected by development results only. The optional 256-update budget can continue past 128 only if C was reached and all matched arms gain at least two percentage points in exact dev structure on the unseen stratum from step 96 to step 128 while retaining the prerequisite bindings.

## Native execution and limitations

The pilot distinguishes reference graphs, predicted graphs and predictions revised with independently retrieved and verified 085/088 grammatical evidence. The R1 inventory and 083R2 directed adapters dispatch compatible typed data through the frozen Frontier, 007 incidence binding, 008/009 verification and recovery, and 015G VM. The correction lane records original evidence, conflicts, recoveries and regressions. Supported multi-hop revisions also receive an advisory R6 Soft Feedback probe. The relation result is conditional on the supplied graph. The tested route objectives are the two directions between its first and last canonical entity identities. Inventory aggregation is a native VM objective and appears with its full inventory snapshot.

Atomic descriptions with no ownership and standalone transfer events lack the premises required for inventory execution. Their graphs can be scored, while native execution abstains. The native-compatibility surrogate only aligns directed route slots. It does not claim that 019R1 has separately validated embeddings for all inventory predicates. NEXUS-081's sequence decoder does not expose a compatible graph supervision interface and is not trained here.

The prediction worker seals all five arms before the custodian opens examination targets. The custodian reports each acceptance gate and tests retention on the saved NEXUS-085, NEXUS-086R1, NEXUS-087 and NEXUS-088 probes and the five native mathematics probes. Intermediate checkpoints remain in the pilot directory. Each owner run writes a summary, complete live JSON logs and a compact result archive. No model training, validation or examination was run during delivery.

### Pilot

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-089\run.py --mode pilot --device cuda --max-updates 128
~~~

### Sealed examination

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-089\run.py --mode exam --device cuda
~~~

The examination selects the latest completed pilot by default. Supply **--fit** with a pilot directory to select an earlier run.
