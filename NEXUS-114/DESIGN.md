# NEXUS-114 design notes

## Why layered statuses

NEXUS-113R1 exposed three distinct phenomena that a single abstain/commit head
would conflate:

- original split: parser fails relation on novel questions, while the active verifier can still accept malformed realizations;
- shifted split: active parser parses the held-out `there_in` negative target 160/160, but reverse greedy/beam cannot produce it (novel realization 0/8);
- verifier arm: parser exact acceptance of `which safe does not the 36 beans` is a reward exploit, not a faithful realization.

NEXUS-114 therefore keeps separate status channels:

| Channel | Producer | Meaning |
|---|---|---|
| translator_status | Active + frozen Stage-A parser hypotheses | `interpreted`, `multiple_hypotheses`, or `unparsed` |
| evidence_status | Existing native TRIL core `try_native` / `explore` | `sufficient`, `insufficient`, `unresolved`, or `not_applicable` |
| realizer_status | Greedy/beam reverse + parser verification + surface fidelity | `faithful`, `realizer_failed`, `parser_exact_but_unfaithful`, `verification_conflict` |

## Surface faithfulness and verifier conflict

Parser roundtrip exact is necessary but not sufficient. NEXUS-114 adds two
transparent interface safety checks:

- **frame mismatch**: compare the non-role/non-constraint surface tokens of the
  reference utterance and generated realization; default tolerance is 1 token.
  Missing verbs / added spurious function words such as `the` are flagged.
- **reverse-score gap**: if parser-verified selection differs from the
  highest-probability reverse candidate and drops by more than 1.0 log-prob,
  flag `verification_conflict`. This catches candidates like
  `which locker does not the 24 shells` that a permissive parser accepts.

These thresholds are explicit safety policies, not learned semantic answers.
Human audit remains `UNAVAILABLE`; the learned parser is not an independent
oracle.

## Existing cognitive reuse

Evidence probes call the existing frozen TRIL core (`try_native` / `explore`)
and verify the caller world is unchanged. The translator never vetoes native
access: unresolved or ambiguous hypotheses are retained separately from
native evidence state. No new binary classifier or LLM is introduced.

## Probe suites

- 6 out-of-contract utterances for translator unresolved;
- same `ask_count` query with missing vs present native evidence;
- held-out `there_in` negative utterance where active and frozen teacher parsers disagree;
- held-out novel utterances where active parsing succeeds but realizer fails;
- NEXUS-113R1 verifier-arm malformed-candidate probes for conflict detection.

Promotion remains `NONE`.
