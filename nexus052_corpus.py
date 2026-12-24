"""NEXUS-052A: 100% Public-Domain Philosophy & Evidence-Grounded Synthesis Corpus Builder.

Zero external LLMs, zero synthetic LLM-generated text. Downloads clean public-domain classic
philosophy books from Project Gutenberg + public Wikipedia philosophy/logic/CS articles into a
versioned, SHA-256-logged corpus directory (`runs/NEXUS-052-DECODER/corpus/`) with strictly
disjoint train / val / exam splits.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import time
import urllib.parse
import urllib.request
from typing import Any

from nexus.checkpoint import file_hash, write_json

ROOT = Path(__file__).resolve().parent
DEFAULT_CORPUS_DIR = ROOT / "runs" / "NEXUS-052-DECODER" / "corpus"

# Public-domain classic philosophy works (Project Gutenberg plain-text UTF-8)
GUTENBERG_BOOKS: list[tuple[str, int, str]] = [
    ("russell_problems_of_philosophy", 5827, "Bertrand Russell - The Problems of Philosophy"),
    ("descartes_discourse_on_method", 59, "Rene Descartes - Discourse on the Method"),
    ("hume_human_understanding", 9662, "David Hume - An Enquiry Concerning Human Understanding"),
    ("mill_on_liberty", 34901, "John Stuart Mill - On Liberty"),
    ("marcus_aurelius_meditations", 2680, "Marcus Aurelius - Meditations"),
    ("plato_apology", 1656, "Plato - Apology"),
    ("aristotle_nicomachean_ethics", 8438, "Aristotle - Nicomachean Ethics"),
]

# Public Wikipedia articles on philosophy, logic, epistemology, mind, science & computing
WIKI_TOPICS: list[str] = [
    "Philosophy", "Epistemology", "Logic", "Metaphysics", "Ethics", "Philosophy_of_mind",
    "Free_will", "Determinism", "Consciousness", "Artificial_intelligence", "Turing_test",
    "Chinese_room", "Rationalism", "Empiricism", "Skepticism", "Stoicism", "Existentialism",
    "Pragmatism", "Phenomenology_(philosophy)", "Dialectic", "Scientific_method", "Falsifiability",
    "Occam's_razor", "Bayesian_inference", "Deductive_reasoning", "Inductive_reasoning",
    "Counterfactual_conditional", "Causality", "Information_theory", "Computability_theory",
    "Algorithm", "Data_structure", "Software_architecture", "Object-oriented_programming",
    "Concurrency_(computer_science)", "Digital_signal_processing", "Game_engine",
    "C++", "Python_(programming_language)", "Critical_thinking",
]

UA = "TRIL-Nexus-CorpusBuilder/052 (Educational Research; Public Domain Texts)"


def _http_get_text(url: str, timeout: float = 12.0) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(2_500_000)
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return raw.decode("utf-8", errors="ignore")


def _strip_gutenberg(raw: str) -> str:
    start_m = re.search(r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", raw, re.I)
    end_m = re.search(r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK", raw, re.I)
    s = raw[start_m.end():] if start_m else raw
    if end_m:
        s = s[: end_m.start() - (start_m.end() if start_m else 0)]
    return s


def _normalize_prose(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2014", " - ").replace("\u2013", " - ").replace("\u2026", "...")
    text = re.sub(r"\[[0-9]+\]", "", text)
    # Join single linebreaks inside Gutenberg paragraphs while preserving paragraph breaks
    paras = re.split(r"\n\s*\n+", text)
    clean_paras: list[str] = []
    for p in paras:
        p = re.sub(r"\s+", " ", p).strip()
        if len(p) < 80 or len(p) > 1400:
            continue
        if sum(c.isalpha() for c in p) / max(1, len(p)) < 0.72:
            continue
        # Skip chapter headers / tables of contents / Gutenberg license boilerplate
        if re.match(r"^(?:CHAPTER|BOOK|SECTION|PART|CONTENTS|PREFACE|FOOTNOTES)\b", p, re.I) and len(p) < 120:
            continue
        clean_paras.append(p)
    return "\n\n".join(clean_paras)


def fetch_gutenberg_book(book_id: int) -> str:
    urls = [
        f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt",
        f"https://www.gutenberg.org/files/{book_id}/{book_id}-0.txt",
        f"https://www.gutenberg.org/files/{book_id}/{book_id}.txt",
    ]
    for u in urls:
        try:
            raw = _http_get_text(u, timeout=12.0)
            if len(raw) > 5000:
                return _normalize_prose(_strip_gutenberg(raw))
        except Exception:
            continue
    return ""


def fetch_wiki_article(title: str) -> str:
    q = urllib.parse.quote(title)
    url = (
        f"https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1"
        f"&exsectionformat=plain&titles={q}&format=json&redirects=1"
    )
    try:
        data = json.loads(_http_get_text(url, timeout=8.0))
        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            ext = page.get("extract") or ""
            if len(ext) > 400:
                return _normalize_prose(ext[:35_000])
    except Exception:
        pass
    return ""


def _split_sentences(para: str) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if len(s.strip()) >= 25]
    return sents


def _build_grounded_sft_examples(docs: list[tuple[str, str, list[str]]], seed: int = 52) -> list[dict[str, str]]:
    """Build grounded evidence->synthesis, dialectical philosophy, and epistemic explanation pairs natively."""
    rng = random.Random(seed)
    examples: list[dict[str, str]] = []

    for doc_id, topic_label, paras in docs:
        clean_topic = topic_label.replace("_", " ").replace(" - ", ": ")
        is_phil = any(k in doc_id.lower() for k in ("russell", "descartes", "hume", "mill", "marcus", "plato", "aristotle", "philosoph", "epistem", "ethic", "free_will", "determin", "consc", "mind", "stoic", "skeptic", "dialectic", "turing", "chinese_room"))

        for i, p in enumerate(paras):
            sents = _split_sentences(p)
            if len(sents) < 2:
                continue

            # Mode 1: Grounded Evidence Synthesis
            ev_text = " ".join(sents[:3])[:420]
            ans_text = " ".join(sents[:2])[:320]
            q_templates = [
                f"What do the sources explain about {clean_topic}?",
                f"Summarize the key idea regarding {clean_topic}.",
                f"How should we understand {clean_topic} based on the evidence?",
            ]
            examples.append({
                "doc_id": doc_id,
                "mode": "SYNTHESIS",
                "prompt": f"[MODE: SYNTHESIS]\n[QUESTION] {q_templates[i % len(q_templates)]}\n[EVIDENCE] {ev_text}\n[ANSWER] ",
                "target": f"Based on the available evidence on {clean_topic}, {ans_text[0].lower() + ans_text[1:]}",
            })

            # Mode 2: Dialectical Philosophy (Thesis / Antithesis / Counterfactual / Synthesis)
            if is_phil and len(sents) >= 3:
                thesis = sents[0][:170]
                antithesis = sents[1][:170]
                synth = sents[2][:170]
                examples.append({
                    "doc_id": doc_id,
                    "mode": "PHILOSOPHY",
                    "prompt": (
                        f"[MODE: PHILOSOPHY]\n"
                        f"[QUESTION] Reflect philosophically on {clean_topic}.\n"
                        f"[EVIDENCE] {thesis} | {antithesis} | {synth}\n"
                        f"[ANSWER] "
                    ),
                    "target": (
                        f"Thesis: {thesis} "
                        f"Antithesis: However, one must also weigh the tension that {antithesis[0].lower() + antithesis[1:]} "
                        f"Counterfactual: If we drop this assumption, our conclusion shifts because certainty depends on the premise. "
                        f"Synthesis: {synth}"
                    ),
                })

            # Mode 3: Epistemic Explanation (YES / UNCERTAIN grounded in evidence)
            if i % 4 == 0:
                verdict = "YES" if i % 8 == 0 else "UNCERTAIN"
                ev_short = sents[0][:240]
                if verdict == "YES":
                    tgt = f"Yes, the retrieved evidence supports this claim: {ev_short}"
                else:
                    tgt = f"The available evidence is not sufficient for certainty. What we can say reliably is: {ev_short}"
                examples.append({
                    "doc_id": doc_id,
                    "mode": "EPISTEMIC",
                    "prompt": f"[MODE: EPISTEMIC]\n[VERDICT] {verdict}\n[EVIDENCE] {ev_short}\n[ANSWER] ",
                    "target": tgt,
                })

    rng.shuffle(examples)
    return examples


def build_or_load_corpus(out_dir: Path = DEFAULT_CORPUS_DIR, max_books: int = 7, max_wiki: int = 40) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "corpus_manifest.json"
    if manifest_path.exists() and (out_dir / "pretrain_train.txt").exists() and (out_dir / "sft_train.jsonl").exists():
        print(f"Reusing existing versioned corpus: {manifest_path}", flush=True)
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    docs: list[tuple[str, str, list[str]]] = []
    sources_log: list[dict[str, Any]] = []

    print(f"Building NEXUS-052 public-domain corpus in {out_dir}...", flush=True)
    for slug, bid, label in GUTENBERG_BOOKS[:max_books]:
        txt = fetch_gutenberg_book(bid)
        if txt:
            paras = [p for p in txt.split("\n\n") if len(p) >= 80][:350]
            docs.append((slug, label, paras))
            sources_log.append({"id": slug, "source": f"gutenberg:{bid}", "paragraphs": len(paras), "chars": sum(len(p) for p in paras)})
            print(f"  [Gutenberg] {slug}: {len(paras)} paras ({sum(len(p) for p in paras):,} chars)", flush=True)
        else:
            print(f"  [Gutenberg] {slug}: skipped (unavailable)", flush=True)

    for topic in WIKI_TOPICS[:max_wiki]:
        txt = fetch_wiki_article(topic)
        if txt:
            paras = [p for p in txt.split("\n\n") if len(p) >= 80][:60]
            if paras:
                docs.append((f"wiki_{topic.lower()}", topic.replace("_", " "), paras))
                sources_log.append({"id": f"wiki_{topic.lower()}", "source": f"wikipedia:{topic}", "paragraphs": len(paras), "chars": sum(len(p) for p in paras)})
    print(f"  [Wikipedia] loaded {sum(1 for s in sources_log if s['source'].startswith('wikipedia:'))} public articles", flush=True)

    if not docs:
        raise RuntimeError("Could not download any public corpus documents (check network access).")

    # Disjoint paragraph splits for Stage 1 pre-training (90% train / 10% val)
    all_paras = [p for _, _, ps in docs for p in ps]
    rng = random.Random(52)
    rng.shuffle(all_paras)
    n_val_p = max(40, int(0.10 * len(all_paras)))
    val_paras = all_paras[:n_val_p]
    train_paras = all_paras[n_val_p:]

    pretrain_train_path = out_dir / "pretrain_train.txt"
    pretrain_val_path = out_dir / "pretrain_val.txt"
    pretrain_train_path.write_text("\n\n".join(train_paras), encoding="utf-8")
    pretrain_val_path.write_text("\n\n".join(val_paras), encoding="utf-8")

    # Strictly disjoint splits for Stage 2 Grounded SFT (85% train / 7.5% val / 7.5% unseen exam)
    sft_all = _build_grounded_sft_examples(docs, seed=52)
    n_exam = max(40, int(0.075 * len(sft_all)))
    n_val = max(40, int(0.075 * len(sft_all)))
    sft_exam = sft_all[:n_exam]
    sft_val = sft_all[n_exam: n_exam + n_val]
    sft_train = sft_all[n_exam + n_val:]

    def _dump_jsonl(path: Path, rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    sft_train_path = out_dir / "sft_train.jsonl"
    sft_val_path = out_dir / "sft_val.jsonl"
    sft_exam_path = out_dir / "sft_exam.jsonl"
    _dump_jsonl(sft_train_path, sft_train)
    _dump_jsonl(sft_val_path, sft_val)
    _dump_jsonl(sft_exam_path, sft_exam)

    manifest = {
        "version": "NEXUS-052-CORPUS-v1",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "sources_count": len(sources_log),
        "pretrain_train_chars": pretrain_train_path.stat().st_size,
        "pretrain_val_chars": pretrain_val_path.stat().st_size,
        "sft_train_count": len(sft_train),
        "sft_val_count": len(sft_val),
        "sft_exam_count": len(sft_exam),
        "files": {
            "pretrain_train": str(pretrain_train_path),
            "pretrain_val": str(pretrain_val_path),
            "sft_train": str(sft_train_path),
            "sft_val": str(sft_val_path),
            "sft_exam": str(sft_exam_path),
        },
        "sha256": {
            "pretrain_train": file_hash(pretrain_train_path),
            "pretrain_val": file_hash(pretrain_val_path),
            "sft_train": file_hash(sft_train_path),
            "sft_val": file_hash(sft_val_path),
            "sft_exam": file_hash(sft_exam_path),
        },
        "sources": sources_log,
    }
    write_json(manifest_path, manifest)
    print(
        f"Corpus ready ({manifest['elapsed_seconds']}s): "
        f"pretrain={manifest['pretrain_train_chars']:,} bytes | "
        f"SFT train={len(sft_train)}, val={len(sft_val)}, exam={len(sft_exam)}",
        flush=True,
    )
    return manifest


if __name__ == "__main__":
    build_or_load_corpus()
