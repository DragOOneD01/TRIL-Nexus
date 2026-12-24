# NEXUS-081R3 pe PowerShell

Rulează din rădăcina TRIL-Nexus. Seed-ul implicit este 81091. Pentru replicarea unui contrast, alege același seed alternativ pentru toate brațele și pentru eventualul D. Fiecare comandă se rulează pe o singură linie. Rulările salvează summary.json și report.zip. Traseele native și examenele sunt create numai când rulezi etapele corespunzătoare.

## Sigilează examenul uman înainte de antrenament, dacă ai un JSONL independent

```powershell
$e=(Read-Host 'Calea JSONL uman').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --mode seal-human --independent $e
```

## Antrenează un braț potrivit. Repetă pentru control, decorrelated și progressive

```powershell
$a=Read-Host 'Brațul control, decorrelated sau progressive'; $h=(Read-Host 'Calea human_seal.json, Enter dacă nu ai examen uman').Trim('"'); $s=if($h){@('--human-seal',$h)}; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode train --arm $a @s
```

## Compară rapoartele salvate pentru cele trei brațe

```powershell
$a=(Read-Host 'summary.json control').Trim('"'); $b=(Read-Host 'summary.json decorrelated').Trim('"'); $c=(Read-Host 'summary.json progressive').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --mode compare --study-report $a --study-report $b --study-report $c
```

## Continuă un candidat numai dacă satisface poarta dev

```powershell
$p=(Read-Host 'Checkpointul B sau C selectat pe dev').Trim('"'); $c=(Read-Host 'summary.json al controlului potrivit').Trim('"'); $h=(Read-Host 'Același human_seal.json ca la antrenament, sau Enter').Trim('"'); $s=if($h){@('--human-seal',$h)}; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode train --arm continued --checkpoint $p --control-report $c --until 1024 @s
```

## Geometria completă pe cele patru checkpointuri istorice

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode geometry
```

## Geometria pe candidatul R3

```powershell
$p=(Read-Host 'Checkpointul 081R3').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode geometry --checkpoint $p
```

## Examen istoric sau sintetic

```powershell
$p=(Read-Host 'Checkpointul selectat pe dev').Trim('"'); $c=Read-Host 'Alege historical sau synthetic'; .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode exam --cohort $c --checkpoint $p
```

## Examen uman sigilat înainte de antrenament

```powershell
$p=(Read-Host 'Checkpointul selectat pe dev').Trim('"'); $e=(Read-Host 'Același JSONL uman sigilat').Trim('"'); .\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode exam --cohort human --checkpoint $p --independent $e
```

## Retenție nativă

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --device cuda --mode retention
```

## Reproduce auditul fără inferență sau antrenament

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-081R3\run.py --mode audit
```

### Protocolul examenului

Reține calea human_seal.json afișată în folderul rulării seal-human și transmite-o brațelor primare dacă dorești finalul uman. JSONL-ul independent păstrează schema 081R2 și rămâne separat de exemplele de antrenament. Câmpurile obligatorii sunt text, paraphrase, distractor, graph. Contextul verificabil poate fi furnizat în public. Folosește result pentru rezultat nativ de referință când se aplică. Raportează separat evaluarea manuală a realizărilor inverse pe text liber. Alegerea checkpointului rămâne pe dev. La examen sunt rulate cele cinci condiții R6.
