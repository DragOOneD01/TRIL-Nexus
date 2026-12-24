# NEXUS-013D-A — Lexical Grounding (0.13.3)

First limited English class, separate from the frozen cognitive core and failed 013C candidates. WordNet 3.0 noun lexicographer categories are coarse concept labels, not full word meanings. See https://wordnet.princeton.edu/documentation/lexnames5wn and https://wordnet.princeton.edu/documentation/wndb5wn. Source: Princeton University, WordNet 3.0 (2006); Miller (1995), WordNet: A Lexical Database for English. See https://wordnet.princeton.edu/license-and-commercial-use. Original license is saved with each real run and report; original source archive stays locally in the run folder.

From TRIL-Nexus, PowerShell single-line commands:

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p test_nexus013da.py -v
& $py .\nexus013da.py --device cuda --audit-only
& $py .\nexus013da.py --device cuda --live --run .\runs\NEXUS-013DA
```

If HTTPS fails, manually download WordNet-3.0.tar.gz from the official URL https://wordnetcode.princeton.edu/3.0/WordNet-3.0.tar.gz. Use `--wordnet 'C:\path\WordNet-3.0.tar.gz'` instead of `--live` and a fresh run directory. WordNet ZIP with data.noun and LICENSE also accepted. No automatic fallback or package installation. No archive extraction; only two named data members are read. Only --live performs network I/O; no redirects, max 64 MiB archive. No resume, never overwrite a run directory. Synthetic smoke cannot pass the real examination.

Ten balanced noun classes: 256 train, 64 Dev, 64 Exam synsets per class. Only unique single-noun-sense headwords, disjoint synset IDs/headwords/glosses, own aliases masked in definitions. Other headwords may appear in glosses; this is not corpus-wide vocabulary isolation. Rare/ambiguous words filtered. If a class cannot supply 384 valid examples, fail explicitly rather than change the exam. Byte CNN preserves distinct UTF-8 input; gloss uses hashed unigrams/bigrams (bounded 128 features, possible collisions). Models Word, Gloss, Joint (with 50% word masking in training). Same 1024 updates per arm, batch 64; checkpoints selected on Dev. Select candidate among Gloss/Joint on Dev before Exam. Calibration on Dev only. Test unseen headwords, arbitrary nonce renaming, and deliberately counterfactual glosses (different concept under same spelling). Counterfactual tests conditioning on supplied definition, not correction of a false source. Exact training lookup baseline abstains on novel headwords; unknown without evidence explicitly abstains by rule, not learned. No general OOD detector or autonomous source verification yet. Thresholds: raw exam >=65%, every class >=40%, +15 percentage points vs word-only, nonce/counterfactual >=60%, selective >=90% at >=30% coverage, no source-checkpoint modifications. Selective metrics are not a zero-error guarantee. No automatic promotion. Core checkpoint files checked if present, not loaded; missing hashes are null. No retention inference performed because old parser remains isolated.

Keep the run directory and return NEXUS-013DA_report_*.zip. Report excludes original source archive (kept in run), includes curriculum, license, checkpoint candidates, diagnostics, predictions, hashes and source of new module. Real WordNet run required for pass.
