"""NEXUS-100 factorized top-k parser over the NEXUS-093 R9 backbone.

The parser keeps the learned R9 transducer but factorizes the forward decision
into (canonical template skeleton, topic head, slot pointers).  This exposes a
ranked set of interpretations instead of a single argmax over templates; the
existing reverse realization path is reused unchanged.
"""

import itertools
import math

import torch
from torch import nn
from torch.nn import functional as F

from language093 import CAP, flatten, literal, read_frames, tokens
from learner091r2 import parse as old_inventory
from models095 import TranslatorC

TOPIC_TOKENS = ('@identity', '@skills', '@limits', '@turn')
TOP_K = 8


def decompose_target(target):
    """Split a flattened frame target into skeleton, topic tags and slot values."""
    skeleton, topics, slots = [], [], []
    for word in target:
        if word in TOPIC_TOKENS:
            skeleton.append('@topic')
            topics.append(word)
        elif literal(word):
            skeleton.append('@slot')
            slots.append(word)
        else:
            skeleton.append(word)
    return tuple(skeleton), tuple(topics), slots


class Translator100(TranslatorC):
    """Factorized parser: canonical template skeleton + topic head + slots."""

    def __init__(self, vocabulary, academy, templates, top_k=TOP_K):
        super().__init__(vocabulary, academy, templates)
        self.topic_tokens = list(TOPIC_TOKENS)
        self.topic_ids = {topic: i for i, topic in enumerate(self.topic_tokens)}
        self.max_topics = max((sum(1 for token in template if token == '@topic')
                               for template in self.templates), default=1)
        dim = self.net.dim
        self.topic_head = nn.Linear(dim, len(self.topic_tokens))
        self.topic_queries = nn.Parameter(torch.zeros(self.max_topics, dim))
        self.top_k = int(top_k)
        self.calibration_width = self.top_k

    def parser_logits(self, source, direction, context):
        words, memory, pad = self.encode(source, direction, context)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        template_logits = self.template_head(pooled)
        ptr_logits = (self.slot_queries @ memory[0].T) * (self.net.dim ** -0.5)
        legal = torch.tensor(
            [i > 0 and not w.startswith('@') and any(ch.isalnum() for ch in w)
             for i, w in enumerate(words)],
            dtype=torch.bool, device=self.device)
        ptr_logits = ptr_logits.masked_fill(~legal[None, :], -1e9)
        topic_logits = self.topic_head(pooled.unsqueeze(0) + self.topic_queries)
        return words, template_logits, ptr_logits, topic_logits

    @torch.no_grad()
    def hypotheses(self, text, speaker='user'):
        candidates = generate_candidates(self, text, speaker, top_k=1)
        if not candidates:
            return dict(stream=[], frames=[], inventory=[], structure_valid=False)
        chosen = candidates[0]
        return dict(stream=chosen['stream'], frames=chosen['frames'],
                    inventory=chosen['inventory'],
                    structure_valid=bool(chosen['structure_valid']))

    @torch.no_grad()
    def frame_nll(self, text, frames, speaker='user'):
        if not frames:
            return float('inf')
        raw = ('TRIL: ' + text) if speaker == 'tril' else text
        source = tokens(raw)
        target = flatten(frames)
        if not source or len(source) >= CAP or not target or len(target) >= CAP:
            return float('inf')
        if read_frames(target) != [list(frame) for frame in frames]:
            return float('inf')
        if any(literal(word) and word not in source for word in target):
            return float('inf')
        skeleton, topics, _ = decompose_target(target)
        tid = self.template_ids.get(skeleton)
        if tid is None:
            return float('inf')
        was_training = self.training
        self.eval()
        try:
            words, template_logits, ptr_logits, topic_logits = self.parser_logits(
                source, '@fwd', self.context(raw))
            total = F.log_softmax(template_logits, dim=-1)[tid]
            for index, topic in enumerate(topics):
                label = self.topic_ids.get(topic)
                if label is None:
                    return float('inf')
                total = total + F.log_softmax(topic_logits[index], dim=-1)[label]
            slot = 0
            for index, token in enumerate(skeleton):
                if token != '@slot':
                    continue
                value = target[index]
                positions = [j for j, word in enumerate(words)
                             if j > 0 and word == value and not word.startswith('@')
                             and any(ch.isalnum() for ch in word)]
                if not positions:
                    return float('inf')
                logp = F.log_softmax(ptr_logits[slot], dim=-1)
                total = total + torch.logsumexp(logp[positions], dim=0)
                slot += 1
            number = float((-total / (1 + len(topics) + slot)).detach())
            return number if math.isfinite(number) else float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def beam_hypotheses(self, text, speaker='user', width=4):
        return []

    @torch.no_grad()
    def analyze(self, text, speaker='user', width=None):
        """Score and retain the ranked top-k set of valid interpretations."""
        requested = getattr(self, 'top_k', TOP_K)
        width = max(int(width or 0), requested)
        candidates = generate_candidates(self, text, speaker, top_k=width)
        if candidates:
            first = candidates[0]
            greedy = dict(stream=first['stream'], frames=first['frames'],
                          inventory=first['inventory'],
                          structure_valid=bool(first['structure_valid']))
        else:
            greedy = dict(stream=[], frames=[], inventory=[], structure_valid=False)
        rows = []
        for candidate in candidates:
            frames = candidate['frames']
            valid = bool(candidate['structure_valid'] and candidate['literals_present'])
            if valid and frames:
                forward = self.frame_nll(text, frames, speaker=speaker)
                reverse = self.reverse_nll(frames, text, speaker=speaker)
                support = (0.5 * (forward + reverse)
                           if math.isfinite(forward) and math.isfinite(reverse)
                           else float('inf'))
            else:
                forward = reverse = support = float('inf')
            rows.append(dict(
                stream=candidate['stream'], frames=frames, inventory=candidate['inventory'],
                structure_valid=valid, forward_nll=forward, reverse_nll=reverse,
                support=support, parse_nll=candidate['parse_nll'],
                template_rank=candidate['template_rank'],
                candidate_rank=candidate['candidate_rank'],
                topic_logprob=candidate.get('topic_logprob'),
                template_logprob=candidate.get('template_logprob'),
                source='factorial_topk'))
        valid = [row for row in rows if row['structure_valid']]
        selected = (min(valid, key=lambda row: (row['support'], row['candidate_rank']))
                    if valid else None)
        threshold = getattr(self, 'calibration_threshold', None)
        supported = False
        conflict = False
        supported_frames = 0
        if (selected is not None and threshold is not None
                and math.isfinite(selected['support'])
                and selected['support'] <= threshold):
            distinct = {tuple(tuple(frame) for frame in row['frames'])
                        for row in valid
                        if math.isfinite(row['support']) and row['support'] <= threshold}
            supported_frames = len(distinct)
            conflict = supported_frames > 1
            supported = not conflict
        return dict(text=text, speaker=speaker, greedy=greedy, candidates=rows,
                    selected=selected, threshold=threshold, supported=bool(supported),
                    conflict=bool(conflict), supported_candidates=supported_frames,
                    topk=width,
                    raw_frames=[list(frame) for frame in (greedy.get('frames') or [])],
                    structure_valid=bool(greedy.get('structure_valid')))


