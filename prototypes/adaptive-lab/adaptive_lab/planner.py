"""Deterministic rule planner (ADAPTIVE_ENGINE "initial rule-based approach").

Hard constraints exclude candidates; each has a stated reason:
  holdout reserved · mentor directive · age guidance · mode/adult availability · daily screen budget
Soft rules add or subtract points, and every contribution is recorded:
  need          under-evidenced (concept, dimension) the experience can provide evidence for
  diagnostic    trials that separate the rule from still-plausible competing explanations
  alt_repr      an objective showed difficulty elsewhere: offer a different context/representation
  same_ctx      that context is where the difficulty was observed (do not blindly repeat)
  repeat        same experience as the last episode
  transfer      the concept was observed somewhere and this context is new for it
  retention     enough days have passed to check retention
  interest      mentor-declared interest context (soft, capped at one bonus)
  novelty       context not used in the recent window (keeps interest from becoming a silo)
  prerequisite  soft prerequisite still unevidenced
  offline       an adult is available: prefer an off-screen activity when it also meets a need
  adult_only    the activity can evidence a dimension that no digital experience can (e.g. explanation)
  resolve       app and adult observations disagree: a second observation in the disagreeing context
                and source helps separate context effects from observation effects
Ties break on the more foundational objective (prerequisite depth), then on experience id, so the
same inputs always give the same decision; ties are recorded in the decision.
A mentor's "select_next" replaces the selection but the computed choice stays in the record.
"""
from __future__ import annotations

from . import PLANNER_VERSION, canonical
from .catalog import Catalog
from .state import unresolved_alternatives
from .strategies import discriminated

GOOD = {"observed"}


def _need_component(exp: dict, state: dict, cfg: dict) -> tuple[int, list[dict], list[tuple[str, str]], list[str]]:
    best, comps, targets, refs = 0, [], [], []
    for opp in exp["evidence_opportunities"]:
        if opp["dimension"] == "transfer":       # holdout-only opportunity; transfer is derived for training
            continue
        dstate = state["concepts"][opp["concept_id"]]["dimensions"][opp["dimension"]]
        pts = cfg["need_points"][dstate["status"]]
        if pts > 0:
            targets.append((opp["concept_id"], opp["dimension"]))
            refs += dstate["evidence_refs"]
        if pts > best:
            best = pts
            comps = [{"rule": "need", "points": pts,
                      "reason": f"{opp['dimension']} of {opp['concept_id']} is '{dstate['status']}' (confidence {dstate['confidence']})"}]
    return best, comps, targets, refs


def _depth(catalog: Catalog, cid: str) -> int:
    pre = catalog.concepts[cid]["prerequisites"]
    return 0 if not pre else 1 + max(_depth(catalog, p) for p in pre)


def _adult_only_dimensions(catalog: Catalog) -> set[str]:
    digital = {f"{o['concept_id']}:{o['dimension']}" for e in catalog.experiences.values()
               if e["setting"] == "digital" and e["evaluation_role"] == "training" for o in e["evidence_opportunities"]}
    offline = {f"{o['concept_id']}:{o['dimension']}" for e in catalog.experiences.values()
               if e["setting"] == "offline" for o in e["evidence_opportunities"]}
    return offline - digital


