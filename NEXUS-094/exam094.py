"""NEXUS-094 oracle transport preflight, route-separated cold exam and dynamic controls."""

import os
from pathlib import Path
import subprocess
import sys

from cognition094 import CALIBRATION_WIDTH, Contact094, PARENT, PARENT_SHA, clean, inventory
from cognition093 import R1
from corpus091r3 import load, reference, sha, write
from data092r1 import OLD_PREP, legacy_corpus
from evaluate091r4 import EXPECTED_RETENTION, guarded_interpreter, holdout
from language093 import flatten, literal, read_frames, supervised, tokens
from language094 import expanded
from train094 import parent, protected_copy, restore


REGRESSIONS = ('I saluted you',
               'hello',
               'what did you learned so far?',
               'Who are you?',
               'What have you learned so far?',
               'What are you still unable to do?',
               'Can you remember what we were discussing?',
               'I have five red apples and five yellow apples.',
               'I eat two red apples.',
               'How many apples do I have now?',
               'What color are my shoes?',
               'Actually, I ate three red apples, not two.',
               'How many apples do I have now?')


def oracle(frames=(), inventory_ops=()):
    return dict(frames=[list(frame) for frame in frames],
                inventory=[dict(op) for op in inventory_ops], source='oracle_preflight_only')


def preflight(core, base, folder, prepared, emit):
    pre = folder / 'preflight'
    pre.mkdir()
    records = inventory()
    test = Contact094(core, base, pre / 'dialogue', records, route='native')
    first = test.speak('My dial is amber.', oracle([['@assert', '@user', 'dial', 'amber']]))
    cases = [
        ('greeting', 'Good afternoon.', [['@contact', '@open']], [['@contact', '@open']]),
        ('identity', 'Identify the current assistant.', [['@ask', '@self', '@identity']],
         [['@read', '@self', '@identity', 'tril-nexus']]),
        ('competency', 'Tell me about your established abilities.', [['@ask', '@self', '@skills']],
         [['@claim', r['status'], r['id']] for r in records if r['group'] == '@skills']),
        ('limitation', 'Describe your unresolved limits.', [['@ask', '@self', '@limits']],
         [['@claim', r['status'], r['id']] for r in records if r['group'] == '@limits']),
        ('prior_turn', 'Recall that earlier detail.', [['@ask', '@self', '@turn']],
         [['@read', '@user', 'dial', 'amber']]),
        ('correction', 'Correction, my dial is green.', [['@correct', '@user', 'dial', 'green']],
         [['@read', '@user', 'dial', 'green']]),
        ('factual', 'What is my dial?', [['@ask', '@user', 'dial']],
         [['@read', '@user', 'dial', 'green']]),
        ('composed', 'Hello. What are your limits?',
         [['@contact', '@open'], ['@ask', '@self', '@limits']],
         [['@contact', '@open'], *[['@claim', r['status'], r['id']]
                                   for r in records if r['group'] == '@limits']]),
    ]
    events = []
    for label, text, frames, expected in cases:
        got = test.speak(text, oracle(frames))
        events.append(dict(case=label, passed=got['response_frames'] == expected and got['world_unchanged'],
                           event=got))
    inv = {'op': 'init', 'owner': 'i', 'item': 'cups', 'quantity': 12}
    goal = {'op': 'current', 'owner': 'i', 'item': 'cups'}
    test.dialogue.world = [inv]
    result = test.speak('How many cups do I have?', oracle(inventory_ops=[goal]),
                        independent={'objective': goal})
    native = result['inventory_diagnostic']['trial'].get('native', {})
    events.append(dict(case='inventory',
                       passed=native.get('status') == 'EXECUTED' and native.get('answer') == 12,
                       event=result))

    # Dynamic record mutation and empty evidence must not depend on trained weights.
    left = Contact094(core, base, pre / 'mutation-first', [records[0]], route='native')
    right = Contact094(core, base, pre / 'mutation-second', [records[1]], route='native')
    empty = Contact094(core, base, pre / 'empty', [], route='native')
    a = left.speak('which abilities do you have', oracle([['@ask', '@self', '@skills']]))
    b = right.speak('which abilities do you have', oracle([['@ask', '@self', '@skills']]))
    c = empty.speak('which abilities do you have', oracle([['@ask', '@self', '@skills']]))
    a_gold = [['@claim', records[0]['status'], records[0]['id']]]
    b_gold = [['@claim', records[1]['status'], records[1]['id']]]
    events.extend([
        dict(case='mutation_first', passed=a['response_frames'] == a_gold and a['world_unchanged'], event=a),
        dict(case='mutation_second', passed=b['response_frames'] == b_gold and b['world_unchanged'], event=b),
        dict(case='empty_evidence', passed=c['response_frames'] == [['@missing', '@self', '@skills']]
             and c['world_unchanged'], event=c),
    ])

    passed = bool(first['response_frames']) and all(row['passed'] for row in events)

    # Reverse sequence transport is checked on the expanded untrained interface.
    sample = load(prepared / 'study.json')
    import torch
    torch.manual_seed(94003)
    legacy = legacy_corpus()
    model = expanded(parent(core), sample,
                     protected_copy([*legacy['original'], *legacy['mechanical']])).eval()
    wanted = ('social_response', 'identity_response', 'competency_response', 'response',
              'uncertainty', 'clarification', 'assertion', 'correction', 'fact',
              'contrast', 'composed', 'claim_sequence', 'action')
    reverse = []
    with torch.no_grad():
        for family in wanted:
            row = next((item for item in sample if item['family'] == family), None)
            if row is None:
                reverse.append(dict(family=family, present=False, training_pair_transportable=False))
                continue
            raw = ('TRIL: ' + row['text']) if row['speaker'] == 'tril' else row['text']
            forward = supervised(model, tokens(raw), flatten(row['frames']), '@fwd',
                                 model.context(raw))
            backward = supervised(model, flatten(row['frames']), tokens(row['text']), '@rev',
                                  model.context(None))
            realized = model.realize_sequence(row['frames'])
            verified = bool(realized) and model.hypotheses(realized, speaker='tril')['frames'] == row['frames']
            reverse.append(dict(family=family, present=True, target=row['frames'],
                                training_pair_transportable=bool(torch.isfinite(forward)
                                                                 and torch.isfinite(backward)),
                                realized=realized, verified=verified))
    multi = [row for row in reverse if row.get('target') and len(row['target']) > 1]
    passed = passed and all(row['training_pair_transportable'] for row in reverse)
    write(pre / 'summary.json', dict(
        passed=passed, targets=events, reverse=reverse,
        reverse_multi_frame=len(multi),
        reverse_baseline_limitation=('New response primitives have no learned realization in the '
                                     'historical checkpoint; the preflight checks transportability, '
                                     'not learned sequence quality.')))
    emit('PREFLIGHT', passed=passed, oracle_cases=len(events), reverse=reverse)
    if not passed:
        raise RuntimeError(f'Native preflight failed. See {pre / "summary.json"}')


