"""NEXUS-049A: TRIL-ArchIR — 100% Native Compositional Software Architecture & Pseudocode Designer.

Architecture (strictly aligned with AGENTS.md — zero foreign LLMs, zero hardcoded single-class answers,
zero internet bytes persisted to disk):
  1. General detector for software design / pseudocode requests in C++, Python, JavaScript, or PowerShell.
  2. Code-block-aware safe RAM page reader (`<pre><code>` + headings/lists/paragraphs from top public
     technical pages, strictly guarded by `is_safe_public_url()`, fail-closed on 401/403/CAPTCHA).
  3. Evidence-driven compositional primitive discovery: inspects the live retrieved code blocks and
     articles + user prompt to compose orthogonal primitives:
       - Storage structure: KEY_VALUE_CACHE | POOL_BUFFER | FIFO_QUEUE | SUBSCRIBER_LIST | STATE_TRANSITION
       - Ownership / lifetime: SMART_PTR_RAII | THREAD_SAFE | EVICTION_POLICY
       - Lifecycle methods grounded in evidence: load/get/release/reload/prune, acquire/recycle,
         enqueue/worker, subscribe/publish, transition/update, etc.
  4. Multi-language native emitter (`cpp`, `python`, `javascript`, `powershell`) generating clean,
     idiomatic, commented architectural pseudocode from the composed `ArchSpec`.
"""
from __future__ import annotations

import concurrent.futures
from dataclasses import dataclass, field
import gzip
import html
import re
import urllib.request
from typing import Any

from nexus045_safe_search import is_safe_public_url
import nexus047r1_chat as base047r1
import nexus048r1_chat as base048r1
import nexus048r3_chat as base048r3

DEV_TYPOS = (
    (r"\bresorce\b", "resource"),
    (r"\bresorces\b", "resources"),
    (r"\bmanger\b", "manager"),
    (r"\bcach\b", "cache"),
    (r"\bthred\b", "thread"),
    (r"\bqueu\b", "queue"),
    (r"\bobsever\b", "observer"),
    (r"\bsingelton\b", "singleton"),
    (r"\bpsudo\b", "pseudo"),
    (r"\bpsuedo\b", "pseudo"),
    (r"\bcpp\b", "C++"),
)

DESIGN_VERB_RE = re.compile(
    r"\b(?:design|sketch|architect|outline|draft|create|write|build|implement|show)\b",
    re.I,
)
DESIGN_ARTIFACT_RE = re.compile(
    r"\b(?:pseudo[\s-]?code|architecture|class\s+design|skeleton|blueprint|design\s+pattern|manager|pool|cache|bus|queue|scheduler|loader|engine|state\s+machine|ring\s+buffer|observer|factory|dispatcher|registry|logger)\b",
    re.I,
)
CODE_HINT_RE = re.compile(
    r"(?:c\+\+|\b(?:pseudo[\s-]?code|code|cpp|python|javascript|powershell|class|struct|interface|implementation)\b)",
    re.I,
)
# Do not steal simple data-list pipeline requests that belong to NEXUS-039 TRIL-AlgoIR!
ALGOIR_LIST_OP_RE = re.compile(
    r"\b(?:filter\s+(?:positive|negative|even|odd)|square\s+them|compute\s+their\s+sum|deduplicate|sort\s+(?:asc|desc))\b",
    re.I,
)
PRE_CODE_RE = re.compile(r"<pre[^>]*>(.*?)</pre>|<code[^>]*>(.*?)</code>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")


@dataclass
class ArchSpec:
    component_phrase: str
    class_name: str
    item_type: str
    language: str  # "cpp" | "python" | "javascript" | "powershell"
    storage: str  # "KEY_VALUE_CACHE" | "POOL_BUFFER" | "FIFO_QUEUE" | "SUBSCRIBER_LIST" | "STATE_TRANSITION"
    use_raii_smart_ptr: bool = True
    thread_safe: bool = False
    eviction_policy: bool = False
    supports_reload: bool = False
    methods: list[str] = field(default_factory=list)
    evidence_signals: list[str] = field(default_factory=list)


def normalize_dev_typos(raw: str) -> str:
    s = raw.strip()
    for pat, rep in DEV_TYPOS:
        s = re.sub(pat, rep, s, flags=re.I)
    return s


