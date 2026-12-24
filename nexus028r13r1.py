"""NEXUS-028R13R1: Clean non-leaking open-exam revision of NEXUS-028R13.

Reuses nexus028r13.py without modifying any prior versioned file; points OPEN_EXAM to
nexus028r13r1_open_exam.json (unseen social greeting 'greetings friend' instead of
training-set 'hello').
"""

from pathlib import Path
import nexus028r13 as base


base.NAME = 'NEXUS-028R13R1-SPACY-CONTRACT-EPISTEMIC'
base.OPEN_EXAM = Path('nexus028r13r1_open_exam.json')
base.SOURCES = (
    'nexus028r13r1.py', 'nexus028r13.py', 'nexus028r13_contract.py',
    'nexus028r13_model.py', 'nexus028r13_curriculum.py',
)


if __name__ == '__main__':
    raise SystemExit(base.main())
