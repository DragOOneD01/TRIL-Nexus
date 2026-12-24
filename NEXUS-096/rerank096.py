"""NEXUS-096 candidate generation, HRL/Frontier verification features and learned reranker.

The base hypothesis generator is the NEXUS-095R1 arm-C modular parser, loaded
read-only.  No translator weights are trained here.  Candidate features are
separated into parse confidence, isolated formal grounding/verification and
response realization confidence.  The reranker is a small learned model; no
phrase table or hardcoded threshold by surface form is used.
"""

import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from cognition094 import Contact094, inventory
from corpus091r3 import load, sha
from language093 import flatten, literal, read_frames, tokens
from learner091r2 import parse as old_inventory
from models095 import TranslatorC


BASE_C_SHA = '7e91a0cbef316aab1322ffd72552cb1312184779a8147dadabd7f5223431cc78'
TOP_K = 4

FEATURES = (
    'parse_nll', 'template_logprob', 'slot_logprob_mean', 'template_margin',
    'slot_margin_mean', 'n_slots', 'frame_count', 'template_rank',
    'structure_valid', 'literals_present', 'agenda_ok', 'grounded_positive',
    'grounded_missing', 'response_frame_count', 'response_realization_ok',
    'response_roundtrip_ok', 'response_reverse_nll_log', 'response_evidence_count',
)


def load_base_c(core, base_fit_dir):
    """Load the selected NEXUS-095R1 arm-C checkpoint read-only."""
    from train095r1 import restore
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'C':
        raise ValueError('NEXUS-096 requires a TRAINED_DIAGNOSTIC arm-C fit')
    picked = result.get('selection') or {}
    path = Path(picked['path'])
    if sha(path) != BASE_C_SHA or picked.get('sha256') != BASE_C_SHA:
        raise ValueError('Base arm-C checkpoint is not the expected NEXUS-095R1 artifact')
    model, record = restore(path, core, BASE_C_SHA)
    if record.get('arm') != 'C' or record.get('step') != 2048:
        raise ValueError('Base arm-C checkpoint metadata differs')
    model.eval()
    return model, dict(fit_dir=str(fit), path=str(path), sha256=BASE_C_SHA,
                       version=record.get('version'), step=record.get('step'))


def generate_candidates(model, text, speaker='user', top_k=TOP_K):
    """Generate top-k learned parser candidates with separate parse features."""
    raw = ('TRIL: ' + text) if speaker == 'tril' else text
    source = tokens(raw)
    if not source or len(source) >= 64:
        return []
    words, template_logits, ptr_logits = model.parser_logits(
        source, '@fwd', model.context(raw))
    logp_template = F.log_softmax(template_logits, dim=-1)
    logp_ptr = F.log_softmax(ptr_logits, dim=-1)
    k = min(top_k, len(model.templates))
    values, indices = torch.topk(logp_template, k)
    template_margin = (float(template_logits[indices[0]] - template_logits[indices[1]])
                       if k > 1 else 10.0)
    candidates = []
    seen = set()
    for rank, (tid_tensor, value_tensor) in enumerate(zip(indices, values)):
        tid = int(tid_tensor)
        template = model.templates[tid]
        output, slot_logps, slot_margins, slot = [], [], [], 0
        for token in template:
            if token == '@slot':
                pointer = ptr_logits[slot]
                position = int(pointer.argmax())
                output.append(words[position] if 0 <= position < len(words) else '@unk')
                slot_logps.append(float(logp_ptr[slot, position]))
                if pointer.numel() > 1:
                    top2 = torch.topk(pointer, 2).values
                    slot_margins.append(float(top2[0] - top2[1]))
                else:
                    slot_margins.append(10.0)
                slot += 1
            else:
                output.append(token)
        key = tuple(output)
        if key in seen:
            continue
        seen.add(key)
        frames = read_frames(output)
        structure_valid = bool(frames) and read_frames(flatten(frames)) == frames
        literals_present = bool(frames) and all(
            literal(word) and word in source for word in flatten(frames))
        n_slots = len(slot_logps)
        parse_nll = -(float(value_tensor) + sum(slot_logps)) / (1 + n_slots)
        candidates.append(dict(
            frames=frames, stream=output, inventory=old_inventory(output),
            template_id=tid, template_rank=rank,
            parse_nll=float(parse_nll), template_logprob=float(value_tensor),
            slot_logprob_mean=(float(sum(slot_logps) / n_slots) if n_slots else 0.0),
            template_margin=template_margin,
            slot_margin_mean=(float(sum(slot_margins) / len(slot_margins))
                              if slot_margins else 10.0),
            n_slots=n_slots, frame_count=len(frames),
            structure_valid=structure_valid, literals_present=literals_present))
    return candidates