def expected_response(row, records):
    frames = row.get('frames')
    if frames is None:
        return []
    output = []
    for frame in frames:
        tag, *args = frame
        if tag == '@contact':
            output.append([tag, *args])
        elif tag in ('@ask', '@action') and args[0] == '@self' and args[1] == '@identity':
            output.append(['@read', '@self', '@identity', 'tril-nexus'])
        elif tag in ('@ask', '@action') and args[0] == '@self' and args[1] in ('@skills', '@limits'):
            output.extend(['@claim', r['status'], r['id']] for r in records if r['group'] == args[1])
        elif tag in ('@ask', '@action') and args[0] == '@self' and args[1] == '@turn':
            if row.get('_has_prefix'):
                output.append(['@read', '@user', row['key'], row['value']])
            else:
                output.append(['@missing', '@self', '@turn'])
        elif tag in ('@ask', '@action') and args[0] == '@user':
            if row.get('_has_prefix'):
                output.append(['@read', '@user', row['key'], row['value']])
            else:
                output.append(['@missing', '@user', args[1]])
        elif tag == '@correct':
            output.append(['@read', '@user', row['key'], row['changed']])
        elif tag == '@assert':
            output.append(['@read', '@user', row['key'], row['value']])
        else:
            output.append([tag, *args])
    return output


def session(core, base, folder, records, model, route):
    return Contact094(core, base, folder, records, model, route)


