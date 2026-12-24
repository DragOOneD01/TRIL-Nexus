"""Independent grader. Public questions precede release of labels and typed references."""
import json
from pathlib import Path
import sys

# The grader runs as a standalone script. Inherit no project imports from
# the candidate process and resolve historical modules from the repository.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import curriculum


def main():
    accepted=curriculum.held_out()
    excluded={' '.join(row['text'].casefold().split()) for row in curriculum.historical()+accepted}
    if len(sys.argv)>1:
        file=Path(sys.argv[1])
        human=[]
        for i,line in enumerate(file.read_text(encoding='utf-8-sig').splitlines()):
            if not line.strip():
                continue
            row=json.loads(line)
            if set(row)!={'question','expected_integer'} or type(row['expected_integer']) not in (int,type(None)):
                raise ValueError('JSONL requires question and expected_integer (int or null)')
            key=' '.join(row['question'].casefold().split())
            if not key or key in excluded:
                raise ValueError(f'Empty or non-independent question at line {i+1}')
            excluded.add(key)
            human.append(dict(id=f'independent-{i+1}',text=row['question'],expected=row['expected_integer'],
                              family='independent-language'))
        if not human:
            raise ValueError('Independent file contains no exam questions')
        accepted+=human
    sealed=False
    for line in sys.stdin:
        try:
            op=json.loads(line)['op']
            if op=='public' and not sealed:
                result=[{k:row[k] for k in ('id','text')} for row in accepted]
            elif op=='seal' and not sealed:
                sealed=True
                result=True
            elif op=='grade' and sealed:
                result=accepted
            else:
                raise ValueError('Exam API was called out of order')
            print(json.dumps(dict(reply=result)),flush=True)
        except (ValueError,KeyError) as exc:
            print(json.dumps(dict(error=str(exc))),flush=True)


if __name__=='__main__':
    main()

