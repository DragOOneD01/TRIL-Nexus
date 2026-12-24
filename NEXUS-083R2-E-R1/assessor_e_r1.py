"""Custodian-only Phase E scoring. No labels enter prediction processes."""

from collections import defaultdict
import importlib.util
from pathlib import Path
from statistics import median

import torch

from alignment import alias_map, oracle_positions, translated_aliases
from native_bridge import execute, native_bank


def cartography_metrics(rows, submission, traces, slots, bank):
    refs = {row['id']: row for row in rows}
    pairs = {}
    distances = []
    for prediction in submission['predictions']:
        key = prediction['id']
        selection = prediction['selected']
        if selection is None or key not in slots:
            continue
        row = refs[key]
        candidate = prediction['candidates'][selection]
        expected, _ = oracle_positions(row['spans'])
        indices = {tuple(edge): i for i, edge in enumerate(candidate['edges'])}
        aliases = traces[key]['aliases']
        found, truth = [], []
        for edge in expected:
            if edge not in indices:
                break
            alias = translated_aliases(row['tokens'], aliases, edge)
            predicted, original = slots[key][indices[edge]].float(), bank[alias].float()
            distances.append(float(torch.nn.functional.cosine_similarity(predicted, original, dim=0)))
            found.append(predicted)
            truth.append(original)
        if len(found) == len(expected):
            pairs[key] = (torch.stack(found), torch.stack(truth))
    result = defaultdict(list)
    buckets = defaultdict(dict)
    for row in rows:
        buckets[row['group']][row['meaning'], row['form'], row['order']] = row
    counts = defaultdict(int)
    alias_mismatch = defaultdict(int)
    for group in buckets.values():
        for (meaning, form, order), row in group.items():
            checks = []
            if meaning == 0:
                checks.append(('same_form_contrast', (1, form, order)))
            if form == 0:
                checks.append(('paraphrase', (meaning, 1, order)))
            if order == 0:
                checks.append(('clause_order', (meaning, form, 1)))
            for kind, other in checks:
                a, b = row['id'], group[other]['id']
                key = f'{row["axis"]}/{kind}'
                counts[key] += 1
                if a not in pairs or b not in pairs:
                    continue
                names = {name.casefold() for item in (row, group[other]) for edge in item['edges'] for name in edge}
                first, second = traces[a]['aliases'], traces[b]['aliases']
                if any(name not in first or name not in second or first[name] != second[name] for name in names):
                    alias_mismatch[key] += 1
                    continue
                x, y = pairs[a]
                u, v = pairs[b]
                projected, target = u-x, v-y
                nx, ny = float(projected.norm()), float(target.norm())
                difference = float((projected-target).norm())
                result[key].append(dict(
                    cosine=float(torch.nn.functional.cosine_similarity(projected.flatten(), target.flatten(), dim=0))
                    if nx > 1e-6 and ny > 1e-6 else None,
                    absolute_error=difference, relative_error=difference/ny if ny > 1e-6 else None,
                    projected_movement=nx, target_movement=ny,
                    native_slots_changed=int((target.norm(dim=-1) > 1e-6).sum())))

    def summary(observations, key):
        values = [observation[key] for observation in observations if observation[key] is not None]
        return dict(defined=len(values), median=median(values) if values else None)

    metrics = ('cosine', 'absolute_error', 'relative_error', 'projected_movement', 'target_movement',
               'native_slots_changed')
    return dict(bound_edges=len(distances), median_edge_cosine=median(distances) if distances else None,
                fully_bound_cases=len(pairs), comparisons={
                    key: dict(total=total, covered=len(result[key]), excluded_alias_remapping=alias_mismatch[key],
                              **{metric: summary(result[key], metric) for metric in metrics})
                    for key, total in sorted(counts.items())})


