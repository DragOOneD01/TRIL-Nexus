"""NEXUS-071R4R5: Open-Vocabulary 1-Bit Growth Relational + NEXUS-021R1 Composer + Frozen HRL Chat."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch
import torch.nn.functional as F

import nexus071r3_grounder as gr71r3
import nexus071r4_relational_grounder as r4
import nexus071r4r3_chat as chat3
import nexus071r4r3_growth_grounder as g3
import nexus071r4r5_academy_english as ac5

ROOT = Path(__file__).resolve().parent


class OpenVocabGrowthInterfaceR5(g3.NeuralGrowthRelationalInterfaceR3):
    """Maps unseen words cleanly to `0` (`<UNK>`) using `seen_hashes` saved in the R4R5 checkpoint."""

    def __init__(self, ckpt_path: Path, device: str = "cuda", rel_threshold: float = 0.45):
        super().__init__(ckpt_path=ckpt_path, device=device, rel_threshold=rel_threshold)
        ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=False)
        self.seen_hashes = set(ckpt.get("seen_hashes", []))

    @torch.no_grad()
    def ground_document(self, sentences: list[str]) -> r4.RelationalDocumentGraph:
        if not sentences:
            return r4.RelationalDocumentGraph([], [], [], [], [], [], [])

        toks: list[str] = []
        sids: list[int] = []
        for s_idx, sent in enumerate(sentences[:self.model.max_sents]):
            stoks = gr71r3.tokenize_words(sent)
            if not stoks:
                continue
            if toks:
                toks.append("[SEP]")
                sids.append(s_idx)
            for tk in stoks:
                if len(toks) >= self.model.max_len:
                    break
                toks.append(tk)
                sids.append(s_idx)
            if len(toks) >= self.model.max_len:
                break

        if not toks:
            return r4.RelationalDocumentGraph(sentences, [], [], [], [], [], [])

        T = len(toks)
        max_s = min(len(sentences), self.model.max_sents)
        w = torch.zeros((1, T), dtype=torch.long, device=self.device)
        p = torch.zeros((1, T), dtype=torch.long, device=self.device)
        s = torch.zeros((1, T), dtype=torch.long, device=self.device)
        ortho = torch.zeros((1, T, 2), dtype=torch.float32, device=self.device)
        sid_t = torch.tensor([sids], dtype=torch.long, device=self.device)
        pm = torch.zeros((1, T), dtype=torch.bool, device=self.device)

        for ti, tok in enumerate(toks):
            hw, hp, hs, is_num, is_cap = gr71r3.token_features(tok)
            w[0, ti] = hw if (not self.seen_hashes or hw in self.seen_hashes) else 0
            p[0, ti], s[0, ti] = hp, hs
            ortho[0, ti, 0], ortho[0, ti, 1] = float(is_num), float(is_cap)

        out = self.model(w, p, s, ortho, sid_t, pm, max_s, corrupt_prob=0.0)
        tok_roles = [g3.TOKEN_ROLES[i] for i in out["f_tok"][0].argmax(-1).tolist()]
        s_probs = F.softmax(out["f_sent"][0], dim=-1)
        s_ids_pred = s_probs.argmax(-1).tolist()
        s_roles = [g3.SENT_ROLES[i] for i in s_ids_pred]
        s_confs = [round(float(s_probs[si, s_ids_pred[si]].item()), 3) for si in range(max_s)]

        r_probs = F.softmax(out["f_rel"][0], dim=-1)
        r_vals, r_ids = r_probs.max(dim=-1)
        edges: list[r4.RelationalEdge] = []
        for hi in range(T):
            if toks[hi] == "[SEP]":
                continue
            for di in range(T):
                if hi == di or toks[di] == "[SEP]":
                    continue
                rid = int(r_ids[hi, di].item())
                conf = float(r_vals[hi, di].item())
                if rid > 0 and conf >= self.rel_threshold:
                    edges.append(r4.RelationalEdge(
                        rel=g3.REL_TYPES[rid],
                        head_idx=hi, dep_idx=di,
                        head_tok=toks[hi], dep_tok=toks[di],
                        head_sent=sids[hi], dep_sent=sids[di],
                        conf=round(conf, 3),
                    ))

        return r4.RelationalDocumentGraph(
            sentences=sentences[:max_s], tokens=toks, sent_ids=sids,
            token_roles=tok_roles, sent_roles=s_roles, sent_confs=s_confs, edges=edges,
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R5 Interactive Open-Vocab 1-Bit Growth + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = chat3.resolve_r3_ckpt(ac5.DEFAULT_RUN_DIR)
    print(f"Loading NEXUS-071R4R5 (Open-Vocab 1-Bit GrowthLinear `{ckpt.name}` + 021R1 Composer + Frozen HRL Frontier)...")
    eng = chat3.NativeGrowthCognitiveEngine071R4R3(device=args.device, allow_online=not args.offline, ckpt_path=ckpt)
    eng.grounder = OpenVocabGrowthInterfaceR5(ckpt_path=ckpt, device=eng.device_str)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-071R4R5"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R4R5 | {res['route']} | rel_edges={res['relational_edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R5 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R5.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R5.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R5 | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
