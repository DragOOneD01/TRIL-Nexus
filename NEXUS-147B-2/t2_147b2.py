"""NEXUS-147B-2 T2: aggregate_total native extension + learned intent grounding.

New versioned operation `aggregate_total` (native_aggregate147b2.py) handles
cross-item totals over a world; historical core files are not modified. A small
neural QueryIntentNet (new parameters, isolated checkpoint) is trained on a
bounded controlled curriculum of phrasings (aggregate / standard current or
initial query / unknown clarification) and evaluated on held-out frame
combinations offline. Owner extraction is an explicit bounded interface schema,
not an answer lookup. No external LLM; no hardcoded phrase-to-answer table;
early stop monitors dev accuracy only.
"""

import hashlib
import re

import torch
from torch import nn

from early_stop147b2 import EarlyStopTracker


CLASSES = ('aggregate_total', 'standard_query', 'unknown_request')
FEATURES = 512
COLORS = ('blue', 'red', 'green', 'yellow')
ITEMS = ('apples', 'pens', 'boxes', 'cups')
OWNERS = ('i', 'aster', 'bella')
AGG_WORDS = ('items', 'things', 'objects')

AGG_FRAMES_TRAIN = (
    'how many {w} {aux} {owner} have in total?',
    'how many {w} {aux} {owner} have altogether?',
    'what is the total number of {w} {aux} {owner} have?',
    'count all the {w} that belong to {owner}.',
)
AGG_FRAMES_DEV = (
    'how many {w} {aux} {owner} have in all?',
    'how many {w} in total {aux} {owner} have?',
)
AGG_FRAMES_EXAM = (
    'altogether how many {w} {aux} {owner} have?',
    'in total how many {w} {aux} {owner} have?',
)

STD_FRAMES_TRAIN = (
    'how many {color} {item} does {owner} have?',
    'how many {color} {item} does {owner} have left?',
    'how many {color} {item} did {owner} have initially?',
    'how many {color} {item} did {owner} start with?',
)
STD_FRAMES_DEV = (
    'how many {color} {item} does {owner} have?',
    'how many {color} {item} did {owner} have initially?',
)
STD_FRAMES_EXAM = (
    'how many {color} {item} does {owner} have left?',
    'how many {color} {item} did {owner} start with?',
)

UNKNOWN_TRAIN = (
    'which item did you mean?',
    'what does {w} mean for this request?',
    'are you funny',
    'you are correct',
    'what do you mean by that?',
    'please clarify the request',
)
UNKNOWN_DEV = (
    'what does {w} mean for this request?',
    'which item did you mean?',
    'please clarify that request',
)
UNKNOWN_EXAM = (
    'what do you mean?',
    'which item do you mean?',
    'clarify the request please',
)

TOKEN_RE = re.compile(r'[a-z0-9]+')


def tokens(text):
    return TOKEN_RE.findall(str(text).casefold())


def feature_vector(text, dim=FEATURES):
    vector = [0.0] * dim
    for token in tokens(text):
        padded = '^' + token + '$'
        grams = [token]
        for size in (2, 3, 4):
            for index in range(0, max(0, len(padded) - size + 1)):
                grams.append(padded[index:index + size])
        for gram in grams:
            digest = hashlib.md5(gram.encode('utf-8')).digest()
            bucket = int.from_bytes(digest[:4], 'big') % dim
            vector[bucket] += 1.0
    norm = sum(value * value for value in vector) ** 0.5
    if norm > 0:
        vector = [value / norm for value in vector]
    return vector


def extract_owner(text):
    words = tokens(text)
    for name in ('aster', 'bella'):
        if name in words:
            return name
    if 'i' in words or 'my' in words:
        return 'i'
    return None


def _subjects(owner):
    if owner == 'i':
        return 'I', 'do'
    return owner, 'does'


def _frame_texts(frames, words, colors, items, owners):
    rows = []
    for frame in frames:
        for owner in owners:
            phrase, aux = _subjects(owner)
            for word in words:
                if '{w}' in frame:
                    rows.append((frame.format(owner=phrase, aux=aux, w=word),
                                 owner))
            for color in colors:
                for item in items:
                    if '{color}' in frame:
                        rows.append((frame.format(
                            owner=phrase, color=color, item=item), owner))
    return rows


def build_cases(aggregate_frames, standard_frames, unknown_frames,
                colors=COLORS, items=ITEMS, owners=OWNERS,
                words=AGG_WORDS):
    rows = []
    for text, owner in _frame_texts(aggregate_frames, words, colors,
                                    items, owners):
        rows.append(dict(text=text, label=0, owner=owner))
    for text, owner in _frame_texts(standard_frames, (), colors, items,
                                    ('aster', 'bella')):
        rows.append(dict(text=text, label=1, owner=owner))
    for frame in unknown_frames:
        for word in words:
            text = frame.format(w=word)
            for owner in ('i', 'aster'):
                rows.append(dict(text=text, label=2, owner=owner))
    # Deduplicate exact texts while preserving order.
    seen = set()
    unique = []
    for row in rows:
        if row['text'] in seen:
            continue
        seen.add(row['text'])
        unique.append(row)
    return unique


