# NEXUS-013B v0.13.1 — Autonomous Curriculum (bounded diagnostic planner)

This stage prepares, but does not execute, a curriculum for NEXUS-013C. No internet access, optimizer, training, architecture growth or model promotion. Preserve the 013A source snapshots and the five existing checkpoints. The planner is explicitly programmed; it does not invent arbitrary topics or discover novel pedagogies. The first target is the missing natural-language geographic query interface.

## Diagnostic and lesson selection

- Restore the actual 013A memory from its run directory. Reparse both snapshots, compare parsed facts, provenance hashes and the full ledger. Fail closed if either snapshot is missing or inconsistent. No network fallback.
- Detect unresolved pairs and contradictions; request independent evidence in the *plan* if needed. No factual labels are invented. The current two-publisher agreement is not a guarantee of geographic truth.
- Probe the frozen NEXUS-011 factorized parser with 120 new controlled geographic questions: existing segmented start/goal, full distance, reachability, within a border-crossing limit, and unsupported questions. The original interface only emits start/goal clauses, not the new question intents, so the new intent gap is partly known by design. Baseline uses its actual neural outputs, not a teacher replacement. Test 260 additional original-grammar clauses for prior semantic competence. Entity rosters, scope, and segmentation are explicit, not learned NER.
- Independently compare 24 frozen 013A bound-graph predictions with exact BFS over the evidence-derived graphs. A core score under 99% or legacy semantic score under 98% blocks the normal promotion gate. No claim that these graphs are new to the original 013A run.
- For each family, <95% exact program accuracy or any wrong acceptance yields a repair lesson; otherwise mark retention. Keep legacy and unsupported controls in training material. Record priorities from diagnostic errors and preserve the original model. The action is a recommendation, not automatic promotion.

## Curriculum material

- Supported intents: distance (border edges), reachability, within 1–4 borders, legacy segmented distance. Unsupported requests explicitly rejected. Start/goal order labels (12 or 21) refer to occurrence order, not alphabetical order. A candidate parser will need a numeric lexer for limits. Queries apply to the supplied induced scope, not global travel feasibility.
- Five families, controlled English templates. Country aliases from the verified JSON snapshot; non-single-word names fall back to a safe `countryXX` alias. Template/mention orientation validated. Scope and entity roster are supplied. Random opaque IDs carry no semantic labels. Inputs and labels are separate JSONL files. Groundings are conditional on source agreement. For distance, `unreachable` is a string; booleans for reachability and within; `unknown` is not false. Both extreme graphs must support the answer. Unsupported intent is not a factual contradiction.
- Split by unordered country pair globally across scopes and distinct template strings, including a separate diagnostic split. The pairs were known to 013A; this is a holdout for the *new semantic interface*, not independent new geography or general NLP. With the current snapshot and all repair families selected: 2,412 training examples / 522 Dev / 396 exam, 60 / 24 / 22 unique pairs, 18 / 9 / 9 templates. 120 diagnostics on 12 scope-pairs. The material contains repeated paraphrases of the same pairs. The generated examination labels are physically separate but not secret; 013C must enforce split access and must not tune on exam outcomes. The generator is deterministic with a fixed seed.
- No learning takes place in 013B. 013C should train a separate candidate geographic query parser, compare it with the original, evaluate the full pipeline on held-out syntax/pairs and independent new problems, check retention, then request user approval before promotion. Original 011 parser remains frozen.

## PowerShell (TRIL-Nexus root)
```
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus013*.py' -v
& $py .\nexus013b.py --device cuda --audit-only
& $py .\nexus013b.py --device cuda --replay-from .\runs\NEXUS-013A --run .\runs\NEXUS-013B
```
The original 013A directory must contain the two `.snapshot`, `.facts.json`, `.provenance.json` files and `memory.json`. Four 009 checkpoints plus `runs/NEXUS-011/factorized/selected.pt` are required and pinned by SHA256. Use a new run directory. A report `NEXUS-013B_report_*.zip` is created in the parent directory. Preserve the run directory with the curriculum and split files for 013C. No resume.

`--diagnostic-oracle --device cpu` is an explicit technical-only mode using a random parser and BFS instead of the neural solver. Never yields production PASS. Do not use its diagnosis as a measure of the educated model.
