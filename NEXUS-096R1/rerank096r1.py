"""NEXUS-096R1 fix: literals_present must ignore fixed @tags and check literal args only."""

import rerank096 as _base
from rerank096 import (BASE_C_SHA, FEATURES, TOP_K, Reranker, RerankerTranslator,
                       feature_vector, load_base_c, verify_candidate)
from language093 import flatten, literal, tokens


_original_generate = _base.generate_candidates


def generate_candidates(model, text, speaker='user', top_k=TOP_K):
    candidates = _original_generate(model, text, speaker, top_k)
    raw = ('TRIL: ' + text) if speaker == 'tril' else text
    source = set(tokens(raw))
    for candidate in candidates:
        frames = candidate['frames']
        candidate['literals_present'] = bool(frames) and all(
            (not literal(word)) or word in source for word in flatten(frames))
    return candidates


# Keep the base wrapper's _rows on the corrected candidate generator.
_base.generate_candidates = generate_candidates
