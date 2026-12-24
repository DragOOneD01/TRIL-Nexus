# NEXUS-110 design notes

## Diagnosis from NEXUS-109R1

NEXUS-109R1 reached dev parse 149/160 at step 256 and stayed there through
1024 updates. All 11 dev novel-combination rows and all 10 exam novel rows
failed structure classification; seen-combo dev parse was 149/149. Training
loss headed toward zero while dev did not move: a memorization plateau, not an
optimization shortage.

The held-out combination is also a held-out surface template. In NEXUS-109R1
each factor combination had exactly one template, the parse representation was
one mean-pooled vector shared by four independent linear heads, the additive
factor embeddings were used only for reverse conditioning, and there was no
objective forcing factor separation. Study entity words were in vocabulary
while dev/exam entities became OOV. The factorized model therefore had no
explicit pressure to ignore lexical identity or polarity when classifying
structure.

## NEXUS-110 intervention

1. **Balanced counterfactual corpus.** All 15 study templates have 24 rows.
   Seven paired structure/relation/intent groups (all study groups that have
   both polarities) are generated as matched positive/negative pairs sharing
   owner/container, item, quantity and verb lemma. The held-out negative
   `which_container` template is never generated in study.
2. **Entity-masked parse encoder.** In the parse path, study entity tokens and
   OOV tokens are replaced by one generic placeholder (`@unk` id, marker shape,
   `@ent` n-gram). Pointer/binding targets remain the original token positions,
   so role binding is still trained and evaluated, but factor heads cannot use
   entity identity as a shortcut. Reverse realization keeps raw argument tokens
   for copy.
3. **Factor-specific attention readouts.** Four learned factor queries attend
   over the encoder memory instead of sharing one mean-pooled vector.
4. **Disentanglement objectives.**
   - supervised contrastive loss per factor over the training batch;
   - paired invariance loss `1 - cos` for intent, relation and structure
     representations between matched positive/negative rows (polarity excluded,
     because it changes between the pair);
   - factor cross-entropy and role pointer losses remain the main supervised
     terms; reverse copy/binding loss is kept from NEXUS-109.
5. **Selection fix.** Checkpoint rank is
   `(novel_parse_exact_rate, parse_exact_rate, worst_factor_rate,
   arguments_rate, step)`, so generated-dev realization can no longer select a
   transient early checkpoint. Per-factor confusions and up to 24 error examples
   are saved in each evaluation record for diagnosis.

Model size remains 128x2. The frozen TRIL core is checked unchanged. Promotion
remains `NONE`.
