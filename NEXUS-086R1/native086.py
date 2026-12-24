"""Grounded inventory witnesses and reused native execution."""

import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(ROOT / 'NEXUS-085'))
from native085 import Native, module
import grammar085 as g
from quant086 import DOMAINS, Unresolved, cue, plan_for, propose, schema_examples


BOUNDARY = re.compile(r'(?<=[.!?])\s+|\n+')


class Runtime:
    def __init__(self, device):
        self.native = Native(device)
        self.engine = self.native.engine
        self.rt = self.native.rt
        cognition = module('nexus086_cognition', ROOT / 'NEXUS-080-C-R3/cognition.py')

        class SharedCognition(cognition.Cognitive):
            def __init__(self, engine):
                self.engine, self.rt = engine, engine.rt
                self.cache, self.dispatch = {}, {}

        self.math = SharedCognition(self.engine)
        self.feedback = {}

    def run_plan(self, plan):
        return self.math.run(plan)

    def language(self, text):
        pieces = [dict(text=part.strip()) for part in BOUNDARY.split(text) if part.strip()]
        if not pieces or len(pieces) > 10:
            raise Unresolved('Please provide between one and ten short clauses.')
        return self.native.observe(pieces)

    def interpret(self, text, store, state=(), statement=False):
        try:
            observations = self.language(text)
            established = {value for op in state for value in (op['owner'], op.get('recipient')) if value}
            ops, candidates, errors = propose(observations, store, established)
        except ValueError as exc:
            return dict(status='UNRESOLVED', reason=str(exc), candidates=[]), state
        result = dict(operations=ops, candidates=candidates, tokens=[r['tokens'] for r in observations])
        if errors:
            return dict(result, status='UNRESOLVED', reason=errors[0], issues=errors), state
        try:
            plan, revised = plan_for(ops, state, statement=statement)
        except Unresolved as exc:
            return dict(result, status='UNRESOLVED', reason=str(exc)), state
        if plan is None:
            return dict(result, status='UNRESOLVED', reason='No quantitative question was found.'), state
        execution = self.run_plan(plan)
        return dict(result, plan=plan, status=execution['status'], native=execution), (
            revised if execution['status'] == 'EXECUTED' else state)

    def soft_binding(self, plan):
        """Use native recurrence for one concrete incidence witness, as advisory evidence."""
        r = self.rt.r9
        target = plan['query']['targets'][0]
        endpoint = r.SYMBOLS[target]
        start, middle = r.SYMBOLS[12:14]
        edges = ((start, middle), (middle, endpoint))
        if endpoint not in self.feedback:
            graph = r.r6.Input('086-inventory-incidence', edges, start, 'forward', 2, 'base')
            job = r.Input('086-inventory-incidence', tuple(('R', a, b) for a,b in edges),
                          edges, start, (('R', 'forward'),), start, 'mixed', r.N, 'base')
            try:
                returned, receipt = self.native.parent.reconsider.feedback_route(
                    self.rt, graph, job, {s:s for edge in edges for s in edge}, None, True)
                self.feedback[endpoint] = dict(expected=endpoint, result=returned, trace=receipt)
            except (RuntimeError, ValueError) as exc:
                self.feedback[endpoint] = dict(expected=endpoint, unresolved=str(exc))
        return self.feedback[endpoint]

    def witnesses(self, variants, row):
        epi = self.native.parent.epistemic
        results, codes = [], []
        for variant in variants:
            operation = dict(op=variant['operation'], **{
                role: row['values'][str(position)] if position is not None else row['inherited']
                for role,position in variant['binding'].items()})
            try:
                plan, _ = plan_for([operation], row.get('context', []), statement=True)
            except Unresolved as exc:
                results.append(dict(hypothesis=variant, contradiction=str(exc)))
                codes.append(0)
                continue
            native = self.run_plan(plan)
            result = dict(hypothesis=variant, plan=plan, native=native)
            if native['status'] != 'EXECUTED' and native.get('reason') == 'inventory underflow':
                result['contradiction'] = 'Native inventory bound violated on certified starting amounts'
                codes.append(0)
            elif native['status'] != 'EXECUTED':
                codes.append(epi.ABSTAIN)
            else:
                agrees = all(native[key] == row['observed'][key] for key in ('answer', 'snapshots'))
                codes.append(int(agrees))
                if agrees:
                    result['soft_feedback'] = self.soft_binding(plan)
            results.append(result)
        positions = [i % len(variants) for i in range(8)]
        public = dict(n=[.5]*3, b=[.5]*3, preds=positions,
                      wp=[[codes[i] for i in positions]] + [[epi.ABSTAIN]*8 for _ in range(3)],
                      cards=[dict(certified=True, accuracy=1.)] +
                            [dict(certified=False, accuracy=.5) for _ in range(3)])
        compatible = epi.allowed(public, {0:1})
        survivors = sorted({positions[i] for i in compatible})
        posterior = epi.neural(self.engine.verifier, public, {0:1}, self.rt.d)
        answer = epi.consensus(public, compatible)
        accepted = variants[answer] if answer in survivors and codes[answer] == 1 else None
        return accepted, [variants[i] for i in survivors], dict(
            candidates=results, posterior=posterior, surviving=survivors, selected=accepted)

    def teach(self, rows, induction, emit):
        records = self.native.observe(rows)
        for row, record in zip(rows, records, strict=True):
            tokens = record['tokens']
            expect = row['kind']
            emit('EDUCATION', dict(id=row['id'], text=row['text'], observed=row['observed'],
                                  grounding=row.get('values')))
            context_vec = self.native.context(record, 0, len(tokens))
            if expect == 'frame':
                if tokens[-1] in ('.','?','!'):
                    tokens = tokens[:-1]
                pattern = cue(tokens, {int(p):v for p,v in row['slots'].items()})
                options = schema_examples(row['shape'], pattern)
                acquired, alternatives, receipt = self.witnesses(options, row)
                accepted = acquired is not None
                emit('WITNESS', dict(id=row['id'], **receipt))
            else:
                if len(tokens) != 1:
                    raise ValueError('Atomic evidence requires one cue token.')
                pattern, acquired, accepted = tuple(g.words(tokens)), row['observed'], True
                alternatives = [acquired]
            domain = DOMAINS[expect]
            prior = induction.store.retrieve(domain, pattern)
            induction.add(domain, pattern, row, acquired, context_vec, accepted=accepted,
                          survivors=alternatives)
            current = induction.store.retrieve(domain, pattern)
            corrected = (prior and prior['status'] == current['status'] == 'verified' and
                         prior['binding_constraint'] != current['binding_constraint'])
            status = ('CORRECTED' if corrected else 'ACQUIRED') if current['status'] == 'verified' else (
                'UNRESOLVED' if alternatives else 'REJECTED')
            emit('OPERATION', dict(id=row['id'], cue=pattern, accepted=accepted, disposition=status,
                                   result=current))

    def unchanged(self):
        return (all(self.engine.hash_model(m) == self.rt.before[n] for n,m in self.rt.allmodels.items())
                and self.engine.extra_before == [self.engine.hash_model(m) for m in
                                                 (self.engine.academy.model, self.engine.verifier)])