def behavior_pairs(rows, predictions):
    by_id = {p['id']: p['native'] for p in predictions}
    grouped = defaultdict(dict)
    for row in rows:
        grouped[row['group']][row['meaning'], row['form'], row['order']] = row
    counts = defaultdict(lambda: dict(total=0, both_correct=0, both_correct_changed=0))
    for group in grouped.values():
        for (meaning, form, order), row in group.items():
            if meaning:
                continue
            other = group[1, form, order]
            first, second = by_id[row['id']], by_id[other['id']]
            for axis in (row['axis'], 'all'):
                data = counts[axis]
                data['total'] += 1
                correct = first == row['behavior'] and second == other['behavior']
                data['both_correct'] += int(correct)
                data['both_correct_changed'] += int(correct and first != second)
    return dict(counts)


def failure_components(rows, submission, scored):
    refs = {row['id']: row for row in rows}
    counts = dict(total=len(rows), edge_occurrences_correct=0, query_occurrences_correct=0,
                  hop_bound_correct=0, scope_correct=0, candidate_missing=0,
                  correct_candidate_not_selected=0, native_failed_after_correct_semantics=0)
    for prediction in submission['predictions']:
        key = prediction['id']
        row, grade = refs[key], scored['cases'][key]
        counts['candidate_missing'] += int(not grade['candidate_present'])
        counts['correct_candidate_not_selected'] += int(grade['candidate_present'] and not grade['semantic_correct'])
        counts['native_failed_after_correct_semantics'] += int(grade['semantic_correct'] and not grade['native_correct'])
        if prediction['selected'] is None:
            continue
        candidate = prediction['candidates'][prediction['selected']]
        edges, query = oracle_positions(row['spans'])
        counts['edge_occurrences_correct'] += int(sorted(map(tuple, candidate['edges'])) == sorted(edges))
        counts['query_occurrences_correct'] += int(tuple(candidate['query'][:2]) == query)
        counts['hop_bound_correct'] += int(candidate['query'][2] == row['query'][2])
        counts['scope_correct'] += int(candidate['complete'] == row['complete'])
    return counts


