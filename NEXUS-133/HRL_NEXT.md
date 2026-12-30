# HRL Frontier integration — proposed NEXUS-134

## Decision

Do **not** mix HRL Frontier into NEXUS-133.  NEXUS-133 is a language-component
transfer diagnostic on frozen NEXUS-132 checkpoints.  Involving Frontier now
would confound two variables:

1. whether the language component transfers/boundary-fails;
2. how Frontier selects, reconsiders or recovers using language hypotheses.

Keep NEXUS-133 clean, then integrate Frontier in a separate NEXUS-134 with its
own immutable folder and explicit approval.

## Proposed NEXUS-134 handoff protocol

### 1. Authority and revisability

- HRL Frontier remains cognitive authority; the parser/realizer is advisory
  and never a veto or mandatory perfect-parse gate.
- Preserve the original utterance, provenance, scoped evidence and any
  uncertainty when the language interface abstains, fails or contradicts
  independently grounded evidence.
- Verified acquired knowledge and session facts are protected.  Interpretations
  made from those facts remain revisable.
- No external LLM, no phrase-to-answer runtime lookup, no hidden solver
  replacing native cognitive competence.

### 2. Boundary schema (explicit, not a classifier replacement)

For each native objective, pass separately:

- original utterance + provenance;
- advisory language hypothesis (`frame`, `text`, `confidence/status` if any);
- parser/realizer component status (parsed, uncertain, oov, paraphrase,
  ambiguous, multi-relation, failed, verified, contradicted);
- independently grounded evidence already available;
- unresolved objective and the questions that remain open.

If language output is empty, faulty, ambiguous, out-of-contract or contradicts
evidence, Frontier receives the unresolved objective and available evidence
directly.  Conditional language results stay conditional; only verified native
results become commitments.

### 3. Real native integration tests

- Use the real frozen TRIL native core/Frontier (`try_native`, `explore`,
  existing evidence providers), not mocks of Frontier.
- Run the native access/revisability regressions from NEXUS-090R1 alongside
  existing retention gates before any promotion claim.
- Test:
  - in-contract language -> Frontier handoff;
  - NEXUS-133 transfer cases (unseen lexeme, paraphrase, ambiguity,
    multi-relation) -> Frontier access/recovery;
  - contradiction / faulty language -> Frontier does not adopt it and can
    recover from independently grounded evidence;
  - protected verified knowledge and session-fact behavior;
  - epistemic discovery across independently sourced providers, including
    counterfactual evaluation and evidence acquisition;
  - preservation of the original utterance and raw provenance.

### 4. Causal controls

Run paired conditions with shared evidence:

- language-only / parser-veto baseline (for comparison only);
- language + Frontier handoff with preserved utterance and independent
  evidence;
- no-language / independent-evidence-only control.

Report separately:

- recoveries from language failure/ambiguity;
- regressions of initially correct language readings;
- safe abstentions;
- successful native evidence execution versus semantic correctness;
- counterfactual changes, contradictions and missing-input behavior.

### 5. Acceptance and non-claims

- Promotion remains `NONE` until independent human semantic audit and native
  acceptance gates pass.
- Successful execution alone does not certify semantic reading.
- No mock Frontier result may be reported as native access or promotion.
- Start NEXUS-134 only after NEXUS-133 results are reviewed.
