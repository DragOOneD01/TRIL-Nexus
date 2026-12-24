# NEXUS-081R2 pe PowerShell

Rulează din directorul TRIL-Nexus. Comenzile pornesc procese separate și scriu numai în directoare noi sub NEXUS-081R2/runs, cu excepția suitelor istorice de retenție, care își creează rulările noi în directoarele lor versionate. Fiecare rulare produce summary.json, integritatea părinților și report.zip. Controlul fixează seed 81091. Checkpointul selectat este câmpul selected.

## Control până la pasul cumulativ 512

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode train --arm control --until 512
```

## Geometrie și proba pointerului

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode geometry
```

## Reproducerea auditului pe urme salvate

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --mode audit
```

## Intervenție, numai dacă raportul controlului o permite

```powershell
$c = (Read-Host 'Calea summary.json a controlului 081R2').Trim('"'); $arm = Read-Host 'Alege hard-contrast sau role-pointer'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode train --arm $arm --control-report $c
```

## Examen istoric sau examen sintetic nou

```powershell
$p = (Read-Host 'Calea checkpointului selectat pe dev').Trim('"'); $c = Read-Host 'Alege historical sau synthetic'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode exam --cohort $c --checkpoint $p
```

## Examen uman independent

```powershell
$p = (Read-Host 'Calea checkpointului 081R2 selectat pe dev').Trim('"'); $e = (Read-Host 'Calea examenului uman JSONL').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode exam --cohort human --checkpoint $p --independent $e
```

## Retenție nativă

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R2\run.py --device cuda --mode retention
```

### Protocolul de examinare

Alege checkpointul exclusiv pe dev. Rulează separat setul istoric, setul sintetic nou și fișierul independent pe care îl furnizezi. Un JSONL uman are câte un obiect pe linie, cu text, paraphrase, distractor, graph și opțional public, result și family. Folosește schema de transport 081R1 din manifest și formulează cazurile independent. Scorul reverse automat are vocabular de evaluare controlat. Consultă urmele englezești pentru acceptarea umană a realizărilor libere. Nu folosi setul sigilat pentru alegerea checkpointului. Gradele complete cer atât traducere directă exactă, cât și rezultat nativ și realizare fidelă.
