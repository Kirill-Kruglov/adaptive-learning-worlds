"""Learner state: per concept x dimension labels with uncertainty. No single mastery score.

Status rules (training evidence only):
  unknown                  no evidence at all (not failure)
  inconclusive             evidence exists but cannot be separated from chance
  emerging                 independent support, but only weak
  observed                 independent support that is moderate, or weak support from >= 2 contexts/sources
  observed_with_assistance only assisted support so far
  difficulty_observed      only independent contradicting evidence (context-specific, never "cannot")
  context_dependent        independent support in some contexts and contradiction in others
  mixed                    support and contradiction within the same context
Confidence is "none" / "low" / "medium"; "high" is reserved until a calibrated method exists.
App trials are pooled per context before classification, so several short episodes in one context
add up instead of each being judged alone.
"""
from __future__ import annotations

from collections import defaultdict

from . import INTERPRETER_VERSION
from .catalog import Catalog
from .interpret import classify
from .strategies import STRATEGIES


def _dimension_state(items: list[dict]) -> dict:
    if not items:
        return {"status": "unknown", "confidence": "none", "by_context": {}, "sources": [], "evidence_refs": []}
    by_ctx: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for it in items:
        key = it["direction"] if it["assistance"] == "none" else ("assisted" if it["assistance"] == "assisted" else "assistance_unknown")
        by_ctx[it["context"]][key] += 1
    notes = []
    # pool independent app trials per context
    directions: dict[str, set] = defaultdict(set)   # context -> {"supports","contradicts"} (independent only)
    strong = False
    support_sources = set()
    for ctx in sorted({it["context"] for it in items}):
        pooled = [it for it in items if it["context"] == ctx and it["assistance"] == "none" and "scored_trials" in it.get("basis", {})]
        if pooled:
            k = sum(it["basis"]["rule_consistent"] for it in pooled)
            counts = [m for it in pooled for m in it["basis"]["options_per_trial"]]
            d, s, up, lo = classify(k, counts)
            notes.append(f"{ctx}: app trials pooled {k}/{len(counts)} rule-consistent (chance upper tail {up}, lower tail {lo}) -> {d}")
            if d != "inconclusive":
                directions[ctx].add(d)
            if d == "supports":
                support_sources.add("app")
                strong |= s == "moderate"
        for it in items:
            if it["context"] != ctx or it["assistance"] != "none" or "scored_trials" in it.get("basis", {}):
                continue
            if it["direction"] != "inconclusive":
                directions[ctx].add(it["direction"])
            if it["direction"] == "supports":
                support_sources.add(it["source"])
                strong |= it["strength"] == "moderate"
    sup_ctx = {c for c, d in directions.items() if "supports" in d}
    con_ctx = {c for c, d in directions.items() if "contradicts" in d}
    assisted_support = any(it["assistance"] == "assisted" and it["direction"] == "supports" for it in items)
    unknown_support = any(it["assistance"] == "unknown" and it["direction"] == "supports" for it in items)
    if sup_ctx and con_ctx:
        status = "mixed" if sup_ctx & con_ctx else "context_dependent"
        confidence = "low"
    elif sup_ctx:
        if strong or len(sup_ctx) >= 2 or len(support_sources) >= 2:
            status = "observed"
            confidence = "medium" if (len(sup_ctx) >= 2 or (strong and len(support_sources) >= 2)) else "low"
        else:
            status, confidence = "emerging", "low"
    elif con_ctx:
        status, confidence = "difficulty_observed", "low"
    elif assisted_support:
        status, confidence = "observed_with_assistance", "low"
    elif unknown_support:
        status, confidence = "emerging", "low"
        notes.append("support only with unknown assistance")
    else:
        status, confidence = "inconclusive", "low"
    assisted_ctx = sorted({it["context"] for it in items if it["assistance"] == "assisted" and it["direction"] == "supports"})
    if assisted_ctx and status not in ("observed_with_assistance",):
        notes.append(f"assisted support in {assisted_ctx} (kept separate; not independent evidence)")
    out = {
        "status": status,
        "confidence": confidence,
        "by_context": {c: dict(sorted(v.items())) for c, v in sorted(by_ctx.items())},
        "sources": sorted({it["source"] for it in items}),
        "evidence_refs": [it["evidence_id"] for it in items],
        "last_day": max(it["day"] for it in items),
    }
    if notes:
        out["notes"] = notes
    return out


def build(learner_ref: str, catalog: Catalog, evidence: list[dict], trial_outcomes: list[dict]) -> dict:
    """Recompute the full state from all training evidence (pure function: same input, same state)."""
    concepts = {}
    for cid, concept in sorted(catalog.concepts.items()):
        items = [e for e in evidence if e["concept_id"] == cid and e["evaluation_role"] == "training"]
        dims = {d: _dimension_state([e for e in items if e["dimension"] == d]) for d in concept["dimensions"]}
        relevant = [o for o in trial_outcomes
                    if o["status"] == "scored" and o["assistance"] == "none"
                    and catalog.experience(o["experience_id"])["evaluation_role"] == "training"
                    and (o["concept_id"] == cid or cid in catalog.experience(o["experience_id"]).get("diagnostic_for", []))]
        alt = {s: f"{sum(s in o['strategies_consistent'] for o in relevant)}/{len(relevant)}" for s in STRATEGIES} if relevant else {}
        concepts[cid] = {
            "contexts_seen": sorted({e["context"] for e in items}),
            "alternative_explanations": alt,
            "dimensions": dims,
        }
    return {
        "schema": "alw.learner_state.v0.1",
        "learner_ref": learner_ref,
        "interpreter_version": INTERPRETER_VERSION,
        "evidence_count": sum(1 for e in evidence if e["evaluation_role"] == "training"),
        "concepts": concepts,
    }


def unresolved_alternatives(concept_state: dict) -> list[str]:
    """Non-rule strategies that explain the learner's independent answers at least as well as the rule."""
    alt = concept_state.get("alternative_explanations") or {}
    if not alt:
        return []
    rule_k = int(alt["rule"].split("/")[0])
    return [s for s in STRATEGIES[1:] if int(alt[s].split("/")[0]) >= rule_k]
