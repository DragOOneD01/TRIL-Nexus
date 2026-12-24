"""NEXUS-102 learned reranker over the frozen NEXUS-100R1 factorized top-k parser.

The base parser weights are read-only.  Candidate features combine parse
margin/rank, bidirectional support gaps, topic agreement/conflict, and isolated
HRL/Frontier grounding + response-realization checks.  A small learned listwise
reranker ranks the top-k set; development calibrates a conflict-aware commit
threshold.  No hardcoded phrase table or test-specific rule is used.
"""

import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from cognition094 import inventory
from corpus091r3 import load, sha
from models100 import TOP_K, generate_candidates
from rerank096 import verify_candidate


BASE_100R1_SHA = '9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688'

FEATURES = (
    'parse_nll', 'template_logprob', 'topic_logprob', 'slot_logprob_mean',
    'template_margin', 'slot_margin_mean', 'n_slots', 'n_topics', 'frame_count',
    'template_rank', 'candidate_rank', 'forward_nll_log', 'reverse_nll_log',
    'support_log', 'support_gap_best', 'support_rank', 'parse_gap_best',
    'distinct_candidates', 'topic_majority_share', 'topic_matches_majority',
    'is_greedy', 'base_threshold_under_count', 'base_conflict',
    'agenda_ok', 'grounded_positive', 'grounded_missing', 'response_frame_count',
    'response_realization_ok', 'response_roundtrip_ok', 'response_reverse_nll_log',
    'response_evidence_count',
)
TOPIC_TOKENS = ('@identity', '@skills', '@limits', '@turn')


def load_base_100r1(core, base_fit_dir):
    """Load the selected NEXUS-100R1 factorized parser read-only."""
    from train100r1 import restore as restore_base
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'factorial-topk':
        raise ValueError('NEXUS-102 requires a TRAINED_DIAGNOSTIC NEXUS-100R1 fit')
    picked = result.get('selection') or {}
    path = Path(picked['path'])
    if sha(path) != BASE_100R1_SHA or picked.get('sha256') != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint is not the expected artifact')
    model, record = restore_base(path, core, BASE_100R1_SHA)
    if record.get('arm') != 'factorial-topk' or record.get('step') != 4096:
        raise ValueError('Base NEXUS-100R1 checkpoint metadata differs')
    model.eval()
    model.requires_grad_(False)
    return model, dict(fit_dir=str(fit), path=str(path), sha256=BASE_100R1_SHA,
                       version=record.get('version'), step=record.get('step'),
                       top_k=int(getattr(model, 'top_k', 8)),
                       calibration_threshold=getattr(model, 'calibration_threshold', None))


def candidate_rows(base_model, text, speaker='user', top_k=TOP_K):
    """Return valid factorized candidates merged with analyze support features."""
    analysis = base_model.analyze(text, speaker=speaker, width=top_k)
    generated = generate_candidates(base_model, text, speaker, top_k=top_k)
    by_stream = {tuple(item['stream']): item for item in generated}
    rows = []
    for row in analysis['candidates']:
        if not row.get('structure_valid'):
            continue
        extra = by_stream.get(tuple(row.get('stream') or []), {})
        if not extra.get('literals_present', True):
            continue
        merged = dict(extra)
        merged.update(row)
        merged['literals_present'] = bool(extra.get('literals_present', True))
        rows.append(merged)
    return rows, analysis


def _frames_key(frames):
    return tuple(tuple(frame) for frame in frames)


def _topics(frames):
    tags = []
    for frame in frames:
        for value in frame:
            if value in TOPIC_TOKENS:
                tags.append(value)
    return tuple(sorted(set(tags)))


def group_context(rows, analysis, base_model):
    supports = [float(row['support']) for row in rows
                if isinstance(row.get('support'), (int, float))
                and math.isfinite(float(row['support']))]
    parse_values = [float(row['parse_nll']) for row in rows
                    if isinstance(row.get('parse_nll'), (int, float))
                    and math.isfinite(float(row['parse_nll']))]
    ordered_support = sorted(supports)
    ordered_parse = sorted(parse_values)
    topic_counts = {}
    for row in rows:
        key = _topics(row['frames'])
        topic_counts[key] = topic_counts.get(key, 0) + 1
    majority_topic = (max(topic_counts, key=topic_counts.get) if topic_counts else None)
    greedy_key = _frames_key(analysis['greedy'].get('frames') or [])
    base_threshold = getattr(base_model, 'calibration_threshold', None)
    under_base = 0
    if base_threshold is not None:
        distinct_under = set()
        for row in rows:
            value = row.get('support')
            if isinstance(value, (int, float)) and math.isfinite(float(value)) \
                    and float(value) <= float(base_threshold):
                distinct_under.add(_frames_key(row['frames']))
        under_base = len(distinct_under)
    return dict(supports=ordered_support, parses=ordered_parse,
                distinct=len({_frames_key(row['frames']) for row in rows}),
                majority_topic=majority_topic, topic_counts=topic_counts,
                greedy_key=greedy_key, base_under=under_base,
                base_conflict=int(under_base > 1),
                total=max(1, len(rows)))


