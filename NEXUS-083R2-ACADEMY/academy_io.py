"""Versioned file and historical dependency boundary."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(1, str(ROOT))
VERSION = HERE.name


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(2**20), b''):
            h.update(data)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)


def jsonl(path):
    with path.open(encoding='utf-8') as f:
        return [json.loads(row) for row in f if row.strip()]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def protect():
    pins = {}
    for source in (HERE/'parent_manifest.json', ROOT/'NEXUS-083/parent_manifest.json'):
        pins.update({ROOT/name: sha for name, sha in read(source)['artifacts'].items()})
    for path, sha in pins.items():
        if not path.is_file() or digest(path) != sha:
            raise ValueError(f'Protected dependency mismatch: {path}')
    return pins


def check(pins):
    if any(not p.is_file() or digest(p) != sha for p, sha in pins.items()):
        raise RuntimeError('A protected historical artifact changed')


def old_e():
    folder = ROOT/'NEXUS-083R2-E'
    sys.path.insert(1, str(folder))
    return load_module('academy_historical_phase_e', folder/'run.py')
