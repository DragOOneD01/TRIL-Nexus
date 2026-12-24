# NEXUS-094R2 — formal self-probe

Diagnostic only. No training or weight update. Promotion — none.

Model source — selected-fit (NEXUS-094R1, step 2048)

Totals — {'steps': 20, 'grounding_ok': 20, 'grounding_failed': 0, 'steps_with_response': 18, 'realization_verified': 14, 'realization_roundtrip_ok': 14, 'native_checks': 1, 'native_ok': 1, 'world_unchanged': 20}

| Group | Step | Grounding | Realized | Roundtrip | Native | Response frames | Realization |
|---|---|---:|---:|---:|---|---|---|
| self_inventory | identity | yes | yes | yes | - | [['@read', '@self', '@identity', 'tril-nexus']] | My name is tril-nexus. |
| self_inventory | skills | yes | no | no | - | [['@claim', '@shown', 'inventory'], ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'], ['@claim', '@partial', 'composition']] | Inventory is demonstrated. relations is demonstrated. mathematics is partially demonstrated. composition is demonstrated. composition is demonstrated. |
| self_inventory | limits | yes | no | no | - | [['@claim', '@failed', 'extended-composition'], ['@claim', '@failed', 'new-conversation'], ['@claim', '@unknown', 'open-conversation'], ['@claim', '@unsupported', 'runtime-teacher']] |  |
| self_inventory | turn_without_fact | yes | yes | yes | - | [['@missing', '@self', '@turn']] | I have no evidence about my turn. |
| self_inventory | contact_open | yes | yes | yes | - | [['@contact', '@open']] | Good morning |
| self_inventory | contact_ack | yes | yes | yes | - | [['@contact', '@ack']] | Thanks |
| self_inventory | contact_close | yes | yes | yes | - | [['@contact', '@close']] | See you soon. |
| self_inventory | user_claim_rejected | yes | no | no | - | [] |  |
| fact_lifecycle | assert | yes | yes | yes | - | [['@read', '@user', 'marker', 'amber']] | For your marker, you gave amber. |
| fact_lifecycle | ask | yes | yes | yes | - | [['@read', '@user', 'marker', 'amber']] | For your marker, you gave amber. |
| fact_lifecycle | turn | yes | yes | yes | - | [['@read', '@user', 'marker', 'amber']] | For your marker, you gave amber. |
| fact_lifecycle | conflicting_assert | yes | yes | yes | - | [['@clarify', '@user', 'marker']] | Could you clarify your marker? |
| fact_lifecycle | correct | yes | yes | yes | - | [['@read', '@user', 'marker', 'cedar']] | You reported cedar as your marker. |
| fact_lifecycle | ask_after_correct | yes | yes | yes | - | [['@read', '@user', 'marker', 'cedar']] | You reported cedar as your marker. |
| fact_lifecycle | turn_after_correct | yes | yes | yes | - | [['@read', '@user', 'marker', 'cedar']] | You reported cedar as your marker. |
| mutation_all | skills | yes | no | no | - | [['@claim', '@shown', 'inventory'], ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'], ['@claim', '@partial', 'composition']] | Inventory is demonstrated. relations is demonstrated. mathematics is partially demonstrated. composition is demonstrated. composition is demonstrated. |
| mutation_one | skills | yes | yes | yes | - | [['@claim', '@shown', 'inventory']] | Inventory is demonstrated. |
| mutation_empty | skills | yes | yes | yes | - | [['@missing', '@self', '@skills']] | I have no evidence about my skills. |
| mutation_dynamic | skills | yes | no | no | - | [['@claim', '@shown', 'inventory'], ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'], ['@claim', '@partial', 'composition'], ['@claim', '@shown', 'probe-telemetry']] | Inventory is demonstrated. relations is demonstrated. mathematics is partially demonstrated. composition is demonstrated. composition is demonstrated. composition is demonstrated. |
| native_inventory | current_cups | yes | no | no | EXECUTED | [] |  |

## Formal self-report

- **self_inventory.identity**: frames=[['@read', '@self', '@identity', 'tril-nexus']]; grounding_ok=True; realized=True; text='My name is tril-nexus.'
- **self_inventory.skills**: frames=[['@claim', '@shown', 'inventory'], ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'], ['@claim', '@partial', 'composition']]; grounding_ok=True; realized=False; text='Inventory is demonstrated. relations is demonstrated. mathematics is partially demonstrated. composition is demonstrated. composition is demonstrated.'
- **self_inventory.limits**: frames=[['@claim', '@failed', 'extended-composition'], ['@claim', '@failed', 'new-conversation'], ['@claim', '@unknown', 'open-conversation'], ['@claim', '@unsupported', 'runtime-teacher']]; grounding_ok=True; realized=False; text=''
- **mutation_dynamic.skills**: frames=[['@claim', '@shown', 'inventory'], ['@claim', '@shown', 'relations'], ['@claim', '@shown', 'mathematics'], ['@claim', '@partial', 'composition'], ['@claim', '@shown', 'probe-telemetry']]; grounding_ok=True; realized=False; text='Inventory is demonstrated. relations is demonstrated. mathematics is partially demonstrated. composition is demonstrated. composition is demonstrated. composition is demonstrated.'

## Interpretation

Core formal grounding intact: True. Realization roundtrip intact: False.

A failed grounding row points at the frozen native/grounding interface; a grounding pass with failed realization points at the neural reverse translator. This probe does not diagnose why a training loss failed; it separates the cognitive core from the language interface.
