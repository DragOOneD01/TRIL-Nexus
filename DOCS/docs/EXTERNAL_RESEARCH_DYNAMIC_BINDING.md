# External Research Note — Dynamic Entity Binding

**Status:** external research context awaiting maintainer reproduction and owner approval.  
**Source:** GitHub Discussion #6, comment `discussioncomment-20835275` by `tire0011`:
<https://github.com/DragOOneD01/TRIL-Nexus/discussions/6#discussioncomment-20835275>

All numerical results below were reported by the external researcher and have
not yet been independently reproduced by the maintainer. No upstream
implementation, retraining, checkpoint change or experiment execution is
authorized by this note.

## Reported finding

Using frozen checkpoints (SHA-256 verified), no retraining, no external LLM
inference, no HLR/HRL changes and no added parameters (1,343,034), the external
researcher compared original parsing with dynamic normalization of argument
spans to `@ent` on an unseen-entity test:

| Variant | Exact in-scope (n=33) | Unseen entities (n=22) | False acceptance (n=10) |
|---|---:|---:|---:|
| Original | 8/33 | 1/22 | 8/10 |
| Dynamic binding | 32/33 | 22/22 | 6/10 |
| Post-hoc constrained validation | 8/33 | 1/22 | 8/10 |
| Combined | 32/33 | 22/22 | 6/10 |
| Deterministic reference | 32/33 | 22/22 | 1/10 |

The reported root cause is that `NEXUS-115/model115.py:encode_parse115` masks
only the fixed study entity vocabulary (`model.entity_words`, 31 words) to
`@ent`. Unseen entity tokens retain their surface/character n-gram features,
which the frozen role/constraint pointer heads were not trained to select.
The model already contains copy/pointer competence, but the unfamiliar entity
representation is not routed into it.

## Code-level consistency check (static inspection only)

In `NEXUS-115/model115.py`, `encode_parse115` does:

- known `entity_words` -> `@ent`, id `1`, shape `1`;
- every other token (including unseen entities and OOV predicates) -> its own
  word id if known, otherwise id `1`, its token shape, and its character
  n-grams.

`Factor115` then uses `factor_representations`, role pointer `role_queries` and
generic constraint pointers against that encoder memory. The raw token list
remains `words`; therefore a copy pointer can still copy the original surface
form of a position if the role/constraint heads select that position. This is
consistent with the external explanation: dynamic argument-span normalization
at parse-input time could restore the training-time `@ent` representation
without changing weights or losing raw surface copy.

## Trade-off to preserve

NEXUS-115 intentionally preserved OOV predicate character n-grams so unseen
verbs such as `retain`/`enclose` can still be parsed. A blanket rule that maps
all OOV tokens to `@ent` would regress that capability (the older NEXUS-110
`encode_parse` behavior). The unresolved question is:

> How to identify/normalize only argument spans to `@ent` while keeping
> non-argument OOV predicates on their original shape + char n-gram path.

The external implementation and test harness are needed to determine whether
their dynamic span normalization is generic or depends on fixture/template
structure. It must be reviewed for no test-specific/gold-span shortcuts before
any upstream adaptation.

## Evaluation cautions

- Identity binding on unfamiliar tokens is not conceptual or semantic
  understanding; category/property meaning remains a separate research target.
- False acceptance remains high (6/10 vs deterministic reference 1/10); improved
  exactness must not be reported as semantic reliability.
- The integrated native HLR access path remained blocked in the external
  evaluation by a formal-memory provenance hash mismatch involving
  `runs/NEXUS-015H-CURRICULUM-DISCOVERY` / `runs/NEXUS-015IR2-PERSISTENT-INVESTIGATION`
  artifacts. Git LFS pointer files are a possible cause in public clones; check
  `git lfs install`/`git lfs pull` or avoid LFS filtering for required JSON/JSONL
  artifacts before reproduction.
- Multi-turn language, unrestricted open-vocabulary semantics and general
  compositional generalization remain unresolved; promotion remains `NONE`.

## Next step proposed to the owner

1. Obtain the external researcher's versioned implementation, frozen test
   cases, reproducible scripts, report and evidence entries from `tire0011`.
2. Reproduce their five variants locally on the exact frozen checkpoint hashes
   without modifying NEXUS-115/NEXUS-116 or historical artifacts.
3. Inspect the span-normalization rule for generality, leakage and OOV-predicate
   preservation; compare with a generic argument-span proposer/search and the
   existing epistemic/verifier guard.
4. Only after reproduction and owner approval, implement a **new versioned**
   experiment (not an edit to 115/116) with independent study/dev/exam splits,
   retention on NEXUS-115 predicates, false-acceptance/abstention reporting and
   the full HLR access gate.
