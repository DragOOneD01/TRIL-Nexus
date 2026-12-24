"""Raw Academy features and the ordered lexical comparator for later experiments."""

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent


def extract(context, texts, capture=None):
    """Return ordered token tensors without reading references or deriving roles."""
    if capture is None:
        # In the original workspace, reuse the exact Phase C activation hooks.
        source = HERE / 'academy_capture.py'
        if not source.is_file():
            source = HERE.parents[1] / 'NEXUS-083R2-C/academy_capture.py'
        spec = importlib.util.spec_from_file_location('nexus083c_capture', source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        capture = module.capture
    records = capture(context, texts)
    return [dict(tokens=record['tokens'],
                 ordered_lexical=record['stages']['academy.word'],
                 contextual=record['stages']['academy.pass2.norm'],
                 pooled_control=record['pooled'],
                 native_roles=record['fine_roles'],
                 native_relations=record['fine_relations'])
            for record in records]
