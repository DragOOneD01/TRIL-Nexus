# NEXUS-084 — Autonomous Linguistic Knowledge Acquisition

The selected construction is the English passive with an explicit agent in a directed relation, as in “Y is supplied by X.” The new partition contains 12 resolvable questions and four insufficient-information controls. Questions vary names, clause position, case, repeated entities, route direction and one- or two-hop limits. The educational handout is based on the British Council's [Passives lesson](https://learnenglish.britishcouncil.org/free-resources/grammar/b1-b2/passives). Its examples use unrelated domains.

The 64 existing Phase E development items containing “is supplied by” were inspected through stored submissions and references. The contextual and ordered lexical arms each proposed and selected the exact interpretation in 0/64. Their native outcomes matched the references in 28/64 and 30/64 respectively. Exact interpretation in that comparison includes directed occurrence pairs, query occurrences, hop limit and coverage. These are stored Phase E results.

## Acquisition boundary

| Existing interface | Supported operation and boundary |
|---|---|
| Academy R13, `nexus076_e1.Context.encode` | Produces frozen contextual token representations. Its interface does not acquire a verified role constraint from a lesson. |
| 015G/H, `nexus015g.Library.import_def` and `nexus015h.organize` | Imports named formal definitions and organizes existing formal goals. A prose grammatical explanation supplies neither a compatible declaration nor an executable binding. |
| 078 and 012R6, `Engine.acquire` and `Engine.investigate` in `NEXUS-078/native.py` | Run an acquisition lifecycle with a supplied scoped expression, four structured scene cards, the existing R/S action catalog and observations over those hypotheses. The evidence interface needs typed candidates and witnesses. It cannot construct an occurrence-level grammatical variable binding from this lesson. |
| 010 and 079, `nexus010.Journal` and `NEXUS-079/address.py` | Round-trip typed records. The address index recognizes a verified scoped expression and its action port. Its record contract cannot represent and reapply a grammatical relationship over novel occurrences. |
| 080, `Planner.examine_raw` in `NEXUS-080/composition.py` | Retrieves acquired occurrence candidates and explicitly leaves unsupported precedence and argument binding unresolved. Its structured planner requires supported action semantics and typed constraints. |
| 083R2-E, `alignment.proposal` and `native_bridge.execute` | The frozen proposal receives Academy features and fit parameters. Optional spans are oracle positions. There is no acquired role-evidence input. Native injection accepts bound candidate slots and a query and executes Frontier. |

The missing operation is **verified acquisition and later contextual application of a relation between grammatical roles and native argument occurrences**. Current APIs cannot construct that representation from a lesson, verify it through native examples and use it to bind previously unseen English occurrences. No linguistic record was committed. The conditions after acquisition and after restart with memory are blocked. The restart without memory arm is unmeasured because there is no acquired condition to ablate.

## Owner-run baseline

The baseline loads the frozen Academy R13 and original native runtime through the 078 engine, uses the Phase E contextual proposal, 007 binding and R7 evidence, and calls the existing Frontier injection on selected candidates. It records exact occurrence-level interpretation, native outcome and their conjunction, with unsupported answers counted separately. The custodian reads the sealed reference after the raw-input subprocess has exited. This separation is by process and file access convention.

The acquisition acceptance target remains at least 10/12 joint exact interpretations and native executions after restart with memory, with zero unsupported answers on four controls. That target is untested. The historical contextual Phase E prediction process recorded 24.844 seconds for its full development batch and comparators. NEXUS-084 uses one arm on 16 inputs with a 240-second subprocess timeout. Its runtime on the owner's GTX 1060 remains unmeasured. No research workload was run during delivery.

From the TRIL-Nexus root:

```powershell
.\.venv-neural\Scripts\python.exe -B .\NEXUS-084\run.py --device cuda
```

The command writes a unique directory under `NEXUS-084/runs/` with the baseline predictions, assessment, summary and compact archive. It makes no writes to the historical implementation or fitted weights.