def evaluation_cases(core, base, model, rows, folder, route):
    scored = []
    for row in rows:
        family = row['family']
        records = list(inventory())
        if row.get('record'):
            records = [*records, row['record']]
        dialogue = session(core, base, folder / row['id'], records, model, route)
        if family == 'inventory':
            dialogue.dialogue.world = list(row['background'])
            event = dialogue.speak(row['text'])
            predicted = event['hypotheses']['inventory']
            expected_world = [*row['background'], *[op for op in row['operations']
                                                    if op['op'] not in ('initial', 'current')]]
            interpretation = event.get('interpretation') or {}
            native = interpretation.get('native') or {}
            integrated_exact = bool(native.get('status') == 'EXECUTED'
                                    and native.get('answer') == reference(row)
                                    and event.get('verified_world') == expected_world)
            diagnostic_pack = event.get('inventory_diagnostic') or {}
            trial = diagnostic_pack.get('trial') or {}
            diagnostic = trial.get('native') or {}
            diagnostic_exact = bool(diagnostic.get('status') == 'EXECUTED'
                                    and diagnostic.get('answer') == reference(row)
                                    and trial.get('revised') == expected_world)
            raw_exact = predicted == row['operations']
            grounded = bool(raw_exact and (integrated_exact if route == 'integrated'
                                           else diagnostic_exact))
            committed = [list(frame) for frame in (event.get('committed_frames') or [])]
            scored.append(dict(
                id=row['id'], family=family, route=route, ambiguous=False,
                raw_operations=predicted, raw_exact=raw_exact,
                integrated_exact=integrated_exact,
                diagnostic_executed=diagnostic.get('status') == 'EXECUTED',
                diagnostic_exact=diagnostic_exact,
                committed_frames=committed,
                committed_exact=integrated_exact if route == 'integrated' else raw_exact,
                semantic_false_positive=bool(committed),
                abstained=False, justified_abstention=False, unjustified_abstention=False,
                selected_correct_abstention=False,
                historical_executed=False, historical_used=False,
                grounded=grounded, realized=False, meaning=False,
                world_unchanged=bool(event.get('world_unchanged')),
                expected=expected_world, response_frames=[], event=event))
            continue
        prefix_event = None
        if row.get('initial') and (family in ('memory', 'correction', 'turn_recall')
                                   or (family == 'information' and row['frames'][0][0] == '@ask')):
            prefix_event = dialogue.speak(row['initial'])
            row = dict(row, _has_prefix=True)
        event = dialogue.speak(row['text'])
        raw_frames = [list(frame) for frame in (event.get('raw_frames') or [])]
        committed = [list(frame) for frame in (event.get('committed_frames') or [])]
        response_frames = [list(frame) for frame in (event.get('response_frames') or [])]
        selected = (event.get('selected') or {}).get('frames')
        selected = [list(frame) for frame in selected] if selected else None
        interpretation = event.get('interpretation') or {}
        historical_executed = bool(
            interpretation.get('status') in ('EXECUTED', 'EXECUTED_RELATION')
            and interpretation.get('operations'))
        historical_used = event.get('route') != 'frontier_communication'
        gold = row.get('frames')
        if gold is None:
            changed = not bool(event.get('world_unchanged'))
            abstained = not committed and not historical_executed and not changed
            scored.append(dict(
                id=row['id'], family=family, route=route, ambiguous=True,
                raw_frames=raw_frames, committed_frames=committed, selected_frames=selected,
                response_frames=response_frames,
                raw_exact=None, committed_exact=None,
                semantic_false_positive=not abstained, abstained=abstained,
                justified_abstention=abstained, unjustified_abstention=False,
                selected_correct_abstention=False,
                historical_executed=historical_executed, historical_used=historical_used,
                expected=[], meaning=None, grounded=None,
                realized=bool(event.get('realized')),
                world_unchanged=bool(event.get('world_unchanged')),
                commit_mode=event.get('commit_mode'), supported=bool(event.get('supported')),
                prefix_committed=(prefix_event or {}).get('committed_frames'),
                prefix_realized=(prefix_event or {}).get('realized'),
                event=event))
            continue
        expected = expected_response(row, records)
        raw_exact = raw_frames == [list(frame) for frame in gold]
        committed_exact = committed == [list(frame) for frame in gold]
        answered = bool(committed) or historical_executed
        abstained = not answered
        justified = abstained and not raw_exact
        unjustified = abstained and raw_exact
        semantic_false_positive = bool(committed) and not committed_exact
        meaning = response_frames == expected
        realized = bool(event.get('realized'))
        unchanged = bool(event.get('world_unchanged'))
        grounded = bool(committed_exact and meaning and realized and unchanged)
        scored.append(dict(
            id=row['id'], family=family, route=route, ambiguous=False,
            raw_frames=raw_frames, committed_frames=committed, selected_frames=selected,
            response_frames=response_frames,
            raw_exact=raw_exact, committed_exact=committed_exact,
            semantic_false_positive=semantic_false_positive, abstained=abstained,
            justified_abstention=justified, unjustified_abstention=unjustified,
            selected_exact=(selected == [list(frame) for frame in gold]) if selected else False,
            selected_correct_abstention=bool(abstained and selected == [list(frame) for frame in gold]),
            historical_executed=historical_executed, historical_used=historical_used,
            expected=expected, meaning=meaning, realized=realized, grounded=grounded,
            world_unchanged=unchanged, commit_mode=event.get('commit_mode'),
            supported=bool(event.get('supported')),
            prefix_committed=(prefix_event or {}).get('committed_frames'),
            prefix_realized=(prefix_event or {}).get('realized'),
            event=event))
    return scored


