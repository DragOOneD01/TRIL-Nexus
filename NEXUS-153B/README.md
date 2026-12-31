# NEXUS-153B owner run guide

**Baseline zero-shot pe limbaj real — SVAMP (MIT, 1000 probleme reale).**
Fără antrenament, fără tuning pe evaluare, fără GSM8K, fără LLM extern.

## Ce face

- verifică SVAMP.json față de manifestul 153A (hash, licență MIT, zero overlap
  cu prior sintetic și cele 50 diagnostice expuse);
- rulează pipeline-ul frozen:
  - 152C evidence extractor din întrebarea brută → graf de dovezi prezis;
  - 151 slot model beam candidați → 152B justificator J1–J8 pe dovezile
    prezise → acceptă doar `JUSTIFIED` + execuție nativă;
- raportează onest: corecte, greșite, abțineri active, rată schema validă
  extragere, per-Type, context top-candidat brut;
- NU antrenează pe SVAMP și NU folosește foldurile CSV ASDiv/MAWPS din repo-ul
  SVAMP; cele 50 diagnostice GSM8K nu sunt folosite; testul oficial e sigilat.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153B\run.py --device cuda --out .\NEXUS-153B\runs\svamp-baseline-v1
```

Dacă folderul există, folosește `svamp-baseline-v2`. `--limit N` doar pentru
smoke (gate-ul full-sealed eval va fi false). După rulare trimite
`NEXUS-153B\runs\svamp-baseline-v1\REPORT.md`.
