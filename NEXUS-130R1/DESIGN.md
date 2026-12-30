# NEXUS-130R1 design — pair-invariance causal repair fresh-split fix

## Failure of NEXUS-130

`corpus116r1._fresh_rows` requires 8 fresh rows for every template. Template 6
(`who {verb} {qty} {item}?` possession positive, with only `keeps` in
development/exam) has only 48 possible surfaces under the frozen study
vocabulary; NEXUS-115 (16), NEXUS-116 mutual (16) and NEXUS-116R1 (16) used
all 48. Excluding all prior surfaces leaves zero rows for template 6.

## Fix in NEXUS-130R1

- New `prepare130.py` excludes all prior prepared surfaces, takes up to 8
  unused rows per template, records per-template availability, and skips
  exhausted template 6 (and any other exhausted template if present).
- Development and exam remain disjoint; study is the frozen NEXUS-115 study;
  held-out combination and pair checks remain enforced.
- Arms, training code (`NEXUS-130/train130.py` read-only with version
  NEXUS-130R1), cold exam protocol and metrics are unchanged.
- Prepared seal records skipped templates and per-template counts; report
  discloses the skipped template so evaluation is not mistaken for an
  all-template fresh split.

## Limits

- Template 6 is absent from fresh development/exam; metrics are therefore not
  identical to NEXUS-116R1's 160-row exam. Comparisons across NEXUS-130R1 arms
  share the same split and remain causal; no historical claim is altered.
- Promotion `NONE`.