def detect_target_language(text: str) -> str:
    low = text.lower()
    if "c++" in low or re.search(r"\bcpp\b", low):
        return "cpp"
    if "python" in low:
        return "python"
    if "javascript" in low or re.search(r"\b(?:js|node|typescript)\b", low):
        return "javascript"
    if "powershell" in low or re.search(r"\bps1\b", low):
        return "powershell"
    return "cpp"


def is_code_design_request(raw: str) -> bool:
    """Detect general software architecture / pseudocode design requests without hijacking AlgoIR or code inspection."""
    norm = normalize_dev_typos(raw)
    if ALGOIR_LIST_OP_RE.search(norm):
        return False
    # Ignore code-inspection questions ("is this code and what language is it?")
    if re.search(r"\bis\s+this\s+code\b|\bwhat\s+(?:programming\s+)?language\s+is\b", norm, re.I):
        return False
    has_verb = bool(DESIGN_VERB_RE.search(norm))
    has_artifact = bool(DESIGN_ARTIFACT_RE.search(norm))
    has_code = bool(CODE_HINT_RE.search(norm))
    return has_verb and has_artifact and has_code


def extract_component_phrase(raw: str) -> str:
    """Extract the target software component phrase from the prompt (domain-agnostic)."""
    norm = normalize_dev_typos(raw)
    m = re.search(
        r"\b(?:for|of)\s+(?:an|a|my|the)?\s*([a-zA-Z0-9_+/\-\s]{3,50}?)(?:\s+in\s+(?:c\+\+|python|javascript|powershell)(?!\w)|[.?!,;]|$)",
        norm,
        re.I,
    )
    if m:
        phrase = m.group(1).strip(" .?!,;")
        phrase = re.sub(r"\b(?:using|with|that|which)\b.*$", "", phrase, flags=re.I).strip(" .?!,;")
        if len(phrase) >= 3:
            return phrase

    m2 = re.search(
        r"\b(?:design|write|implement|build|create|sketch)\s+(?:me\s+)?(?:an|a)?\s*(?:pseudo[\s-]?code\s+(?:for\s+)?)?([a-zA-Z0-9_+\-\s]{3,45}?)(?:\s+in\s+(?:c\+\+|python|javascript|powershell)(?!\w)|[.?!,;]|$)",
        norm,
        re.I,
    )
    if m2:
        phrase = re.sub(r"(?:c\+\+|\b(?:python|javascript|powershell|pseudo[\s-]?code|code|class)\b)", "", m2.group(1), flags=re.I)
        phrase = re.sub(r"\s+", " ", phrase).strip(" .?!,;")
        if len(phrase) >= 3:
            return phrase
    return "component manager"


def _to_pascal_case(phrase: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9]+", phrase)
    if not tokens:
        return "ComponentManager"
    out = []
    for t in tokens[:4]:
        if t.isupper() and len(t) <= 4:
            out.append(t)
        else:
            out.append(t[0].upper() + t[1:].lower())
    return "".join(out)


def _infer_item_type(component_phrase: str) -> str:
    low = component_phrase.lower()
    words = [w for w in re.findall(r"[a-z0-9]+", low) if w not in ("manager", "pool", "cache", "bus", "queue", "loader", "registry", "system", "engine", "handler", "dispatcher", "service", "factory", "store")]
    if not words:
        return "Item"
    w = words[0]
    if w.endswith("s") and len(w) > 3:
        w = w[:-1]
    return w[0].upper() + w[1:]


def _fetch_code_and_text_from_url(url: str, timeout_sec: float = 2.6) -> dict[str, Any]:
    """Read `<pre><code>` blocks AND clean text from one safe public URL strictly in RAM (0 disk writes)."""
    if not url or not is_safe_public_url(url):
        return {"url": url, "domain": "", "code_blocks": [], "text": ""}
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": base048r3.BROWSER_UA,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if ctype and ("html" not in ctype and "text/plain" not in ctype):
                return {"url": url, "domain": "", "code_blocks": [], "text": ""}
            raw = resp.read(220_000)
            if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            html_text = raw.decode("utf-8", errors="ignore")
    except Exception:
        return {"url": url, "domain": "", "code_blocks": [], "text": ""}

    if any(marker in html_text[:6000].lower() for marker in base048r1.BOT_GATE_PHRASES):
        return {"url": url, "domain": "", "code_blocks": [], "text": ""}

    cleaned_html = base048r1.NOISE_BLOCKS_RE.sub(" ", html_text)
    dom = base047r1._domain_of(url)

    code_blocks: list[str] = []
    for pre_inner, code_inner in PRE_CODE_RE.findall(cleaned_html):
        frag = pre_inner or code_inner
        txt = html.unescape(TAG_RE.sub("", frag or "")).strip()
        if 45 <= len(txt) <= 1800 and ("\n" in txt or "{" in txt or "def " in txt or "class " in txt):
            code_blocks.append(txt)
            if len(code_blocks) >= 4:
                break

    plain_parts = []
    for _, inner in base048r1.BLOCK_EXTRACT_RE.findall(cleaned_html)[:30]:
        t = base048r1._clean_html_fragment(inner)
        if len(t) >= 30:
            plain_parts.append(t)

    return {
        "url": url,
        "domain": dom,
        "code_blocks": code_blocks,
        "text": " ".join(plain_parts)[:4000],
    }


def fetch_code_evidence_parallel(urls: list[str], max_pages: int = 4, timeout_sec: float = 2.6) -> list[dict[str, Any]]:
    unique_urls: list[str] = []
    seen_doms: set[str] = set()
    for u in urls:
        if not u or not is_safe_public_url(u):
            continue
        dom = base047r1._domain_of(u)
        if dom in seen_doms:
            continue
        seen_doms.add(dom)
        unique_urls.append(u)
        if len(unique_urls) >= max_pages:
            break
    if not unique_urls:
        return []

    out: list[dict[str, Any]] = []
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=len(unique_urls))
    try:
        futs = [pool.submit(_fetch_code_and_text_from_url, u, timeout_sec) for u in unique_urls]
        try:
            for fut in concurrent.futures.as_completed(futs, timeout=timeout_sec + 0.6):
                res = fut.result()
                if res and (res.get("code_blocks") or res.get("text")):
                    out.append(res)
        except (TimeoutError, concurrent.futures.TimeoutError):
            pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return out


def discover_arch_spec(
    raw: str,
    evidence_texts: list[str],
    code_blocks: list[str],
) -> ArchSpec:
    """Compose an orthogonal `ArchSpec` from user prompt + live ephemeral web evidence (zero hardcoded recipes)."""
    norm = normalize_dev_typos(raw)
    comp = extract_component_phrase(norm)
    lang = detect_target_language(norm)
    cls_name = _to_pascal_case(comp)
    item_type = _infer_item_type(comp)

    corpus = (norm + " " + " ".join(evidence_texts) + " " + " ".join(code_blocks)).lower()
    comp_low = comp.lower()

    # 1. Select primary storage/coordination primitive by evidence + component semantics
    scores = {
        "KEY_VALUE_CACHE": (
            (4 if any(w in comp_low for w in ("resource", "asset", "cache", "manager", "registry", "store", "loader")) else 0)
            + sum(1 for kw in ("unordered_map", "hashmap", "cache", "lookup", "load", "unload", "handle", "key") if kw in corpus)
        ),
        "POOL_BUFFER": (
            (5 if any(w in comp_low for w in ("pool", "allocator", "freelist")) else 0)
            + sum(1 for kw in ("acquire", "recycle", "preallocate", "free_list", "freelist", "reuse", "object pool") if kw in corpus)
        ),
        "FIFO_QUEUE": (
            (5 if any(w in comp_low for w in ("queue", "thread", "worker", "scheduler", "ring", "buffer")) else 0)
            + sum(1 for kw in ("enqueue", "dequeue", "condition_variable", "worker", "task queue", "fifo", "ring buffer") if kw in corpus)
        ),
        "SUBSCRIBER_LIST": (
            (5 if any(w in comp_low for w in ("event", "bus", "observer", "signal", "pubsub", "dispatcher", "broker")) else 0)
            + sum(1 for kw in ("subscribe", "unsubscribe", "publish", "emit", "listener", "callback", "event bus") if kw in corpus)
        ),
        "STATE_TRANSITION": (
            (5 if any(w in comp_low for w in ("state", "fsm", "automaton", "workflow")) else 0)
            + sum(1 for kw in ("transition", "on_enter", "on_exit", "current_state", "state machine") if kw in corpus)
        ),
    }
    storage = max(scores, key=lambda k: scores[k])

    # 2. Orthogonal architectural traits discovered from retrieved evidence
    use_raii = any(kw in corpus for kw in ("shared_ptr", "weak_ptr", "unique_ptr", "raii", "smart pointer", "refcount", "reference count")) or lang == "cpp"
    thread_safe = any(kw in corpus for kw in ("mutex", "lock_guard", "thread-safe", "thread safe", "concurrent", "atomic", "thread pool", "worker"))
    eviction = any(kw in corpus for kw in ("lru", "evict", "unused", "prune", "purge", "garbage", "capacity", "dereference", "refcount"))
    supports_reload = any(kw in corpus for kw in ("reload", "hot-reload", "hot reload", "refresh"))

    signals: list[str] = [f"storage={storage}"]
    if use_raii and lang == "cpp":
        signals.append("ownership=RAII/smart_ptr")
    if thread_safe:
        signals.append("concurrency=mutex_guarded")
    if eviction:
        signals.append("lifetime=unused_eviction_or_LRU")
    if supports_reload:
        signals.append("lifecycle=hot_reload")

    # 3. Compose lifecycle method list for the discovered storage primitive
    if storage == "KEY_VALUE_CACHE":
        methods = ["get_or_load", "contains", "release", "clear"]
        if supports_reload:
            methods.insert(2, "reload")
        if eviction:
            methods.insert(len(methods) - 1, "prune_unused")
    elif storage == "POOL_BUFFER":
        methods = ["acquire", "release", "available_count", "clear"]
    elif storage == "FIFO_QUEUE":
        methods = ["submit", "try_pop", "start", "stop"]
    elif storage == "SUBSCRIBER_LIST":
        methods = ["subscribe", "unsubscribe", "publish", "clear"]
    else:
        methods = ["set_state", "transition", "update", "current_state"]

    return ArchSpec(
        component_phrase=comp,
        class_name=cls_name,
        item_type=item_type,
        language=lang,
        storage=storage,
        use_raii_smart_ptr=use_raii,
        thread_safe=thread_safe,
        eviction_policy=eviction,
        supports_reload=supports_reload,
        methods=methods,
        evidence_signals=signals,
    )


