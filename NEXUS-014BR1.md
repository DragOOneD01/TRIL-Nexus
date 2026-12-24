# NEXUS-014B-R1 — Open English Curriculum Integration (0.14.2)

Acquisition only; no neural education, no promotion. The Academy requests a bounded set of public teaching sources and creates a local CEFR-indexed teaching library. It does not infer a mastered vocabulary or certify CEFR ability. Source selection is an explicit catalogue, not autonomous arbitrary web browsing.

## Run (PowerShell, from TRIL-Nexus)

```
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus014br1.py --audit-only
& $py .\nexus014br1.py --level A1 --run .\runs\NEXUS-014BR1
```

No new dependencies beyond the existing environment. Default cache `runs/academy_library`; SHA-256-addressed raw CSV plus source pointers. `--offline` uses validated cache only; `--refresh` requests new snapshots, without replacing a valid pointer on failed fetch. Each run uses a new directory. For retry, choose `--run .\runs\NEXUS-014BR1-RETRY`; valid downloads are reused. For corrupted cached content use `--refresh` with a new run directory. `--core-only` requests the first five sources (two CEFR-J profiles and EnglishCue vocabulary, grammar and verbs). Default requests all nine. A failure is reported, not silently replaced by synthetic data. Exit code 2 if a requested source failed. No credentials, uploads or redirects. Only fixed public HTTPS GET endpoints; bounded MIME, size, timeout and schema checks. Existing 013A transport reused for raw.githubusercontent.com; a separate hostname-pinned equivalent for englishcue.app. Raw bytes retained in local cache; parsed records and programme in run directory.

## Sources

- CEFR-J vocabulary profile v1.5 and grammar profile 20180315, from the Open Language Profiles repository https://github.com/openlanguageprofiles/olp-en-cefrj. Authoritative versions for these files (not the newer 1.6 wordlist). GitHub repository terms permit research and commercial use with citation; official CEFR-J page contains additional commercial-use consultation language. Local research only pending clarification. Credit in attribution.json.
- Seven open EnglishCue CSV datasets from https://englishcue.app/datasets, CC BY 4.0 with attribution. Vocabulary, grammar corrections, verbs, collocations, idioms, phrasal verbs, commonly confused words. Uses open dataset downloads, not premium lessons.

Sources with unavailable or nonliteral CEFR labels remain UNASSIGNED. Original fields and row identities retained. Exact duplicate rows removed per source; same headword with different senses preserved. Different level claims are listed, not overwritten. Lexical coverage is a conservative heuristic based on written forms, not a neural mastery test; no dependency is marked mastered. Word forms explicitly supplied by the verb dataset contribute to coverage. This is a programme index plus teaching pool, not a complete language course or independent exam. No exam construction, curriculum training, or checkpoint writes. ESOL, VOA, WordNet and UD expansion deferred. No claims of independent publisher agreement or fact truth merely because a source was fetched.

## Outputs

- `acquisition.json`, `provenance.json`, `source_catalog.json`, `attribution.json`, `summary.json`.
- `teaching_records.json`: normalized rows with exact provenance and source level; local only.
- `curriculum.json`: lexicon, units, conflicts, dependency audit and lexical coverage; local only.
- `NEXUS-014BR1_report_*.zip`: counts, status, attribution, source hashes and code; no full source corpus. Hashes of local material also recorded, not verifiable from report alone.

`acquisition_pass` means every requested source validated; `core_ready` means all five core sources validated. Neither means the Academy has learned the material. The next stage must establish prerequisites and independent assessments before training. Treat source data as data, never executable instructions.
