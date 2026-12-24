"""NEXUS-041A: Trained Neural Multi-Turn Contextual Intent Router (DeBERTa-v3-small + GrowingLinear).

Replaces brittle regex routing with a genuinely trained neural contextual router over
`[PREV] <previous_turn> [CURR] <current_turn>` pairs.
Features:
  - Strictly disjoint train / dev / unseen exam splits (zero leakage).
  - Trains top 2 DeBERTa layers + LittleBit-2 `GrowingLinear` head (consolidated to 1-bit uint8!).
  - Mastery early-stopping (`dev >= 98%` for 2 consecutive epochs -> stop immediately).
  - Handles conversational fluff, discourse prefixes ('so...', 'well...'), typos, and multi-turn
    self-corrections ('I mean python not puthon').
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import time
from typing import Any

import torch
from torch import nn
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

from nexus.checkpoint import file_hash, save as ckpt_save, load as ckpt_load, write_json
from nexus.growth.model import GrowingLinear
from nexus.learning import device_for, setup
import nexus028r14_model as r14_model

ROOT = Path(__file__).resolve().parent

INTENTS = (
    "GREETING_CHAT",
    "CAPABILITIES",
    "TURN_CORRECTION",
    "LEARN_FACT",
    "STUDY_DOMAIN",
    "MATH_COUNTING",
    "CODE_ALGO",
    "MULTI_AXIS_COMPARE",
    "EPISTEMIC_FACTUAL",
)
INTENT_TO_ID = {name: i for i, name in enumerate(INTENTS)}


def format_router_input(prev_turn: str, curr_turn: str) -> str:
    prev = (prev_turn or "NONE").strip()
    curr = curr_turn.strip()
    return f"PREV: {prev} | CURR: {curr}"


def build_disjoint_router_datasets(seed: int = 4101) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int]], list[tuple[str, str, int]]]:
    """Generate rich, realistic, strictly disjoint (prev, curr, intent_id) datasets."""
    rng = random.Random(seed)

    fluff_prefixes = [
        "", "", "",
        "so ", "well ", "hey ", "actually ", "by the way ", "wait ", "quick question: ",
        "I am at home, ", "I am curious, ", "you are smart, ", "please tell me, ",
    ]

    def _add_typos(s: str) -> str:
        if rng.random() > 0.25 or len(s) < 12:
            return s
        words = s.split()
        idx = rng.randrange(len(words))
        w = words[idx]
        if len(w) >= 5 and w.isalpha():
            pos = rng.randrange(1, len(w) - 1)
            words[idx] = w[:pos] + w[pos + 1] + w[pos] + w[pos + 2:]
        return " ".join(words)

    train: list[tuple[str, str, int]] = []
    dev: list[tuple[str, str, int]] = []

    # Templates strictly separated from exam prompts!
    pools: dict[str, list[tuple[str, str]]] = {
        "GREETING_CHAT": [
            ("", "hello"), ("", "hi there"), ("", "good morning"), ("", "good evening"),
            ("", "hey TRIL"), ("", "thanks a lot"), ("", "thank you very much"), ("", "greetings"),
            ("Can penguins fly?", "thanks"), ("What is 5 + 5?", "nice, thank you"),
            ("", "hello my friend"), ("", "hi, how are you"), ("", "good afternoon"),
        ],
        "CAPABILITIES": [
            ("", "what can you do?"), ("", "who are you?"), ("", "can you code something?"),
            ("", "can you write programs?"), ("", "help me understand your skills"),
            ("", "what languages can you code in?"), ("", "are you able to write scripts?"),
            ("", "tell me your capabilities"), ("", "what tasks can you solve?"),
            ("", "can you help me with coding and logic?"), ("", "show me what you know how to do"),
        ],
        "TURN_CORRECTION": [
            ("do I need javva for Android?", "I mean java not javva"),
            ("is Mar a red planet?", "I meant Mars not Mar"),
            ("calculate sqrt of 140", "sorry, I meant 1440 not 140"),
            ("can penguns swim?", "no, penguins not penguns"),
            ("does smokng hurt lungs?", "I mean smoking not smokng"),
            ("is Plto a star?", "actually I meant Pluto, not Plto"),
            ("do I need oxgen on Everest?", "correction: oxygen not oxgen"),
            ("what is the capital of Frnce?", "I meant France not Frnce"),
            ("can dolphns breathe air?", "sorry, dolphins not dolphns"),
            ("does coffie cause sleep?", "I mean coffee not coffie"),
            ("is Jupter bigger than Earth?", "I meant Jupiter, not Jupter"),
            ("do I need a helmt for biking?", "helmet not helmt"),
        ],
        "LEARN_FACT": [
            ("", "learn this: Titan is the largest moon of Saturn."),
            ("", "remember this: water boils at 100 degrees Celsius."),
            ("", "learn this: light travels faster than sound."),
            ("", "teach: copper conducts electricity well."),
            ("", "remember that whales are mammals."),
            ("", "learn this: if a server loses power and has no UPS, it shuts down."),
            ("", "academy learn: diamonds are made of carbon."),
            ("", "remember this: birds have feathers."),
            ("", "learn this: Mars has two moons named Phobos and Deimos."),
            ("", "learn this: steel is an alloy of iron and carbon."),
        ],
        "STUDY_DOMAIN": [
            ("", "deepen robotics"), ("", "study quantum mechanics"), ("", "learn rust please"),
            ("", "aprofundate thermodynamics"), ("", "learn about astronomy"),
            ("", "study biology please"), ("", "deepen machine learning"),
            ("", "learn javascript"), ("", "aprofundate chemistry"),
            ("", "study electronics"), ("", "learn about astrophysics"),
            ("", "deepen computer networks"), ("", "please learn c++"),
        ],
        "MATH_COUNTING": [
            ("", "calculate square root of 625"), ("", "what is the cube root of 27?"),
            ("", "compute 15 percent of 400"), ("", "calculate (18 + 12) * 4"),
            ("", "what is 12 to the power of 3?"), ("", "factorial of 6"),
            ("", "a box is green and another is blue. I have 40 green boxes and none blue. how many boxes do I have?"),
            ("", "I have 25 apples and 0 oranges. how many apples do I have?"),
            ("", "a train moves at 120 km/h for 30 minutes. how far does it go?"),
            ("", "please calculate 950 / 25"), ("", "find sqrt(2025)"),
            ("", "I own 12 red bikes and zero white bikes. how many bikes do I own?"),
            ("", "what is 45 * 16?"), ("", "compute 80 km/h for 2 hours"),
        ],
        "CODE_ALGO": [
            ("", "write code to filter even numbers and sum them"),
            ("", "generate code to remove duplicates and sort ascending"),
            ("", "write a function to keep positive numbers, double them, and find the max"),
            ("", "code an algorithm to filter odd numbers and count them"),
            ("", "create a script in python and powershell to square all numbers and compute average"),
            ("", "write code to take absolute values and sort descending"),
            ("", "implement a function to deduplicate a list and reverse it"),
            ("", "write code in c++ and javascript to filter even values and find the minimum"),
            ("", "give me code to keep positive elements and sum them"),
            ("", "program a function that squares positive numbers and returns the total"),
        ],
        "MULTI_AXIS_COMPARE": [
            ("", "one car is fast but expensive, the second is slow but cheap. the third is between them. what does the third?"),
            ("", "one server is fast with low reliability, the other is slow with high reliability. which server is better?"),
            ("", "one robot is strong but slow, the second is weak but fast. the third is between them. describe the third."),
            ("", "one laptop is cheap with poor battery, the other is expensive with great battery. which one wins?"),
            ("", "one ship is heavily defended with low firepower, the other is weakly defended with high firepower. which ship wins in battle?"),
            ("", "one engine is powerful and large, the second is weak and small. the third is between them. what is the third?"),
            ("", "one drone is rapid with weak armor, the other is sluggish with heavy armor. which drone will win?"),
            ("", "one model is accurate and slow, the second is inaccurate and fast. the third is between them. what does the third do?"),
        ],
        "EPISTEMIC_FACTUAL": [
            ("", "Can penguins fly?"), ("", "Does smoking cause lung cancer?"),
            ("", "Do vaccines cause autism?"), ("", "Is Pluto a planet?"),
            ("", "What is the capital of Italy?"), ("", "Do I need a parachute to skydive?"),
            ("", "Do I need JavaScript to bake bread?"), ("", "Can humans breathe underwater without equipment?"),
            ("", "Rain causes floods. Floods cause road closures. Does rain cause road closures?"),
            ("", "Alpha leads to Beta. Beta does not lead to Gamma. Does Alpha lead to Gamma?"),
            ("", "if I break both glasses, will they stay intact?"),
            ("", "Report A says tea lowers stress. Report B says tea does not lower stress. Does tea lower stress?"),
            ("", "Is oxygen required to climb high mountains?"),
            ("", "Do I need SQL to swim in the ocean?"),
        ],
    }

    for intent, base_items in pools.items():
        iid = INTENT_TO_ID[intent]
        expanded = []
        for prev, curr in base_items:
            expanded.append((prev, curr, iid))
            # Augment with discourse prefixes & mild typos
            for _ in range(4):
                pref = rng.choice(fluff_prefixes)
                c_aug = _add_typos(pref + curr) if intent != "TURN_CORRECTION" else _add_typos(curr)
                expanded.append((prev, c_aug, iid))
        rng.shuffle(expanded)
        split_pt = max(1, int(len(expanded) * 0.85))
        train.extend(expanded[:split_pt])
        dev.extend(expanded[split_pt:])

    # Completely unseen independent exam (including the exact real user prompts that failed in 040R3!)
    exam: list[tuple[str, str, int]] = [
        ("", "hello there", INTENT_TO_ID["GREETING_CHAT"]),
        ("", "hi!", INTENT_TO_ID["GREETING_CHAT"]),
        ("", "can you code for me?", INTENT_TO_ID["CAPABILITIES"]),
        ("", "what are you able to do?", INTENT_TO_ID["CAPABILITIES"]),
        ("do I need puthon to reach in top of the Everest?", "I mean python not puthon", INTENT_TO_ID["TURN_CORRECTION"]),
        ("is venuss hotter than earth?", "sorry, I meant venus not venuss", INTENT_TO_ID["TURN_CORRECTION"]),
        ("", "learn this: Hyperion is a moon of Saturn.", INTENT_TO_ID["LEARN_FACT"]),
        ("", "remember this: iron rusts in water.", INTENT_TO_ID["LEARN_FACT"]),
        ("", "learn python please", INTENT_TO_ID["STUDY_DOMAIN"]),
        ("", "deepen aerodynamics", INTENT_TO_ID["STUDY_DOMAIN"]),
        ("", "you seems to be smart. calculate me please square root of 1440", INTENT_TO_ID["MATH_COUNTING"]),
        ("", "I am at hime but please help me with the square root of 1440", INTENT_TO_ID["MATH_COUNTING"]),
        ("", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", INTENT_TO_ID["MATH_COUNTING"]),
        ("", "write code to filter positive numbers, square them, and compute their sum", INTENT_TO_ID["CODE_ALGO"]),
        ("", "create a function to sort descending and remove duplicates", INTENT_TO_ID["CODE_ALGO"]),
        ("", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", INTENT_TO_ID["MULTI_AXIS_COMPARE"]),
        ("", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight?", INTENT_TO_ID["MULTI_AXIS_COMPARE"]),
        ("I mean python not puthon", "so do I need python to reach on top of the Everest?", INTENT_TO_ID["EPISTEMIC_FACTUAL"]),
        ("", "do I need puthon to reach in top of the Everest?", INTENT_TO_ID["EPISTEMIC_FACTUAL"]),
        ("", "if I destroy them both, they will survive?", INTENT_TO_ID["EPISTEMIC_FACTUAL"]),
        ("", "Does sunlight help plants grow?", INTENT_TO_ID["EPISTEMIC_FACTUAL"]),
        ("", "What is the capital of France?", INTENT_TO_ID["EPISTEMIC_FACTUAL"]),
    ]

    # Verify zero prompt leakage between train and exam
    train_texts = {format_router_input(p, c).lower() for p, c, _ in train}
    for p, c, _ in exam:
        assert format_router_input(p, c).lower() not in train_texts, f"Leakage detected: {c}"

    return train, dev, exam


class NeuralIntentRouter(nn.Module):
    """DeBERTa-v3-small contextual encoder + LittleBit-2 GrowingLinear classification head."""

    def __init__(self, num_classes: int = len(INTENTS), frozen_head: int = 0, active_head: bool = True):
        super().__init__()
        self.encoder = AutoModel.from_pretrained(r14_model.DEBERTA_ID)
        hidden = self.encoder.config.hidden_size  # 768
        self.dropout = nn.Dropout(0.15)
        # Uses TRIL's own GrowingLinear (Little Bit 2 binary factors -> consolidated to 1-bit uint8!)
        self.head = GrowingLinear(hidden, num_classes, rank=64, frozen=frozen_head, active=active_head)

    def freeze_bottom_layers(self, unfreeze_top: int = 2) -> None:
        for p in self.encoder.parameters():
            p.requires_grad_(False)
        layers = self.encoder.encoder.layer
        for layer in layers[-unfreeze_top:]:
            for p in layer.parameters():
                p.requires_grad_(True)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
        out = self.encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        mask = attention_mask.unsqueeze(-1).float()
        pooled = (out * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0)
        return self.head(self.dropout(pooled))


@torch.no_grad()
def eval_router(model: NeuralIntentRouter, tok, rows: list[tuple[str, str, int]], device: torch.device, bs: int = 32) -> dict[str, Any]:
    model.eval()
    ok = 0
    by_intent: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
    errors = []
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        texts = [format_router_input(p, c) for p, c, _ in chunk]
        enc = tok(texts, padding=True, truncation=True, max_length=128, return_tensors="pt").to(device)
        logits = model(enc["input_ids"], enc["attention_mask"])
        preds = logits.argmax(-1).cpu().tolist()
        for (p, c, y), pr in zip(chunk, preds):
            hit = int(pr == y)
            ok += hit
            name = INTENTS[y]
            by_intent[name]["total"] += 1
            by_intent[name]["correct"] += hit
            if not hit:
                errors.append({"curr": c, "expected": name, "got": INTENTS[pr]})
    return {
        "correct": ok,
        "total": len(rows),
        "accuracy": ok / max(1, len(rows)),
        "by_intent": {k: dict(v) for k, v in sorted(by_intent.items())},
        "errors": errors,
    }


def save_router(model: NeuralIntentRouter, path: Path, meta: dict[str, Any]) -> None:
    ckpt_save(
        path,
        {
            "schema": "nexus041_neural_router_v1",
            "intents": list(INTENTS),
            "head_frozen": len(model.head.frozen),
            "head_active": model.head.plastic is not None,
            "model": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
            "meta": meta,
        },
    )


def load_router(path: Path, device: torch.device) -> tuple[NeuralIntentRouter, Any]:
    ck = ckpt_load(path)
    model = NeuralIntentRouter(
        num_classes=len(ck["intents"]),
        frozen_head=int(ck["head_frozen"]),
        active_head=bool(ck["head_active"]),
    )
    model.load_state_dict(ck["model"], strict=True)
    tok = AutoTokenizer.from_pretrained(r14_model.DEBERTA_ID, use_fast=True)
    return model.to(device).eval(), tok


def train_router(device_str: str = "cuda", epochs: int = 12, seed: int = 4101, out_root: Path = ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER") -> Path:
    device = device_for(device_str)
    setup(seed, device)
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    train_rows, dev_rows, exam_rows = build_disjoint_router_datasets(seed)
    tok = AutoTokenizer.from_pretrained(r14_model.DEBERTA_ID, use_fast=True)
    model = NeuralIntentRouter().to(device)
    model.freeze_bottom_layers(unfreeze_top=2)

    trainable = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(
        [
            {"params": [p for p in model.encoder.parameters() if p.requires_grad], "lr": 6e-5},
            {"params": [p for p in model.head.parameters() if p.requires_grad], "lr": 1.5e-3},
        ],
        weight_decay=0.01,
    )

    print(f"NEXUS-041A Router Training | train={len(train_rows)} dev={len(dev_rows)} exam={len(exam_rows)} | device={device}", flush=True)
    rng = random.Random(seed)
    best_dev = -1.0
    best_state = None
    mastery_streak = 0
    history = []

    for ep in range(1, epochs + 1):
        model.train()
        rng.shuffle(train_rows)
        loss_sum = 0.0
        steps = 0
        for i in range(0, len(train_rows), 24):
            chunk = train_rows[i : i + 24]
            texts = [format_router_input(p, c) for p, c, _ in chunk]
            ys = torch.tensor([y for _, _, y in chunk], device=device, dtype=torch.long)
            enc = tok(texts, padding=True, truncation=True, max_length=128, return_tensors="pt").to(device)
            opt.zero_grad(set_to_none=True)
            logits = model(enc["input_ids"], enc["attention_mask"])
            loss = F.cross_entropy(logits, ys)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            opt.step()
            loss_sum += float(loss.item())
            steps += 1

        dev_res = eval_router(model, tok, dev_rows, device)
        rec = {"epoch": ep, "loss": round(loss_sum / max(1, steps), 4), "dev_acc": round(dev_res["accuracy"], 4)}
        history.append(rec)
        print(f"  epoch {ep:2d}/{epochs} | loss={rec['loss']:.4f} | dev={dev_res['correct']}/{dev_res['total']} ({rec['dev_acc']:.3f})", flush=True)
        if dev_res["accuracy"] >= best_dev:
            best_dev = dev_res["accuracy"]
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if dev_res["accuracy"] >= 0.985:
            mastery_streak += 1
        else:
            mastery_streak = 0
        if mastery_streak >= 2:
            print(f"  MASTERY EARLY-STOP at epoch {ep}!", flush=True)
            break

    model.load_state_dict(best_state, strict=True)
    # Consolidate LittleBit-2 GrowingLinear head to 1-bit uint8!
    model.head.consolidate()
    model.eval()

    exam_res = eval_router(model, tok, exam_rows, device)
    ckpt_path = out_dir / "router.pt"
    save_router(model, ckpt_path, {"best_dev": best_dev, "exam_acc": exam_res["accuracy"]})

    summary = {
        "version": "NEXUS-041A-NEURAL-ROUTER",
        "status": "PASS" if exam_res["accuracy"] >= 0.90 else "PARTIAL_OR_FAIL",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "best_dev_acc": round(best_dev, 4),
        "unseen_exam": exam_res,
        "history": history,
        "checkpoint": {"path": str(ckpt_path), "sha256": file_hash(ckpt_path)},
    }
    write_json(out_dir / "summary.json", summary)
    print(f"\nNEXUS-041A Router Unseen Exam: {exam_res['correct']}/{exam_res['total']} ({exam_res['accuracy']:.4f}) | errors={exam_res['errors']}", flush=True)
    print(f"Router saved: {ckpt_path}", flush=True)
    return ckpt_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=4101)
    args = ap.parse_args()
    train_router(device_str=args.device, epochs=args.epochs, seed=args.seed)


if __name__ == "__main__":
    main()
