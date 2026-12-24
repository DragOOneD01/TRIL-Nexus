# NEXUS-094 study, supervision and realization design

## Purpose

NEXUS-094 teaches the existing 081/R9 pointer translator to generalize across
social formulations, identity/competency/limitation/memory requests, user
proposition corrections, complete response sequences and dynamic claim
arguments. The cognitive runtime still decides what is grounded; the translator
only proposes frames and realizes verified response frames.

All material is authored offline in `lessons094.py`. No external teacher or
LLM is used at runtime or during preparation.

## Partition custody

`lessons094.prepare(folder)` writes four disjoint partitions and a seal:

- `study.json`: supervised authored language examples used for training.
- `development.json`: 72 authored probe rows (6 repeats over 12 families) used
  only for development metrics and threshold calibration.
- `reverse-development.json`: 16 authored reverse/roundtrip development rows.
- `exam.json`: 84 sealed rows = 72 authored probes over the same 12 families
  with unseen surfaces plus 6 inventory rows and 6 dynamic-claim rows.
- `seal.json`: SHA-256 and family counts for every partition.

The preparation checks:

- every non-ambiguous row is structurally transportable (`read_frames` roundtrip,
  literal arguments present in the input surface, length below `CAP=64`);
- no supervised surface overlaps another split (including initial prefix
  utterances);
- the inventory exam surfaces do not overlap the historical 092/092R1 corpora
  or the new splits;
- the exam has no duplicate surface;
- study deduplication fails closed on conflicting targets for the same
  speaker/text pair.

The exact generated counts are recorded in `prepared/seal.json`. The exam is
not read during optimization; `train094.fit` records the sealed exam hash in
`training.json`, and the cold exam process verifies both the hash and a
different process id before scoring.

## Social and conversational coverage

`SAID` defines separate train/development/exam paraphrases for:

- social opening, acknowledgement and closing;
- identity, skills/competency and limits/limitation requests;
- prior-turn memory requests.

The study intentionally contains `"hello"` and other basic social forms. The
sealed exam uses different formulations (for example `"howdy"`,
`"salutations"`, `"what is up"`, `"which skills can you prove"`,
`"what are your unproven tasks"`, `"what did i tell you earlier"`) and unseen
composed/contrast forms. `CONTRAST` supplies lexically similar but different
intents (for example greeting versus asking for a name or abilities) in each
split. `AMBIGUOUS` supplies under-grounded requests whose expected behavior is
abstention rather than a fabricated commitment.

## Proposition and correction supervision

For each split, `assertion`, `ask_fact` and `correction` provide distinct
surfaces for user facts. Study covers a broad key/value inventory; development
and exam use different keys and values. This supports:

- role identification (`@user`, key, value);
- distinction between assertion, factual question and correction;
- scoped memory queries and revisions in the dialogue runtime;
- explicit abstention when no evidence exists.

The study also includes response-side sentences for `@read`, `@missing`,
`@clarify`, `@uncertainty`-style uncertainty and clarification, so realization
is supervised for both grounded and under-grounded outcomes.

## Argument-independent `@claim` realization

`CLAIM_KEYS` spans 24 competency-like arguments. The four native inventory keys
(`inventory`, `relations`, `mathematics`, `composition`) use their truthful
statuses in both study surfaces. Other keys are authored language examples and
are not claims about the live runtime.

`SURFACE` maps each status (`@shown`, `@partial`, `@failed`, `@unsupported`,
`@unknown`) to a natural phrase. Study includes:

- single-claim responses for every claim key;
- a second surface for every key;
- 14 claim sequences of length 2 to 5, including the four native skills and
  four native limits as complete sequences and mixed-status sequences.

This is intended to teach the pointer/copy mechanism to transport arbitrary
literal arguments from the formal frame sequence into English, rather than
memorizing only the four inventory names. The dynamic-claim exam rows add a
runtime record whose id/status/group is not in the original inventory, so
success requires argument transfer and full-sequence realization without
retraining.

## Complete-sequence realization

`language094.Translator094` inherits the NEXUS-093 pointer decoder and adds:

- `realize_sequence(frames)`: one reverse decode over the flattened complete
  frame sequence, followed by punctuation spacing cleanup;
- `realize_frames(frames)`: compatibility alias that now calls the complete
  sequence method;
- `frame_nll` and `reverse_nll`: the translator's own teacher-forced
  bidirectional objective used as a revisable support signal. An
  out-of-vocabulary target token in the diagnostic score uses the existing
  `@unk` row at that scoring step; training remains strict `language093`
  supervision and never uses this fallback;
- `beam_hypotheses`: a bounded legal forward beam over the existing masked
  pointer decoder;
- `analyze`: combines greedy and beam candidates, scores structural validity and
  bidirectional support, and marks a candidate as supported only when a
  development-selected threshold exists and support is at or below it.

`Contact094.realization` realizes the complete grounded response sequence once
and verifies a greedy roundtrip
`model.hypotheses(text_out, speaker='tril')['frames'] == response_frames`.
Roundtrip success is reported separately from semantic correctness and from
grounding. The threshold is never used to block `request_access`.

## Cognitive grounding and response policy

`cognition094.Contact094` extends the existing Contact policy:

- `@contact` is grounded as the current communicative act.
- `@ask`/`@action` about `@self/@identity` reads the protected project identity.
- `@ask`/`@action` about `@self/@skills` or `@self/@limits` retrieves the
  active `094-competency` records, verifies them with the existing
  `verify_records` evidence interface, and returns `@claim` records or
  `@missing` when no visible evidence exists.
- User assertions/corrections require witnessed literal tokens, reject reserved
  self-claims, resolve conflicts and revisions through scoped `094-proposition`
  records, and return `@read`, `@clarify` or `@missing` accordingly.
- A user utterance cannot certify a `@claim`.
- Unsupported readings are not silently turned into answers: the original
  utterance is preserved, `request_access` is called, and on the integrated
  route the historical interpretation/dialogue path is used when there is
  independently grounded or typed inventory evidence. The calibrated frames
  are only committed when the development-selected threshold supports them.

The new journal kinds (`094-competency`, `094-proposition`, `094-turn`) are
isolated from the historical `093-*` records and remain scoped to the
conversation.

## Learning and frozen components

Only the translator parameters learn. The 093 selected checkpoint is loaded
with integrity and ancestry checks; vocabulary expansion starts fresh AdamW
moments because embedding/output tensor shapes change, matching the 093
protocol. The frozen Academy, native runtime, Frontier, dialogue, memory and
retention modules do not receive optimizer updates. Training uses a bounded
2048-update trajectory with fixed seed, development milestones and a replay
mixture (`0.40` forward, `0.30` reverse, `0.30` historical inventory base loss).
