# NEXUS-141 design — semantic induction from consequences

## Direction

NEXUS-139R1/140 bound new words from explicit `X means Y` definitions. This
step removes the explicit definition: the learner receives observed
consequences (initial state, action utterance with a new word, observed final
quantity) and must discover which known action hypothesis native execution
supports.

This follows the ChatGPT-suggested separation:
- observed quantitative effect is not full verb meaning (`add` does not prove
  receive vs buy vs find);
- NEXUS-136R4 did not establish `concept_first` superiority; the current line
  is complementary continual learning without weight updates, while training
  method research remains open and separate.

## Mechanism (`induce141.py`)

- `KNOWN_ACTION_SURFACES` = known transitive action surfaces from the frozen
  NEXUS-136R1 corpus lexicon (`gets`, `receives`, `loses`, `eats`) — explicit
  bounded hypothesis space, reported as a limitation.
- For each observation, substitute candidate surface into the action utterance,
  parse with frozen direct-frozen model (`select_objective`), execute the
  candidate action objective natively on the independent initial world
  (`_native_evaluate`), and check the native final quantity equals observed
  final quantity.
- A candidate is compatible only if it reproduces every observation for that
  word. Compatible candidates sharing one native effect (`add`/`sub`) resolve
  `effect_resolved`; no lexical synonymy/full meaning claim is made
  (`full_verb_meaning_claimed=False`, `unique_surface` reported, expected
  false for `daxes`/`blorps`).
- No compatible candidate -> `inconsistent`, no journal entry / no commitment.
- Journal stores only word, compatible surfaces/effects, hypothesis space and
  provenance; no expected query answers.

## Observations and queries (`probes141.py`)

- `daxes`: increase observations -> expected compatible `gets`/`receives`,
  effect `add`.
- `blorps`: decrease observations -> expected compatible `loses`/`eats`,
  effect `sub`.
- `zaps`: one inconsistent observation (5, action 3, observed 9) -> expected
  `inconsistent`.
- `plinks`: conflict between observations (one increase-like, one
  decrease-like) -> expected `inconsistent`.
- Held-out queries:
  - `q-daxes-chatgpt-wording`: John 4 green cups + daxes 6, exact wording
    `how many green cups does john have now?` -> 10;
  - `q-daxes-canonical`: same with trained template `have left?` -> 10;
  - `q-daxes-bags`, `q-blorps-pens`, `q-blorps-initial`, `q-blorps-apples`.

Query evaluation:
- baseline: parse raw action utterance (with OOV new word) + query with frozen
  model, execute natively;
- induced: for each compatible hypothesis surface, substitute, parse action,
  build world = initial + induced action objective, execute query objective
  natively; require consensus answer across compatible hypotheses and exact
  action/query objectives;
- cold reload: fresh child process loads only `induced-journal.json` (isolated)
  and repeats induced query evaluation.

## Provenance and fairness

Initial/final quantities are independent structured evidence (parser advisory),
matching the AGENTS.md rule that language interpretation cannot veto access to
available evidence. Action utterances are within the frozen model's trained
grammar with a color attribute; this is a controlled adaptation of the prompt
example (+ explicit color) and is reported. The exact ChatGPT `now` wording is
reported separately from canonical templates. No training, no external LLM,
no internet; all historical artifacts read-only; `promotion = NONE`.
