# NEXUS-083R2-B · Cartografia relațiilor native

Faza A din rularea `1797796489201550400` a obținut 24/24 pe ambele trasee pentru referință, reinjecție exactă, contrafactual și reconstrucție. Faza B reutilizează hook-urile R6/019R1 și R7/006 ale acelei versiuni. Se verifică raportul fazei A înainte de încărcarea nucleului integrat 015IR3 și 021R1. Ponderile rămân înghețate.

## Setul și condițiile

Sunt sigilate 144 de cazuri: 12 perechi orientate, patru tipuri de schimbare de rol și trei contexte potrivite. Perechile țintă sunt distincte de cele șase folosite în faza A și de țintele de examen ale rulării originale 019R1. Adresele A–P aparțin alfabetului nativ cunoscut. Așadar noutatea privește țintele experimentale, iar expunerea istorică din antrenarea R6 rămâne posibilă. Donorii fiecărui dreptunghi aparțin partiției de studiu 019R1 construite pentru această probă.

| Context | Modificare |
|---|---|
| Bază | Patru muchii, poziția slotului echilibrată după pereche și rol. |
| Reordonare | Aceleași muchii, cu ordinea inversată și slotul mutat. |
| Distractori suplimentari | Două muchii deconectate adăugate la final. Cele patru muchii inițiale își păstrează pozițiile. |

Fiecare context are referință nativă, reinjecție exactă, contrafactual potrivit, reconstrucție 019R1, control fără injecție, roluri inversate și activări amestecate. Muchia țintă lipsește din scaffold, iar adresele obiectivului sunt furnizate de diagnostic. Procesul evaluator citește răspunsurile sigilate după salvarea predicțiilor.

## Măsurători

- **Aditivitate** măsurată prin deplasări pentru sursă, destinație și schimbarea comună. Raportăm cosinusul, norma reziduului și diferența relativă în memoria R6 și în slotul encoderului R7.
- **Sensibilitate la context** măsurată pentru aceeași schimbare, calculată ca diferență între intervenția exactă și scaffold. Comparăm logiturile R6, slotul R7 și adiacența Frontier după reordonare și adăugarea distractorilor.
- **Efect cauzal** măsurat prin traseul complet R6 și distanța Frontier. Reutilizăm pragurile fazei A și le raportăm separat pentru fiecare context și fiecare familie. Raportăm și câte dintre cele 48 de cazuri semantice au rezultat corect în toate cele trei contexte.

Condiția cauzală de reconstrucție trece dreptunghiul R6 prin encoderul nativ R7. Analiza geometrică suplimentară măsoară separat un dreptunghi direct în spațiul encoderului R7. Scorurile din cele șapte brațe rămân distincte de acea măsură geometrică.

## Rulare

Din rădăcina TRIL-Nexus:

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-083R2-B\run.py --device cuda --mode phase-b
```

Rularea folosește loturi de 12 cazuri și produce `native_predictions.json`, `native_grades.json`, `rectangle_geometry.json`, `context_geometry.json`, tensori, `summary.json` și `report.zip` sub un director nou din `NEXUS-083R2-B/runs/`. Rularea integrată aparține proprietarului. Concluziile se limitează la relațiile orientate tipizate ale studiului.