def _log1p(value, cap=10.0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return cap
    if not math.isfinite(number):
        return cap
    return math.log1p(max(0.0, number))


def feature_vector(candidate, verification, context):
    supports = context['supports']
    parses = context['parses']
    support = candidate.get('support')
    support_ok = (isinstance(support, (int, float))
                  and math.isfinite(float(support)))
    support_value = float(support) if support_ok else 1e9
    best_support = supports[0] if supports else support_value
    support_rank = (supports.index(support_value) if support_ok and support_value in supports
                    else len(supports))
    parse_nll = float(candidate.get('parse_nll', 0.0))
    best_parse = parses[0] if parses else parse_nll
    topic_key = _topics(candidate['frames'])
    majority_share = (context['topic_counts'].get(topic_key, 0) / context['total']
                      if context['topic_counts'] else 0.0)
    values = dict(
        parse_nll=parse_nll,
        template_logprob=float(candidate.get('template_logprob', 0.0)),
        topic_logprob=float(candidate.get('topic_logprob', 0.0)),
        slot_logprob_mean=float(candidate.get('slot_logprob_mean', 0.0)),
        template_margin=float(candidate.get('template_margin', 0.0)),
        slot_margin_mean=float(candidate.get('slot_margin_mean', 0.0)),
        n_slots=float(candidate.get('n_slots', 0)),
        n_topics=float(candidate.get('n_topics', 0)),
        frame_count=float(candidate.get('frame_count', len(candidate.get('frames', [])))),
        template_rank=float(candidate.get('template_rank', 0)),
        candidate_rank=float(candidate.get('candidate_rank', 0)),
        forward_nll_log=_log1p(candidate.get('forward_nll', candidate.get('parse_nll'))),
        reverse_nll_log=_log1p(candidate.get('reverse_nll', 10.0)),
        support_log=_log1p(support if support_ok else 10.0),
        support_gap_best=float(support_value - best_support),
        support_rank=float(support_rank),
        parse_gap_best=float(parse_nll - best_parse),
        distinct_candidates=float(context['distinct']),
        topic_majority_share=float(majority_share),
        topic_matches_majority=float(topic_key == context['majority_topic']),
        is_greedy=float(_frames_key(candidate['frames']) == context['greedy_key']),
        base_threshold_under_count=float(context['base_under']),
        base_conflict=float(context['base_conflict']),
        agenda_ok=float(bool(verification['agenda_ok'])),
        grounded_positive=float(bool(verification['grounded_positive'])),
        grounded_missing=float(bool(verification['grounded_missing'])),
        response_frame_count=float(verification['response_frame_count']),
        response_realization_ok=float(bool(verification['response_realization_ok'])),
        response_roundtrip_ok=float(bool(verification['response_roundtrip_ok'])),
        response_reverse_nll_log=_log1p(verification.get('response_reverse_nll',
                                                        float('inf'))),
        response_evidence_count=float(verification['response_evidence_count']),
    )
    return [values[name] for name in FEATURES]


def score_rows(core, base_store, base_model, reranker, mean, std, text,
               speaker='user', folder=None, records=None):
    rows, analysis = candidate_rows(base_model, text, speaker, getattr(base_model, 'top_k', TOP_K))
    if not rows:
        return [], analysis
    records = inventory() if records is None else records
    context = group_context(rows, analysis, base_model)
    scored = []
    for index, item in enumerate(rows):
        verify_folder = Path(folder or Path('.')) / f'v{index}'
        verification = verify_candidate(
            core, base_store, records, text, item['frames'], verify_folder, base_model)
        vector = feature_vector(item, verification, context)
        x = torch.tensor([vector], dtype=torch.float32, device=base_model.device)
        x = (x - mean.to(base_model.device)) / std.to(base_model.device)
        with torch.no_grad():
            score = float(reranker(x).item())
        row = dict(item)
        row.update(verification)
        row['score'] = score
        row['support'] = -score
        row['base_support'] = item.get('support')
        row['forward_nll'] = item.get('forward_nll', item.get('parse_nll'))
        row['reverse_nll'] = item.get('reverse_nll', verification.get('response_reverse_nll'))
        scored.append(row)
    return scored, analysis


class Reranker102(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(width, 32), nn.Tanh(), nn.Linear(32, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


class RerankerTranslator102:
    """Translator-compatible wrapper: frozen 100R1 parser + learned reranker."""

    def __init__(self, base_model, core, reranker, mean, std, top_k, threshold,
                 verification_folder):
        self.base = base_model
        self.core = core
        self.reranker = reranker.to(base_model.device)
        self.mean = mean.to(base_model.device)
        self.std = std.to(base_model.device)
        self.top_k = int(top_k)
        self.calibration_threshold = threshold
        self.calibration = None
        self.calibration_width = self.top_k
        self.verification_folder = Path(verification_folder)

    @property
    def device(self):
        return self.base.device

    def eval(self):
        self.base.eval()
        self.reranker.eval()
        return self

    def train(self, mode=True):
        self.base.train(mode)
        self.reranker.train(mode)
        return self

    def context(self, raw):
        return self.base.context(raw)

    def hypotheses(self, text, speaker='user'):
        return self.base.hypotheses(text, speaker)

    def propose(self, text):
        return self.base.propose(text)

    def realize(self, operations):
        return self.base.realize(operations)

    def realize_sequence(self, frames):
        return self.base.realize_sequence(frames)

    def realize_frames(self, frames):
        return self.base.realize_sequence(frames)

    def frame_nll(self, text, frames, speaker='user'):
        return self.base.frame_nll(text, frames, speaker)

    def reverse_nll(self, frames, text, speaker='user'):
        return self.base.reverse_nll(frames, text, speaker)

    def beam_hypotheses(self, text, speaker='user', width=4):
        return self.base.beam_hypotheses(text, speaker, width)

    def _rows(self, text, speaker='user'):
        base_store = getattr(self.core, 'base_store', None)
        if base_store is None:
            raise ValueError('Core has no base_store for formal verification')
        return score_rows(self.core, base_store, self.base, self.reranker,
                          self.mean, self.std, text, speaker,
                          self.verification_folder / 'verify', inventory())

    def analyze(self, text, speaker='user', width=None):
        rows, analysis = self._rows(text, speaker)
        valid = [row for row in rows if row.get('structure_valid')]
        selected = max(valid, key=lambda row: row['score']) if valid else None
        threshold = self.calibration_threshold
        selected_out = None
        supported = False
        conflict = False
        supported_frames = 0
        if selected is not None:
            selected_out = dict(
                stream=selected['stream'], frames=selected['frames'],
                inventory=selected['inventory'], structure_valid=selected['structure_valid'],
                forward_nll=selected['forward_nll'], reverse_nll=selected['reverse_nll'],
                support=selected['support'], score=selected['score'],
                parse_nll=selected.get('parse_nll'), source='reranker102',
                grounded_positive=selected.get('grounded_positive'),
                response_realization_ok=selected.get('response_realization_ok'),
                response_roundtrip_ok=selected.get('response_roundtrip_ok'))
            if threshold is not None and math.isfinite(selected['support']) \
                    and selected['support'] <= threshold:
                distinct = {_frames_key(row['frames']) for row in valid
                            if math.isfinite(row['support']) and row['support'] <= threshold}
                supported_frames = len(distinct)
                conflict = supported_frames > 1
                supported = not conflict
        candidates_out = [dict(
            stream=row['stream'], frames=row['frames'], inventory=row['inventory'],
            structure_valid=row['structure_valid'], forward_nll=row['forward_nll'],
            reverse_nll=row['reverse_nll'], support=row['support'], score=row['score'],
            parse_nll=row.get('parse_nll'), source='reranker102',
            grounded_positive=row.get('grounded_positive'),
            response_realization_ok=row.get('response_realization_ok'),
            response_roundtrip_ok=row.get('response_roundtrip_ok')) for row in rows]
        greedy = analysis.get('greedy') or dict(stream=[], frames=[], inventory=[],
                                                structure_valid=False)
        return dict(text=text, speaker=speaker, greedy=greedy,
                    candidates=candidates_out, selected=selected_out,
                    threshold=threshold, supported=bool(supported),
                    conflict=bool(conflict), supported_candidates=supported_frames,
                    topk=self.top_k,
                    raw_frames=[list(frame) for frame in (greedy.get('frames') or [])],
                    structure_valid=bool(greedy.get('structure_valid')))
