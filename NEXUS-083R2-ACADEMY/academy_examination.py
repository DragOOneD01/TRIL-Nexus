"""Custodian authoring for a fresh held-out alignment examination."""
import secrets
import uuid

from academy_io import ROOT,HERE,digest,write,read,jsonl,load_module


def seal(folder):
    if folder.exists():
        raise FileExistsError(folder)
    target=folder
    folder=target.with_name(f'{target.name}.pending-{uuid.uuid4().hex}')
    folder.mkdir(parents=True,exist_ok=False)
    public=folder/'public'
    private=folder/'custodian'
    public.mkdir();private.mkdir()
    author=load_module('academy_final_author',ROOT/'NEXUS-083R2-D/evaluator_private/author_dataset.py')
    author.SIZE={'exam':32}
    author.KNOWN='Canter Harkel Solwick Atwell Brookham Colden Daven Fairholt Greenock Healden Jorden Kitwall Manford Northam Pinham Quarry Redhall Winterham'.split()
    author.NOVEL='Wynmoor Canwell Beadlow Castmere Dryden Eldwich Fleeton Glenfield Harrowgate Inwell Kingsmead Lowbury Merrow Norwick Petersham Reedmere Stanton Thirlwell'.split()
    author.STYLES=dict(
        shared=(('{src} grants entry to {dst}.','{dst} receives an exit from {src}.'),
                '{spare} lies outside.', 'Can {start} visit {goal} in {limit} moves?'),
        heldout=(('{src} opens onto {dst}.','{dst} has entry from {src}.'),
                 '{spare} stays separate.', 'At {start}, is {goal} within {limit} hops?'))
    seed=secrets.randbits(96)
    rows,labels,spans=author.build(seed)['exam']
    if len(rows)!=256:
        raise ValueError('Unexpected independent final partition size')
    old={r['text'] for split in ('study','dev','exam') for r in jsonl(ROOT/f'NEXUS-083R2-D/runtime_inputs/{split}.jsonl')}
    if old.intersection(row['text'] for row in rows):
        raise ValueError('Final examination overlaps Phase D')
    for path,table in ((public/'exam.jsonl',rows),(private/'exam_reference.jsonl',labels),
                       (private/'exam_oracle_spans.jsonl',spans)):
        author.write_rows(path,table)
    write(private/'seed.json',dict(seed=seed))
    result=dict(cases=len(rows),groups=32,synthetic=True,sha256={
        path.relative_to(folder).as_posix():digest(path) for path in
        (public/'exam.jsonl',private/'exam_reference.jsonl',private/'exam_oracle_spans.jsonl')})
    write(folder/'seal.json',result)
    folder.rename(target)
    return result
