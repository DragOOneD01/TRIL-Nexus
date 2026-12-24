# NEXUS-013D-A-R2 — Recursive Semantic Grounding (v0.13.5)

The 013DAR1 contextual encoder mastered the three controlled lessons but failed natural WordNet. This experiment reuses the promoted composition checkpoint, the frozen HLR/R7 frontier, and the WordNet 3.0 archive from 013DA. It is an experiment in bounded recursive grounding, not general English comprehension.

## Run (Windows PowerShell, one line per command)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus013*.py' -v
& $py .\nexus013dar2.py --device cuda --audit-only
& $py .\nexus013dar2.py --device cuda --previous .\runs\NEXUS-013DAR1 --lexical-from .\runs\NEXUS-013DA --run .\runs\NEXUS-013DAR2
```

Run from the TRIL-Nexus root. The run directory must not exist. Requires local 013DA/013DAR1 curricula, summary/manifest files, WordNet source archive, promoted composition.pt, and four historical cognitive checkpoints validated against NEXUS-009. No internet, no new dependencies. Alternative WordNet archive: `--wordnet PATH` (same data hash). `--oracle-graphs` is a diagnostic only, never a full PASS. `--smoke --oracle-graphs --device cpu --steps 16` uses artificial data and randomly initialized lexical encoder; not a natural-language or trained-core result.

## Protocol

- Fresh balanced WordNet train/dev/exam, exclude all selected IDs, words and exact masked definitions from 013DA and 013DAR1. Same R1 sizing rule (normally 1600/400/400); fail closed if insufficient data. Gloss-only inference receives masked definition, not query ID/name/category. Separate taxonomy control receives the unseen synset ID; it is NOT evidence of understanding a definition.
- Public lexical index retains words, glosses and noun hypernym pointers, never lexicographer classes. Teacher labels from historical/new Train only, plus R1 educational word anchors and explicitly named root senses with matching gloss cues; held-out synsets excluded from labeled memory. Real WordNet's categories need not be perfectly inherited; root cues are teacher assumptions, not truth guarantees.
- Direct encoder starts at composition.pt, trains on fresh glosses with 25% foundation replay, selects on Dev retention then accuracy (512 updates default). It is a candidate only. Previous checkpoints never overwritten.
- Shallow, recursive gloss (follow candidate definitions), linked recursive (follow hypernyms of retrieved candidate senses, fallback to gloss), and direct taxonomy (query ID diagnostic). Head candidates use a bounded lexical/phrase heuristic with context overlap and inflection normalization, not an independently trained grammar. Graph construction is explicit retrieval. Depth <=7 concept hops, <=16 total nodes, three initial hypotheses, bounded branching. Missing/cyclic/ambiguous evidence can abstain. Strict variants reject capped graphs and conflicting reachable labels.
- Randomized symbol mapping, frozen HLR relation encoder and R7 learned transition extraction + fixed frontier rollout (15 steps). Exact BFS runs on identical graphs as a control/scoring reference; never consulted for neural decisions. An unused symbol provides a negative reachability control whenever the graph has space; a failed negative probe rejects the lexical prediction. The independent graph-distance check does not validate the inferred lexical edge itself. Controller/verifier checkpoint integrity is checked, but this experiment uses fixed frontier, not learned halting or NEXUS-008's local verifier.
- Raw hybrid combines direct candidate and recursive paths; may fall back to unverified direct guess. Safe hybrid chooses agreement or a Dev-calibrated confidence+support rule, otherwise abstains. Agreement between these views is not independent-source corroboration: both depend on WordNet and shared head heuristics. Dev selects raw policy among gloss/linked/hybrid; separate conservative gate uses Dev only. Exam is locked afterwards. No test threshold fitting.
- Counterfactual: substitute another held-out gloss while target name/ID remains unchanged, text arms never receive ID. Direct taxonomy excluded. Stress: replace initial classifier label with a different uniformly sampled class (no gold at injection), preserve confidence to simulate corrupted decision, recover from evidence; counts actual initially wrong labels corrected and previously correct natural answers lost. This is label-level recovery, not semantic proof or autonomous retraining.
- Retention: compare foundation exam before and after direct candidate learning. Full historical cognitive exam not rerun. No automatic promotion.

## PASS and advantage

Real WordNet, actual trained core, historical exclusion, >=99% neural graph-distance accuracy vs exact and zero failures on negative probes; selected raw >=65% normal and >=60% counterfactual, safe >=90% selective accuracy with >=30% coverage, foundation mastery >=90% and each category >=80%, positive net natural recovery, protected inputs unchanged. ADVANTAGE separate: >=3 percentage-point normal improvement over direct, no counterfactual regression, positive net recovery. No guaranteed advantage or real-world truth claim.

Outputs: curriculum, anchor_labels, training, direct_candidate.pt, Dev selection, full per-question graph traces with exact and neural distances, normal/counterfactual and forced-label results, retention, hashes, summary, ZIP. Historical WordNet license copied to real report. Real graph memory provenance remains local to original source archive.
