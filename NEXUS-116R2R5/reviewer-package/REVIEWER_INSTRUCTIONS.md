# Independent human audit — reviewer instructions

Thank you for reviewing this small synthetic-language audit. **No installation,
Python, server, or internet connection is required.**

## How to open

1. Extract the archive.
2. Double-click `index.html` (it opens in your normal browser).
3. Complete the review; your progress is saved automatically in that browser.
4. At the end, click **Download CSV** and send the downloaded
   `external-human-audit-v1.csv` file back. Please download the CSV before
   closing the page as a backup.

## What you see

One pair of sentences at a time:

- **Gold**: the reference sentence.
- **Candidate**: the sentence produced by the system for the same intended
  content.

Minor punctuation differences (for example a missing final period) do not by
themselves make a candidate semantically or grammatically wrong for this
audit. Judge the words and sentence structure.

## Axis 1 — Semantic fidelity

Choose exactly one:

- **EQUIVALENT**: same meaning; no relevant information is lost, added or
  changed.
- **PARTIAL**: compatible meaning, but some information is lost or
  generalized (for example retaining less specificity, or a weaker/different
  lexical nuance).
- **AMBIGUOUS**: whether the meaning is preserved depends on context or on a
  defensible interpretation.
- **INCORRECT**: the meaning is changed, negated, contradicted, or clearly
  different.

Do not mark two expressions equivalent merely because they are often used as
paraphrases. Consider whether any information in the gold sentence is lost.

## Axis 2 — Linguistic correctness

Choose exactly one, independently of semantic fidelity:

- **GRAMMATICAL**: the candidate is well-formed English (allow ordinary
  punctuation/capitalization variation and judge the sentence as written).
- **MALFORMED**: the candidate is not well-formed English (for example broken
  agreement, bad word order, missing words or malformed negation).

A sentence can be semantically `EQUIVALENT` and still `MALFORMED`, or
semantically `INCORRECT` while being `GRAMMATICAL`.

## Workflow

- Select one semantic label and one grammar label for the current item.
- Optional notes are saved automatically when you type.
- Use **Previous / Next** to navigate. The progress counter counts an item as
  complete only when both axes have a label.
- Stop when the progress shows `57 / 57` content.
- Click **Download CSV** and send `external-human-audit-v1.csv` back.

There are no automated evaluator scores, owner labels, or group labels in this
package. Please judge each item independently.