def parser_batch_loss100(model, examples):
    """Mean factorized parser loss (skeleton + topic + slot pointer) over examples."""
    if not examples:
        return model.net.word.weight.new_zeros(())
    losses = []
    for item in examples:
        words, template_logits, ptr_logits, topic_logits = model.parser_logits(
            item['source'], '@fwd', item['context'])
        target = item['target']
        skeleton, topics, _ = decompose_target(target)
        tid = model.template_ids.get(skeleton)
        if tid is None:
            raise ValueError(f'Parser skeleton absent from training vocabulary: {skeleton}')
        parts = [F.cross_entropy(template_logits[None],
                                 torch.tensor([tid], device=model.device))]
        for index, topic in enumerate(topics):
            label = model.topic_ids.get(topic)
            if label is None:
                raise ValueError(f'Unknown topic tag in training target: {topic!r}')
            parts.append(F.cross_entropy(topic_logits[index][None],
                                         torch.tensor([label], device=model.device)))
        slot = 0
        for index, token in enumerate(skeleton):
            if token != '@slot':
                continue
            value = target[index]
            positions = [j for j, word in enumerate(words)
                         if j > 0 and word == value and not word.startswith('@')
                         and any(ch.isalnum() for ch in word)]
            if not positions:
                raise ValueError(f'Parser slot value absent from source: {value!r}')
            logp = F.log_softmax(ptr_logits[slot], dim=-1)
            parts.append(-torch.logsumexp(logp[positions], dim=0))
            slot += 1
        losses.append(torch.stack(parts).mean())
    return torch.stack(losses).mean()


