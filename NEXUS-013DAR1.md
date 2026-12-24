# NEXUS-013D-A-R1 — Progressive Conceptual Education (v0.13.4)

Goal: diagnose whether incremental conceptual grounding and ordered contextual encoding improve generalization over direct gloss classification. This is controlled English education and coarse noun classification, not general language understanding.

## Run (PowerShell, from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus013*.py' -v
& $py .\nexus013dar1.py --device cuda --audit-only
& $py .\nexus013dar1.py --device cuda --previous .\runs\NEXUS-013DA --run .\runs\NEXUS-013DAR1
```

Uses `curriculum.json` and `wordnet_source.archive` from the previous run. If the archive is missing, use `--wordnet PATH` or `--live` (one authorised fetch). Never modifies previous files. New run directory must not exist. No resume. Synthetic `--smoke` cannot pass the real experiment. `--foundation-steps` default 512 (per lesson), `--natural-steps` 1024. Do not tune on Exam. Keep all candidate checkpoints and report.

## Curriculum

* Anchors: 80 explicitly teacher-labelled basic terms, 640 train/160 dev/160 exam controlled expressions. Known-anchor retention, not unseen lexical generalization.
* Relations: 6,480/1,620/1,620. Head concept and contextual distractor; both orientations; disjoint unordered anchor pairs across splits.
* Composition: 12,960/2,700/2,700. Negation and contrast, both orientations, held-out pair and template combinations. Same lexical inventory; different role structure.
* Natural glosses: balanced 10-class WordNet 3.0 definitions, target 1,600/400/400 (adaptive size 4n/n/n, n=min(40, floor(min eligible/6)), minimum n=24). Exclude all IDs, selected words, and exact masked glosses of 013DA (including its Train). Prefer monosemous lemmas, but permit polysemous headwords with separate sense definitions, at most one selected occurrence per headword. Exact glosses also disjoint. Related concepts and gloss vocabulary can overlap. No hypernym/class label supplied for the target. Gloss-only model, so arbitrary renaming is invariant by construction, not a learned capability. Train-only lexical memory includes explicit anchor meanings and unambiguous single-token WordNet training headwords. Global monosemy uses inventory counts, not exam labels. Ambiguous anchor senses remain a limitation.

## Arms

Direct ordered encoder: natural glosses only. Progressive flat: order-invariant pooling. Progressive ordered: word and character features, local convolution, one contextual attention layer and learned pooling. Equal initialization for shared tensors; flat bypasses contextual layers. Natural step cap identical, but direct uses 64 current samples/update, progressive 48 plus 16 replay, and total compute differs. All use same lexical evidence for natural stage. No arbitrary target-word spelling shortcuts. Byte/subword hashing retains open representation but collisions possible. No frozen core weights loaded or changed; hashes checked if present.

## Mastery and selection

Two consecutive Dev checks (8 per stage) at >=90% overall and >=80% every class for foundations, >=65% and >=40% for natural glosses. Every earlier Dev stage must meet its threshold at the same check. If blocked, save best Dev checkpoint and stop that arm; never advance. Replay draws from earlier Train only. No exam used for choosing checkpoints, arm or selective threshold. Final examination includes diagnostics of blocked arms; these do not qualify. Only a progressive arm completing all stages can be selected. Acceptance: real data, historical exclusions, all stage mastery, independent foundation exam thresholds, natural accuracy >=65%, min class >=40%, counterfactual gloss accuracy >=60%, Dev-calibrated selective accuracy >=90% and coverage >=30%, protected hashes unchanged. Advantage is separately flagged for >=3pp natural accuracy gain over direct arm without more selective errors (not equal total FLOPs). No auto-promotion.

Outputs: curriculum, memory, training/Dev histories, progress, selected checkpoints, selection, individual exam predictions, metrics, source and output hashes. Report excludes original WordNet archive, retains license. No general claims from synthetic smoke test. Not a complete grammar curriculum; relation and composition lessons use authored templates, and WordNet class labels are coarse lexical categories, not factual truth.
