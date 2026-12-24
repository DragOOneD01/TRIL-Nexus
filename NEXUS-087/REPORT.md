# NEXUS-087 — HRL Frontier Active Conversational Reasoning

The starting point is the sealed 47-operation journal from NEXUS-086R1 run 1797858871160117600. Exact supported forms use R1's bindings. Academy contextual tags do not overrule those bindings. The R2 alignment supplies occurrence-level evidence and unmatched material when exact binding is incomplete. Explicit polarity remains visible and blocks an unconditional affirmative reading.

## Conversational cycle

For plausible inventory readings, the existing 021R1 scheduler ranks typed hypotheses. The original 080-C-R3 assembly uses native argument binding, verification and repair and the inherited 015G VM to compute quantities. The 012R6 observation mechanism is reused on the typed candidates and on a user's explicit choice among displayed objectives. The diagnostics distinguish native plan dispatch for a typed reading when the exploratory agenda has not ranked it. Session facts are read-only during exploratory execution.

For an unknown suffix or other contiguous lexical extension of a fully anchored quantity question, the system tests initial and current inventory objectives. The wording is preserved and the results are shown as conditional readings. The user can choose the intended numbered scope or restate the complete supported question. The selected objective is associated with that turn and executed again against the original verified session fingerprint. If the inventory has changed, the system asks for the question again. Unknown lexical material with no verified argument binding remains a pending objective.

A clarification is evidence about the user's intended objective. A new variable-bearing question frame needs two corroborating, independently discriminating verified contexts in the same conversation. Repeating an answer in the same world does not provide a second witness. If equally supported confirmations conflict, 085 leaves the association unresolved. An explicit revision of a prior answer withdraws only the evidence for that clarification. These controls reuse the existing 085 Induction and 010 journal. Acquired extensions are limited to the supported temporal objectives.

The 078 engine restores the original native runtime and scoped key mechanism. Conversational snapshots and lexical revisions use 010 rather than storing new English operations as 079 action ports. The inherited 015H/015IR3 executable memory supports the native arithmetic path. 019R1/native injection remain available through the existing NEXUS-085 relational path. The historical formal-definition API is unchanged.

## Memory and validation

Every turn writes a new 010 state and language snapshot with a seal. The state records verified inventory operations, question and result history, bound plans, pending objectives and provenance. The conversation log retains full hypotheses and verification receipts. Loaded linguistic acquisitions are scoped to that conversation. The console uses deterministic English. Verbose mode prints the live diagnostic record alongside the response.

The focused validation compares 48 R1 inventory outcomes and 32 NEXUS-085 relational outcomes, then checks five existing native mathematics probes. It includes the known John regression separately from new conversations: conditional responses, re-execution after clarification, corroboration followed by reuse after a sealed 010 reload, conflicting confirmations and recovery, negation, initial versus current inventory and missing world knowledge. The model workload is owned by the user. Source syntax, data consistency and the existing journal seal were inspected during delivery. Runtime and measured results are pending.

### Focused validation

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-087\run.py --mode validate --device cuda
~~~

### Interactive

~~~powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-087\run.py --mode interactive --device cuda
~~~

Reply with a displayed option number to clarify. Use **/revise 2** to revise a prior clarification, **--verbose** for diagnostic output, or **--session** with the printed session ID to reopen a saved conversation.
