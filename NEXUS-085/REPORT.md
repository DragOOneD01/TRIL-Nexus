# NEXUS-085 — HRL Frontier Grounded Grammar Induction

The experiment uses 40 inspectable educational witnesses and a separate 32-case examination. The model learns cue-bound argument permutations, licensed question prefixes, reusable hop-limit suffixes and explicit coverage declarations. A relation cue binds two occurrence slots. Its direction is learned from grounded demonstrations. Question suffixes and relation clauses can be reused in combinations absent from the education set. The supported surface scope is two adjacent variable slots around a learned span of one to five tokens, optional known prefix material and a separately learned query suffix. General paraphrase induction and multiword entity discovery are outside this run.

## Acquisition and execution

1. Academy R13 produces occurrence-preserving token vectors. Training slot positions come from the lesson. At inference, bounded lexical anchors locate candidate slots and Academy entity roles contribute evidence alongside capitalization. Contextual cosine is recorded as advisory evidence. Multiple competing bindings remain unresolved.
2. The 021R1 dependency graph and Frontier rank the two argument permutations for native exploration. Both must produce distinguishable consequences for the 012R6 observation to resolve a binding. Native 007 supplies binding evidence. The 019R1 bank and 083R2-E injection execute the corresponding slot representation. The frozen 008-lineage verifier and 009 recovery check positive paths. A direct typed edge-membership check validates the repaired trace.
3. Certified observations constrain the 012R6 hypotheses. The observed answer also has to agree with the educational role annotation. Two consistent confirmed demonstrations license a binding. Unconfirmed and contradicted alternatives are retained with provenance in 010 journal revisions. Coverage comes from separately certified educational declarations. Runtime incompleteness does not block a verified positive path using known premises.
4. The 078 engine restores the validated 015IR3/021R1 integration and inherited formal memory. Acquisition reuses the 078 scoped addressing convention and 010 index. The adapter supplies the occurrence binding missing from the older 079/080 raw path. It does not invoke their incompatible R/S action-port or typed action program interfaces. The 015H discovery API requires named formal definitions, so it remains restored as inherited knowledge and is not used to pretend an English cue is a formal declaration.

The correction control introduces two intentionally miscalibrated educational witnesses. A verified replacement witness explicitly withdraws them and a second independent example must corroborate the new binding. The grader checks a held raw correction probe before and after the revision and checks that unrelated records are preserved. This demonstrates correction after certified source revocation if it succeeds. Correction from contradictory evidence with equally trusted sources remains unresolved.

## Measurements

Separate model processes compare the frozen Phase E track, empty acquisition state, the newly acquired journal, and cold processes with and without that journal. Only the custodian reads examination labels, after all workers exit. File and process separation are used within this local repository. No independent human-authored exam is included.

The reports distinguish cue retrieval, exact edges, exact query, candidate availability, complete interpretation, Frontier execution, coincidental native correctness and unsupported answers. Joint correctness after cold reload is the primary metric. The five acceptance checks cover 22/28 joint, 6/8 unseen combinations, 6/8 composed questions, zero unsupported answers and improvement over controls. The experiment also requires a correction and stable warm-to-cold predictions.

This delivery does not include acquired records or measured model scores. The owner run creates `operations.jsonl`, the before-correction journal, the acquisition and correction traces and `results.zip` in a unique directory. The workload is capped at 255 seconds across all three workers. Runtime on the GTX 1060 remains unmeasured.

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-085\run.py --device cuda
```

