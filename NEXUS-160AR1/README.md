# NEXUS-160AR1 owner run guide

Fix pentru două rezultate false din auditul 160A (erori în scriptul de audit, nu
în repository):
- `nexus021r1.CATALOG` e atribuire top-level și nu era numărată de scanner →
  acum e recunoscută;
- flag-urile seq2seq ale succesorilor erau căutate în dicționarul greșit →
  acum `TransformerDecoderLayer` e detectat corect în 149C/149FR1.

Concluziile 160A rămân aceleași: 136R4 = 100% cold exam (4 arm-uri);
`Factor136` = transformer encoder + `ConceptMemory` + pointer queries +
`HRLAdapter`, fără decoder; 144B = buclă diagnostic frozen direct-frozen, 0
training; 145B-R1/146R2 = PASS/VERIFIED; 149+ = CharMathSeq2Seq seq2seq;
158/159 = plafon ~70% dev / ~12% SVAMP.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-160AR1\audit160a.py --out .\NEXUS-160AR1\runs\arch-audit-v1
```

Dacă folderul există, folosește `arch-audit-v2`. Read-only; după rulare trimite
`NEXUS-160AR1\runs\arch-audit-v1\REPORT.md`.
