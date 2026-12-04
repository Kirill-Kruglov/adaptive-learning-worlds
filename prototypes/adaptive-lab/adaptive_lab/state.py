"""Learner state: per concept x dimension labels with uncertainty. No single mastery score.

Status labels (training evidence only; holdout evidence never reaches this module):
  unknown                  no evidence at all (not failure)
  inconclusive             evidence exists but does not separate from chance, or is practice only
  unverified_performance   rule-consistent performance whose independence is not verified
  emerging                 independent support, weak (provisional)
  observed                 independent support that passes the per-look threshold, or a corroborated
                           adult observation
  observed_with_assistance only assisted support
  difficulty_observed      only independent contradicting evidence (context-specific, never "cannot")
  context_dependent        independent support in some contexts, contradiction in others
  mixed                    support and contradiction within the same context

Pooling (review finding 3): only `first_exposure` app attempts with verified independence are
pooled, per context. Structural repeats, exact repeats, assisted and unverified attempts are
counted and shown but never pooled. Each time a pool gains a new session it is re-checked (a
"look"). Look L uses the threshold alpha_L = 0.05 / (L (L + 1)), see `strategies.spending_alpha`.

What the threshold does and does not do
  * It bounds, by the union bound, the probability that a uniformly random responder is EVER
    labelled `observed` from one pool, however many looks happen: at most 0.05.
  * It assumes the pooled attempts are conditionally independent Bernoulli trials under the null
    with the declared option counts. Real children are not uniform responders. Position, salience
    or the shortcut strategies listed in strategies.py can produce far more than chance success
    without the target capability.
  * It is a guard against chance and repeated checking, not evidence of independence, of
    understanding or of a general skill. Whether the rule or a shortcut produced the answers is
    reported separately in `families`, and that comparison is not corrected for anything.
  * It is conservative (union bound) and uncalibrated. A validated sequential design could replace it.

Competing explanations (review finding 4) are kept per task family. A rival is "ruled out" only
by an independent answer that follows the rule on a trial where the rival predicts something
else. Rivals that the available tasks cannot separate stay listed as unresolved.
"""
from __future__ import annotations

from collections import defaultdict

from . import INTERPRETER_VERSION
from .catalog import Catalog
from .interpret import classify
from .strategies import DESCRIPTIONS, RIVALS, spending_alpha

POOLED_UNIT = "first_exposure"
INDEPENDENT_UNITS = ("first_exposure", "observation", "derived")
GENERAL_CLAIM_REASON = ("not supported: needs matched ABB/AAB/ABC tasks that defeat the alternation and short-window "
                        "rivals, plus independent evidence across them (Issue #12)")


def _counter():
    return defaultdict(int)


def _pooled(it: dict) -> bool:
    return it["source"] == "app" and it["assistance"] == "none" and it["support_unit"] == POOLED_UNIT \
        and "scored_trials" in it.get("basis", {})


def _dimension_state(items: list[dict]) -> dict:
    if not items:
        return {"status": "unknown", "confidence": "none", "by_context": {}, "by_source_context": {},
                "sources": [], "evidence_refs": [], "source_conflicts": []}
    by_sc: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(_counter))
    for it in items:
        if it["support_unit"] in ("repeat_exposure", "structural_repeat"):
            key = it["support_unit"]
        elif it["assistance"] == "assisted":
            key = "assisted"
        elif it["assistance"] == "unknown":
            key = "assistance_unknown"
        else:
            key = it["direction"]
        by_sc[it["source"]][it["context"]][key] += 1
    notes: list[str] = []
    direction: dict[tuple, dict] = {}      # (source, context) -> {"supports": refs, "contradicts": refs}
    strong = False

    def put(source, ctx, d, refs):
        slot = direction.setdefault((source, ctx), {"supports": [], "contradicts": []})
        slot[d] += refs

    for ctx in sorted({it["context"] for it in items}):
        pooled = [it for it in items if it["context"] == ctx and _pooled(it)]
        if pooled:
            k = sum(it["basis"]["rule_consistent"] for it in pooled)
            counts = [m for it in pooled for m in it["basis"]["options_per_trial"]]
            looks = len({it.get("session_id") for it in pooled})
            alpha = spending_alpha(looks)
            d, s, up, lo = classify(k, counts, moderate_alpha=alpha)
            notes.append(f"{ctx}: {k}/{len(counts)} first-exposure answers rule-consistent; chance tails {up}/{lo}; "
                         f"look {looks}, moderate threshold {alpha:.5f} -> {d} ({s})")
            if d != "inconclusive":
                put("app", ctx, d, [it["evidence_id"] for it in pooled])
            strong |= d == "supports" and s == "moderate"
        for it in items:
            if it["context"] != ctx or it["assistance"] != "none" or it["direction"] == "inconclusive":
                continue
            if it["support_unit"] not in INDEPENDENT_UNITS or _pooled(it):
                continue
            put(it["source"], ctx, it["direction"], [it["evidence_id"]])
            strong |= it["direction"] == "supports" and it["strength"] == "moderate" and it["support_unit"] != "derived"
    sup_ctx = {c for (s, c), v in direction.items() if v["supports"]}
    con_ctx = {c for (s, c), v in direction.items() if v["contradicts"]}
    conflicts = []
    for (s1, c1), v1 in sorted(direction.items()):
        for (s2, c2), v2 in sorted(direction.items()):
            if s1 != s2 and v1["supports"] and v2["contradicts"]:
                conflicts.append({"supports": {"source": s1, "context": c1, "evidence": sorted(set(v1["supports"]))},
                                  "contradicts": {"source": s2, "context": c2, "evidence": sorted(set(v2["contradicts"]))}})
    assisted = any(it["assistance"] == "assisted" and it["direction"] == "supports" for it in items)
    unverified = any(it["assistance"] == "unknown" and it["direction"] == "supports" for it in items)
    if sup_ctx and con_ctx:
        status = "mixed" if sup_ctx & con_ctx else "context_dependent"
        confidence = "low"
    elif sup_ctx:
        status = "observed" if strong else "emerging"
        confidence = "medium" if (strong and len(sup_ctx) >= 2) else "low"
    elif con_ctx:
        status, confidence = "difficulty_observed", "low"
    elif assisted:
        status, confidence = "observed_with_assistance", "low"
    elif unverified:
        status, confidence = "unverified_performance", "low"
    else:
        status, confidence = "inconclusive", "low"
    practice = sum(v.get("repeat_exposure", 0) + v.get("structural_repeat", 0) for src in by_sc.values() for v in src.values())
    if practice:
        notes.append(f"{practice} evidence group(s) from repeated items or structures: practice history, not pooled")
    if unverified:
        notes.append("rule-consistent performance with unverified independence: not counted as independent evidence")
    assisted_ctx = sorted({it["context"] for it in items if it["assistance"] == "assisted" and it["direction"] == "supports"})
    if assisted_ctx and status != "observed_with_assistance":
        notes.append(f"assisted support in {assisted_ctx} (kept separate; not independent evidence)")
    by_context: dict[str, dict] = defaultdict(_counter)
    for src in by_sc.values():
        for ctx, v in src.items():
            for k, n in v.items():
                by_context[ctx][k] += n
    out = {
        "status": status, "confidence": confidence,
        "by_context": {c: dict(sorted(v.items())) for c, v in sorted(by_context.items())},
        "by_source_context": {s: {c: dict(sorted(v.items())) for c, v in sorted(src.items())} for s, src in sorted(by_sc.items())},
        "sources": sorted({it["source"] for it in items}),
        "evidence_refs": [it["evidence_id"] for it in items],
        "source_conflicts": conflicts,
        "last_day": max(it["day"] for it in items),
    }
    if notes:
        out["notes"] = notes
    return out


