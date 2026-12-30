# NEXUS-117R2 — DIAGNOSTIC

Production promotion — none.
Hierarchical type curriculum + decomposed faithful realization (base + polarity edit).
Teacher calls — 0.

## Arm: curriculum

- Training status: `TRAINED_DIAGNOSTIC`; selection parse — `256`; composed — `256`.
- Cold status: `DIAGNOSTIC`; promotion — `NONE`.
- Parse active: parse 91/120, novel 6/6, constraints 108/120, type_cat 109/120, item_cat 120/120.
- greedy: seen 79/114, novel 0/6, overall 0.6583.
- beam_top_reverse: seen 78/114, novel 0/6, overall 0.6500.
- beam_verified: seen 88/114, novel 0/6, overall 0.7333.
- beam_faithful: seen 61/114, novel 0/6, overall 0.5083.
- beam_oracle: seen 88/114, novel 0/6, overall 0.7333.
- Contract distinct: 6/7; fidelity: 14/14.
- Unseen lexeme probes: active 5/8; teacher 7/8.
- Gates: `{'parse_exact': False, 'novel_parse_exact': True, 'unseen_inflection_parse': False, 'constraints_exact': True, 'arguments': True, 'type_category': True, 'item_category': True, 'realize_greedy': False, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': False, 'contract_distinct': False, 'contract_fidelity': True, 'historical_unchanged': True}`.

## Arm: direct

- Training status: `TRAINED_DIAGNOSTIC`; selection parse — `256`; composed — `256`.
- Cold status: `DIAGNOSTIC`; promotion — `NONE`.
- Parse active: parse 97/120, novel 6/6, constraints 114/120, type_cat 109/120, item_cat 120/120.
- greedy: seen 89/114, novel 0/6, overall 0.7417.
- beam_top_reverse: seen 93/114, novel 0/6, overall 0.7750.
- beam_verified: seen 103/114, novel 0/6, overall 0.8583.
- beam_faithful: seen 66/114, novel 0/6, overall 0.5500.
- beam_oracle: seen 103/114, novel 0/6, overall 0.8583.
- Contract distinct: 7/7; fidelity: 14/14.
- Unseen lexeme probes: active 6/8; teacher 6/8.
- Gates: `{'parse_exact': True, 'novel_parse_exact': True, 'unseen_inflection_parse': False, 'constraints_exact': True, 'arguments': True, 'type_category': True, 'item_category': True, 'realize_greedy': False, 'realize_beam_faithful': False, 'novel_realize_beam_faithful': False, 'contract_distinct': True, 'contract_fidelity': True, 'historical_unchanged': True}`.

