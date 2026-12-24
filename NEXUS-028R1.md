# NEXUS-028R1 — interfață consultativă și validare semantică

Direcție aprobată de proprietar. Stare la livrare `IMPLEMENTED_NOT_RUN`. Proprietarul execută testele și decide dacă rezultatul poate fi promovat.

## Rulare

Din rădăcina TRIL-Nexus, comanda de mai jos deschide consola offline după verificările de retenție.

```powershell
& .\.venv-neural\Scripts\python.exe -B .\nexus028r1.py --device cuda --retention
```

- Adaugă `--exam` cu calea unui fișier JSON deținut de tine pentru a rula examenul în locul consolei. Cu `--retention` activ, raportul include și reluarea competențelor istorice.
- Consola primește text, `native:`, `graph`, `english`, `research:`, `study:` și cereri JSON. O cerere JSON poate furniza simultan `text` și `evidence`. Pentru dovadă tipizată, folosește `kind` cu valoarea `math`, `road`, `english` sau `route_cost`. `math` primește `expression`. `road` primește lista direcționată `edges` și capetele `start` și `goal`. `route_cost` adaugă operandul natural `rate`. `english` folosește contractul DR2, cu graf explicit sau cu `roster` și `sentences`.
- Un plan matematic cu `MISSING_VALUE` poate primi valoarea la următoarea tură ca număr natural sau cu prefixul `value:`. O cerere nouă închide planul în așteptare. Planul lingvistic și rezultatul său sunt atribuite propunerii până la confirmarea sensului de către interlocutor.
- `--online` permite achiziția 027R3 în consolă, cu buget de 12 apeluri pentru transportul lingvistic. Folosește o sesiune distinctă pentru probele live. Raportul păstrează proveniența și urmele transportului. Atingerea unei ținte pentru achiziție necesită examinarea surselor și a consecințelor native.
- Bugetul de calcul este de 600 s cu oprire între cazuri sau ture. VM-ul păstrează limitele de 4.000.000 de pași și 15 s per execuție. Citirea și reverificarea amprentelor pentru `runs` se măsoară separat de bugetul de calcul și pot dura pe discuri lente. Pe CUDA, allocatorul PyTorch este limitat la 2 GiB.

## Părinți și stare

- Nucleu integrat 015IR3, rularea `1797421359369708400`, cu formalismul și procedurile dobândite din 015IR2, rularea `1797420763377211800`. Restaurarea folosește `nexus027.restore` și amprentele din manifestele istorice. Cohorta de retenție include HLR, DR2 și Academy, procedurile 015D/E/F și matematica integrată. 027 `1797450315155314800` furnizează reluarea traducerii restrânse și a verbalizării termenilor. Controlul epistemic IR3 este o reluare sintetică.
- Compoziția 021R1, rularea `1797440035396950500`, este reluată cu memoria formală a IR3 prin `--retention`. `route_cost` reutilizează capabilitatea `cost_vm` din 021R1 cu o distanță produsă de Frontier. Textul liber propune contractele restrânse ale interfeței 028. Selectarea generală a obiectivelor lingvistice prin 021R1 rămâne în afara acestei implementări.
- Jurnalele cele mai recente folosite sunt cele din 027R3, rularea `1797510036993933800`, verificate înainte de copiere. Contextul și operandul lipsă sunt urmărite în jurnalul 010 al sesiunii 028R1. Jurnalele sesiunii se scriu în rularea nouă la închiderea consolei.
- Interfața folosește experimental `selected_interface.pt` din 028, rularea `1797511376089154000`, SHA-256 `29fa39c598d916ddeeb9d75d92f7732a60d66039f249b51c9365ccd3da13125d`. Toate ponderile sunt înghețate. Starea interfeței, vocabularul și arborele de părinți sunt verificate înainte de inferență.
- Fiecare rulare creează `runs/NEXUS-028R1-ADVISORY-LANGUAGE/<run_id>/`. `protected_before.json` înregistrează amprentele surselor, curriculumului, rapoartelor, jurnalelor și checkpointurilor locale. Mediile virtuale și cache-urile Python sunt excluse. `summary.json` include rezultatul verificării finale, configurația, amprentele părinților și starea criteriilor. Un examen produce și `exam.jsonl` cu intrări, rezultate și grade. Zero actualizări de ponderi, zero selecție de checkpoint prin examen și zero dependențe noi.

## Formatul examenului independent

Fișierul este un tablou JSON de obiecte cu `id` unic, `group` și `turns`. Fiecare tură conține un obiect `request` cu `text` și opțional `evidence`, plus un obiect `expect` consumat numai de evaluator. `expect` trebuie să includă `status`. Câmpurile suplimentare se compară cu înregistrarea de ieșire. Un caz începe cu un jurnal de sesiune separat. Turele din același caz împart contextul.

| Grup | Ce trebuie verificat |
|---|---|
| `forward_math`, `forward_class`, `forward_road` | Planul complet în `expect.plan` și răspunsul din `expect.native.answer`. Ordinea operațiilor și direcția muchiilor sunt semnificative. Ordinea faptelor și a rezultatelor de clasificare este flexibilă. |
| `reverse`, `bidirectional` | `expect.realization` este o listă de formulări acceptabile. Evaluatorul permite diferențe de capitalizare în cuvintele generate și cere păstrarea exactă a valorilor copiate. `bidirectional` cere și planul complet, și răspunsul nativ. |
| `counterfactual` | Două ture cu aceeași întrebare și premise schimbate, cu planuri și răspunsuri așteptate distincte. Perechea este corectă când ambele ture sunt corecte. |
| `recovery` | Text și dovezi tipizate în aceeași cerere. Verifică `path` egal cu `independent_evidence`, răspunsul nativ și `proposal.plan`, care poate fi `null` dacă propunerea a fost respinsă. |
| `missing` | Prima tură cere un operand și returnează `MISSING_VALUE`. Ultima tură completează valoarea prin `dialogue_operand` și verifică răspunsul nativ. |

Folosește familii de enunțuri și combinații independente de curriculum și de examenul arhivat 028. Include rute accesibile și inaccesibile, permutări de etichete și premise contradictorii. Pentru o rută inaccesibilă, verifică `native.route_state` sau interpretarea nativă, deoarece decoderul numeric se abține de la verbalizarea santinelei Frontier. Atingerea țintei cere 90% pe fiecare grup și cel puțin un caz în fiecare grup. Retenția și integritatea se raportează separat. Achiziția live rămâne un criteriu separat pentru promovare.
