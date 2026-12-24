import hashlib
from pathlib import Path
from nexus.checkpoint import ROOT,source_hashes as foundation_hashes

def source_hashes():
    hashes=foundation_hashes()
    for path in [*sorted((ROOT/'nexus'/'factorized').glob('*.py')),ROOT/'nexus002.py']:
        hashes[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes
