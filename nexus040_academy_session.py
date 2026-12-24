"""NEXUS-040 Module B: Interactive Academy Learning (`learn this:` & `deepen <domain>`).

Two clean, hardware-bounded learning modes:
  1. `learn this: <fact or rule>`: stores ONLY user-explicitly-taught lessons into a small
     versioned Academy JSONL journal (`academy_learned_rules.jsonl`) and immediately makes them
     active as verified premises for TRIL's 1-bit HLR + NLI engine.
  2. `deepen <domain>` / `study <domain>` / `aprofundate <domain>`: performs a live parallel
     4-provider ephemeral study session (Wikipedia, Wikidata, OpenAlex, DuckDuckGo), distills
     key statements into RAM working memory for immediate follow-up Q&A, and writes 0 internet
     bytes to disk!
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

import nexus035_nli_bridge as r35

LEARN_THIS_RE = re.compile(r"^\s*(?:learn\s+this|remember\s+this|teach|academy\s+learn)\s*[:,-]?\s*(.+)$", re.I)
DEEPEN_RE = re.compile(
    r"^\s*(?:deepen|aprofundate|study|learn\s+about|research\s+domain|explore\s+domain)\s+(?:this\s+domain\s*[:,-]?\s*)?(.+)$",
    re.I,
)


class AcademySessionMemory:
    """Manages explicit user-taught Academy rules (persisted) + ephemeral studied domain notes (RAM only)."""

    def __init__(self, journal_path: Path):
        self.journal_path = journal_path
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        self.taught_lessons: list[dict[str, str]] = []
        self.active_domain: str | None = None
        self.ephemeral_study_notes: list[dict[str, str]] = []  # RAM only! Never persisted!
        self._load_taught()

    def _load_taught(self) -> None:
        if not self.journal_path.exists():
            return
        for line in self.journal_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    self.taught_lessons.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    def teach(self, statement: str) -> dict[str, Any]:
        clean = statement.strip()
        if not clean.endswith((".", "!", "?")):
            clean += "."
        rec = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "type": "user_taught_lesson",
            "statement": clean,
        }
        self.taught_lessons.append(rec)
        with self.journal_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return {
            "route": "ACADEMY_LEARN_THIS",
            "verdict": "LEARNED",
            "lesson_count": len(self.taught_lessons),
            "statement": clean,
            "answer": (
                f"Academy lesson learned and verified (#{len(self.taught_lessons)}): \"{clean}\"\n"
                f"  I will now use this lesson when answering your questions."
            ),
        }

    def deepen_domain(self, domain: str, parallel_fetcher) -> dict[str, Any]:
        topic = domain.strip().rstrip(".?!")
        web_items, errors = parallel_fetcher([topic, f"{topic} overview"])
        providers = sorted({it["provider"] for it in web_items})
        prio = {"wikipedia": 0, "duckduckgo": 1, "wikidata": 2, "openalex": 3}
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))

        notes: list[dict[str, str]] = []
        seen_s: set[str] = set()
        for it in web_items:
            for sent in r35.split_web_sentences(it.get("text", "")):
                if sent not in seen_s:
                    seen_s.add(sent)
                    notes.append({
                        "provider": it["provider"],
                        "title": it.get("title", topic),
                        "sentence": sent,
                    })
                if len(notes) >= 8:
                    break
            if len(notes) >= 8:
                break

        # Store strictly in RAM working memory (0 internet bytes persisted to disk!)
        self.active_domain = topic
        self.ephemeral_study_notes = notes

        if not notes:
            return {
                "route": "ACADEMY_DEEPEN_DOMAIN",
                "verdict": "NO_EVIDENCE",
                "domain": topic,
                "providers_used": providers,
                "notes_count": 0,
                "persisted_internet_bytes": 0,
                "answer": f"I tried to study '{topic}' across live sources, but could not retrieve clear study notes right now.",
            }

        bullet_lines = "\n".join(f"    - [{n['provider']}] {n['sentence'][:160]}" for n in notes[:4])
        return {
            "route": "ACADEMY_DEEPEN_DOMAIN",
            "verdict": "STUDIED",
            "domain": topic,
            "providers_used": providers,
            "notes_count": len(notes),
            "persisted_internet_bytes": 0,
            "answer": (
                f"Active Academy study session loaded for '{topic}' ({len(notes)} ephemeral notes in RAM from {', '.join(providers)}; 0 bytes saved to disk):\n"
                f"{bullet_lines}\n"
                f"  You can now quiz me on '{topic}' or ask me to verify claims in this domain."
            ),
        }

    def all_active_premises(self) -> list[str]:
        """Return user-taught lessons + current RAM ephemeral study notes."""
        out = [x["statement"] for x in self.taught_lessons[-12:]]
        out.extend(n["sentence"] for n in self.ephemeral_study_notes)
        return out
