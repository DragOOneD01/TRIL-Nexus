# NEXUS-119 — DIAGNOSTIC

Production promotion — none.
Continual language acquisition: new lesson with/without REPLAY; hybrid structural mask; frozen NEXUS-115 baseline.
Teacher calls — 0; total optimizer updates — 512.

## Frozen baseline (NEXUS-115 parse)

- Old dev: 152/160.
- New dev: 118/120.
- Frozen probes: 47/51.

### Frozen probe categories

| Category | Exact | Total | Rate |
|---|---:|---:|---:|
| oov_predicates_seen_entities | 6 | 8 | 0.7500 |
| seen_retention | 13 | 13 | 1.0000 |
| unseen_entities | 15 | 15 | 1.0000 |
| unseen_entities_oov_predicates | 8 | 8 | 1.0000 |
| unseen_inflection_seen_entities | 5 | 7 | 0.7143 |

## Arm: new_only

- Status: `TRAINED_DIAGNOSTIC`; selected step: `0`; old-dev: 152/160; new-dev: 118/120; lost old-dev: 0 (allowed 1).
- Frozen probes: 47/51 (rate 0.9216).

### Probe categories

| Category | Exact | Total | Rate |
|---|---:|---:|---:|
| oov_predicates_seen_entities | 6 | 8 | 0.7500 |
| seen_retention | 13 | 13 | 1.0000 |
| unseen_entities | 15 | 15 | 1.0000 |
| unseen_entities_oov_predicates | 8 | 8 | 1.0000 |
| unseen_inflection_seen_entities | 5 | 7 | 0.7143 |

- Gates: `{'historical_unchanged': True, 'old_dev_loss_within_1pct': True, 'seen_retention_not_worse': True, 'selected_has_real_checkpoint': False}`.

## Arm: replay

- Status: `TRAINED_DIAGNOSTIC`; selected step: `0`; old-dev: 152/160; new-dev: 118/120; lost old-dev: 0 (allowed 1).
- Frozen probes: 47/51 (rate 0.9216).

### Probe categories

| Category | Exact | Total | Rate |
|---|---:|---:|---:|
| oov_predicates_seen_entities | 6 | 8 | 0.7500 |
| seen_retention | 13 | 13 | 1.0000 |
| unseen_entities | 15 | 15 | 1.0000 |
| unseen_entities_oov_predicates | 8 | 8 | 1.0000 |
| unseen_inflection_seen_entities | 5 | 7 | 0.7143 |

- Gates: `{'historical_unchanged': True, 'old_dev_loss_within_1pct': True, 'seen_retention_not_worse': True, 'selected_has_real_checkpoint': False}`.

## Scope note

This is a synthetic continual-learning diagnostic. It uses frozen historical checkpoints as initialization, new synthetic lesson data and read-only frozen probes. It does not modify historical artifacts and does not establish general language competence. Promotion remains NONE.

