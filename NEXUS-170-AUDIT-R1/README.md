# NEXUS-170-AUDIT-R1 — Cognitive Educational Interface Inventory (owner run guide)

**Inventar read-only al interfețelor educaționale cognitive**, complementar
pentru `NEXUS-170-AUDIT` (L/W/P/C/S), concentrat exclusiv pe:

- **achiziția prin observații**: R12/R12R1 `DiscoveryRuntime`, `observe_acquire`,
  `evidence_need`, conflict/retragere/restaurare, jurnale/cold reload;
- **HRL/Frontier**: `FrozenFrontierEngine`, `FrontierEvidenceSelector`,
  `LocalRelationalSelector`, candidate-local anchors/goals/relations, hash-uri
  checkpoint și configurație înghețată;
- **formularea și verificarea ipotezelor**: `HypothesisGenerator`,
  `ObservableVerifier`, separarea generator/selector/verificator; referințe
  144B/145B/156A/152B;
- **feedback, contradicții, recuperare**: statusuri R12, retragere,
  `evidence_need`, acces/reconsiderare nativ 090R1, runtime/evidence/dialogue
  090R4;
- **persistența și izolarea stării elevului**: jurnal R12, cold-reload child
  fără gold, isolare per runtime/folder, checkpoint-uri înghețate, memorie
  episodică `nexus010` ca referință.

## Ce face

- Verifică sumarele înghețate R12R1 / audit169 / R169-A, cele 63 de hash-uri
  de artefacte părinte înregistrate de R12R1 și hash-urile celor 4 checkpoint-uri
  HRL față de `hrl_config.checkpoint_hashes`.
- Extrage static AST clasele/metodele/funcțiile/semnăturile și SHA-256 pentru
  componentele cognitive inventariate; nu importă și nu execută module din
  proiect; fără antrenament/inferență/rețea.
- Scrie livrabilul principal
  **`COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md`**, plus
  `INTERFACE_INVENTORY.json`, `REUSE_MATRIX.json`, `REUSE_MATRIX.md`,
  `REPORT.md`, `summary.json`, `manifest.json`.
- Documentează golurile onest: R169-A a arătat limitele R12 pe multi-eveniment,
  context, remapare, construcții noi și type guards; conflictul R12 păstrează
  commitment-ul vechi; HRL e înghețat dar auditul extern Phase 7A arată
  reachability echivalent BFS și mai lent; nu există încă izolare multi-elev/
  sesiune/merge.

## Comanda (o linie, folder nou)

Din `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-AUDIT-R1\audit.py --out .\NEXUS-170-AUDIT-R1\runs\audit-r1-v1
```

Dacă folderul există, folosește `audit-r1-v2`. După rulare trimite
`NEXUS-170-AUDIT-R1\runs\audit-r1-v1\COGNITIVE_EDUCATIONAL_INTERFACE_INVENTORY.md`.
