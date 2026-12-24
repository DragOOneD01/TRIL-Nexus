# NEXUS-112 design notes

## Purpose

After NEXUS-111R1, parsing and parser-verified realization reached 160/160 on
the narrow in-schema diagnostic. Before any further training, this audit maps
the reach and limits of that frozen competence.

## Suites

1. **Lexical unseen:** 64 authored probes, 16 templates x 4 rows, fresh
   vocabulary (owners/containers/items/quantities 25-28). Four rows use the
   held-out combination. Report parse active/teacher, greedy realization,
   beam top-reverse, parser-verified beam and beam oracle.
2. **In-domain retention:** 16 probes on study vocabulary and all templates.
3. **Semantic contract pairs:** 8 contrast pairs. The key pair is
   `which locker does not contain 24 shells?` versus
   `which bag does not contain 24 shells?`; under the current schema both have
   `owner=@none`, so the queried container type is lost. The audit reports
   observed schema distinction and whether the left fidelity token survives
   realization.
4. **Unseen predicates:** 8 probes replacing study verbs with unseen
   synonyms (`keeps`, `stores`). Since parse masks every OOV token, this tests
   whether lexical generalization is limited to roles or extends to predicates.
5. **Out-of-contract:** 6 utterances (yes/no question, modal, conditional,
   two claims, request, open wh-question) with a parser that has no abstention
   path. Report forced predictions and factor confidence.
6. **Multi-frame:** 4 two-clause/two-claim probes. Report that the model can
   return only one frame jointly, plus oracle-split clause parse accuracy.
7. **Context follow-ups:** 4 context+follow-up probes. Report follow-up-alone
   and concatenated parse exactness; the architecture has no multi-turn or
   anaphora interface.

## Verification boundary

The frozen Stage-A parser is a learned verifier, not an independent human
oracle. Human audit is `UNAVAILABLE`; external teacher calls are zero. This is
a capability-direction audit, not a promotion evaluation. Promotion remains
`NONE`.
