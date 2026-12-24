"""Independent grader of sealed, paired contexts using the Phase A criteria."""

import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'NEXUS-083R2'))
from grade_phase_a import grade

CONTEXTS = ('base', 'reordered', 'extra_distractors')


def grade_contexts(labels, predictions):
    split = {}
    indices = {}
    for context in CONTEXTS:
        indices[context] = {row['semantic_key']: i for i, row in enumerate(labels)
                            if row['context'] == context}
        selected = sorted(indices[context].values())
        observed = dict(cases=[predictions['cases'][i] for i in selected],
                        r6={name: [values[i] for i in selected]
                            for name, values in predictions['r6'].items()},
                        frontier={name: dict(distance=[values['distance'][i] for i in selected])
                                  for name, values in predictions['frontier'].items()})
        split[context] = grade([labels[i] for i in selected], observed)
    keys = set(indices['base'])
    if any(set(index) != keys for index in indices.values()) or len(labels) != len(keys) * len(CONTEXTS):
        raise ValueError('Missing or unbalanced matched contexts')

    lanes = {'r6': predictions['r6'], 'frontier': {name: value['distance']
                                                  for name, value in predictions['frontier'].items()}}
    target = {'r6': 'r6_trace', 'frontier': 'frontier_distance'}
    robust = {}
    for lane, arms in lanes.items():
        robust[lane] = {}
        for name, output in arms.items():
            groups = [[indices[context][key] for context in CONTEXTS] for key in sorted(keys)]
            all_correct = sum(all(output[i] == labels[i][target[lane]] for i in group) for group in groups)
            invariant = sum(all(output[i] == output[group[0]] for i in group[1:]) for group in groups)
            robust[lane][name] = dict(total=len(keys), all_contexts_correct=all_correct,
                                      same_prediction_all_contexts=invariant)
    return dict(pooled=grade(labels, predictions), by_context=split, matched_robustness=robust,
                criteria_met_in_every_context=all(row['gate'] for row in split.values()))


def main(folder):
    manifest = json.loads((HERE / 'dataset_manifest.json').read_bytes())
    expected = (HERE / 'native_reference_labels.json').read_bytes()
    if hashlib.sha256(expected).hexdigest() != manifest['sha256']['native_reference_labels.json']:
        raise ValueError('Sealed Phase B labels were modified')
    prediction = (folder / 'native_predictions.json').read_bytes()
    result = grade_contexts(json.loads(expected), json.loads(prediction))
    result['predictions_sha256'] = hashlib.sha256(prediction).hexdigest()
    with (folder / 'native_grades.json').open('x', encoding='utf-8') as file:
        json.dump(result, file, indent=2, allow_nan=False)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