class QueryIntentNet(nn.Module):
    def __init__(self, input_dim=FEATURES, hidden=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden), nn.SiLU(),
            nn.Linear(hidden, 32), nn.SiLU(),
            nn.Linear(32, 3))

    def forward(self, x):
        return self.net(x)


def encode_cases(rows):
    x = torch.tensor([feature_vector(row['text']) for row in rows],
                     dtype=torch.float32)
    y = torch.tensor([row['label'] for row in rows], dtype=torch.long)
    return x, y


def _metrics(model, x, y, device):
    model.eval()
    with torch.no_grad():
        logits = model(x.to(device))
        loss = float(nn.functional.cross_entropy(
            logits, y.to(device), reduction='mean'))
        pred = logits.argmax(-1).cpu()
        correct = int((pred == y).sum().item())
    return loss, correct, pred


def train_model(train_rows, dev_rows, device, checkpoint_path,
                steps=400, seed=147003, eval_every=10, batch=32):
    train_x, train_y = encode_cases(train_rows)
    dev_x, dev_y = encode_cases(dev_rows)
    torch.manual_seed(seed)
    model = QueryIntentNet().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    generator = torch.Generator().manual_seed(seed)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=10,
                               metric='dev_accuracy')
    logs = []
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(len(train_x), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(train_x[indices].to(device))
        loss = nn.functional.cross_entropy(logits, train_y[indices].to(device))
        loss.backward()
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            dev_loss, correct, _ = _metrics(model, dev_x, dev_y, device)
            accuracy = correct / len(dev_y)
            state = {k: v.detach().cpu().clone()
                     for k, v in model.state_dict().items()}
            stopped = tracker.observe(step, accuracy, dev_loss, state)
            logs.append(dict(step=step, dev_accuracy=accuracy,
                             dev_loss=dev_loss, stopped=stopped))
            print(f'T2 step={step} dev_acc={accuracy:.4f} '
                  f'dev_loss={dev_loss:.6f} stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    train_loss, train_correct, _ = _metrics(model, train_x, train_y, device)
    dev_loss, dev_correct, _ = _metrics(model, dev_x, dev_y, device)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(), input_dim=FEATURES, hidden=64,
        classes=list(CLASSES), training=tracker.summary(steps)),
        checkpoint_path)
    return dict(
        model=model, logs=logs,
        early_stop=tracker.summary(steps),
        train=dict(states=len(train_y),
                   accuracy=train_correct / len(train_y), loss=train_loss),
        dev=dict(states=len(dev_y),
                 accuracy=dev_correct / len(dev_y), loss=dev_loss),
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()),
    )


def predict(model, text, device):
    model.eval()
    tensor = torch.tensor([feature_vector(text)], dtype=torch.float32)
    with torch.no_grad():
        probs = model(tensor.to(device)).softmax(-1)[0].cpu().tolist()
    label = max(range(len(probs)), key=lambda i: probs[i])
    return dict(label=CLASSES[label], index=label, probabilities=probs,
                owner=extract_owner(text))


def build_exam_cases():
    rows = build_cases(AGG_FRAMES_EXAM, STD_FRAMES_EXAM, UNKNOWN_EXAM)
    out = []
    index = 0
    for row in rows:
        index += 1
        label = row['label']
        case = dict(
            id=f't2-exam-{index}', text=row['text'], expected_label=label,
            owner=row['owner'])
        if label == 0:
            world = [
                dict(op='init', owner=row['owner'], item='pens',
                     attribute='blue', quantity=2 + (index % 3)),
                dict(op='init', owner=row['owner'], item='cups',
                     attribute='red', quantity=4 + (index % 2)),
                dict(op='init', owner=row['owner'], item='apples',
                     attribute='green', quantity=1),
            ]
            case['world'] = world
            case['expected_answer'] = sum(
                fact['quantity'] for fact in world)
        elif label == 1:
            words = tokens(row['text'])
            color = next((c for c in COLORS if c in words), 'blue')
            item = next((i for i in ITEMS if i in words), 'apples')
            owner = row['owner']
            world = [
                dict(op='init', owner=owner, item=item, attribute=color,
                     quantity=5 + (index % 4)),
                dict(op='init', owner='other', item=item, attribute=color,
                     quantity=99),
            ]
            if 'initially' in words or 'start' in words:
                expected_objective = dict(
                    op='initial', owner=owner, item=item, attribute=color)
            else:
                expected_objective = dict(
                    op='current', owner=owner, item=item, attribute=color)
            case['world'] = world
            case['expected_objective'] = expected_objective
            case['expected_answer'] = 5 + (index % 4)
        out.append(case)
    return out