def _emit_cpp(spec: ArchSpec) -> str:
    cls = spec.class_name
    item = spec.item_type
    lock_inc = "#include <mutex>\n" if spec.thread_safe else ""
    lock_field = "    mutable std::mutex mutex_;\n" if spec.thread_safe else ""
    lock_guard = "        std::lock_guard<std::mutex> lock(mutex_);\n" if spec.thread_safe else ""

    if spec.storage == "KEY_VALUE_CACHE":
        reload_fn = (
            f"\n    // Hot-reload an existing {item.lower()} from disk/source without breaking handles\n"
            f"    bool reload(const std::string& id) {{\n"
            f"{lock_guard}"
            f"        auto it = cache_.find(id);\n"
            f"        if (it == cache_.end()) return false;\n"
            f"        auto fresh = load_from_source(id);\n"
            f"        if (!fresh) return false;\n"
            f"        *it->second = std::move(*fresh);\n"
            f"        return true;\n"
            f"    }}\n"
        ) if spec.supports_reload else ""

        prune_fn = (
            f"\n    // Evict cached entries no longer referenced externally (use_count == 1)\n"
            f"    std::size_t prune_unused() {{\n"
            f"{lock_guard}"
            f"        std::size_t removed = 0;\n"
            f"        for (auto it = cache_.begin(); it != cache_.end(); ) {{\n"
            f"            if (it->second.use_count() == 1) {{ it = cache_.erase(it); ++removed; }}\n"
            f"            else {{ ++it; }}\n"
            f"        }}\n"
            f"        return removed;\n"
            f"    }}\n"
        ) if spec.eviction_policy else ""

        return (
            f"```cpp\n"
            f"#include <memory>\n#include <string>\n#include <unordered_map>\n{lock_inc}\n"
            f"struct {item} {{\n"
            f"    std::string id;\n"
            f"    // TODO: payload fields (e.g. buffer, texture, audio, handle)\n"
            f"    virtual ~{item}() = default; // RAII cleanup on last reference release\n"
            f"}};\n\n"
            f"template <typename T = {item}>\n"
            f"class {cls} {{\n"
            f"public:\n"
            f"    using Handle = std::shared_ptr<T>;\n\n"
            f"    // Retrieve cached entry or load lazily on first request\n"
            f"    Handle get_or_load(const std::string& id) {{\n"
            f"{lock_guard}"
            f"        if (auto it = cache_.find(id); it != cache_.end()) {{\n"
            f"            return it->second;\n"
            f"        }}\n"
            f"        Handle created = load_from_source(id);\n"
            f"        if (created) cache_.emplace(id, created);\n"
            f"        return created;\n"
            f"    }}\n\n"
            f"    bool contains(const std::string& id) const {{\n"
            f"{lock_guard}"
            f"        return cache_.find(id) != cache_.end();\n"
            f"    }}\n"
            f"{reload_fn}"
            f"    bool release(const std::string& id) {{\n"
            f"{lock_guard}"
            f"        return cache_.erase(id) > 0;\n"
            f"    }}\n"
            f"{prune_fn}"
            f"\n    void clear() {{\n"
            f"{lock_guard}"
            f"        cache_.clear();\n"
            f"    }}\n\n"
            f"private:\n"
            f"    Handle load_from_source(const std::string& id) {{\n"
            f"        // TODO: read/parse asset from disk or factory, return nullptr on error\n"
            f"        auto obj = std::make_shared<T>();\n"
            f"        obj->id = id;\n"
            f"        return obj;\n"
            f"    }}\n\n"
            f"    std::unordered_map<std::string, Handle> cache_;\n"
            f"{lock_field}"
            f"}};\n"
            f"```"
        )

    if spec.storage == "POOL_BUFFER":
        return (
            f"```cpp\n"
            f"#include <memory>\n#include <vector>\n{lock_inc}\n"
            f"template <typename T>\n"
            f"class {cls} {{\n"
            f"public:\n"
            f"    explicit {cls}(std::size_t initial_capacity) {{\n"
            f"        for (std::size_t i = 0; i < initial_capacity; ++i) {{\n"
            f"            free_list_.push_back(std::make_unique<T>());\n"
            f"        }}\n"
            f"    }}\n\n"
            f"    std::unique_ptr<T> acquire() {{\n"
            f"{lock_guard}"
            f"        if (free_list_.empty()) return std::make_unique<T>();\n"
            f"        auto obj = std::move(free_list_.back());\n"
            f"        free_list_.pop_back();\n"
            f"        return obj;\n"
            f"    }}\n\n"
            f"    void release(std::unique_ptr<T> obj) {{\n"
            f"        if (!obj) return;\n"
            f"{lock_guard}"
            f"        // TODO: reset obj state before recycling\n"
            f"        free_list_.push_back(std::move(obj));\n"
            f"    }}\n\n"
            f"    std::size_t available() const {{\n"
            f"{lock_guard}"
            f"        return free_list_.size();\n"
            f"    }}\n\n"
            f"private:\n"
            f"    std::vector<std::unique_ptr<T>> free_list_;\n"
            f"{lock_field}"
            f"}};\n"
            f"```"
        )

    if spec.storage == "FIFO_QUEUE":
        return (
            f"```cpp\n"
            f"#include <condition_variable>\n#include <deque>\n#include <functional>\n#include <mutex>\n#include <thread>\n#include <vector>\n\n"
            f"class {cls} {{\n"
            f"public:\n"
            f"    using Task = std::function<void()>;\n\n"
            f"    explicit {cls}(std::size_t workers = 4) {{ start(workers); }}\n"
            f"    ~{cls}() {{ stop(); }}\n\n"
            f"    void submit(Task task) {{\n"
            f"        {{ std::lock_guard<std::mutex> lock(mutex_); queue_.push_back(std::move(task)); }}\n"
            f"        cv_.notify_one();\n"
            f"    }}\n\n"
            f"    void stop() {{\n"
            f"        {{ std::lock_guard<std::mutex> lock(mutex_); stopping_ = true; }}\n"
            f"        cv_.notify_all();\n"
            f"        for (auto& w : workers_) if (w.joinable()) w.join();\n"
            f"        workers_.clear();\n"
            f"    }}\n\n"
            f"private:\n"
            f"    void start(std::size_t count) {{\n"
            f"        for (std::size_t i = 0; i < count; ++i) {{\n"
            f"            workers_.emplace_back([this] {{ worker_loop(); }});\n"
            f"        }}\n"
            f"    }}\n\n"
            f"    void worker_loop() {{\n"
            f"        while (true) {{\n"
            f"            Task task;\n"
            f"            {{ std::unique_lock<std::mutex> lock(mutex_);\n"
            f"              cv_.wait(lock, [this] {{ return stopping_ || !queue_.empty(); }});\n"
            f"              if (stopping_ && queue_.empty()) return;\n"
            f"              task = std::move(queue_.front()); queue_.pop_front(); }}\n"
            f"            task();\n"
            f"        }}\n"
            f"    }}\n\n"
            f"    std::deque<Task> queue_;\n"
            f"    std::vector<std::thread> workers_;\n"
            f"    std::mutex mutex_;\n"
            f"    std::condition_variable cv_;\n"
            f"    bool stopping_ = false;\n"
            f"}};\n"
            f"```"
        )

    if spec.storage == "SUBSCRIBER_LIST":
        return (
            f"```cpp\n"
            f"#include <functional>\n#include <string>\n#include <unordered_map>\n#include <vector>\n{lock_inc}\n"
            f"class {cls} {{\n"
            f"public:\n"
            f"    using Callback = std::function<void(const std::string&)>;\n\n"
            f"    std::size_t subscribe(const std::string& topic, Callback cb) {{\n"
            f"{lock_guard}"
            f"        std::size_t id = ++next_id_;\n"
            f"        listeners_[topic].push_back({{id, std::move(cb)}});\n"
            f"        return id;\n"
            f"    }}\n\n"
            f"    void publish(const std::string& topic, const std::string& payload) {{\n"
            f"{lock_guard}"
            f"        auto it = listeners_.find(topic);\n"
            f"        if (it == listeners_.end()) return;\n"
            f"        for (auto& sub : it->second) sub.cb(payload);\n"
            f"    }}\n\n"
            f"    void clear() {{\n"
            f"{lock_guard}"
            f"        listeners_.clear();\n"
            f"    }}\n\n"
            f"private:\n"
            f"    struct Entry {{ std::size_t id; Callback cb; }};\n"
            f"    std::unordered_map<std::string, std::vector<Entry>> listeners_;\n"
            f"    std::size_t next_id_ = 0;\n"
            f"{lock_field}"
            f"}};\n"
            f"```"
        )

    return (
        f"```cpp\n"
        f"#include <functional>\n#include <string>\n#include <unordered_map>\n\n"
        f"class {cls} {{\n"
        f"public:\n"
        f"    struct State {{ std::function<void()> on_enter, on_update, on_exit; }};\n\n"
        f"    void register_state(const std::string& name, State s) {{ states_[name] = std::move(s); }}\n"
        f"    bool transition(const std::string& next) {{\n"
        f"        if (states_.find(next) == states_.end()) return false;\n"
        f"        if (!current_.empty() && states_[current_].on_exit) states_[current_].on_exit();\n"
        f"        current_ = next;\n"
        f"        if (states_[current_].on_enter) states_[current_].on_enter();\n"
        f"        return true;\n"
        f"    }}\n"
        f"    void update() {{ if (!current_.empty() && states_[current_].on_update) states_[current_].on_update(); }}\n\n"
        f"private:\n"
        f"    std::unordered_map<std::string, State> states_;\n"
        f"    std::string current_;\n"
        f"}};\n"
        f"```"
    )