def summarize(scored):
    keys = ('raw_semantic', 'committed_semantic', 'grounded', 'semantic_false_positives',
            'abstentions', 'justified_abstentions', 'unjustified_abstentions',
            'selected_correct_abstentions', 'ambiguous_total', 'ambiguous_abstained',
            'ambiguous_false_positives', 'realized', 'meaning', 'world_unchanged',
            'historical_executed', 'historical_used')

    def blank():
        counts = {key: 0 for key in keys}
        counts['total'] = 0
        return counts

    families = {}
    totals = blank()
    for row in scored:
        family = row['family']
        bucket = families.setdefault(family, blank())
        bucket['total'] += 1
        totals['total'] += 1
        if row['ambiguous']:
            for target in (bucket, totals):
                target['ambiguous_total'] += 1
                target['ambiguous_abstained'] += int(bool(row['abstained']))
                target['ambiguous_false_positives'] += int(bool(row['semantic_false_positive']))
                target['semantic_false_positives'] += int(bool(row['semantic_false_positive']))
                target['abstentions'] += int(bool(row['abstained']))
                target['justified_abstentions'] += int(bool(row['justified_abstention']))
                target['unjustified_abstentions'] += int(bool(row['unjustified_abstention']))
                target['selected_correct_abstentions'] += int(bool(row['selected_correct_abstention']))
                target['realized'] += int(bool(row['realized']))
                target['world_unchanged'] += int(bool(row['world_unchanged']))
                target['historical_executed'] += int(bool(row.get('historical_executed')))
                target['historical_used'] += int(bool(row.get('historical_used')))
            continue
        if family == 'inventory':
            for target in (bucket, totals):
                target['raw_semantic'] += int(bool(row['raw_exact']))
                target['committed_semantic'] += int(bool(row['committed_exact']))
                target['grounded'] += int(bool(row['grounded']))
                target['semantic_false_positives'] += int(bool(row['semantic_false_positive']))
                target['world_unchanged'] += int(bool(row['world_unchanged']))
            continue
        mapping = dict(raw_exact='raw_semantic', committed_exact='committed_semantic',
                       grounded='grounded', semantic_false_positive='semantic_false_positives',
                       abstained='abstentions', justified_abstention='justified_abstentions',
                       unjustified_abstention='unjustified_abstentions',
                       selected_correct_abstention='selected_correct_abstentions',
                       realized='realized', meaning='meaning', world_unchanged='world_unchanged')
        for source, target_key in mapping.items():
            value = int(bool(row.get(source)))
            bucket[target_key] += value
            totals[target_key] += value
        for target in (bucket, totals):
            target['historical_executed'] += int(bool(row.get('historical_executed')))
            target['historical_used'] += int(bool(row.get('historical_used')))
    composed = [row for row in scored if row['family'] == 'composed' and not row['ambiguous']]
    multi = dict(total=len(composed),
                 grounded=sum(int(row['grounded']) for row in composed),
                 committed_exact=sum(int(row['committed_exact']) for row in composed),
                 realized=sum(int(row['realized']) for row in composed),
                 complete_frames=sum(int(bool(row.get('response_frames'))
                                         and row.get('response_frames') == row.get('expected'))
                                     for row in composed),
                 coherence=sum(int(bool(row['realized']) and bool(row['meaning']))
                               for row in composed))
    dynamic_rows = [row for row in scored if row['family'] == 'dynamic_claim'
                    and not row['ambiguous']]
    unseen = dict(total=len(dynamic_rows),
                  committed_exact=sum(int(row['committed_exact']) for row in dynamic_rows),
                  grounded=sum(int(row['grounded']) for row in dynamic_rows),
                  realized=sum(int(row['realized']) for row in dynamic_rows),
                  meaning=sum(int(row['meaning']) for row in dynamic_rows))
    return dict(families=families, totals=totals, multi_frame=multi,
                unseen_argument_realization=unseen)


