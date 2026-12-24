# NEXUS-081R4 pe PowerShell

Rulează din rădăcina TRIL-Nexus. Baseline-ul folosește cele două checkpointuri deja selectate pe dev și predicțiile salvate la examenul R3-R1. Recuperarea folosește numai pachetul public înainte de sigilarea ieșirilor. Pentru comparația completă, rulează recuperarea separat pentru cele două cohorte și cele două checkpointuri. Fiecare comandă se execută pe o singură linie.

## Completează referințele native ale baseline-ului din predicțiile salvate

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device cuda --mode baseline
```

## Diagnostic cu prefix corect și perturbat, pentru un checkpoint

```powershell
$a=Read-Host 'Checkpointul control sau progressive'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device cuda --mode prefix --arm $a
```

## Recuperare controlată sau naturală, toate ablațiile

```powershell
$a=Read-Host 'Checkpointul control sau progressive'; $c=Read-Host 'Cohorta controlled sau natural'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device cuda --mode recovery --arm $a --cohort $c
```

## Restaurare în proces nou, cu aceleași setări

```powershell
$p=(Read-Host 'Calea summary.json a rulării recovery').Trim('"'); $s=Get-Content -Raw -LiteralPath $p | ConvertFrom-Json; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device $s.device --mode restoration --arm $s.translator_arm --cohort $s.cohort --previous $p
```

## Retenția nativă

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --device cuda --mode retention
```

## Reproduce notarea semantică offline a predicțiilor arhivate

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R4\run.py --mode baseline-saved
```

Fiecare rulare scrie summary.json și report.zip într-un folder nou sub NEXUS-081R4/runs. Folosește scorurile controlate pentru mecanism și diferențele pereche din natural pentru generalizare. Rezultatele native și fidelitatea englezei se citesc separat. Nu folosi seturile sigilate pentru schimbarea bugetului sau a algoritmului. Pilotul de învățare este condiționat de câștiguri măsurate și de o versiune separată.