def verify_candidate(core, base, records, text, frames, folder, model):
    """Isolated formal grounding + response realization features (no disk writes)."""
    defaults = dict(agenda_ok=False, response_frames=[], grounded_positive=False,
                    grounded_missing=False, response_frame_count=0,
                    response_realization_ok=False, response_roundtrip_ok=False,
                    response_reverse_nll=float('inf'), response_evidence_count=0)
    if not frames:
        return defaults
    contact = Contact094(core, base, folder, records, model=None, route='native')
    agenda = contact.core.agenda(len(frames))
    order = agenda.get('order', []) if agenda else []
    seen = set(tokens(text))
    response, proofs = [], []
    for index, frame in enumerate(frames):
        if index not in order:
            proofs.append(dict(index=index, reason='not_authorized'))
            continue
        grounded, proof = contact.grounded(frame, text, seen)
        response.extend(grounded)
        proofs.append(dict(index=index, objective=frame, **proof))
    response = [list(frame) for frame in response]
    grounded_positive = any(frame[0] not in ('@missing', '@clarify') for frame in response)
    grounded_missing = bool(response) and all(
        frame[0] in ('@missing', '@clarify') for frame in response)
    evidence_count = sum(1 for proof in proofs if proof.get('evidence') is not None)
    text_out = model.realize_sequence(response) if response else ''
    roundtrip = (model.hypotheses(text_out, speaker='tril')['frames']
                 if text_out else [])
    realization_ok = bool(text_out) and roundtrip == response
    reverse_nll = (model.reverse_nll(response, text_out, speaker='tril')
                   if text_out else float('inf'))
    return dict(
        agenda_ok=(len(order) == len(frames)),
        response_frames=response,
        grounded_positive=bool(grounded_positive),
        grounded_missing=bool(grounded_missing),
        response_frame_count=len(response),
        response_realization_ok=bool(realization_ok),
        response_roundtrip_ok=bool(realization_ok),
        response_reverse_nll=float(reverse_nll),
        response_evidence_count=int(evidence_count))


def feature_vector(candidate, verification):
    reverse_nll = verification.get('response_reverse_nll', float('inf'))
    reverse_log = math.log1p(reverse_nll) if math.isfinite(reverse_nll) else 10.0
    values = dict(
        parse_nll=float(candidate['parse_nll']),
        template_logprob=float(candidate['template_logprob']),
        slot_logprob_mean=float(candidate['slot_logprob_mean']),
        template_margin=float(candidate['template_margin']),
        slot_margin_mean=float(candidate['slot_margin_mean']),
        n_slots=float(candidate['n_slots']),
        frame_count=float(candidate['frame_count']),
        template_rank=float(candidate['template_rank']),
        structure_valid=float(bool(candidate['structure_valid'])),
        literals_present=float(bool(candidate['literals_present'])),
        agenda_ok=float(bool(verification['agenda_ok'])),
        grounded_positive=float(bool(verification['grounded_positive'])),
        grounded_missing=float(bool(verification['grounded_missing'])),
        response_frame_count=float(verification['response_frame_count']),
        response_realization_ok=float(bool(verification['response_realization_ok'])),
        response_roundtrip_ok=float(bool(verification['response_roundtrip_ok'])),
        response_reverse_nll_log=float(reverse_log),
        response_evidence_count=float(verification['response_evidence_count']),
    )
    return [values[name] for name in FEATURES]


class Reranker(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(width, 32), nn.Tanh(), nn.Linear(32, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)


class RerankerTranslator:
    """Translator-compatible wrapper: parse candidates + learned reranker."""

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
        self.calibration_width = 3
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
        candidates = generate_candidates(self.base, text, speaker, self.top_k)
        valid = [item for item in candidates
                 if item['structure_valid'] and item['literals_present']]
        records = inventory()
        base = getattr(self.core, 'base_store', None)
        if base is None:
            raise ValueError('Core has no base_store for formal verification')
        rows = []
        for index, item in enumerate(valid):
            verification = verify_candidate(
                self.core, base, records, text, item['frames'],
                self.verification_folder / f'v{index}', self.base)
            vector = feature_vector(item, verification)
            x = torch.tensor([vector], dtype=torch.float32, device=self.device)
            x = (x - self.mean) / self.std
            with torch.no_grad():
                score = float(self.reranker(x).item())
            rows.append(dict(item, **verification, score=score, support=-score,
                             forward_nll=item['parse_nll'],
                             reverse_nll=verification['response_reverse_nll']))
        return rows

    def analyze(self, text, speaker='user', width=3):
        greedy = self.base.hypotheses(text, speaker)
        threshold = self.calibration_threshold
        if not greedy.get('frames'):
            return dict(text=text, speaker=speaker, greedy=greedy, candidates=[],
                        selected=None, threshold=threshold, supported=False,
                        raw_frames=[], structure_valid=False)
        rows = self._rows(text, speaker)
        selected = max(rows, key=lambda row: row['score']) if rows else None
        selected_out = None
        supported = False
        if selected is not None:
            selected_out = dict(
                stream=selected['stream'], frames=selected['frames'],
                inventory=selected['inventory'], structure_valid=selected['structure_valid'],
                forward_nll=selected['forward_nll'], reverse_nll=selected['reverse_nll'],
                support=selected['support'], score=selected['score'], source='reranker',
                parse_nll=selected['parse_nll'],
                grounded_positive=selected['grounded_positive'],
                response_realization_ok=selected['response_realization_ok'])
            supported = bool(threshold is not None and selected['support'] <= threshold)
        candidates_out = [dict(
            stream=row['stream'], frames=row['frames'], inventory=row['inventory'],
            structure_valid=row['structure_valid'], forward_nll=row['forward_nll'],
            reverse_nll=row['reverse_nll'], support=row['support'], score=row['score'],
            source='reranker', parse_nll=row['parse_nll'],
            grounded_positive=row['grounded_positive'],
            response_realization_ok=row['response_realization_ok'],
            response_roundtrip_ok=row['response_roundtrip_ok']) for row in rows]
        return dict(text=text, speaker=speaker, greedy=greedy,
                    candidates=candidates_out, selected=selected_out,
                    threshold=threshold, supported=supported,
                    raw_frames=[list(frame) for frame in (greedy.get('frames') or [])],
                    structure_valid=bool(greedy.get('structure_valid')))
