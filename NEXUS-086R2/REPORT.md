# NEXUS-086R2 — Flexible Semantic Alignment

R2 uses the 47 active records in the sealed journal from R1 run 1797858871160117600. It reuses Academy R13, the original 010 lookup, 021R1 Frontier planning, the 080-C-R3 native inventory runner with binding, verification and repair, and 012R6 evidence scoring. Existing acquisition code, model weights and historical memory remain read-only.

## Alignment

1. Exact matches take the fast path. Otherwise, learned literal anchors retrieve up to eight compatible frames. A bounded beam aligns frame components to token occurrences. The alignment can leave tokens or components unmatched, match a slot to a multi-token span, and move a comma-delimited component to a clause boundary. Same-type occurrence order stays fixed, including transfer participants.
2. Hypotheses carry the learned operation and revision, role bindings and spans, anchor occurrences, unmatched material and unresolved constraints. Academy token roles and similarity to the stored educational context contribute evidence. The reported confidence is a ranking score. Session inventory can supply known multiword identities or a unique pronoun referent. New multiword names require contextual entity support. Multiword items and attributes require an established identity.
3. Frontier schedules up to four typed readings. The original native runner checks incidence and executes the mathematical plan. An explicitly verified inventory underflow can contradict a reading. Missing facts and inconclusive executions leave it open. Partial readings can generate a native probe without licensing a conversational answer or changing session memory.
4. Unknown modifiers remain explicit. Punctuation used for a clause boundary or dislocation is recorded. Negation and potentially temporal or conditional material retain uncertainty when the retrieved operation cannot represent them. A read-only answer can report a common number only when every remaining reading executes and agrees. Session changes require a unique supported interpretation and verified execution.

The adapter distinguishes unknown expressions, unresolved bindings, missing world facts and missing session context. Unresolved turns preserve the given inventory. The current R13 per-clause limit and the existing four-group, five-event inventory limits still apply. The alignment explores bounded dislocation and lexical anchors rather than unrestricted paraphrase interpretation.

## Owner validation

The focused command replays the prior 48 inventory and 32 relational cases against their validated outcomes, checks five native arithmetic probes and runs ten alignment and session steps. The multiword retention probe starts from an established session identity. It checks slot spans independently of whether Academy can discover a new multiword name. The focused custodian files are read after the worker seals predictions. Interactive output always includes live diagnostics.

Results and model runtime are pending. No model workload, focused validation or interactive session was launched in delivery.

### Focused validation

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-086R2\run.py --mode validate --device cuda
```

### Interactive

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-086R2\run.py --mode interactive --device cuda
```
