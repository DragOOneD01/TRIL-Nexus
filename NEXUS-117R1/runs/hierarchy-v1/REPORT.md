# NEXUS-117R1 — DIAGNOSTIC

Production promotion — none.
Hierarchical type curriculum (category supervision + ordered training vs direct).
Teacher calls — 0.

## Arm: curriculum

- Training status: `TRAINED_DIAGNOSTIC`; selection parse — `256`; reverse — `256`.
- Cold status: `DIAGNOSTIC`; promotion — `NONE`.
- Parse active: parse 108/120, novel 0/6, constraints 120/120, type_cat 120/120, item_cat 120/120.
- greedy: seen 114/114, novel 0/6, overall 0.9500.
- beam_top_reverse: seen 114/114, novel 0/6, overall 0.9500.
- beam_verified: seen 114/114, novel 0/6, overall 0.9500.
- beam_faithful: seen 78/114, novel 0/6, overall 0.6500.
- beam_oracle: seen 114/114, novel 0/6, overall 0.9500.
- Contract distinct: 7/7; fidelity: 14/14.
- Unseen lexeme probes: active 6/8; teacher 5/8.
- Gates: `{'parse_exact': True, 'novel_parse_exact': False, 'unseen_inflection_parse': True, 'constraints_exact': True, 'arguments': True, 'type_category': True, 'item_category': True, 'realize_greedy': True, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': False, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}`.

## Arm: direct

- Training status: `TRAINED_DIAGNOSTIC`; selection parse — `256`; reverse — `128`.
- Cold status: `DIAGNOSTIC`; promotion — `NONE`.
- Parse active: parse 98/120, novel 6/6, constraints 114/120, type_cat 110/120, item_cat 120/120.
- greedy: seen 95/114, novel 0/6, overall 0.7917.
- beam_top_reverse: seen 97/114, novel 0/6, overall 0.8083.
- beam_verified: seen 104/114, novel 0/6, overall 0.8667.
- beam_faithful: seen 73/114, novel 0/6, overall 0.6083.
- beam_oracle: seen 104/114, novel 0/6, overall 0.8667.
- Contract distinct: 7/7; fidelity: 14/14.
- Unseen lexeme probes: active 6/8; teacher 6/8.
- Gates: `{'parse_exact': True, 'novel_parse_exact': True, 'unseen_inflection_parse': False, 'constraints_exact': True, 'arguments': True, 'type_category': True, 'item_category': True, 'realize_greedy': False, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': False, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}`.

