# 014B-R1 validation

- 14 new unit tests passed (including synthetic cache replay, tampering, malformed schema, failure preservation, conflicting levels, prerequisite audit, private DNS rejection, and mocked HTTP/redirect/MIME/length/compression guards).
- 27/27 focused 014 tests passed; 16/16 legacy 013A tests passed. Full regression was attempted but interrupted by execution timeout; no full-suite pass claimed.
- `--audit-only` passed with explicitly synthetic rows for all nine catalogue entries and offline replay; synthetic snapshots cannot be accepted as live source data.
- Source inspection via GitHub: actual CEFR-J v1.5 CSV header and 7,799 rows (A1 1,164; A2 1,411; B1 2,446; B2 2,778), grammar profile header and 500 rows (330 empty explicit CEFR-J levels; four B2.2* labels retained as unassigned); no malformed rows detected by source inspection. EnglishCue schemas/URLs and licensing verified from published documentation, not downloaded payloads.
- Live acquisition attempt of five core sources in this environment failed DNS resolution, as expected given environment restrictions. Correctly produced acquisition_pass=false and no teaching source records. Actual HTTPS download and parsing on user's system remain unvalidated.
- No neural model updates or new parameters; no exam/promotion; no external service paid or authenticated. Prior archive members retained byte-identical.
