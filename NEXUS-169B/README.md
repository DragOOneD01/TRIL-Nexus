# NEXUS-169B owner run guide

**R169-B — comparație matched pe limbaj real** între:
- referințele istorice Transformer **164B** și **166B** (read-only, fără
  inferență/training Transformer în această rulare);
- modelul nativ istoric de limbaj real **167R2** (păstrat
  `PARTIAL_OR_FAILED`/provenance `UNKNOWN`, read-only);
- lanțul nativ validat curent **L/W/P/C/S/R11 Tier1-4 + R12R1**, care **nu are
  încă un interface validat brut întrebare→răspuns** și raportează cinstit
  `unsupported/abstention` pe fiecare item real (0 răspunsuri, 0 fabricație).

## Ce face

- Verifică aceleași split-uri licențiate ASDiv/MAWPS `salt=NEXUS-158A`
  (dev 233, sealed 271, SVAMP 1000, exposed-50 50), același corpus/licență
  SHA-256, split-uri disjuncte, overlap exposed-50 = 0.
- Reia din artefactele înghețate rândurile per-item ale 164B/166B/167R2
  (doar `question_sha256`, status, `exact_match`, flag-uri extraction și
  agregate; **fără text brut de întrebare**), verifică replay-ul față de
  sumarele stocate și alinierea seturilor de itemi între brațe.
- Calculează tabele pe split-uri + comparații pereche (166B vs 164B, 167R2 vs
  164B, 167R2 vs 166B): câte corecte, both/only, delta e2e și extraction în
  puncte procentuale.
- Înregistrează separat referința nativă pe **structured evidence** 163AR1
  (100% dev/sealed când evidence graph-ul este furnizat) și rezultatele
  sintetice controlate (R12R1/Tier4/R169-A), care **nu** sunt comparații de
  limbaj real.
- Retenție bit-identică L/W/P/C/S/R10/R11 Tier1-4 + R12R1, artefacte
  înghețate SHA-256 neschimbate, lineage/core/checkpoints/native-access/
  retention; fără antrenament/inferență Transformer/rețea/LLM extern;
  `capability_result=FAIL` pentru lanțul curent pe scopul limbaj real brut;
  provenance `VERIFIED`; `promotion=NONE`.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169B\run.py --license-ack --out .\NEXUS-169B\runs\r169b-real-language-v1
```

Dacă folderul există, folosește `r169b-real-language-v2`. După rulare trimite
`NEXUS-169B\runs\r169b-real-language-v1\REPORT.md`.

**Rezultatul așteptat:** pe sealed e2e, 166B conduce (~55.7%), 164B ~51.3%,
167R2 ~20.7%; lanțul curent validat raportează unsupported/abstain pe limbaj
real. Nu e eroare: arată exact unde stăm — gap-ul e la interfața lingvistică
(sinonime/paradigme/engleză brută), nu la aritmetica nativă.