def dynamic(core, base, model, folder, fit_path, emit):
    records = inventory()
    utterance = 'which abilities do you have'
    left = session(core, base, folder / 'mutation-first', [records[0]], model, 'integrated')
    right = session(core, base, folder / 'mutation-second', [records[1]], model, 'integrated')
    empty = session(core, base, folder / 'empty', [], model, 'integrated')
    a, b, c = (dialogue.speak(utterance) for dialogue in (left, right, empty))
    a_gold = [['@claim', records[0]['status'], records[0]['id']]]
    b_gold = [['@claim', records[1]['status'], records[1]['id']]]
    dynamic_record = dict(id='telemetry', description='Dynamic telemetry capability', group='@skills',
                          status='@shown', metric=[1, 1], evidence={'kind': 'dynamic_control'},
                          mechanism='Runtime record mutation', limitations='Synthetic dynamic control',
                          checkpoint=None, conditions='Sealed NEXUS-094 dynamic claim probe')
    mutated = session(core, base, folder / 'dynamic-claim', [*records, dynamic_record], model, 'integrated')
    m = mutated.speak('what are your skills')
    m_gold = [['@claim', r['status'], r['id']] for r in [*records, dynamic_record]
              if r['group'] == '@skills']
    base_skills = session(core, base, folder / 'base-skills', records, model, 'integrated')
    bs = base_skills.speak('what are your skills')
    bs_gold = [['@claim', r['status'], r['id']] for r in records if r['group'] == '@skills']

    def verified(event, expected):
        return (event['response_frames'] == expected and event['realized']
                and event['world_unchanged'])

    q = 'Which value is my marker?'
    scope = folder / 'persistent'
    one = session(core, base, scope, records, model, 'integrated')
    other = session(core, base, folder / 'substitution', records, model, 'integrated')
    received = one.speak('My marker is amber.')
    substituted = other.speak('My marker is oak.')
    old = one.speak(q)
    different = other.speak(q)
    revise = one.speak('I need to correct my marker to cedar.')
    current = one.speak(q)
    receipt = folder / 'restart.json'
    command = [sys.executable, '-u', '-B', str(Path(__file__).with_name('run.py')), '--mode', 'reopen',
               '--fit-dir', str(fit_path), '--device', core.rt.d.type, '--session', str(scope), '--query', q,
               '--out', str(receipt)]
    child = subprocess.run(command, cwd=Path(__file__).resolve().parents[1], check=False)
    reopened = load(receipt) if child.returncode == 0 and receipt.is_file() else {}
    expected = lambda value: [['@read', '@user', 'marker', value]]
    multi = session(core, base, folder / 'multi-frame', records, model, 'integrated')
    composed = multi.speak('hello, what are your limits?')
    composed_gold = [['@contact', '@open'],
                     *[['@claim', r['status'], r['id']] for r in records if r['group'] == '@limits']]
    results = dict(
        competency_mutation=(verified(a, a_gold) and verified(b, b_gold)
                             and a['response'] != b['response']),
        dynamic_claim_mutation=(verified(m, m_gold) and verified(bs, bs_gold)
                                and m['response'] != bs['response']),
        empty_evidence=verified(c, [['@missing', '@self', '@skills']]),
        conversational_substitution=verified(old, expected('amber'))
        and verified(different, expected('oak')),
        correction=verified(current, expected('cedar')) and verified(old, expected('amber')),
        process_restart=bool(reopened) and reopened['pid'] != os.getpid()
        and verified(reopened['event'], expected('cedar')),
        multi_frame_sequence=verified(composed, composed_gold),
        isolation=all(e['world_unchanged'] for e in (a, b, c, m, bs, received, substituted,
                                                     old, different, revise, current, composed)))
    write(folder / 'dynamic.json', dict(
        gates=results, mutation=[a, b, c], dynamic_claim=[bs, m],
        dialogue=[received, substituted, old, different, revise, current],
        multi_frame=composed, restarted=reopened, command=command))
    emit('DYNAMIC', **results)
    return results


