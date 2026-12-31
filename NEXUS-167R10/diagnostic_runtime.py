"""NEXUS-167R10 integrated L/W/P/C/S diagnostic runtime wrapper.

Dispatches fresh diagnostic public items to the frozen NEXUS-167R9
SemanticRuntime / frozen R8 structure runtime without modifying them:
- D1 lexical unknown word semantics;
- D2 known-word semantic-gap word/structure queries;
- D3 semantic claim verification;
- D4 semantic composition (hierarchy/binds/case variants);
- D5 semantically constrained reconstruction/repair reasoning;
- D6 frozen structural control (R8).
No training, no tuning, no gold access; diagnostic only.
"""


class DiagnosticRuntime:
    def __init__(self, semantic_runtime):
        self.semantic_runtime = semantic_runtime
        self.structure_runtime = semantic_runtime.structure_runtime

    def predict(self, public):
        predictions = {}
        predictions['D1_lexical_unknown'] = {
            item['id']: self.semantic_runtime.resolve_word_semantics(
                item['word'])
            for item in public.get('D1_lexical_unknown', [])}
        d2 = {}
        for item in public.get('D2_semantic_gap', []):
            if 'word' in item:
                d2[item['id']] = (
                    self.semantic_runtime.resolve_word_semantics(
                        item['word']))
            else:
                d2[item['id']] = self.semantic_runtime.compose_semantic(
                    item['structure'])
        predictions['D2_semantic_gap'] = d2
        predictions['D3_semantic_claims'] = {
            item['id']: self.semantic_runtime.verify_claim(
                item['structure'], item['claim'])
            for item in public.get('D3_semantic_claims', [])}
        predictions['D4_semantic_composition'] = {
            item['id']: self.semantic_runtime.compose_semantic(
                item['structure'])
            for item in public.get('D4_semantic_composition', [])}
        d5 = {}
        for item in public.get('D5_semantic_reasoning', []):
            if item.get('kind') == 'reconstruct':
                d5[item['id']] = (
                    self.semantic_runtime.reconstruct_semantic(
                        item['partial'], item['candidates'],
                        item['requirement']))
            else:
                d5[item['id']] = (
                    self.semantic_runtime.repair_semantic(
                        item['observed'], item['candidates'],
                        item['requirement']))
        predictions['D5_semantic_reasoning'] = d5
        predictions['D6_structure_control'] = {
            item['id']: self.structure_runtime.compose(item['structure'])
            for item in public.get('D6_structure_control', [])}
        return predictions


def selfcheck():
    class FakeStructureRuntime:
        def compose(self, node):
            return dict(status='ok', structure=['phrase', [0]])

    class FakeSemanticRuntime:
        structure_runtime = FakeStructureRuntime()

        def resolve_word_semantics(self, word):
            return dict(status='no_commitment')

        def compose_semantic(self, structure):
            return dict(status='ok', semantic=['phrase', [['ent0',
                                                            'entity']]])

        def verify_claim(self, structure, claim):
            return dict(status='ok', verified=True)

        def reconstruct_semantic(self, partial, candidates, requirement):
            return dict(status='ok',
                        semantic=['phrase', [['ent0', 'entity']]])

        def repair_semantic(self, observed, candidates, requirement):
            return dict(status='ok', verification='repaired',
                        semantic=['phrase', [['ent0', 'entity']]])

    runtime = DiagnosticRuntime(FakeSemanticRuntime())
    node = {'kind': 'phrase', 'ref_id': 'rp0', 'tokens': ['wax']}
    predicate = dict(kind='word_type', leaf_ref='rp0', word_index=1,
                     atom='ent0', type='entity')
    predictions = runtime.predict(dict(
        D1_lexical_unknown=[dict(id='d1', word='nope')],
        D2_semantic_gap=[dict(id='d2w', word='gap'),
                         dict(id='d2s', structure=node)],
        D3_semantic_claims=[dict(id='d3', structure=node,
                                 claim=predicate)],
        D4_semantic_composition=[dict(id='d4', structure=node)],
        D5_semantic_reasoning=[
            dict(id='d5r', kind='reconstruct', partial=node,
                 candidates=[node], requirement=predicate),
            dict(id='d5p', kind='repair', observed=node,
                 candidates=[node], requirement=predicate)],
        D6_structure_control=[dict(id='d6', structure=node)]))
    checks = dict(
        d1=bool(predictions['D1_lexical_unknown']['d1']['status']
                == 'no_commitment'),
        d2=bool(predictions['D2_semantic_gap']['d2w']['status']
                == 'no_commitment'
                and predictions['D2_semantic_gap']['d2s']['status']
                == 'ok'),
        d3=bool(predictions['D3_semantic_claims']['d3'].get(
            'verified') is True),
        d4=bool(predictions['D4_semantic_composition']['d4']['status']
                == 'ok'),
        d5=bool(predictions['D5_semantic_reasoning']['d5r']['status']
                == 'ok'
                and predictions['D5_semantic_reasoning']['d5p'].get(
                    'verification') == 'repaired'),
        d6=bool(predictions['D6_structure_control']['d6']['status']
                == 'ok'),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
