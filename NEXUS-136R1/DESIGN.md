# NEXUS-136R1 design

NEXUS-136 failed before creating any prepared split:

```text
corpus136.build()
  -> _sentence_rows(STUDY_PAIRS, ...)
  -> _sentence_row(...)
  -> ATTRIBUTE_BY_WORD[attr_name]
KeyError: 'attr:red'
```

`STUDY_PAIRS` mistakenly used concept IDs for attributes (`attr:red`, ...)
while `TEMPLATES` and `_sentence_row` expect attribute surface words
(`red`, ...).  NEXUS-136R1 adds a fresh `corpus136.py` whose `STUDY_PAIRS`
uses attribute surfaces; held-out pairs, dev/exam generation, concepts,
templates and all other semantics are unchanged.

Architecture, model, training, cold exam, arms and budget are reused read-only
from NEXUS-136.  No old artifact is modified; `promotion` remains `NONE`.
