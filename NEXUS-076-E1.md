# NEXUS-076 E1 — Native English Semantic Equivalence

E1 learns to bind a single English possession assertion to an entity, an item and a natural-number quantity. The same binding must give the same inventory and survive a typed change selected and executed through 021R1 and 015G. Integration uses the 075R3 inventory representation and replay with the frozen post-015IR3 runtime. The interface accepts one assertion of up to 40 tokens, one-word entities and items, and quantities from 0 to 64. Chat prints the proposed interpretation in English.

## Local training

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076.py --device cuda --train
~~~

The default is 600 optimizer updates with a maximum of 800 and a 20-minute limit checked between updates. The final validation runs after training. The best development checkpoint is saved once as e1.pt in the new run directory. Reports are written to runs/NEXUS-076-ENGLISH-E1/<run_id>/summary.json. A partial result exits with code 1 and retains the candidate and report.

## Independent exam

~~~powershell
.\.venv-neural\Scripts\python.exe -B .\nexus076.py --device cuda --candidate '<full path to e1.pt>' --exam-file '<full path to exam.jsonl>'
~~~

Each JSONL row contains text, binding, group and family. A binding is [entity, item, quantity] or null for non-ownership. Use the same integer group for paraphrases of one fact. Supply both a paraphrase group and a non-ownership example. Example structure using invented values

~~~json
{"text":"Eight globes are Sela's property.","binding":["sela","globes",8],"group":1,"family":"possessive"}
~~~

Use fresh formulations and groups. Exact token-normalized repetitions across the generated curriculum, development and built-in exam are rejected. The independent exam file enters evaluation after weights have been selected. To inspect a saved model interactively, pass --chat with --candidate.

## Learning and evaluation

The new language projections, role pointers, quantity and ownership heads learn from examples. Academy token contexts, the original 005R6 neural read and refinement blocks, 005R7 via 021R1 and the post-015IR3 competencies are frozen. The E1 adapter uses a continuous expected native symbol embedding between reads. This is a new interface to the frozen 005R6 machinery.

019R1 produces native factorial rectangle activations over paired symbolic entity and item roles. These activations supervise an auxiliary projection. Each role uses eight buckets, so collisions are possible. Separate learned pointers resolve identities from the actual utterance. This use of 019R1 tests its contribution as a representation target. The experiment does not isolate a causal gain from 019R1 without an additional ablation.

Native VM outcomes supervise probability mass assigned to quantity hypotheses with the expected consequences under addition and modulo. Exact bindings, ownership and paraphrase consistency provide complementary supervision. The runtime has no access to the curriculum rules or exam targets when interpreting the text. The trainer introduces a subset of assertion groups first, then expands exposure and replays previously sampled groups. No consolidation or promotion is automatic.

Development selection combines grouped equivalence, execution results and non-ownership rejection. The built-in exam holds out structural families and entity and item vocabularies. Its natural English is generated. Final authorization depends on independent inputs. The report counts exact bindings, grouped equivalence, end-to-end outcomes, rejection, performance by family and prior cognitive probes. The historical P6 alarm probe remains reported and was already unresolved in 075R3. Typed interventions test use of the learned binding by the native runtime. Their English interpretation is outside E1.

## Preflight

CUDA run 1797693841122737900 checked frozen model loading and integrity, the adapter forward pass, native rectangle activations, the native VM outcome table, finite loss and an executed typed inventory change from 12 to 15. It performed zero optimizer updates. Learning, generalization, training throughput and retention after training require the local run.

