# NEXUS-094R2 self-probe protocol

## Question

Can we ask TRIL in its own formal language what it knows and can execute,
without the English translator deciding what the request means?

## Method

`selfprobe094r2.run_probe` sends explicit frame sequences through the
`oracle` argument of `cognition094.Contact094.speak`. In that path:

- `Contact094` does not call `model.analyze` or the English greedy decoder;
- `Contact094` still calls `request_access`, builds the agenda, grounds frames
  with the existing scoped evidence/verification code, runs native diagnostics
  for inventory operations, and records journals under the new run folder;
- the selected translator is used only for response realization and greedy
  roundtrip verification.

The formal input text is the flattened frame sequence itself (for example
`@assert @user marker amber`). For `@assert`/`@correct`, `Contact094` checks
that the literal topic/value occur in that text, so the formal serialization
contains them.

## Probe oracle

The expected response frames in `build_sessions` are a diagnostic test oracle
only. They are not used by runtime inference and are not a phrase-to-answer
lookup. The probe asks the same kinds of questions the frozen runtime already
answers: identity, skills, limits, contact, user fact assertion/read/correction,
claim rejection, dynamic record visibility and native inventory execution.

## What each result means

- `grounding_ok`: the response frames returned by the frozen grounding layer
  equal the expected frames.
- `realized` / `realization_roundtrip_ok`: the selected neural translator
  produced a response text and its greedy forward read returned the same
  response frames.
- `native_status` / `native_answer`: direct native execution result for the
  formal inventory operation.
- `world_unchanged`: the probe did not mutate the dialogue world.

## Limits

- This is not subjective self-explanation. TRIL does not report why AdamW or a
  calibration threshold failed.
- The realization side still uses the selected neural translator; a failed
  realization is not a failed grounding.
- No weights are trained or changed. No exam checkpoint selection is made.
- A completed diagnostic is not a promotion; promotion remains `NONE`.