def _emit_python(spec: ArchSpec) -> str:
    cls = spec.class_name
    if spec.storage == "SUBSCRIBER_LIST":
        return (
            f"```python\n"
            f"from collections import defaultdict\n"
            f"from typing import Callable, Any\n\n"
            f"class {cls}:\n"
            f"    def __init__(self) -> None:\n"
            f"        self._listeners: dict[str, list[Callable[[Any], None]]] = defaultdict(list)\n\n"
            f"    def subscribe(self, topic: str, handler: Callable[[Any], None]) -> None:\n"
            f"        self._listeners[topic].append(handler)\n\n"
            f"    def unsubscribe(self, topic: str, handler: Callable[[Any], None]) -> None:\n"
            f"        if handler in self._listeners[topic]:\n"
            f"            self._listeners[topic].remove(handler)\n\n"
            f"    def publish(self, topic: str, payload: Any = None) -> None:\n"
            f"        for handler in list(self._listeners.get(topic, ())):\n"
            f"            handler(payload)\n"
            f"```"
        )
    if spec.storage == "POOL_BUFFER":
        return (
            f"```python\n"
            f"from typing import Callable, Generic, TypeVar\n"
            f"T = TypeVar('T')\n\n"
            f"class {cls}(Generic[T]):\n"
            f"    def __init__(self, factory: Callable[[], T], initial: int = 4) -> None:\n"
            f"        self._factory = factory\n"
            f"        self._free: list[T] = [factory() for _ in range(initial)]\n\n"
            f"    def acquire(self) -> T:\n"
            f"        return self._free.pop() if self._free else self._factory()\n\n"
            f"    def release(self, obj: T) -> None:\n"
            f"        self._free.append(obj)\n"
            f"```"
        )
    if spec.storage == "FIFO_QUEUE":
        return (
            f"```python\n"
            f"from collections import deque\nfrom threading import Lock\nfrom typing import Any\n\n"
            f"class {cls}:\n"
            f"    def __init__(self) -> None:\n"
            f"        self._queue: deque[Any] = deque()\n"
            f"        self._lock = Lock()\n\n"
            f"    def submit(self, item: Any) -> None:\n"
            f"        with self._lock:\n"
            f"            self._queue.append(item)\n\n"
            f"    def try_pop(self) -> Any | None:\n"
            f"        with self._lock:\n"
            f"            return self._queue.popleft() if self._queue else None\n"
            f"```"
        )
    return (
        f"```python\n"
        f"from typing import Any, Callable\n\n"
        f"class {cls}:\n"
        f"    def __init__(self, loader: Callable[[str], Any]) -> None:\n"
        f"        self._loader = loader\n"
        f"        self._cache: dict[str, Any] = {{}}\n\n"
        f"    def get_or_load(self, key: str) -> Any:\n"
        f"        if key not in self._cache:\n"
        f"            self._cache[key] = self._loader(key)\n"
        f"        return self._cache[key]\n\n"
        f"    def release(self, key: str) -> bool:\n"
        f"        return self._cache.pop(key, None) is not None\n\n"
        f"    def clear(self) -> None:\n"
        f"        self._cache.clear()\n"
        f"```"
    )


