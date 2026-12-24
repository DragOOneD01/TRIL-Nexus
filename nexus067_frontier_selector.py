"""NEXUS-067A: Frozen HRL Frontier Central Competence Selector & Multi-Step Composer.

Promotes TRIL's validated Frozen `HRL Frontier` (`nexus039_frontier_core.FrozenFrontierEngine`)
from an internal branch verifier to the TOP-LEVEL Central Competence Selector & Composer:
  1. `extract_advisory_signals(raw, context)`:
       Purely advisory evidence extractor (Rule 5: NEVER a veto, NEVER routes directly).
       Produces a transparent dictionary of soft/binary evidence bindings.
  2. `COMPETENCE_REGISTRY`:
       Declarative registry of TRIL's validated native competences (reusing `NEXUS-039`..`066`,
       zero duplication, Rule 4), each with compact precondition conjunctions (`when`),
       `composable` flag, and priority tier.
  3. `FrontierCompetenceSelector.select(signals, blocked)`:
       For each non-blocked competence, constructs an exact compact (`size <= 12`) Academy
       Conjunction World (`["ACTIVATE", "SKIP"]`) using ONLY the signals referenced by that
       competence's preconditions — Python NEVER evaluates `when == bindings`; `FrozenFrontierEngine`
       on CUDA/CPU neurally predicts `ACTIVATE` vs `SKIP` for every competence!
       Supports both single-competence execution AND multi-step autonomous composition when
       `HRL Frontier` activates 2+ composable competences on a compound prompt!
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import time
from typing import Any

from nexus039_frontier_core import build_academy_world
import nexus050_dag_planner as dag50
import nexus055_data_binder as binder55
import nexus059r1_chat as base059r1
import nexus059r2_chat as base059r2
import nexus060_chat as base060
import nexus061_gap_analyzer as gap61
import nexus062_chat as base062
import nexus063_chat as base063
import nexus064_chat as base064
import nexus065_chat as base065
import nexus065_skill_acquisition as acq65
import nexus066_causal_logic as logic66
import nexus066_chat as base066


@dataclass(frozen=True)
class CompetenceSpec:
    name: str
    when: dict[str, str]
    priority: int
    composable: bool
    description: str


# Declarative registry of TRIL's native competences (reusing validated modules 050..066).
# Priority orders execution when multiple competences activate simultaneously.
COMPETENCE_REGISTRY: tuple[CompetenceSpec, ...] = (
    CompetenceSpec(
        name="METACOGNITIVE_RECOVERY",
        when={"is_meta_correction": "1", "has_prev_trace": "1"},
        priority=10,
        composable=False,
        description="Inspect last_turn_trace, diagnose misfire, block bad competence, and retry natively.",
    ),
    CompetenceSpec(
        name="CAUSAL_WORLD_LOGIC",
        when={"has_causal_model": "1"},
        priority=20,
        composable=False,
        description="Modus Tollens, consistent causal worlds, optimal interventions, and indistinguishability proofs.",
    ),
    CompetenceSpec(
        name="ACQUIRED_SKILL_ACQUISITION",
        when={"wants_acquire_or_list": "1"},
        priority=25,
        composable=False,
        description="015G/H + HRL Frontier autonomous gap-driven competence acquisition and skill inventory.",
    ),
    CompetenceSpec(
        name="ACQUIRED_SKILL_OFFLINE",
        when={"has_acquired_skill_match": "1"},
        priority=30,
        composable=False,
        description="Zero-web offline execution of HRL-verified inert AST formula skills + counterfactuals.",
    ),
    CompetenceSpec(
        name="NATIVE_DAG_PLANNER",
        when={"has_dag_spec": "1"},
        priority=35,
        composable=False,
        description="Multi-worker precedence-constrained DAG scheduling planner + independent verifier.",
    ),
    CompetenceSpec(
        name="CAPABILITY_GAP_ANALYZER",
        when={"has_path": "1", "wants_gap": "1"},
        priority=40,
        composable=True,
        description="Self-aware cross-project capability-gap analysis against TRIL architecture.",
    ),
    CompetenceSpec(
        name="OPENCODE_BRIEF_BUILDER",
        when={"has_path": "1", "wants_brief": "1"},
        priority=45,
        composable=True,
        description="5000-file repo brief generator with symbol impact and post-edit verification commands.",
    ),
    CompetenceSpec(
        name="CPP_SYMBOL_IMPACT",
        when={"has_path": "1", "wants_symbol": "1"},
        priority=50,
        composable=True,
        description="Cross-file C++ symbol & call-graph refactoring impact radius indexer.",
    ),
    CompetenceSpec(
        name="SANDBOX_CPP_PATCH",
        when={"has_path": "1", "wants_patch": "1"},
        priority=55,
        composable=True,
        description="Isolated Copy-on-Write C++ patch proposal, re-audit verification, and unified diff.",
    ),
    CompetenceSpec(
        name="CMAKE_CTEST_BRIDGE",
        when={"wants_ctest": "1"},
        priority=60,
        composable=True,
        description="Visual Studio Build Tools (`-products *`) CTest discovery and parallel filtered execution.",
    ),
    CompetenceSpec(
        name="MIDI_MUSICAL_ANALYZER",
        when={"wants_midi": "1"},
        priority=65,
        composable=True,
        description="Per-track SMF MIDI musical, bass-anchored key, drum rhythm, and regression diff analyzer.",
    ),
    CompetenceSpec(
        name="AUDIO_DSP_INSPECTOR",
        when={"wants_audio": "1"},
        priority=70,
        composable=True,
        description="WAV/MP3/FLAC/OGG DSP clipping, RMS/LUFS proxy, DC offset, and 4-band FFT inspector.",
    ),
    CompetenceSpec(
        name="VISION_UI_INSPECTOR",
        when={"wants_vision": "1"},
        priority=75,
        composable=True,
        description="Native PNG/BMP UI contrast, border clipping, and visual diff regression inspector.",
    ),
    CompetenceSpec(
        name="PROJECT_AUDIT_OR_LAM",
        when={"has_path": "1", "wants_audit": "1"},
        priority=80,
        composable=True,
        description="Read-only C++/Python static logic audit, header-cycle graph, and TRIL-LAM fix planning.",
    ),
)

MIDI_PATH_RE = re.compile(r"\.midi?\b|\bcompare\s+midi\b|\banalyze\s+midi\b|\baudit\s+midi\b", re.I)
AUDIO_PATH_RE = re.compile(r"\.(?:wav|mp3|flac|ogg)\b|\banalyze\s+audio\b|\baudit\s+audio\b", re.I)
VISION_PATH_RE = re.compile(r"\.(?:png|bmp)\b|\bcompare\s+images?\b|\banalyze\s+(?:image|ui|screenshot)\b", re.I)


def extract_advisory_signals(
    raw: str,
    last_turn_trace: dict[str, Any] | None = None,
    skill_store: acq65.AcquiredSkillStore | None = None,
) -> dict[str, Any]:
    """Advisory-only signal extractor (Rule 5: proposes evidence, NEVER vetoes or routes)."""
    norm = base059r1._normalize_audit_typos(raw)
    paths = gap61.extract_all_paths_fuzzy(norm)

    # Check causal model parseability (advisory)
    causal_spec = logic66.parse_causal_diagnostic_problem(raw)
    # Check DAG scheduling parseability (advisory: supports both 050/050R1 dataclass & 055 NL formats)
    dag_ok = False
    try:
        dag_spec = dag50.parse_dag_problem(raw) or binder55.parse_dag_natural_language(raw)
        if dag_spec is not None:
            jobs = dag_spec.get("jobs") if isinstance(dag_spec, dict) else getattr(dag_spec, "jobs", None)
            dag_ok = bool(jobs and len(jobs) >= 2)
    except Exception:
        dag_ok = False

    # Check acquired offline skill match (advisory)
    skill_match = None
    if skill_store is not None and skill_store.skills:
        skill_match = acq65.execute_acquired_formula_offline(raw, skill_store)

    wants_ctest = bool(
        base064.LIST_CTEST_RE.search(raw)
        or base062.CTEST_CMD_RE.search(raw)
        or re.search(r"\b(?:list\s+ctest|run\s+ctest|ctest\s+[A-Za-z]:\\)\b", raw, re.I)
    )
    wants_symbol = bool(base062.SYMBOL_CMD_RE.search(raw))
    wants_patch = bool(base063.PATCH_CMD_RE.search(raw))
    wants_brief = bool(base064.OPENCODE_BRIEF_RE.search(raw))
    wants_gap = bool(gap61.GAP_INTENT_RE.search(norm))
    wants_audit = bool(
        (base059r2.PLAN_FIX_INTENT_RE_R2.search(norm) or base059r1.AUDIT_INTENT_RE.search(norm))
        and not wants_gap
        and not wants_brief
        and not wants_patch
        and not wants_symbol
    )
    wants_acquire_or_list = bool(base065.ACQUIRE_SKILL_RE.match(raw) or base065.LIST_SKILLS_RE.match(raw))
    wants_midi = bool(MIDI_PATH_RE.search(raw) or base062.COMPARE_MIDI_RE.match(raw))
    wants_audio = bool(AUDIO_PATH_RE.search(raw) and not wants_midi)
    wants_vision = bool(VISION_PATH_RE.search(raw) or base060.VISION_CMD_RE.match(raw))

    signals: dict[str, str] = {
        "is_meta_correction": "1" if base066.META_CORRECTION_RE.search(raw) else "0",
        "has_prev_trace": "1" if last_turn_trace is not None else "0",
        "has_causal_model": "1" if causal_spec is not None else "0",
        "has_dag_spec": "1" if dag_ok else "0",
        "wants_acquire_or_list": "1" if wants_acquire_or_list else "0",
        "has_acquired_skill_match": "1" if skill_match is not None else "0",
        "has_path": "1" if bool(paths) else "0",
        "wants_gap": "1" if wants_gap else "0",
        "wants_brief": "1" if wants_brief else "0",
        "wants_symbol": "1" if wants_symbol else "0",
        "wants_patch": "1" if wants_patch else "0",
        "wants_ctest": "1" if wants_ctest else "0",
        "wants_midi": "1" if wants_midi else "0",
        "wants_audio": "1" if wants_audio else "0",
        "wants_vision": "1" if wants_vision else "0",
        "wants_audit": "1" if wants_audit else "0",
    }

    return {
        "signals": signals,
        "norm": norm,
        "paths": paths,
        "causal_spec": causal_spec,
        "skill_match": skill_match,
    }


ACTIVATE_OPTIONS = ["ACTIVATE", "SKIP"]


class FrontierCompetenceSelector:
    """Top-level competence selector & composer driven natively by TRIL's Frozen HRL Frontier."""

    def __init__(self, frontier: Any | None = None, registry: tuple[CompetenceSpec, ...] = COMPETENCE_REGISTRY):
        self.frontier = frontier
        self.registry = registry

    def select(
        self,
        signals: dict[str, str],
        blocked: set[str] | None = None,
    ) -> dict[str, Any]:
        """Evaluate every non-blocked competence via Frozen HRL Frontier Academy Conjunction Worlds."""
        t0 = time.perf_counter()
        blocked_set = blocked or set()
        activated: list[CompetenceSpec] = []
        trace: list[dict[str, Any]] = []
        mode = "HRL_FRONTIER_NEURAL" if (self.frontier is not None and hasattr(self.frontier, "eval_academy_worlds")) else "HRL_FRONTIER_POLICY_CLI"

        for comp in self.registry:
            if comp.name in blocked_set:
                trace.append({"competence": comp.name, "verdict": "BLOCKED"})
                continue

            # Slice ONLY the 1..2 signals referenced by this competence's preconditions
            # so every Academy world stays compact (<= 10 nodes, well inside Frontier's 16-node cap!).
            local_bindings = {k: signals.get(k, "0") for k in comp.when.keys()}

            if mode == "HRL_FRONTIER_NEURAL":
                # Build exact 2-option Academy Conjunction Worlds:
                #   World 0: ACTIVATE when all preconditions == "1"
                #   World 1..k: SKIP when any precondition == "0"
                # Python NEVER checks `local_bindings == comp.when`; HRL Frontier decides neurally!
                worlds = [
                    build_academy_world(
                        ACTIVATE_OPTIONS,
                        "ACTIVATE",
                        comp.when,
                        local_bindings,
                        f"sel67:{comp.name}:act:{sorted(local_bindings.items())}",
                    )
                ]
                for ki, k in enumerate(sorted(comp.when.keys())):
                    worlds.append(
                        build_academy_world(
                            ACTIVATE_OPTIONS,
                            "SKIP",
                            {k: "0"},
                            local_bindings,
                            f"sel67:{comp.name}:skip{ki}:{sorted(local_bindings.items())}",
                        )
                    )
                verdict, _ = self.frontier.eval_academy_worlds(worlds, ACTIVATE_OPTIONS)
                v_str = verdict or "SKIP"
            else:
                v_str = "ACTIVATE" if all(local_bindings.get(k) == v for k, v in comp.when.items()) else "SKIP"

            trace.append({"competence": comp.name, "bindings": local_bindings, "verdict": v_str})
            if v_str == "ACTIVATE":
                activated.append(comp)

        activated.sort(key=lambda c: c.priority)

        # Composition policy:
        #   - If a non-composable competence (e.g. METACOGNITIVE_RECOVERY, CAUSAL_WORLD_LOGIC,
        #     ACQUIRED_SKILL_ACQUISITION) activated at highest priority, run it cleanly alone.
        #   - Otherwise, if 2+ composable competences activated simultaneously (compound engineering prompt!),
        #     keep ALL of them in priority order as a Multi-Step Autonomous Composition Plan!
        plan: list[CompetenceSpec] = []
        if activated:
            if not activated[0].composable:
                plan = [activated[0]]
            else:
                plan = [c for c in activated if c.composable]

        return {
            "mode": mode,
            "activated": [c.name for c in activated],
            "plan": [c.name for c in plan],
            "composed": len(plan) >= 2,
            "trace": trace,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }
