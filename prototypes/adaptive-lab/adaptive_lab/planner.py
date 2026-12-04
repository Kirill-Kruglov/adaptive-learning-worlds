"""Deterministic rule planner (ADAPTIVE_ENGINE "initial rule-based approach").

Hard eligibility (one function, used for computed choices AND mentor overrides; review finding 7):
  holdout reserved · active mentor exclusion · age guidance · declared modes (offline included) ·
  adult availability · daily screen budget
A mentor can lift an exclusion only by revoking it; `select_next` cannot override any hard reason.

Soft rules add or subtract points. Every component carries the evidence ids it relies on
(review finding 9):
  need, diagnostic, alt_repr, same_ctx, repeat, transfer, retention, prerequisite, resolve,
  adult_only   evidence-based components
  interest, novelty, offline   preference components (not evidence about the learner)
Ties break on the more foundational objective, then experience id, and are recorded. The decision
also states whether EVIDENCE separates the selected option from the alternatives, or whether a
preference or the tie-break did (`decision_basis`, review finding 11). Weights are unchanged and
uncalibrated.
"""
from __future__ import annotations

from . import PLANNER_VERSION, canonical
from .catalog import Catalog
from .state import unresolved_rivals
from .strategies import discriminated, family

GOOD = {"observed"}
ASSESSED = ("execution", "prediction", "recognition")
PREFERENCE_RULES = {"interest", "novelty", "offline"}
TASK_DIM = {"extend": "execution", "predict": "prediction", "find_break": "recognition"}


def _depth(catalog: Catalog, cid: str) -> int:
    pre = catalog.concepts[cid]["prerequisites"]
    return 0 if not pre else 1 + max(_depth(catalog, p) for p in pre)


def _adult_only_dimensions(catalog: Catalog) -> set[str]:
    digital = {f"{o['concept_id']}:{o['dimension']}" for e in catalog.experiences.values()
               if e["setting"] == "digital" and e["evaluation_role"] == "training" for o in e["evidence_opportunities"]}
    offline = {f"{o['concept_id']}:{o['dimension']}" for e in catalog.experiences.values()
               if e["setting"] == "offline" for o in e["evidence_opportunities"]}
    return offline - digital


def hard_eligibility(exp: dict, learner: dict, request: dict, directives: list[dict], digital_today: int, budget: int) -> tuple[list[str], str | None]:
    """Typed hard reasons (empty = eligible) and, if needed, the explicit mode transition proposed."""
    reasons, proposed_mode = [], None
    if exp["evaluation_role"] == "holdout":
        reasons.append("holdout: reserved for held-out evaluation; never selected during training")
    for d in directives:
        if (d["action"] == "exclude_experience" and d.get("target") == exp["id"]) or \
           (d["action"] == "exclude_context" and d.get("target") == exp["context"]):
            reasons.append(f"mentor_exclusion: directive {d['directive_id']} ({d['mentor_role']}): {d['reason']}")
    lo, hi = exp["age_guidance"]
    if not lo <= learner["age_years"] <= hi:
        reasons.append(f"age: guidance {lo}-{hi} does not include {learner['age_years']}")
    if exp["setting"] == "offline":
        if not request["mentor_available"]:
            reasons.append("adult: off-screen activity needs an adult, and none is available")
        if request["mode"] not in exp["modes"]:
            if "guided_offline" in exp["modes"] and request["mode"] in ("solo", "co_play", "paired") and request["mentor_available"]:
                proposed_mode = "guided_offline"
            else:
                reasons.append(f"mode: '{request['mode']}' is not a declared mode {exp['modes']}")
    else:
        if request["mode"] not in exp["modes"]:
            reasons.append(f"mode: '{request['mode']}' is not a declared mode {exp['modes']}")
        if digital_today >= budget:
            reasons.append("screen_budget: daily screen budget reached; prefer off-screen activity or a break")
    return reasons, proposed_mode


def plan(catalog: Catalog, state: dict, learner: dict, request: dict, episodes: list[dict], directives: list[dict]) -> dict:
    cfg = catalog.config
    day = request["day"]
    digital_today = sum(1 for e in episodes if e["day"] == day and e["setting"] == "digital")
    if "screen_budget_per_day" in request:
        budget, budget_source = request["screen_budget_per_day"], "caregiver/institution policy in request"
    else:
        budget, budget_source = cfg["max_digital_episodes_per_day"], "PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)"
    recent_ctx = [e["context"] for e in episodes[-cfg["novelty_window"]:]]
    last_exp = episodes[-1]["experience_id"] if episodes else None
    active = [d for d in directives if d["action"] in ("exclude_experience", "exclude_context")]
    select_next = next((d for d in reversed(directives) if d["action"] == "select_next"), None)
    adult_only_dims = _adult_only_dimensions(catalog)

    constraint_checks = [
        {"check": "holdout_reserved", "result": "holdout experiences are never offered during training"},
        {"check": "screen_budget", "result": f"{digital_today}/{budget} digital episodes on day {day}; source: {budget_source}"},
        {"check": "adult_available", "result": request["mentor_available"]},
        {"check": "mentor_directives_active", "result": [d["directive_id"] for d in active]},
    ]
    difficulty: dict[str, dict] = {}
    for cid, cst in state["concepts"].items():
        ctxs: dict[str, list] = {}
        for dst in cst["dimensions"].values():
            for ctx, counts in dst["by_context"].items():
                if counts.get("contradicts", 0) > counts.get("supports", 0):
                    ctxs.setdefault(ctx, []).extend(dst["evidence_refs"])
        difficulty[cid] = ctxs
    diagnostic_gaps = []
    for cid, cst in sorted(state["concepts"].items()):
        for fam, rivals in sorted(unresolved_rivals(cst).items()):
            separable = {s for e in catalog.experiences.values() if e["evaluation_role"] == "training"
                         for t in e["trials"] if family(t) == fam for s in discriminated(t)}
            missing = sorted(set(rivals) - separable)
            if missing:
                diagnostic_gaps.append({"family": fam, "rivals_no_catalog_task_can_separate": missing,
                                        "note": "these competing explanations stay open; broader diagnostic tasks are Issue #12"})

    candidates, excluded = [], []
    for exp_id, exp in sorted(catalog.experiences.items()):
        reasons, proposed_mode = hard_eligibility(exp, learner, request, active, digital_today, budget)
        if reasons:
            excluded.append({"experience_id": exp_id, "reasons": reasons})
            continue
        concept = exp["objectives"][0]
        cst = state["concepts"][concept]
        comps, targets = [], []

        def add(rule, points, reason, refs=()):
            comps.append({"rule": rule, "points": points, "reason": reason, "evidence_refs": sorted(set(refs))})

        best, best_comp = 0, None
        for opp in exp["evidence_opportunities"]:
            dstate = state["concepts"][opp["concept_id"]]["dimensions"].get(opp["dimension"])
            if dstate is None:
                continue
            pts = cfg["need_points"][dstate["status"]]
            if pts > 0:
                targets.append((opp["concept_id"], opp["dimension"]))
            if pts > best:
                best = pts
                best_comp = ("need", pts, f"{opp['dimension']} of {opp['concept_id']} is '{dstate['status']}' (confidence {dstate['confidence']})",
                             dstate["evidence_refs"])
        if best_comp:
            add(*best_comp)
        for fam, rivals in sorted(unresolved_rivals(cst).items()):
            separated = sorted({s for t in exp["trials"] if family(t) == fam for s in discriminated(t)} & set(rivals))
            if separated:
                add("diagnostic", cfg["diagnostic_points"], f"can separate the rule from {', '.join(separated)} in {fam}",
                    cst["dimensions"][TASK_DIM[fam.split(":")[1]]]["evidence_refs"])
                targets.append((concept, f"rivals:{fam}"))
                break
        diff = difficulty.get(concept, {})
        conflicts = [c for d in ASSESSED if d in cst["dimensions"] for c in cst["dimensions"][d]["source_conflicts"]
                     if {c["supports"]["source"], c["contradicts"]["source"]} == {"app", "mentor"}]
        conflict_here = [c for c in conflicts if exp["context"] in (c["supports"]["context"], c["contradicts"]["context"])]
        if conflict_here and exp["setting"] == "offline":
            refs = [r for c in conflict_here for r in c["supports"]["evidence"] + c["contradicts"]["evidence"]]
            add("resolve", cfg["resolve_conflict_points"],
                f"app evidence and adult observations of {concept} point in opposite directions; another adult observation in "
                f"'{exp['context']}' can help tell context effects from observation effects", refs)
        elif diff:
            if exp["context"] in diff:
                add("same_ctx", cfg["same_context_after_difficulty_points"],
                    f"difficulty was observed in '{exp['context']}': do not blindly repeat", diff[exp["context"]])
            else:
                add("alt_repr", cfg["alternative_representation_points"],
                    f"difficulty observed in {sorted(diff)}; '{exp['context']}' ({exp['representation']}) is an alternative presentation",
                    [r for refs in diff.values() for r in refs])
        if exp_id == last_exp:
            add("repeat", cfg["repeat_points"], "same experience as the most recent episode (chronological)")
        observed = [d for d in ASSESSED if d in cst["dimensions"] and cst["dimensions"][d]["status"] in GOOD]
        observed_refs = [r for d in observed for r in cst["dimensions"][d]["evidence_refs"]]
        if observed and exp["context"] not in cst["contexts_seen"] and exp["setting"] == "digital":
            add("transfer", cfg["transfer_context_points"], f"{concept} observed elsewhere ({', '.join(observed)}); "
                f"'{exp['context']}' is a new context for it", observed_refs)
            targets.append((concept, "transfer"))
        ret = cst["dimensions"].get("retention")
        last_day = max((cst["dimensions"][d].get("last_day", -1) for d in ASSESSED if d in cst["dimensions"]), default=-1)
        if ret and ret["status"] == "unknown" and observed and day - last_day >= cfg["retention_gap_days"]:
            add("retention", cfg["retention_points"], f"{day - last_day} days since the last evidence for {concept}: retention can be checked",
                observed_refs)
            targets.append((concept, "retention"))
        for pre in catalog.concepts[concept]["prerequisites"]:
            pdims = state["concepts"][pre]["dimensions"]
            if not any(pdims[d]["status"] in GOOD | {"emerging"} for d in ("execution", "prediction")):
                add("prerequisite", cfg["prerequisite_unevidenced_points"],
                    f"soft prerequisite {pre} not yet independently evidenced (lower priority, not a label)",
                    pdims["execution"]["evidence_refs"] + pdims["prediction"]["evidence_refs"])
        if exp["context"] in learner["declared_interests"]:
            add("interest", cfg["interest_points"], f"mentor-declared interest in '{exp['context']}' (soft preference, not evidence)")
        if exp["context"] not in recent_ctx and exp["setting"] == "digital":
            add("novelty", cfg["novelty_points"], f"'{exp['context']}' not used in the last {cfg['novelty_window']} episodes")
        if exp["setting"] == "offline" and request["mentor_available"] and best > 0:
            add("offline", cfg["offline_with_mentor_points"], "an adult is available: off-screen activity meets a need")
            adult_only = sorted({f"{c}:{d}" for c, d in targets} & adult_only_dims)
            if adult_only:
                add("adult_only", cfg["adult_only_dimension_points"], f"{', '.join(adult_only)} can only be evidenced with an adult present",
                    [r for c, d in targets if f"{c}:{d}" in adult_only for r in state["concepts"][c]["dimensions"][d]["evidence_refs"]])
        score = sum(c["points"] for c in comps)
        evidence_score = sum(c["points"] for c in comps if c["rule"] not in PREFERENCE_RULES)
        cand = {"experience_id": exp_id, "score": score, "evidence_score": evidence_score, "components": comps,
                "_targets": targets, "_objective": concept}
        if proposed_mode:
            cand["proposed_mode"] = proposed_mode
        candidates.append(cand)

    candidates.sort(key=lambda c: (-c["score"], _depth(catalog, c["_objective"]), c["experience_id"]))
    positive = [c for c in candidates if c["score"] > 0]
    tie, basis = None, None
    if positive:
        top = positive[0]
        if len(positive) > 1 and positive[0]["score"] == positive[1]["score"]:
            tie = {"tied": [c["experience_id"] for c in positive if c["score"] == top["score"]],
                   "rule": "more foundational objective first (prerequisite depth), then experience id"}
        rivals = [c for c in positive[1:] if c["evidence_score"] >= top["evidence_score"]]
        basis = {"kind": "evidence" if not rivals else "preference_or_tie",
                 "note": "evidence-based components alone rank the selected option first" if not rivals else
                 f"evidence does not separate the selected option from {', '.join(c['experience_id'] for c in rivals[:5])}"
                 + (" …" if len(rivals) > 5 else "") + "; preference components or the tie-break decided"}
        computed = {"kind": "experience", "experience_id": top["experience_id"], "objective": top["_objective"],
                    "target_dimensions": sorted({f"{c}:{d}" for c, d in top["_targets"]}),
                    "reasons": [c["reason"] for c in top["components"] if c["points"] > 0]}
        if "proposed_mode" in top:
            computed["proposed_mode"] = top["proposed_mode"]
            computed["reasons"].append("proposes switching to guided off-screen mode with the available adult")
        evidence_considered = sorted({r for c in top["components"] for r in c["evidence_refs"]})
    else:
        computed = {"kind": "break", "reasons": ["no candidate meets a need under the current constraints; suggest a break or free play"]}
        evidence_considered = []

    selected, override = computed, None
    if select_next:
        target = catalog.experience(select_next.get("target", ""))
        if target is None:
            override = {"directive_id": select_next["directive_id"], "applied": False, "reason": "unknown experience"}
        else:
            reasons, proposed_mode = hard_eligibility(target, learner, request, active, digital_today, budget)
            if reasons:
                override = {"directive_id": select_next["directive_id"], "applied": False,
                            "reason": "rejected by hard eligibility: " + "; ".join(reasons)
                            + ("; revoke the exclusion first" if any(r.startswith("mentor_exclusion") for r in reasons) else "")}
            else:
                override = {"directive_id": select_next["directive_id"], "applied": True, "mentor_role": select_next["mentor_role"],
                            "reason": select_next["reason"]}
                selected = {"kind": "experience", "experience_id": target["id"], "objective": target["objectives"][0],
                            "target_dimensions": [], "reasons": [f"mentor override ({select_next['mentor_role']}): {select_next['reason']}"]}
                if proposed_mode:
                    selected["proposed_mode"] = proposed_mode

    public = [{k: v for k, v in c.items() if not k.startswith("_")} for c in candidates]
    inputs = {"state": state, "request": request, "learner": learner, "episodes": episodes, "directives": directives,
              "catalog": catalog.digest, "planner_version": PLANNER_VERSION}
    decision = {
        "schema": "alw.decision.v0.2", "planner_version": PLANNER_VERSION, "inputs_digest": canonical.digest(inputs),
        "request": request, "selected": selected, "computed_choice": computed, "candidates": public, "excluded": excluded,
        "constraint_checks": constraint_checks, "evidence_considered": evidence_considered,
    }
    if basis:
        decision["decision_basis"] = basis
    if diagnostic_gaps:
        decision["diagnostic_gaps"] = diagnostic_gaps
    if override:
        decision["mentor_override"] = override
    if tie:
        decision["tie_break"] = tie
    decision["decision_id"] = "dec-" + canonical.digest(decision)
    return decision