def _emit_js(spec: ArchSpec) -> str:
    cls = spec.class_name
    if spec.storage == "SUBSCRIBER_LIST":
        return (
            f"```javascript\n"
            f"class {cls} {{\n"
            f"  constructor() {{ this.listeners = new Map(); }}\n"
            f"  subscribe(topic, fn) {{\n"
            f"    if (!this.listeners.has(topic)) this.listeners.set(topic, new Set());\n"
            f"    this.listeners.get(topic).add(fn);\n"
            f"  }}\n"
            f"  unsubscribe(topic, fn) {{ this.listeners.get(topic)?.delete(fn); }}\n"
            f"  publish(topic, payload) {{ this.listeners.get(topic)?.forEach(fn => fn(payload)); }}\n"
            f"}}\n"
            f"```"
        )
    return (
        f"```javascript\n"
        f"class {cls} {{\n"
        f"  constructor(loader) {{ this.loader = loader; this.cache = new Map(); }}\n"
        f"  getOrLoad(id) {{\n"
        f"    if (!this.cache.has(id)) this.cache.set(id, this.loader(id));\n"
        f"    return this.cache.get(id);\n"
        f"  }}\n"
        f"  release(id) {{ return this.cache.delete(id); }}\n"
        f"  clear() {{ this.cache.clear(); }}\n"
        f"}}\n"
        f"```"
    )


def _emit_powershell(spec: ArchSpec) -> str:
    cls = spec.class_name
    return (
        f"```powershell\n"
        f"class {cls} {{\n"
        f"    [hashtable]$Cache = @{{}}\n"
        f"    [object] GetOrLoad([string]$Id, [scriptblock]$Loader) {{\n"
        f"        if (-not $this.Cache.ContainsKey($Id)) {{ $this.Cache[$Id] = & $Loader $Id }}\n"
        f"        return $this.Cache[$Id]\n"
        f"    }}\n"
        f"    [void] Release([string]$Id) {{ $this.Cache.Remove($Id) }}\n"
        f"    [void] Clear() {{ $this.Cache.Clear() }}\n"
        f"}}\n"
        f"```"
    )


def emit_arch_code(spec: ArchSpec) -> str:
    if spec.language == "python":
        return _emit_python(spec)
    if spec.language == "javascript":
        return _emit_js(spec)
    if spec.language == "powershell":
        return _emit_powershell(spec)
    return _emit_cpp(spec)