def assess(rt, args, folder, report, phase_e):
    # Resolve I/O through the explicitly loaded parent entry point.
    D, digest, history = phase_e.D, phase_e.digest, phase_e.history
    private_rows, read, sealed = phase_e.private_rows, phase_e.read, phase_e.sealed
    spec = importlib.util.spec_from_file_location('nexus083d_assessor', D / 'evaluator_private/grade.py')
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    rows = private_rows(args.split, 'reference')
    fit_summary = read(args.fit_dir / 'summary.json')
    checkpoint = sealed(args.fit_dir / 'frozen_alignment.pt', fit_summary['artifact_sha256'])
    artifact_sha = digest(checkpoint)
    native_pairs = set()
    submissions = {}
    for track in ('oracle', 'autonomous'):
        source = args.pred_dir / track
        summary = read(source / 'summary.json')
        if (summary['split'], summary['track'], summary['artifact_sha256'], summary['status'],
            summary['parent_integrity']) != (args.split, track, artifact_sha, 'FROZEN_PREDICTIONS_SAVED', 'UNCHANGED'):
            raise ValueError(f'Unmatched execution receipt for {track}')
        for arm, arm_receipt in summary['arms'].items():
            p = read(sealed(source / f'{arm}_predictions.json', arm_receipt['predictions_sha256']))
            if p['artifact_sha256'] != artifact_sha or not p['track'].startswith(track + '_'):
                raise ValueError('Wrong prediction receipt or track')
            t = read(sealed(source / f'{arm}_native_trace.json', arm_receipt['trace_sha256']))
            slots = (torch.load(sealed(source / f'{arm}_slots.pt', arm_receipt['slots_sha256']),
                                weights_only=True, map_location='cpu')
                     if arm_receipt['slots_sha256'] else {})
            submissions[track, arm] = p, t, slots
            for row in rows:
                aliases = t[row['id']].get('aliases', {})
                native_pairs.update((aliases[a.casefold()], aliases[b.casefold()]) for a, b in row['edges']
                                    if a.casefold() in aliases and b.casefold() in aliases)
        if track == 'autonomous':
            legacy = read(sealed(source / 'legacy081_predictions.json', summary['legacy081']['sha256']))

    exact = {}
    for row in rows:
        aliases = alias_map(row['tokens'], row['spans'].values())
        edges, query = oracle_positions(row['spans'])
        candidate = dict(edges=edges, query=(*query, row['query'][2]), complete=row['complete'])
        pairs = [translated_aliases(row['tokens'], aliases, edge) for edge in edges]
        native_pairs.update(pairs)
        exact[row['id']] = candidate, aliases, pairs
    bank = native_bank(rt, native_pairs)
    exact_predictions = []
    exact_calls = 0
    exact_steps = 0
    for row in rows:
        candidate, aliases, pairs = exact[row['id']]
        native, trace = execute(rt, row['tokens'], candidate, aliases, torch.stack([bank[edge] for edge in pairs]))
        exact_predictions.append(dict(id=row['id'], candidates=[candidate], selected=0, native=native))
        exact_calls += trace['controller_calls']
        exact_steps += trace['steps']
    exact_submission = dict(track='oracle_contextual', predictions=exact_predictions)
    exact_grade = evaluator.grade(exact_submission, rows)

    verdicts, e3 = {}, {}
    for (track, arm), (submission, traces, slots) in submissions.items():
        name = f'{track}/{arm}'
        scored = evaluator.grade(submission, rows)
        scored['native_behavior_contrast'] = behavior_pairs(rows, submission['predictions'])
        scored['failure_components'] = failure_components(rows, submission, scored)
        verdicts[name] = scored
        if slots:
            e3[name] = cartography_metrics(rows, submission, traces, slots, bank)

    legacy_edges = {}
    for row in rows:
        frames = legacy[row['id']]['frames']
        edge = {tuple(str(frame[i]).casefold() for i in (1, 3)) for frame in frames
                if frame[0] == '@edge' and frame[-1] is True}
        ref = {tuple(name.casefold() for name in pair) for pair in row['edges']}
        legacy_edges[row['id']] = dict(directed_edge_set_correct=edge == ref, emitted_edge=bool(edge))
    historical = dict(cases=len(rows), edge_set_correct=sum(x['directed_edge_set_correct'] for x in legacy_edges.values()),
                      emitted_edge=sum(x['emitted_edge'] for x in legacy_edges.values()),
                      reachability='NO_EQUIVALENT_NATIVE_QUERY_IN_081_TRANSPORT')

    preferred = verdicts['oracle/contextual']
    native = preferred['cohorts']['all']['native_correct'] / len(rows)
    delta = preferred['native_behavior_contrast']['all']
    contrast = delta['both_correct_changed'] / delta['total']
    controls = {name: verdicts['oracle/'+name]['cohorts']['all']['native_correct'] / len(rows)
                for name in ('random', 'shuffled', 'address_only', 'ordered_lexical', 'pooled', 'disabled')}
    original = exact_grade['cohorts']['all']['native_correct'] / len(rows)
    gates = dict(original_support=original >= .95, oracle_behavior=native >= .85,
                 oracle_contrast=contrast >= .85,
                 advantage_over_random_and_shuffled=all(native-controls[x] >= .10 for x in ('random', 'shuffled')))
    history.write(folder / 'exact_native_predictions.json', exact_submission)
    history.write(folder / 'native_and_semantic_grades.json', verdicts)
    history.write(folder / 'e3_transformation_consistency.json', e3)
    history.write(folder / 'legacy081_grade.json', historical)
    report.update(status='MEASURED_E1_E2_E3', split=args.split, artifact_sha256=artifact_sha,
                  exact_native_behavior=original, exact_native_controller_calls=exact_calls,
                  exact_native_frontier_steps=exact_steps, oracle_contextual_behavior=native,
                  oracle_same_form_behavior=contrast, oracle_controls=controls,
                  incremental_context_over_address=native-controls['address_only'],
                  legacy081=historical, gate2_components=gates,
                  gate2='PENDING_EXAM' if args.split != 'exam' else
                  'MET_FOR_ORACLE_DIAGNOSTIC' if all(gates.values()) else 'NOT_MET',
                  dependent_phase_f='PENDING_REVIEW')
