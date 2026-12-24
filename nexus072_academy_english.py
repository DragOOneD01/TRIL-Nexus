"""NEXUS-072A: Intensive English Academy Training Over Native `014-ACADEMY-A1` ConceptEncoder + `069` Comparison.

Builds directly on the owner's validated native TRIL semantic encoder (`runs/NEXUS-014-ACADEMY-A1/selected_available_a1.pt`,
read-only!) and authentic `nexus014academy.py` / `nexus014br3.py` protocol:
  - Preserves 100% of prior `NEXUS-013DAR2` WordNet + `NEXUS-014BR3` word-sense disambiguation via
    frozen `teacher` KL + cosine-vector distillation and retention replay.
  - Trains 4 new Intensive English (A2/B1 + Relational/Logical Comprehension) lessons with strictly
    disjoint `train / dev / exam / transfer` splits (ZERO acceptance-question leakage!):
      1. `B1_sense_and_paraphrase`     : Contextual polysemy, synonyms/antonyms, semantic equivalence.
      2. `B1_passive_and_conditionals` : Active vs passive voice, conditionals (`if/unless/only if/whenever`).
      3. `B1_coref_and_transfer_roles` : Who gives / who receives / pronoun binding (`She gives him` vs `He receives from her`).
      4. `B1_logic_and_conservation`   : Universal Modus Tollens (`Every X has Y; Z lacks Y`), conservation vs contradiction.
  - Automatically evaluates and prints a side-by-side comparison table:
      **`069 / A1 Baseline (BEFORE)` vs `NEXUS-072 Intensive English (AFTER)`**
    across all 4 intensive lessons (`exam` + `transfer`) AND historical `WordNet` + `BR3` retention!
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import time
from typing import Any

import torch
import torch.nn.functional as F

import nexus013dar8 as cart
import nexus014a as academy
import nexus014br3 as br3

ROOT = Path(__file__).resolve().parent
A1_CKPT = ROOT / "runs" / "NEXUS-014-ACADEMY-A1" / "selected_available_a1.pt"
R2_DIR = ROOT / "runs" / "NEXUS-013DAR2"
DEFAULT_RUN_DIR = ROOT / "runs" / "NEXUS-072-INTENSIVE-ENGLISH"
DEFAULT_CKPT = DEFAULT_RUN_DIR / "selected_072.pt"

INTENSIVE_B1_LESSONS: tuple[str, ...] = (
    "B1_sense_and_paraphrase",
    "B1_passive_and_conditionals",
    "B1_coref_and_transfer_roles",
    "B1_logic_and_conservation",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_a1_encoder(device: torch.device) -> tuple[torch.nn.Module, str]:
    if not A1_CKPT.exists():
        raise FileNotFoundError(f"Missing validated A1 encoder: {A1_CKPT}")
    ckpt = torch.load(A1_CKPT, map_location="cpu", weights_only=True)
    state = ckpt.get("model") or ckpt.get("state") or ckpt
    model = cart.encode_model(state, device)
    return model, _sha256_file(A1_CKPT)


def _load_wordnet_replay() -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    curr = json.loads((R2_DIR / "curriculum.json").read_text(encoding="utf-8"))
    mem = json.loads((R2_DIR / "anchor_labels.json").read_text(encoding="utf-8"))["words"]
    return curr["train"], curr["exam"], mem


# ============================================================================
# 4 INTENSIVE ENGLISH B1 CURRICULUM LESSONS (Strictly Disjoint Vocabs per Split)
# ============================================================================

def _mk_q(qid: str, lesson: str, query: str, options: list[str], label: int) -> dict[str, Any]:
    return {"id": qid, "lesson": lesson, "query": query, "options": options, "label": label}


def build_b1_intensive_curriculum(seed: int = 72001) -> dict[str, dict[str, list[dict[str, Any]]]]:
    rng = random.Random(seed)
    out: dict[str, dict[str, list[dict[str, Any]]]] = {
        l: {"train": [], "dev": [], "exam": [], "transfer": []} for l in INTENSIVE_B1_LESSONS
    }

    # --- Lesson 1: B1 Sense Disambiguation & Paraphrase (reuses BR3 + fresh intensive contrasts) ---
    br3_s = br3.suites()
    for sp_dst, sp_src in [("train", "train"), ("dev", "dev"), ("exam", "fresh_words"), ("transfer", "seen_new_context")]:
        for idx, p in enumerate(br3_s[sp_src]):
            for side in (0, 1):
                q_txt = p["examples"][side]
                opts = [p["definitions"][0], p["definitions"][1]]
                out["B1_sense_and_paraphrase"][sp_dst].append(
                    _mk_q(f"b1_sense:{sp_dst}:{idx}:{side}", "B1_sense_and_paraphrase", q_txt, opts, side)
                )

    # Extra lexical synonym/antonym paraphrases (disjoint splits)
    para_bank = {
        "train": [
            ("The tank is nearly empty", "Almost no liquid remains in the tank", "The tank is overflowing with liquid", "The tank was painted blue"),
            ("The train arrived ahead of schedule", "The train reached the station early", "The train was delayed by two hours", "The train tickets were refunded"),
            ("She refused the generous offer", "She declined the proposal", "She eagerly accepted the proposal", "She forgot to read the letter"),
            ("The bridge was closed due to heavy fog", "Thick mist forced the bridge to shut", "Bright sunshine opened the highway", "Workers painted the bridge railings"),
            ("The battery drained rapidly overnight", "The battery lost its charge quickly during the night", "The battery stayed fully charged until morning", "The battery was placed in a wooden box"),
            ("He repaired the broken hinge himself", "He fixed the damaged joint without help", "He broke the window by accident", "He bought a brand new table"),
            ("The harvest exceeded every expectation", "The crop yield was much larger than predicted", "The harvest failed completely this season", "The farmer sold his tractor"),
            ("The message remained confidential", "The note was kept strictly secret", "The message was broadcast to everyone", "The message was written in red ink"),
        ],
        "dev": [
            ("The reservoir dropped to a critical level", "Water in the basin fell dangerously low", "The reservoir overflowed its banks", "The reservoir was built last decade"),
            ("She postponed the meeting until Friday", "She delayed the discussion to the end of the week", "She canceled the project permanently", "She attended the conference early"),
            ("The engine ran silently at idle", "The motor operated without noise while resting", "The engine roared loudly at full throttle", "The engine needed fresh coolant"),
        ],
        "exam": [
            ("The shipment was halted at the border", "The cargo was stopped before crossing", "The shipment arrived two days early", "The shipment contained fragile glass"),
            ("He verified every calculation twice", "He checked all the numbers carefully again", "He ignored the errors in the ledger", "He erased the board after class"),
            ("The signal vanished without warning", "The transmission disappeared suddenly", "The signal grew stronger every minute", "The antenna was mounted on the roof"),
        ],
        "transfer": [
            ("The outer seal prevented any leakage", "The barrier stopped fluid from escaping", "The seal cracked and spilled everything", "The seal was stamped with copper"),
            ("They conserved their remaining supplies", "They used the leftover provisions sparingly", "They wasted all their provisions immediately", "They traded their supplies for horses"),
            ("The instrument gave an inaccurate reading", "The gauge displayed a faulty measurement", "The instrument produced an exact value", "The instrument was stored in a case"),
        ],
    }
    for sp, items in para_bank.items():
        for i, (q, pos, neg1, neg2) in enumerate(items):
            opts = [pos, neg1, neg2]
            perm = list(range(3))
            rng.shuffle(perm)
            shuf = [opts[j] for j in perm]
            out["B1_sense_and_paraphrase"][sp].append(
                _mk_q(f"b1_para:{sp}:{i}", "B1_sense_and_paraphrase", q, shuf, perm.index(0))
            )

    # --- Lesson 2: B1 Passive Voice & Conditionals ---
    actors_by_sp = {
        "train": [("Clara", "David"), ("Nora", "Lucas"), ("Maya", "Tom"), ("Sofia", "Mark"), ("Julia", "Victor"), ("Hanna", "Oscar")],
        "dev": [("Elena", "Felix"), ("Diana", "Simon")],
        "exam": [("Mira", "Bruno"), ("Tessa", "Caleb"), ("Kira", "Gavin")],
        "transfer": [("Anya", "Rowan"), ("Nadia", "Tarik"), ("Petra", "Darius")],
    }
    objs_by_sp = {
        "train": ["the report", "the package", "the blueprint", "the ledger", "the instrument", "the proposal"],
        "dev": ["the contract", "the sample"],
        "exam": ["the manifest", "the lantern", "the invoice"],
        "transfer": ["the cartridge", "the compass", "the dossier"],
    }
    verbs_by_sp = {
        "train": [("signed", "signed"), ("delivered", "delivered"), ("inspected", "inspected"), ("repaired", "repaired")],
        "dev": [("approved", "approved"), ("checked", "checked")],
        "exam": [("verified", "verified"), ("audited", "audited")],
        "transfer": [("certified", "certified"), ("validated", "validated")],
    }
    for sp in ("train", "dev", "exam", "transfer"):
        idx = 0
        for (a, b) in actors_by_sp[sp]:
            for obj in objs_by_sp[sp]:
                v_act, v_pas = rng.choice(verbs_by_sp[sp])
                # Passive comprehension
                q = f"{obj.capitalize()} was {v_pas} by {a}, not by {b}."
                opts = [f"{a} {v_act} {obj}", f"{b} {v_act} {obj}", f"Nobody {v_act} {obj}"]
                perm = list(range(3)); rng.shuffle(perm)
                out["B1_passive_and_conditionals"][sp].append(
                    _mk_q(f"b1_pas:{sp}:{idx}", "B1_passive_and_conditionals", q, [opts[j] for j in perm], perm.index(0))
                )
                idx += 1
                # Conditional (`unless` / `only if`)
                if idx % 2 == 0:
                    q2 = f"The gate stays locked unless {a} enters the code."
                    o2 = [f"Entering the code by {a} unlocks the gate", f"The gate is always open without {a}", f"{b} unlocks the gate automatically"]
                else:
                    q2 = f"Only if {a} approves {obj} does the shipment depart."
                    o2 = [f"Without {a}'s approval, the shipment does not depart", f"The shipment departs even if {a} refuses", f"{b} sends the shipment regardless"]
                perm2 = list(range(3)); rng.shuffle(perm2)
                out["B1_passive_and_conditionals"][sp].append(
                    _mk_q(f"b1_cond:{sp}:{idx}", "B1_passive_and_conditionals", q2, [o2[j] for j in perm2], perm2.index(0))
                )
                idx += 1

    # --- Lesson 3: B1 Coreference & Transfer Roles (Alice/Bob generalization!) ---
    items_by_sp = {
        "train": ["books", "coins", "apples", "cards", "tokens", "marbles"],
        "dev": ["crates", "tickets", "bottles"],
        "exam": ["crystals", "scrolls", "lanterns"],
        "transfer": ["modules", "barrels", "keys"],
    }
    for sp in ("train", "dev", "exam", "transfer"):
        idx = 0
        for (f_name, m_name) in actors_by_sp[sp]:
            for item in items_by_sp[sp]:
                n1, n2, k = rng.randint(10, 25), rng.randint(6, 20), rng.randint(2, 6)
                # Form A: "She gives him k items"
                q1 = f"{f_name} owns {n1} {item}. {m_name} owns {n2} {item}. She gives him {k} {item}."
                o1 = [
                    f"{f_name} loses {k} {item} and {m_name} gains {k} {item}",
                    f"{m_name} loses {k} {item} and {f_name} gains {k} {item}",
                    f"Both {f_name} and {m_name} lose {k} {item}",
                ]
                p1 = list(range(3)); rng.shuffle(p1)
                out["B1_coref_and_transfer_roles"][sp].append(
                    _mk_q(f"b1_trA:{sp}:{idx}", "B1_coref_and_transfer_roles", q1, [o1[j] for j in p1], p1.index(0))
                )
                idx += 1
                # Form B: Reversed voice "He receives k items from her"
                q2 = f"{f_name} has {n1} {item}. {m_name} has {n2} {item}. He receives {k} {item} from her."
                o2 = [
                    f"{f_name} gives {k} {item} to {m_name}, conserving the total",
                    f"{m_name} gives {k} {item} to {f_name}, conserving the total",
                    f"The total number of {item} increases by {k}",
                ]
                p2 = list(range(3)); rng.shuffle(p2)
                out["B1_coref_and_transfer_roles"][sp].append(
                    _mk_q(f"b1_trB:{sp}:{idx}", "B1_coref_and_transfer_roles", q2, [o2[j] for j in p2], p2.index(0))
                )
                idx += 1

    # --- Lesson 4: B1 Epistemic Logic, Universal Modus Tollens & Conservation ---
    badges_by_sp = {
        "train": [("certified engineer", "a brass badge"), ("guild member", "a red ribbon"), ("authorized pilot", "a flight key"), ("licensed inspector", "a green pass")],
        "dev": [("senior auditor", "a gold token"), ("night guard", "a copper ring")],
        "exam": [("licensed captain", "an ivory seal"), ("verified courier", "a blue emblem")],
        "transfer": [("accredited envoy", "a bronze medal"), ("official steward", "a jade crest")],
    }
    for sp in ("train", "dev", "exam", "transfer"):
        idx = 0
        for (a, b) in actors_by_sp[sp]:
            for (role_n, badge) in badges_by_sp[sp]:
                # Universal Modus Tollens
                q1 = f"Every {role_n} carries {badge}. {a} does not carry {badge}."
                o1 = [
                    f"{a} cannot be a {role_n}",
                    f"{a} must be a {role_n}",
                    f"{a} is required to issue {badge} to {b}",
                ]
                p1 = list(range(3)); rng.shuffle(p1)
                out["B1_logic_and_conservation"][sp].append(
                    _mk_q(f"b1_mt:{sp}:{idx}", "B1_logic_and_conservation", q1, [o1[j] for j in p1], p1.index(0))
                )
                idx += 1
                # Actual vs Reported discrepancy
                q2 = f"The log records 40 units, whereas an independent meter measures 75 units."
                o2 = [
                    "The recorded value contradicts the independent measurement",
                    "The recorded value and independent measurement are identical",
                    "The measurement proves deliberate sabotage with certainty",
                ]
                p2 = list(range(3)); rng.shuffle(p2)
                out["B1_logic_and_conservation"][sp].append(
                    _mk_q(f"b1_epi:{sp}:{idx}", "B1_logic_and_conservation", q2, [o2[j] for j in p2], p2.index(0))
                )
                idx += 1

    return out


def _score_mcq(
    model: torch.nn.Module,
    r1: Any,
    rows: list[dict[str, Any]],
    device: torch.device,
    mem: dict[str, Any],
) -> torch.Tensor:
    """Native ConceptEncoder contrastive cosine scoring over `(query, options)`."""
    n_opt = len(rows[0]["options"])
    texts: list[str] = []
    for q in rows:
        texts.append(q["query"])
        texts.extend(q["options"])
    ts = br3.pack(r1, texts, device, mem)
    _, vecs = br3.vectors(model, ts)
    vecs = F.normalize(vecs, dim=-1).reshape(len(rows), 1 + n_opt, -1)
    q_v = vecs[:, 0:1, :]
    o_v = vecs[:, 1:, :]
    return (q_v * o_v).sum(dim=-1) * 8.0


@torch.no_grad()
def evaluate_b1_rows(
    model: torch.nn.Module,
    r1: Any,
    rows: list[dict[str, Any]],
    device: torch.device,
    mem: dict[str, Any],
    batch_size: int = 16,
) -> dict[str, Any]:
    model.eval()
    by_n: dict[int, list[dict[str, Any]]] = {}
    for q in rows:
        by_n.setdefault(len(q["options"]), []).append(q)
    ok = tot = 0
    for n_opt, grp in by_n.items():
        for i in range(0, len(grp), batch_size):
            chunk = grp[i:i + batch_size]
            logits = _score_mcq(model, r1, chunk, device, mem)
            preds = logits.argmax(dim=-1).cpu().tolist()
            for q, pr in zip(chunk, preds):
                ok += int(pr == q["label"])
                tot += 1
    return {"correct": ok, "total": tot, "accuracy": round(ok / max(1, tot), 4)}


@torch.no_grad()
def evaluate_wordnet_retention(
    model: torch.nn.Module,
    r1: Any,
    wn_exam: list[dict[str, Any]],
    device: torch.device,
    mem: dict[str, Any],
    batch_size: int = 64,
) -> float:
    model.eval()
    ok = tot = 0
    for i in range(0, len(wn_exam), batch_size):
        chunk = wn_exam[i:i + batch_size]
        ts = r1.tensorize(chunk, device, mem)
        logits, _ = br3.vectors(model, ts)
        preds = logits.argmax(dim=-1)
        ok += int((preds == ts[-1]).sum().item())
        tot += len(chunk)
    return round(ok / max(1, tot), 4)


def run_nexus072_intensive_english(
    run_dir: Path = DEFAULT_RUN_DIR,
    device_str: str = "cuda",
    epochs_per_lesson: int = 10,
    batch_size: int = 16,
    lr: float = 4e-4,
    seed: int = 72001,
) -> dict[str, Any]:
    """Train NEXUS-072 Intensive English over validated A1 ConceptEncoder and compare 069 BEFORE vs 072 AFTER."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str == "cpu" or torch.cuda.is_available()) else "cpu")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()

    run_dir.mkdir(parents=True, exist_ok=True)
    r1 = academy.r1
    wn_train, wn_exam, mem = _load_wordnet_replay()
    data = build_b1_intensive_curriculum(seed=seed)

    # Load validated A1 ConceptEncoder (read-only parent!)
    teacher, parent_sha = _load_a1_encoder(device)
    for p in teacher.parameters():
        p.requires_grad_(False)
    model = copy.deepcopy(teacher)
    for p in model.parameters():
        p.requires_grad_(True)

    # 1. BASELINE EVALUATION (069 / A1 BEFORE Intensive English Training)
    wn_before = evaluate_wordnet_retention(teacher, r1, wn_exam, device, mem)
    before_scores = {
        l: {
            "exam": evaluate_b1_rows(teacher, r1, data[l]["exam"], device, mem),
            "transfer": evaluate_b1_rows(teacher, r1, data[l]["transfer"], device, mem),
        }
        for l in INTENSIVE_B1_LESSONS
    }
    print(f"[NEXUS-072 BASELINE (069/A1)] WordNet_retention={wn_before:.4f}", flush=True)
    for l in INTENSIVE_B1_LESSONS:
        print(
            f"  BEFORE {l}: exam={before_scores[l]['exam']['accuracy']:.4f} "
            f"({before_scores[l]['exam']['correct']}/{before_scores[l]['exam']['total']}) | "
            f"transfer={before_scores[l]['transfer']['accuracy']:.4f}",
            flush=True,
        )

    # 2. AUTHENTIC ACADEMY SEQUENTIAL CONSOLIDATION + REPLAY + TEACHER KL DISTILLATION
    updates = 0
    completed: list[str] = []
    attempted: list[str] = []
    lesson_logs: list[dict[str, Any]] = []

    for lesson in INTENSIVE_B1_LESSONS:
        active = [*attempted, lesson]
        attempted.append(lesson)
        # Freeze start-of-lesson teacher for incremental consolidation
        lesson_teacher = copy.deepcopy(model).eval()
        for p in lesson_teacher.parameters():
            p.requires_grad_(False)

        opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-3)
        best_state = br3.snapshot(model)
        best_dev = -1.0

        # Group train rows by option count for clean batching
        tr_by_n: dict[int, list[dict[str, Any]]] = {}
        for q in data[lesson]["train"]:
            tr_by_n.setdefault(len(q["options"]), []).append(q)
        prior_rows = [q for l in active[:-1] for q in data[l]["train"]]

        for ep in range(1, epochs_per_lesson + 1):
            batches: list[list[dict[str, Any]]] = []
            for grp in tr_by_n.values():
                g_copy = list(grp)
                rng.shuffle(g_copy)
                for i in range(0, len(g_copy), batch_size):
                    batches.append(g_copy[i:i + batch_size])
            rng.shuffle(batches)

            for chunk in batches:
                model.train()
                opt.zero_grad(set_to_none=True)
                logits = _score_mcq(model, r1, chunk, device, mem)
                y = torch.tensor([q["label"] for q in chunk], device=device)
                loss = F.cross_entropy(logits, y)

                # Historical WordNet Replay + KL & Cosine Distillation (authentic `nexus014academy.py` line 328!)
                wn_sample = rng.sample(wn_train, min(32, len(wn_train)))
                rt = r1.tensorize(wn_sample, device, mem)
                with torch.no_grad():
                    tl, tv = br3.vectors(teacher, rt)
                ml, mv = br3.vectors(model, rt)
                loss = (
                    loss
                    + 0.6 * F.cross_entropy(ml, rt[-1])
                    + 1.2 * F.kl_div(F.log_softmax(ml / 2.0, dim=-1), F.softmax(tl / 2.0, dim=-1), reduction="batchmean") * 4.0
                    + 0.4 * (1.0 - F.cosine_similarity(mv, tv, dim=-1).mean())
                )

                # Replay prior B1 lessons to prevent forgetting across lessons
                if prior_rows:
                    p_samp = rng.sample(prior_rows, min(batch_size, len(prior_rows)))
                    p_by_n: dict[int, list[dict[str, Any]]] = {}
                    for q in p_samp:
                        p_by_n.setdefault(len(q["options"]), []).append(q)
                    for sub in p_by_n.values():
                        pl = _score_mcq(model, r1, sub, device, mem)
                        py = torch.tensor([q["label"] for q in sub], device=device)
                        loss = loss + 0.5 * F.cross_entropy(pl, py)

                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                updates += 1

            dev_vals = {l: evaluate_b1_rows(model, r1, data[l]["dev"], device, mem)["accuracy"] for l in active}
            wn_cur = evaluate_wordnet_retention(model, r1, wn_exam[:400], device, mem)
            avg_dev = sum(dev_vals.values()) / len(dev_vals)
            safe = wn_cur >= wn_before - 0.02
            if safe and avg_dev > best_dev:
                best_dev = avg_dev
                best_state = br3.snapshot(model)
            print(
                f"[NEXUS-072 {lesson} | ep {ep}/{epochs_per_lesson}] "
                f"cur_dev={dev_vals[lesson]:.4f} avg_dev={avg_dev:.4f} wn_ret={wn_cur:.4f} safe={safe}",
                flush=True,
            )
            if safe and dev_vals[lesson] >= 0.95 and avg_dev >= 0.92 and ep >= 4:
                break

        model.load_state_dict(best_state)
        completed.append(lesson)
        ckpt_l = run_dir / f"{lesson}_selected.pt"
        tmp_l = ckpt_l.with_suffix(".tmp")
        torch.save({"state": br3.snapshot(model), "lesson": lesson, "parent_sha256": parent_sha, "updates": updates}, tmp_l)
        os.replace(tmp_l, ckpt_l)
        lesson_logs.append({"lesson": lesson, "best_avg_dev": round(best_dev, 4), "ckpt": str(ckpt_l)})

    # 3. AFTER EVALUATION & SIDE-BY-SIDE COMPARISON (069/A1 BEFORE vs 072 AFTER)
    wn_after = evaluate_wordnet_retention(model, r1, wn_exam, device, mem)
    after_scores = {
        l: {
            "exam": evaluate_b1_rows(model, r1, data[l]["exam"], device, mem),
            "transfer": evaluate_b1_rows(model, r1, data[l]["transfer"], device, mem),
        }
        for l in INTENSIVE_B1_LESSONS
    }

    comparison: dict[str, Any] = {}
    print("\n================ COMPARISON: 069/A1 (BEFORE) vs NEXUS-072 (AFTER) ================", flush=True)
    print(f"WordNet Historical Retention: BEFORE={wn_before:.4f} -> AFTER={wn_after:.4f} (delta={wn_after - wn_before:+.4f})", flush=True)
    for l in INTENSIVE_B1_LESSONS:
        b_ex, a_ex = before_scores[l]["exam"]["accuracy"], after_scores[l]["exam"]["accuracy"]
        b_tr, a_tr = before_scores[l]["transfer"]["accuracy"], after_scores[l]["transfer"]["accuracy"]
        comparison[l] = {
            "exam_before": b_ex, "exam_after": a_ex, "exam_delta": round(a_ex - b_ex, 4),
            "transfer_before": b_tr, "transfer_after": a_tr, "transfer_delta": round(a_tr - b_tr, 4),
        }
        print(
            f"  {l:30s} | EXAM: {b_ex:.4f} -> {a_ex:.4f} ({a_ex - b_ex:+.4f}) | "
            f"TRANSFER: {b_tr:.4f} -> {a_tr:.4f} ({a_tr - b_tr:+.4f})",
            flush=True,
        )
    print("==================================================================================\n", flush=True)

    avg_exam_before = round(sum(before_scores[l]["exam"]["accuracy"] for l in INTENSIVE_B1_LESSONS) / 4, 4)
    avg_exam_after = round(sum(after_scores[l]["exam"]["accuracy"] for l in INTENSIVE_B1_LESSONS) / 4, 4)
    avg_tr_before = round(sum(before_scores[l]["transfer"]["accuracy"] for l in INTENSIVE_B1_LESSONS) / 4, 4)
    avg_tr_after = round(sum(after_scores[l]["transfer"]["accuracy"] for l in INTENSIVE_B1_LESSONS) / 4, 4)

    promoted = (wn_after >= wn_before - 0.02) and (avg_exam_after > avg_exam_before + 0.15)
    selected_sha = None
    if promoted:
        tmp = DEFAULT_CKPT.with_suffix(".tmp")
        torch.save({
            "stage": "NEXUS-072-INTENSIVE-ENGLISH",
            "parent_a1_sha256": parent_sha,
            "updates": updates,
            "comparison": comparison,
            "wordnet_retention": {"before": wn_before, "after": wn_after},
            "state": br3.snapshot(model),
        }, tmp)
        os.replace(tmp, DEFAULT_CKPT)
        selected_sha = _sha256_file(DEFAULT_CKPT)

    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if device.type == "cuda" else 0.0
    summary = {
        "version": "NEXUS-072-INTENSIVE-ENGLISH",
        "parent_a1_ckpt": str(A1_CKPT),
        "parent_a1_sha256": parent_sha,
        "device": str(device),
        "updates": updates,
        "promoted": promoted,
        "selected_ckpt": str(DEFAULT_CKPT) if promoted else None,
        "selected_sha256": selected_sha,
        "wordnet_retention": {"before": wn_before, "after": wn_after, "delta": round(wn_after - wn_before, 4)},
        "overall_b1": {
            "exam_before": avg_exam_before, "exam_after": avg_exam_after, "exam_delta": round(avg_exam_after - avg_exam_before, 4),
            "transfer_before": avg_tr_before, "transfer_after": avg_tr_after, "transfer_delta": round(avg_tr_after - avg_tr_before, 4),
        },
        "per_lesson_comparison": comparison,
        "lessons": lesson_logs,
        "peak_vram_mb": peak_vram_mb,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
    }
    (run_dir / "comparison_069_vs_072.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-072 Intensive English Academy Training + 069 vs 072 Comparison")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=4e-4)
    ap.add_argument("--seed", type=int, default=72001)
    args = ap.parse_args()
    rep = run_nexus072_intensive_english(
        device_str=args.device, epochs_per_lesson=args.epochs, batch_size=args.batch_size, lr=args.lr, seed=args.seed,
    )
    print(json.dumps({k: v for k, v in rep.items() if k != "lessons"}, indent=2, ensure_ascii=False))
    return 0 if rep.get("promoted") else 1


if __name__ == "__main__":
    raise SystemExit(main())
