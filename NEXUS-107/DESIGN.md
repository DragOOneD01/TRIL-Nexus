# NEXUS-107 design notes

## Hypothesis

A single undifferentiated latent vector conflates semantic competence with
concrete arguments. NEXUS-107 factorizes:

\[
z = (z_{intent}, z_{relation}, z_{structure})
\]

and keeps owner, item and quantity in explicit role pointers copied from the
source. The transformer stays 128x2; factor heads and pointer queries are small
additions.

## Model

`Factor107`:
- shared `TransducerR9(128x2)` encoder/decoder;
- three linear factor heads over pooled encoder state;
- three learned role queries + `@none` logit for copy/binding;
- reverse decoder conditioned on serialized semantic factors + bound arguments
  and trained with pointer-marginal copy loss;
- forward loss = factor cross-entropy + role copy logsumexp losses.

## Split design

- study: owners/containers/items/quantities set A;
- development and sealed exam: unseen owners/containers/items/quantities sets B/C;
- all surface templates and relations appear in study, but the concrete
  arguments are new, testing whether factorized semantics transfers while binding
  copies the actual values.

## Limits

This is a bilingual relation-language diagnostic, not the full 094R1
communicative exam; no external LLM, no phrase lookup, core untouched.
Promotion remains `NONE`.
