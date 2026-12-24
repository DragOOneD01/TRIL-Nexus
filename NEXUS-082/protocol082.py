"""Public interface shared by the learner and the isolated laboratory."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
VERSION='NEXUS-082'
SEED=82021
BUDGET=3
MAX_HYPOTHESES=6
INITIAL_HYPOTHESES=3
MODES=('fixed','random','native','alien')
ATOMS={row['id']:(row['contract']['port'],row['contract']['direction'])
       for row in json.loads((HERE/'IDEA_ATOMS.json').read_bytes())['atoms']}
NODES=tuple('ABCDEFGHIJKLMNOP')


def read(path):
    return json.loads(path.read_bytes())


def write(path,payload):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(payload,fp,ensure_ascii=False,indent=2,allow_nan=False)


def append(path,payload):
    with path.open('a',encoding='utf-8') as fp:
        fp.write(json.dumps(payload,ensure_ascii=False,allow_nan=False)+'\n')


def receipt_key(arm,world):
    return arm+'/'+world
