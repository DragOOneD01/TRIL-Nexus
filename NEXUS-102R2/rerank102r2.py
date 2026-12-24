"""NEXUS-102R2 reranker device fix: move reranker/mean/std to base model device."""

import rerank102 as _base


def score_rows(core, base_store, base_model, reranker, mean, std, text,
               speaker='user', folder=None, records=None):
    reranker = reranker.to(base_model.device)
    mean = mean.to(base_model.device)
    std = std.to(base_model.device)
    return _base.score_rows(core, base_store, base_model, reranker, mean, std,
                            text, speaker, folder, records)
