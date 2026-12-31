# NEXUS-170-DESIGN-A — Native Educational Interface Mapping (owner guide)

Design-only task: learner-side technical specification for the jointly
reviewed TRIL Educational Interface contract. **No implementation/training/
inference is authorized until joint contract review and explicit owner
approval.** `promotion=NONE`.

## Livrabile

- `REPORT.md` — sumar + decizii + stop point.
- `NATIVE_OPERATION_MAPPING.md` + `native_operation_mapping.json` — maparea
  exactă reset/teach/observe/feedback/query/save/reload/inspect pe surse,
  clase, callables, input/output, dependențe, acces HRL/evidence, persistență,
  verificare/recuperare, limitări/gap-uri.
- `schemas/request_envelope.schema.json`,
  `schemas/response_envelope.schema.json`,
  `schemas/payloads.schema.json` — propuneri versionate
  `tril-educational-interface/0.2-proposed`.
- `LEARNER_STATE_CONTRACT.md`, `EXAMINATION_ISOLATION_CONTRACT.md`,
  `EVIDENCE_BOUNDARIES.md`.
- `OPEN_INTERFACE_QUESTIONS.md` — întrebări pentru acordul joint cu evaluatorul.
- `IMPLEMENTATION_GAP_INVENTORY.md` — gap-uri de implementare.
- `REMEDIATION_NEXUS_156A.md` — politica pentru defectul istoric NEXUS-156A
  (fără import funcțional; viitoare implementare în fișier nou versionat).
- `validate_design.py` — validare read-only a documentelor JSON, referințelor
  din inventarele auditurilor și absenței dependenței funcționale NEXUS-156A;
  nu testează conformitatea cu o implementare inexistentă.

## Comanda de validare read-only (opțională, folder nou)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-DESIGN-A\validate_design.py --out .\NEXUS-170-DESIGN-A\runs\design-validation-v1
```

Dacă folderul există, folosește `design-validation-v2`. Trimite
`NEXUS-170-DESIGN-A\runs\design-validation-v1\summary.json` și
`NEXUS-170-DESIGN-A\REPORT.md`.

## Notă

Designul se oprește aici; implementarea cere review joint al contractului și
aprobarea explicită a owner-ului. Defectul istoric `NEXUS-156A/synthesis156a.py`
(SyntaxError unmatched ')' linia 356) rămâne în fișierul vechi read-only și nu
poate fi folosit ca dependență funcțională; orice implementare viitoare care are
nevoie de acel pattern trebuie să creeze un fișier nou corectat, versionat,
validat AST/selfcheck.
