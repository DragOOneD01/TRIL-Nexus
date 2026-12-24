# NEXUS-091R1 — Installed Ollama Tag Selection

NEXUS-091 qualification-v1 reached the local Ollama server and stopped before generation. The server listed qwen3.5:4b-q4_K_M, while the entry point required qwen3.5:4b. The original code and blocked run are preserved.

The new release defaults to the installed quantized tag. An explicit tag can be supplied within the approved Qwen 3.5 4B family. Matching tolerates letter case and the client sends the canonical spelling reported by the server. Qualification and pilot receipts pin both the actual tag and its digest. Generation, model residency checks and unloading all use the same selected tag.

The revision reuses the NEXUS-091 typed worlds, blind review, and frozen Frontier qualification. It uses its own run and cache directories. Validation scope is local Python and a simulated Ollama metadata and request sequence. Live generation and native qualification remain pending owner execution.