def plan(catalog: Catalog, state: dict, learner: dict, request: dict, episodes: list[dict], directives: list[dict]) -> dict:
    cfg = catalog.config
    day = request["day"]
    digital_today = sum(1 for e in episodes if e["day"] == day and e["setting"] == "digital")
    recent_ctx = [e["context"] for e in episodes[-cfg["novelty_window"]:]]
    last_exp = episodes[-1]["experience_id"] if episodes else None
    active = [d for d in directives if d["action"] in ("exclude_experience", "exclude_context")]
    select_next = next((d for d in reversed(directives) if d["action"] == "select_next"), None)

    constraint_checks = [
        {"check": "holdout_reserved", "result": "holdout experiences never offered during training"},
        {"check": "screen_budget", "result": f"{digital_today}/{cfg['max_digital_episodes_per_day']} digital episodes on day {day}"},
        {"check": "adult_available", "result": request["mentor_available"]},
        {"check": "mentor_directives_active", "result": [d["directive_id"] for d in active]},
    ]
    # difficulty contexts per concept (independent contradicting evidence)
    difficulty_ctx: dict[str, set] = {}
    for cid, cst in state["concepts"].items():
        ctxs = set()
        for dst in cst["dimensions"].values():
            for ctx, counts in dst["by_context"].items():
                if counts.get("contradicts", 0) > counts.get("supports", 0):
                    ctxs.add(ctx)
        difficulty_ctx[cid] = ctxs
    # contexts where app and mentor evidence disagree (context_dependent / mixed across sources)
    conflict_ctx: dict[str, set] = {}
    for cid, cst in state["concepts"].items():
        ctxs = set()
        for dst in cst["dimensions"].values():
            if dst["status"] in ("context_dependent", "mixed") and {"app", "mentor"} <= set(dst["sources"]):
                ctxs |= {c for c, n in dst["by_context"].items() if n.get("contradicts", 0)}
        conflict_ctx[cid] = ctxs

    candidates, excluded = [], []
    for exp_id, exp in sorted(catalog.experiences.items()):
        reasons = []
        if exp["evaluation_role"] == "holdout":
            reasons.append("reserved for held-out transfer evaluation; never selected during training")
        for d in active:
            if (d["action"] == "exclude_experience" and d.get("target") == exp_id) or \
               (d["action"] == "exclude_context" and d.get("target") == exp["context"]):
                reasons.append(f"mentor directive {d['directive_id']} ({d['mentor_role']}): {d['reason']}")
        lo, hi = exp["age_guidance"]
        if not lo <= learner["age_years"] <= hi:
            reasons.append(f"age guidance {lo}-{hi} does not include {learner['age_years']}")
        if exp["setting"] == "offline":
            if not request["mentor_available"]:
                reasons.append("off-screen activity needs an adult, and none is available")
        else:
            if request["mode"] not in exp["modes"]:
                reasons.append(f"mode '{request['mode']}' not supported")
            if digital_today >= cfg["max_digital_episodes_per_day"]:
                reasons.append("daily screen budget reached; prefer off-screen activity or a break")
        if reasons:
            excluded.append({"experience_id": exp_id, "reasons": reasons})
            continue

        need, comps, targets, refs = _need_component(exp, state, cfg)
        concept = exp["objectives"][0]
        cst = state["concepts"][concept]
        # diagnostic: separates the rule from still-plausible alternative explanations
        for diag_concept in [concept] + exp.get("diagnostic_for", []):
            unresolved = unresolved_alternatives(state["concepts"][diag_concept])
            if unresolved:
                separated = sorted({s for t in exp["trials"] for s in discriminated(t)} & set(unresolved))
                if separated:
                    comps.append({"rule": "diagnostic", "points": cfg["diagnostic_points"],
                                  "reason": f"can separate the rule from {', '.join(separated)} for {diag_concept}"})
                    targets.append((diag_concept, "competing_explanations"))
                    break
        # alternative representation after difficulty
        diff = difficulty_ctx.get(concept, set())
        conflict = conflict_ctx.get(concept, set())
        if exp["context"] in conflict and exp["setting"] == "offline":
            comps.append({"rule": "resolve", "points": cfg["resolve_conflict_points"],
                          "reason": f"app and adult observations of {concept} disagree; another adult observation in '{exp['context']}' can help tell context from observation effects"})
        elif diff:
            if exp["context"] in diff:
                comps.append({"rule": "same_ctx", "points": cfg["same_context_after_difficulty_points"],
                              "reason": f"difficulty was observed in '{exp['context']}': do not blindly repeat"})
            else:
                comps.append({"rule": "alt_repr", "points": cfg["alternative_representation_points"],
                              "reason": f"difficulty observed in {sorted(diff)}; '{exp['context']}' ({exp['representation']}) is an alternative presentation"})
        if exp_id == last_exp:
            comps.append({"rule": "repeat", "points": cfg["repeat_points"], "reason": "same experience as the last episode"})
        # transfer: concept observed somewhere, context new for it
        observed_somewhere = any(cst["dimensions"][d]["status"] in GOOD for d in ("execution", "prediction", "recognition") if d in cst["dimensions"])
        if observed_somewhere and exp["context"] not in cst["contexts_seen"] and exp["setting"] == "digital":
            comps.append({"rule": "transfer", "points": cfg["transfer_context_points"],
                          "reason": f"{concept} observed elsewhere; '{exp['context']}' is a new context for it"})
            targets.append((concept, "transfer"))
        # retention
        ret = cst["dimensions"].get("retention")
        last_day = max((cst["dimensions"][d].get("last_day", -1) for d in ("execution", "prediction", "recognition") if d in cst["dimensions"]), default=-1)
        if ret and ret["status"] == "unknown" and observed_somewhere and day - last_day >= cfg["retention_gap_days"]:
            comps.append({"rule": "retention", "points": cfg["retention_points"],
                          "reason": f"{day - last_day} days since the last evidence for {concept}: retention can be checked"})
            targets.append((concept, "retention"))
        # prerequisites (soft)
        for pre in catalog.concepts[concept]["prerequisites"]:
            pdims = state["concepts"][pre]["dimensions"]
            if not any(pdims[d]["status"] in GOOD | {"emerging"} for d in ("execution", "prediction")):
                comps.append({"rule": "prerequisite", "points": cfg["prerequisite_unevidenced_points"],
                              "reason": f"soft prerequisite {pre} not yet evidenced (lower priority, not a label)"})
        if exp["context"] in learner["declared_interests"]:
            comps.append({"rule": "interest", "points": cfg["interest_points"],
                          "reason": f"mentor-declared interest in '{exp['context']}' (soft preference)"})
        if exp["context"] not in recent_ctx and exp["setting"] == "digital":
            comps.append({"rule": "novelty", "points": cfg["novelty_points"],
                          "reason": f"'{exp['context']}' not used in the last {cfg['novelty_window']} episodes"})
        if exp["setting"] == "offline" and request["mentor_available"] and need > 0:
            comps.append({"rule": "offline", "points": cfg["offline_with_mentor_points"],
                          "reason": "an adult is available: off-screen activity meets a need"})
            adult_only = sorted({f"{c}:{d}" for c, d in targets} & _adult_only_dimensions(catalog))
            if adult_only:
                comps.append({"rule": "adult_only", "points": cfg["adult_only_dimension_points"],
                              "reason": f"{', '.join(adult_only)} can only be evidenced with an adult present"})
        score = sum(c["points"] for c in comps)
        candidates.append({"experience_id": exp_id, "score": score, "components": comps,
                           "_targets": targets, "_refs": refs, "_objective": concept})

    candidates.sort(key=lambda c: (-c["score"], _depth(catalog, c["_objective"]), c["experience_id"]))
    positive = [c for c in candidates if c["score"] > 0]
    tie = None
    if len(positive) > 1 and positive[0]["score"] == positive[1]["score"]:
        tie = {"tied": [c["experience_id"] for c in positive if c["score"] == positive[0]["score"]],
               "rule": "more foundational objective first (prerequisite depth), then experience id"}
    if positive:
        top = positive[0]
        computed = {"kind": "experience", "experience_id": top["experience_id"], "objective": top["_objective"],
                    "target_dimensions": sorted({f"{c}:{d}" for c, d in top["_targets"]}),
                    "reasons": [c["reason"] for c in top["components"] if c["points"] > 0]}
        evidence_considered = sorted(set(top["_refs"]))
    else:
        computed = {"kind": "break", "reasons": ["no candidate meets a need under the current constraints; suggest a break or free play"]}
        evidence_considered = []

    selected, override = computed, None
    if select_next:
        target = select_next.get("target")
        ex = next((x for x in excluded if x["experience_id"] == target), None)
        exp = catalog.experience(target)
        if exp is None:
            override = {"directive_id": select_next["directive_id"], "applied": False, "reason": "unknown experience"}
        elif ex is not None and not all(r.startswith("mentor directive") for r in ex["reasons"]):
            override = {"directive_id": select_next["directive_id"], "applied": False,
                        "reason": "rejected by hard constraints: " + "; ".join(ex["reasons"])}
        else:
            override = {"directive_id": select_next["directive_id"], "applied": True, "mentor_role": select_next["mentor_role"],
                        "reason": select_next["reason"]}
            selected = {"kind": "experience", "experience_id": target, "objective": exp["objectives"][0],
                        "target_dimensions": [], "reasons": [f"mentor override ({select_next['mentor_role']}): {select_next['reason']}"]}

    public_candidates = [{k: v for k, v in c.items() if not k.startswith("_")} for c in candidates]
    inputs = {"state": state, "request": request, "learner": learner, "episodes": episodes, "directives": directives,
              "catalog": catalog.digest, "planner_version": PLANNER_VERSION}
    inputs_digest = canonical.digest(inputs)
    decision = {
        "schema": "alw.decision.v0.1",
        "planner_version": PLANNER_VERSION,
        "inputs_digest": inputs_digest,
        "request": request,
        "selected": selected,
        "computed_choice": computed,
        "candidates": public_candidates,
        "excluded": excluded,
        "constraint_checks": constraint_checks,
        "evidence_considered": evidence_considered,
    }
    if override:
        decision["mentor_override"] = override
    if tie:
        decision["tie_break"] = tie
    decision["decision_id"] = "dec-" + canonical.digest({k: v for k, v in decision.items()})
    return decision
