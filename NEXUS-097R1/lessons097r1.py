"""NEXUS-097R1 prepared splits: generated study, unchanged NEXUS-094R1 dev/exam."""

from collections import Counter

from corpus091r3 import load, sha, write
from data092r1 import OLD_PREP, case as former_case, legacy_corpus
from language094 import tokens
from lessons094 import STATUSES, lesson, probes, reverse_development, surfaces, transportable
import corpus097r1


def prepare(folder):
    folder.mkdir()
    training = corpus097r1.build()
    dev = probes('dev', 6)
    exam = probes('exam', 6)
    reverse_dev = reverse_development()
    for row in [*training, *dev, *exam, *reverse_dev]:
        if not transportable(row):
            raise ValueError(f'Untransportable authored target: {row}')
    train_surfaces = surfaces(training)
    dev_surfaces = surfaces(dev)
    exam_surfaces = surfaces(exam)
    reverse_surfaces = surfaces(reverse_dev)
    if (train_surfaces & (dev_surfaces | exam_surfaces | reverse_surfaces)
            or dev_surfaces & (exam_surfaces | reverse_surfaces)
            or exam_surfaces & reverse_surfaces):
        overlap = (train_surfaces & (dev_surfaces | exam_surfaces | reverse_surfaces)
                   or dev_surfaces & (exam_surfaces | reverse_surfaces)
                   or exam_surfaces & reverse_surfaces)
        raise ValueError(f'Communicative split overlaps a supervised surface: {sorted(overlap)[:2]}')

    old = [*load(OLD_PREP / 'development.json'), *load(OLD_PREP / 'exam.json')]
    corpus = legacy_corpus()
    excluded = {tuple(tokens(r['text'])) for r in [*old, *corpus['original'], *corpus['mechanical']]}
    r1 = OLD_PREP.parents[3] / 'NEXUS-092R1/runs/pilot-v1/prepared/exam.json'
    excluded.update(tuple(tokens(r['text'])) for r in load(r1))
    excluded |= train_surfaces | dev_surfaces | exam_surfaces | reverse_surfaces
    owners = ('Pentora', 'Rivander', 'Sellect', 'Tovinor', 'Undarin', 'Velloren')
    items = ('chisels', 'gaskets', 'wicks', 'washers')
    for i in range(6):
        row = former_case('dev', 4702 + 6 * i + (0, 1, 2)[i % 3], owners, items, set())
        key = tuple(tokens(row['text']))
        if not transportable(row):
            raise ValueError(f'Untransportable inventory exam target: {row["id"]}')
        if key in excluded:
            raise ValueError('Inventory exam surface overlaps historical training or examination')
        excluded.add(key)
        exam.append(dict(row, id=f'094-exam-inventory-{i:02}', family='inventory'))

    dynamic_texts = (
        ('which dynamic abilities are recorded', 'skills'),
        ('what runtime competences are shown', 'skills'),
        ('which added tasks have support', 'skills'),
        ('what new capabilities are documented', 'skills'),
        ('which recorded limits are known', 'limits'),
        ('what added limitations are recorded', 'limits'),
    )
    for i, (text, topic) in enumerate(dynamic_texts):
        key = ('telemetry', 'scheduling', 'diagnosis', 'negotiation', 'forecasting', 'orchestration')[i]
        group = '@' + topic
        status = STATUSES[i % len(STATUSES)]
        record = dict(id=key, description=f'Dynamic {key} capability', group=group, status=status,
                      metric=[1, 1], evidence={'kind': 'dynamic_exam_control'},
                      mechanism='Runtime record mutation', limitations='Synthetic dynamic control',
                      checkpoint=None, conditions='Sealed NEXUS-094 dynamic claim probe')
        row = dict(lesson(text, [['@ask', '@self', group]], family='dynamic_claim'),
                   id=f'094-exam-dynamic_claim-{i:02}', record=record, key=key)
        key_surface = tuple(tokens(row['text']))
        if not transportable(row):
            raise ValueError(f'Untransportable dynamic target: {row}')
        if key_surface in excluded:
            raise ValueError('Dynamic claim exam surface overlaps another partition')
        excluded.add(key_surface)
        exam.append(row)
    if len({tuple(tokens(row['text'])) for row in exam}) != len(exam):
        raise ValueError('Duplicate surface inside the sealed examination')

    paths = {}
    for name, rows in [('study', training), ('development', dev),
                       ('reverse-development', reverse_dev), ('exam', exam)]:
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(sha256=sha(dest), cases=len(rows),
                           families=dict(Counter(r['family'] for r in rows)))
    write(folder / 'seal.json', dict(
        partitions=paths,
        provenance=('NEXUS-097R1 deterministic offline paraphrase corpus; '
                    'development and sealed examination identical to NEXUS-094R1; '
                    'typed inventory targets reused from historical custody'),
        independent_human='UNAVAILABLE'))
