"""Independent Phase A grader. Reads references only after predictions are written."""

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CONDITIONS = ('native_original', 'alignment_disabled', 'exact_reinjection',
              'matched_counterfactual', 'cartographic_reconstruction', 'swapped_roles', 'shuffled')


def grade(reference, observed):
    n = len(reference)
    if not n or observed['cases'] != [row['id'] for row in reference]:
        raise ValueError('Native predictions must match the sealed case order')
    expected = {'r6': [row['r6_trace'] for row in reference],
                'frontier': [row['frontier_distance'] for row in reference]}
    verdicts = {}
    for lane, targets in expected.items():
        predictions = observed[lane]
        if lane == 'frontier':
            predictions = {name: row['distance'] for name, row in predictions.items()}
        if set(predictions) != set(CONDITIONS) or any(len(x) != n for x in predictions.values()):
            raise ValueError(f'Incomplete native control records in {lane}')
        correct = {name: [p == g for p, g in zip(value, targets)] for name, value in predictions.items()}
        counts = {name: sum(value) for name, value in correct.items()}
        original, injected, disabled = (correct[key] for key in
                                        ('native_original', 'matched_counterfactual', 'alignment_disabled'))
        preserved = sum(p == q for p, q in zip(predictions['native_original'], predictions['exact_reinjection']))
        regressed = sum(a and not b for a, b in zip(original, correct['exact_reinjection']))
        informative = [a and not b for a, b in zip(original, disabled)]
        changed_appropriately = sum(a and b for a, b in zip(informative, injected))
        conditions = dict(
            reference_95_percent=counts['native_original'] * 100 >= 95 * n,
            exact_behavior_preserved=preserved == n and regressed == 0,
            counterfactual_90_percent=counts['matched_counterfactual'] * 100 >= 90 * n,
            caused_expected_change=changed_appropriately * 100 >= 90 * n,
            compositional_reconstruction_90_percent=counts['cartographic_reconstruction'] * 100 >= 90 * n,
            negative_controls_degrade=all((counts['matched_counterfactual'] - counts[name]) * 100 >= 15 * n
                                          for name in ('swapped_roles', 'shuffled')),
        )
        by_axis = {axis: {name: dict(correct=sum(flags[i] for i in indices), total=len(indices))
                          for name, flags in correct.items()}
                   for axis in sorted({row['kind'] for row in reference})
                   if (indices := [i for i, row in enumerate(reference) if row['kind'] == axis])}
        verdicts[lane] = dict(total=n, correct_by_condition=counts, by_axis=by_axis,
                              exact_behaviors_preserved=preserved, exact_correct_regressed=regressed,
                              informative=sum(informative), expected_causal_changes=changed_appropriately,
                              gates=conditions, gate=all(conditions.values()))
    f_disabled = observed['frontier']['alignment_disabled']['distance']
    verdicts['frontier']['disabled_expected_unreachable'] = sum(
        p == row['frontier_disabled_distance'] for p, row in zip(f_disabled, reference))
    return dict(gate=all(item['gate'] for item in verdicts.values()), lanes=verdicts)


def main(folder):
    manifest = json.loads((HERE / 'dataset_manifest.json').read_bytes())
    reference = (HERE / 'native_reference_labels.json').read_bytes()
    if hashlib.sha256(reference).hexdigest() != manifest['sha256']['native_reference_labels.json']:
        raise ValueError('Sealed native labels were modified')
    prediction = (folder / 'native_predictions.json').read_bytes()
    graded = grade(json.loads(reference), json.loads(prediction))
    graded['predictions_sha256'] = hashlib.sha256(prediction).hexdigest()
    with (folder / 'native_grades.json').open('x', encoding='utf-8') as file:
        json.dump(graded, file, indent=2, allow_nan=False)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