@torch.no_grad()
def generate_candidates(model, text, speaker='user', top_k=TOP_K):
    """Ranked factorized parser candidates with parse features."""
    raw = ('TRIL: ' + text) if speaker == 'tril' else text
    source = tokens(raw)
    if not source or len(source) >= CAP:
        return []
    was_training = model.training
    model.eval()
    try:
        words, template_logits, ptr_logits, topic_logits = model.parser_logits(
            source, '@fwd', model.context(raw))
        logp_template = F.log_softmax(template_logits, dim=-1)
        logp_topic = F.log_softmax(topic_logits, dim=-1)
        logp_ptr = F.log_softmax(ptr_logits, dim=-1)
        template_count = min(max(int(top_k), 4), len(model.templates))
        values, indices = torch.topk(logp_template, template_count)
        template_margin = (float(template_logits[indices[0]] - template_logits[indices[1]])
                           if template_count > 1 else 10.0)
        candidates = []
        seen = set()
        for rank, (tid_tensor, value_tensor) in enumerate(zip(indices, values)):
            tid = int(tid_tensor)
            template = model.templates[tid]
            n_topics = sum(1 for token in template if token == '@topic')
            if n_topics == 0:
                combos = [()]
            else:
                choices = [list(range(len(model.topic_tokens)))] * n_topics
                combos = list(itertools.product(*choices))
                cap = max(int(top_k) * 4, 16)
                if len(combos) > cap:
                    scored = []
                    for combo in combos:
                        score = sum(float(logp_topic[pos, topic])
                                    for pos, topic in enumerate(combo))
                        scored.append((score, combo))
                    scored.sort(key=lambda item: item[0], reverse=True)
                    combos = [combo for _, combo in scored[:cap]]
            for combo in combos:
                topic_score = sum(float(logp_topic[pos, topic])
                                  for pos, topic in enumerate(combo))
                output, slot_logps, slot_margins, slot = [], [], [], 0
                topic_iter = iter(combo)
                for token in template:
                    if token == '@topic':
                        topic_index = next(topic_iter)
                        output.append(model.topic_tokens[topic_index])
                    elif token == '@slot':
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
                    (not literal(word)) or word in source for word in flatten(frames))
                n_slots = len(slot_logps)
                parse_nll = (-(float(value_tensor) + topic_score + sum(slot_logps))
                             / (1 + n_topics + n_slots))
                candidates.append(dict(
                    frames=frames, stream=output, inventory=old_inventory(output),
                    template_id=tid, template_rank=rank,
                    parse_nll=float(parse_nll), template_logprob=float(value_tensor),
                    topic_logprob=float(topic_score),
                    slot_logprob_mean=(float(sum(slot_logps) / n_slots)
                                       if n_slots else 0.0),
                    template_margin=template_margin,
                    slot_margin_mean=(float(sum(slot_margins) / len(slot_margins))
                                      if slot_margins else 10.0),
                    n_slots=n_slots, n_topics=n_topics, frame_count=len(frames),
                    structure_valid=structure_valid, literals_present=literals_present))
        candidates.sort(key=lambda item: item['parse_nll'])
        for index, candidate in enumerate(candidates):
            candidate['candidate_rank'] = index
        return candidates[:int(top_k)]
    finally:
        model.train(was_training)
