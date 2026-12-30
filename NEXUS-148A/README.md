# NEXUS-148A owner run guide

**Inventar read-only + protocol pentru primele evaluări externe (GSM8K, apoi
ARC-AGI/LARC). Fără model, fără rețea, fără date de benchmark deschise.**

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-148A\run.py --out .\NEXUS-148A\runs\inventory-v1
```

Dacă folderul există, folosește `inventory-v2`.

## Ce pregătește

- inventar componente + 16 sidecare + baseline reports;
- audit onest competențe vs cerințe GSM8K/LARC (fără solver integrat general);
- protocol: diagnostic hash-fixed din `train` (default 50), `test` sigilat,
  scoring numeric exact, abținere/resurse/logging, rute zero-shot existente
  (NEXUS-090R4 dialogue, NEXUS-136R4 parse probe), fără LLM/internet/tools;
- principiul: **nu antrenăm TRIL ca să treacă testele**; antrenăm competențe
  generale din curriculum independent și publicăm onest stadiul, inclusiv 0%.

Nu am rulat nimic; după rulare trimite `NEXUS-148A\runs\inventory-v1\REPORT.md`.
