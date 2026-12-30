# NEXUS-146R2 owner run guide

**Generalization pe suprafete noi + formulari naturale noi, apoi sesiune live
"first contact" cu intrebari puse direct de owner.**

## 1) Experimentul 146R2 (arms A-D)

Surfaces noi, never used before: `glim` (attribute), `tora` (item), `nax`
(action), `fep` (unknown), `bex` (relation). Aceleasi 4 brate:
A structured reference / B natural paraphrases / C conversational turns /
D epistemic fail-closed. Acelasi mecanism cognitiv NEXUS-145B + HRL Frontier
frozen + model direct-frozen + VM nativ; fara antrenament.

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R2\run.py --device cuda --out .\NEXUS-146R2\runs\language-v1
```

If the folder exists, use a fresh name such as `language-v2`.
Outputs: `inventory.json`, `INVENTORY_STEP_A.md`, `probes.json`,
`arm-results.json`, `evidence-journal-A/B/C.json`, `cold-reload/summary.json`,
`summary.json`, `REPORT.md`, `diagnostics.jsonl`, `manifest.json`,
`native-access.json`, `results.zip`.

## 2) Live first contact

Interactive bounded prompt where you type directly. It uses the same frozen
model/VM/NEXUS-145B loop/Frontier and the same transparent bounded grammar.
Teaching lines acquire new word categories; inventory statements are remembered
as conversation world; direct questions are answered from the acquired journal
and remembered facts; out-of-grammar input is refused honestly.

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R2\first_contact.py --device cuda --out .\NEXUS-146R2\runs\first-contact-1
```

Inside the session:
- `/examples` — copy-paste lines (attribute/item/action, pronouns, memory);
- `/state` — remembered world, last owner, acquired journal, observations;
- `/reset` — clear conversation state;
- `/quit` or `/exit` — end and write `LIVE_REPORT.md`, `summary.json`,
  `journal.json`, `transcript.jsonl`.

Supported bounded grammar (English): inventory + question + answer; initial
inventory + action sentence with new word + final sentence; inventory-only
statements; direct `How many ... does <owner> have?` questions; acquired-surface
queries (attribute/item/action). Anything else fails closed with a note.
`capability_result = NOT_RUN` (exploratory live session, not a sealed exam),
`provenance_status = VERIFIED` if integrity holds, `promotion = NONE`.
