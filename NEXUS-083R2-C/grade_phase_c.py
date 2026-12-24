"""Separate process for sealed roles, lexical controls, and Academy assessment."""

import hashlib
import json
from pathlib import Path
import sys

import torch

from score_c import evaluate

HERE = Path(__file__).resolve().parent


def grade(folder):
    torch.set_num_threads(1)
    manifest = json.loads((HERE / 'dataset_manifest.json').read_bytes())
    with (folder / 'head_schema.json').open(encoding='utf-8') as file:
        schema = json.load(file)
    findings = {}
    for split, expected in manifest['cases'].items():
        file = HERE / f'{split}_reference.json'
        raw = file.read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest['sha256'][file.name]:
            raise ValueError(f'Modified reference file: {file.name}')
        rows = json.loads(raw)
        if len(rows) != expected:
            raise ValueError(f'Unexpected reference size: {file.name}')
        records = torch.load(folder / f'{split}_activations.pt', map_location='cpu', weights_only=True)
        findings[split] = evaluate(rows, records, schema['roles'].index('ENTITY'),
                                   schema['relations'].index('ARG_OF'))
        del records
    with (folder / 'linguistic_geometry.json').open('x', encoding='utf-8') as file:
        json.dump(findings, file, allow_nan=False, indent=2)


if __name__ == '__main__':
    grade(Path(sys.argv[1]))