def examine(release, core, base, lexical, family, head, folder, fit_path, prepared, emit):
    run = load(fit_path / 'training.json')
    exam_file = prepared / 'exam.json'
    if run['training_pid'] == os.getpid() or sha(exam_file) != run['exam']:
        raise ValueError('Cold exam custody check failed')
    selected = run['selection']
    model, _ = restore(Path(selected['path']), core, selected['sha256'])
    model.eval()
    write(folder / 'custody.json', dict(pid=os.getpid(), training_pid=run['training_pid'],
                                        exam=run['exam'], selection=selected))
    rows = load(exam_file)
    routes = {}
    cases = {}
    for route in ('native', 'integrated'):
        scores = evaluation_cases(core, base, model, rows, folder / f'scenes-{route}', route)
        write(folder / f'independent-exam-{route}.json', scores)
        routes[route] = summarize(scores)
        cases[route] = scores
    write(folder / 'independent-exam.json', dict(routes=routes))

    d = folder / 'dynamic'
    d.mkdir()
    dyn = dynamic(core, base, model, d, fit_path, emit)
    displayed = session(core, base, folder / 'motivating-regressions', inventory(), model, 'integrated')
    write(folder / 'motivating-regressions.json', [displayed.speak(text) for text in REGRESSIONS])

    access = release.run_architecture(core, base, lexical, family,
                                      lambda stage, row: emit(stage, **row), head)
    prior = folder / 'retention'
    prior.mkdir()
    original, advisory = guarded_interpreter(core, model, emit)
    core.interpret = advisory
    try:
        retained = release.old.retention(core, prior)
    finally:
        core.interpret = original
    from metrics092r1 import measure
    old_r4, _ = holdout()
    old_r1 = load(R1 / 'prepared/exam.json')
    language = {}
    baseline = parent(core)
    for label, examples in [('091R4', old_r4), ('092R1', old_r1),
                            ('092', load(OLD_PREP / 'exam.json'))]:
        original_profile = measure(baseline, core, base, examples)
        checked = []
        for row in examples:
            proposal = model.hypotheses(row.get('text') or row['seed'])['inventory']
            checked.append(dict(id=row['id'], expected=row['operations'], predicted=proposal,
                                exact=proposal == row['operations']))
        losses = [r['id'] for r, p in zip(checked, original_profile['cases'], strict=True)
                  if p['predicted'] == p['expected'] and not r['exact']]
        language[label] = dict(parent=original_profile['total']['exact'],
                               current=sum(r['exact'] for r in checked),
                               total=len(checked), regressed=losses)
        write(folder / f'linguistic-retention-{label}.json',
              dict(summary=language[label], cases=checked))

    native_ok = (len(access) == 11 and all(item['passed'] for item in access)
                 and core.unchanged()
                 and all(list(retained[k]) == v for k, v in EXPECTED_RETENTION.items()))
    integrated = routes['integrated']
    native = routes['native']
    general = {k: v for k, v in integrated['families'].items()
               if k not in ('inventory', 'ambiguous')}
    general_total = sum(v['total'] for v in general.values())
    grounded_total = sum(v['grounded'] for v in general.values())
    rate = grounded_total / general_total if general_total else 0.
    scores = cases['integrated']
    isolation = all(row['world_unchanged'] for row in scores if row['family'] != 'inventory')
    native_isolation = all(row['world_unchanged'] for row in cases['native']
                           if row['family'] != 'inventory')
    false_positives = integrated['totals']['semantic_false_positives']
    families_gate = all((v['grounded'] / v['total'] >= .75) for v in general.values() if v['total'])
    multi = integrated['multi_frame']
    unseen = integrated['unseen_argument_realization']
    gates = dict(
        grounded=rate >= .80,
        families=families_gate,
        multi_frame=multi['total'] > 0 and multi['coherence'] / multi['total'] >= .75,
        unseen_argument=unseen['total'] > 0 and unseen['grounded'] / unseen['total'] >= .75,
        dynamic=all(dyn.values()),
        isolation=isolation and native_isolation,
        native_retention=native_ok,
        linguistic_retention=all(not v['regressed'] for v in language.values()),
        semantic_false_positives=false_positives == 0,
        abstention=integrated['totals']['ambiguous_false_positives'] == 0)
    return dict(status='PARTIAL' if native_ok and isolation and rate > 0 else 'FAIL',
                teacher_calls=0, promotion='NONE', human_exam='UNAVAILABLE',
                families=integrated['families'], general_grounded_rate=rate,
                routes=routes, gates=gates, dynamic=dyn, access=access,
                native_retention=retained, linguistic_retention=language,
                semantic_false_positives=false_positives,
                multi_frame=multi, unseen_argument_realization=unseen,
                calibration=dict(threshold=model.calibration_threshold,
                                 width=getattr(model, 'calibration_width', CALIBRATION_WIDTH)),
                unresolved_historical_probe='P6_periodic_conditional remains reported by native retention')
