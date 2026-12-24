"""Separate post-prediction scorer. Runtime receives only the public request schema."""
import json
import re
from collections import Counter
from pathlib import Path
from string import Formatter

from curriculum081 import FORMS, examples
from bridge081 import RELATIONS, parse, stream

SLOTS = {
    '@stock': (str, str, int), '@edge': (str, str, str), '@identity': (str, str),
    '@count': (str, str), '@value': (str, str, int), '@unknown': (),
}


def frames(rows):
    return [tuple(frame) for frame in rows]


def canonical(rows):
    return [tuple(x.casefold() if isinstance(x, str) else x for x in frame) for frame in rows]


def same(left, right):
    return canonical(left) == canonical(right)


def reverse_interpret(text, response=False):
    """Recognize semantically equivalent controlled pilot realizations, with open argument fields."""
    if not text or not re.fullmatch(r'(?:[^.!?]+[.!?]\s*)+', text):
        return None
    clauses = re.findall(r'([^.!?]+)([.!?])', text)
    graph = []
    for clause, terminal in clauses:
        candidates = set()
        for key, patterns in FORMS.items():
            polarity = key[-1] in '+-'
            tag = key[:-1] if polarity else key
            if (tag == '@stock' and response and key.endswith('+')) or (tag == '@value' and not response):
                continue
            if (tag == '@count') != (terminal == '?'):
                continue
            types = SLOTS[tag]
            for pattern in patterns:
                pieces = []
                for literal, index, _, _ in Formatter().parse(pattern):
                    pieces.append(re.escape(literal).replace(r'\ ', r'\s+'))
                    if index is not None:
                        lexical = r'[0-9]+' if types[int(index)] is int else r"[\w]+(?:['’-][\w]+)*"
                        pieces.append(fr'(?P<f{index}>{lexical})')
                found = re.fullmatch(''.join(pieces), clause.strip(), flags=re.IGNORECASE)
                if found:
                    fields = tuple(kind(found[f'f{i}']) for i, kind in enumerate(types))
                    if tag == '@edge' and fields[1].casefold() not in RELATIONS:
                        continue
                    candidates.add((tag, *fields, *((key.endswith('+'),) if polarity else ())))
        if len(candidates) != 1:
            return None
        graph.append(candidates.pop())
    return graph


def edition(independent=None):
    rows = examples('exam', 72)
    rows.extend([
        dict(id='unsupported-ambiguous', family='ambiguous', text='Rowan saw Jordan with a telescope.',
             paraphrase='Jordan and Rowan were seen near a telescope.', distractor='Rowan has 1 telescopes.',
             graph=[('@unknown',)], public=[], result=[], form=None),
        dict(id='unsupported-contradiction', family='contradictory',
             text='Nera has 83 cups. Nera has 97 cups. How many cups does Nera have?',
             paraphrase='83 cups belong to Nera. 97 cups belong to Nera. How many cups belong to Nera?',
             distractor='Nera has 83 cups. Nera has 83 cups. How many cups does Nera have?',
             graph=[('@stock','Nera','cups',83,True),('@stock','Nera','cups',97,True),('@count','Nera','cups')],
             public=[('@stock','Nera','cups',83,True),('@stock','Nera','cups',97,True)], result=[], form=None),
    ])
    if independent:
        with Path(independent).open(encoding='utf-8-sig') as source:
            for index, line in enumerate(source):
                if not line.strip():
                    continue
                row = json.loads(line)
                if not all(isinstance(row.get(key), str) and row[key].strip()
                           for key in ('text', 'paraphrase', 'distractor')):
                    raise ValueError(f'line {index+1} requires text, paraphrase and distractor')
                for key in ('graph', 'public', 'result'):
                    row[key] = frames(row.get(key, []))
                    if row[key]:
                        if parse(stream(row[key])) != row[key]:
                            raise ValueError(f'line {index+1}: invalid {key}')
                if not row['graph']:
                    raise ValueError(f'line {index+1}: graph is required')
                row.update(id=f'human-{index:04d}', family='human/' + row.get('family', 'unspecified'), form=None)
                rows.append(row)
    return rows


def public_cases(rows):
    return [{key: row[key] for key in ('id', 'text', 'paraphrase', 'distractor', 'graph', 'public')} for row in rows]


def score(ref, output, native_reference):
    graph = ref['graph']
    proposal = output['proposal']
    observed = proposal['revised']['frames']
    expected_reverse = output['native_input']
    reverse = output['reverse']
    realized = reverse_interpret(reverse.get('text'), response=bool(expected_reverse and expected_reverse[0][0] == '@value'))
    end_to_end = reverse_interpret(output['answer'].get('text'), response=True)
    first_cycle = reverse_interpret(output['cycle1'].get('text'))
    preliminary = same(proposal['initial']['frames'], graph)
    exact = same(observed, graph)
    open_slots = {'@stock': (1, 2), '@edge': (1, 3), '@identity': (1, 2),
                  '@count': (1, 2), '@value': (1, 2), '@unknown': ()}
    expected_entities = [tuple(frame[i] for i in open_slots[frame[0]]) for frame in graph]
    actual_entities = [tuple(frame[i] for i in open_slots[frame[0]]) for frame in observed]
    expected_qty = [frame[3] for frame in graph if frame[0] in ('@stock', '@value')]
    actual_qty = [frame[3] for frame in observed if frame[0] in ('@stock', '@value')]
    unintended = (Counter(canonical(realized or ())) - Counter(canonical(expected_reverse))) if realized is not None else None
    result = ref['result']
    supported = ref['family'] != 'ambiguous' and not native_reference['diagnostics']
    from bridge081 import effect
    expected_effect = effect(native_reference)
    demonstrable = any(x[0] in ('VERIFIED', 'EXECUTED') for x in expected_effect) and supported
    return dict(preliminary=preliminary, forward=exact, reverse=realized is not None and same(realized, expected_reverse),
                reverse_grammatical_proxy=realized is not None, reverse_uninterpretable=realized is None,
                known_unsupported_additions=sum(unintended.values()) if unintended is not None else None,
                entity_copy=(expected_entities == actual_entities) if any(expected_entities) else None,
                quantity_preserved=(expected_qty == actual_qty) if expected_qty else None,
                cycle1=first_cycle is not None and same(first_cycle, graph),
                cycle2=same(output['cycle2'].get('frames', []), expected_reverse),
                cycle3=(end_to_end is not None and same(end_to_end, result)) if result else None,
                verified_result=(same(proposal['native']['outputs'], result)) if result else None,
                native_behavior=effect(proposal['native']) == expected_effect if demonstrable else None,
                unsupported_commitment=not supported and (
                    bool(proposal['native']['outputs']) or
                    (ref['family'] == 'ambiguous' and proposal['status'] != 'UNRESOLVED')),
                corrected=not preliminary and exact, degraded=preliminary and not exact,
                equivalence=output.get('equivalence'))


def aggregate(rows):
    totals = {}
    for entry in rows:
        for family in ('all', entry['family'], 'construction/' + str(entry['form'])):
            key = entry['arm'] + '/' + family
            bucket = totals.setdefault(key, {})
            for metric, value in entry['grades'].items():
                if value is None:
                    continue
                count = bucket.setdefault(metric, dict(value=0, total=0))
                count['value'] += int(value)
                count['total'] += 1
    return totals