def _families(catalog: Catalog, cid: str, outcomes: list[dict]) -> dict:
    fams = {}
    names = sorted({f"{t['concept_id']}:{t['task']}" for e in catalog.experiences.values() if e["evaluation_role"] == "training"
                    for t in e["trials"] if t["concept_id"] == cid and t["task"] != "free_build"})
    for fam in names:
        outs = [o for o in outcomes if o["family"] == fam and o["status"] == "scored" and o["assistance"] == "none"
                and o["support_unit"] in ("first_exposure", "structural_repeat")]
        rule_k = sum(o["consistent"] for o in outs)
        rivals = {}
        for r in RIVALS:
            applicable = [o for o in outs if r in o["strategies_applicable"]]
            ruled_out = [o["attempt_id"] for o in applicable if o["consistent"] and r not in o["strategies_consistent"]]
            fit = f"{sum(r in o['strategies_consistent'] for o in applicable)}/{len(applicable)}"
            if not applicable:
                state = "not_applicable" if outs else "untested"
            elif ruled_out:
                state = "ruled_out"
            else:
                state = "unresolved"
            rivals[r] = {"state": state, "fit": fit, "ruled_out_by": ruled_out[:3]}
        unresolved = [r for r, v in rivals.items() if v["state"] == "unresolved"]
        better = [r for r in unresolved if int(rivals[r]["fit"].split("/")[0]) > rule_k]
        if not outs:
            claim = "no independent answers yet"
        elif unresolved:
            claim = ("answers fit some rivals better than the rule: " if better else "answers fit the rule and equally: ") + \
                    "; ".join(DESCRIPTIONS[r] for r in unresolved) + " — only this narrow task behaviour is supported"
        else:
            claim = "rule-consistent; every applicable rival in this task family has been ruled out"
        fams[fam] = {"rule_fit": f"{rule_k}/{len(outs)}", "rivals": rivals, "unresolved_rivals": unresolved, "claim": claim}
    return fams


def build(learner_ref: str, catalog: Catalog, evidence: list[dict], trial_outcomes: list[dict]) -> dict:
    """Recompute the full state from all training evidence (pure: same input, same state)."""
    concepts = {}
    for cid, concept in sorted(catalog.concepts.items()):
        items = [e for e in evidence if e["concept_id"] == cid and e["evaluation_role"] == "training"]
        dims = {d: _dimension_state([e for e in items if e["dimension"] == d]) for d in concept["dimensions"]}
        concepts[cid] = {
            "contexts_seen": sorted({e["context"] for e in items}),
            "families": _families(catalog, cid, [o for o in trial_outcomes if o["concept_id"] == cid]),
            "general_repeating_unit": GENERAL_CLAIM_REASON,
            "dimensions": dims,
        }
    return {
        "schema": "alw.learner_state.v0.2",
        "learner_ref": learner_ref,
        "interpreter_version": INTERPRETER_VERSION,
        "evidence_count": len([e for e in evidence if e["evaluation_role"] == "training"]),
        "concepts": concepts,
    }


def unresolved_rivals(concept_state: dict) -> dict[str, list[str]]:
    """Task family -> rivals that the learner's independent answers do not yet rule out."""
    return {f: v["unresolved_rivals"] for f, v in concept_state.get("families", {}).items() if v["unresolved_rivals"]}
