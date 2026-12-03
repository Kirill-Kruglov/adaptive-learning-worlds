"""Replay a synthetic scenario into a decision trace with three separated layers per step:
observed (accepted/rejected raw input), interpreted (evidence), decided (planner records)."""
from __future__ import annotations

from . import INTERPRETER_VERSION, PLANNER_VERSION, canonical, schema
from .catalog import Catalog
from .ingest import Ingestor
from .interpret import Interpreter
from .planner import plan
from .state import build


class ScenarioError(ValueError):
    pass


def _state_summary(state: dict) -> dict:
    """Compact view for traces: status/confidence per concept x dimension plus alternatives."""
    def label(v):
        assisted = [n for n in v.get("notes", []) if n.startswith("assisted support")]
        return f"{v['status']} ({v['confidence']})" + ("; " + assisted[0] if assisted else "")
    return {cid: {"dimensions": {d: label(v) for d, v in c["dimensions"].items()},
                  "contexts_seen": c["contexts_seen"], "alternative_explanations": c["alternative_explanations"]}
            for cid, c in state["concepts"].items()}


def replay(scenario: dict, catalog: Catalog, exclude_holdout_sessions: bool = False) -> dict:
    errs = schema.validate(scenario, "scenario")
    if errs:
        raise ScenarioError("; ".join(errs[:5]))
    learner = scenario["learner"]
    ingest = Ingestor(catalog)
    interp = Interpreter(catalog)
    evidence, outcomes, episodes, directives = [], [], [], []
    holdout_ledger = []
    steps_out = []
    last_recommendation = None
    state = build(learner["learner_ref"], catalog, evidence, outcomes)

    for idx, step in enumerate(scenario["steps"]):
        label = step.get("label", "")
        if step["type"] == "session":
            meta = step["session"]
            exp_ids = {e.get("experience_id") for e in step.get("events", []) if isinstance(e, dict)} | \
                      {m.get("activity_id") for m in step.get("mentor_observations", []) if isinstance(m, dict)}
            is_holdout = any((catalog.experience(x) or {}).get("evaluation_role") == "holdout" for x in exp_ids)
            if exclude_holdout_sessions and is_holdout:
                continue
            ev_res = ingest.events(step.get("events", []), meta["session_id"])
            mo_res = ingest.mentor_observations(step.get("mentor_observations", []), meta["session_id"])
            result = interp.session(meta["day"], ev_res.accepted, mo_res.accepted, ev_res.warnings)
            evidence += result["evidence"]
            outcomes += result["trial_outcomes"]
            holdout_ledger += result["holdout_evidence"]
            played = sorted({e["experience_id"] for e in ev_res.accepted} | {m["activity_id"] for m in mo_res.accepted})
            for exp_id in played:
                exp = catalog.experience(exp_id)
                if exp["evaluation_role"] == "training":
                    episodes.append({"experience_id": exp_id, "context": exp["context"], "setting": exp["setting"], "day": meta["day"]})
            state = build(learner["learner_ref"], catalog, evidence, outcomes)
            followed = None
            if last_recommendation is not None and played and not is_holdout:
                followed = last_recommendation in played
            steps_out.append({
                "step": idx, "type": "session", "label": label, "session": meta,
                "followed_last_recommendation": followed,
                "observed": {
                    "accepted_events": [e["event_id"] for e in ev_res.accepted],
                    "accepted_mentor_observations": [m["observation_id"] for m in mo_res.accepted],
                    "rejected": ev_res.rejected + mo_res.rejected,
                    "ignored": ev_res.ignored + mo_res.ignored,
                    "warnings": ev_res.warnings,
                },
                "interpreted": {
                    "trial_outcomes": result["trial_outcomes"],
                    "evidence": result["evidence"],
                    "routed_to_holdout_ledger": [e["evidence_id"] for e in result["holdout_evidence"]],
                    "notes": result["notes"],
                },
                "state_after": _state_summary(state),
            })
        elif step["type"] == "mentor_directive":
            d = step["directive"]
            if d["action"] == "revoke":
                directives = [x for x in directives if x["directive_id"] != d.get("target")]
            else:
                directives.append(d)
            steps_out.append({"step": idx, "type": "mentor_directive", "label": label, "directive": d,
                              "active_directives": [x["directive_id"] for x in directives]})
        elif step["type"] == "plan":
            decision = plan(catalog, state, learner, step["request"], episodes, directives)
            # select_next is one-shot: consumed by the decision it influenced
            directives = [x for x in directives if x["action"] != "select_next"]
            last_recommendation = decision["selected"].get("experience_id")
            steps_out.append({"step": idx, "type": "plan", "label": label, "decision": decision})

    evaluation = {
        "note": "Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.",
        "evidence": holdout_ledger,
        "summary": [{"experience_id": e["experience_id"], "context": e["context"], "day": e["day"], "direction": e["direction"],
                     "strength": e["strength"], "assistance": e["assistance"], "basis": e.get("basis", {})} for e in holdout_ledger],
    }
    return {
        "schema": "alw.trace.v0.1",
        "scenario_id": scenario["scenario_id"],
        "scenario_digest": canonical.digest(scenario),
        "catalog_digest": catalog.digest,
        "planner_version": PLANNER_VERSION,
        "interpreter_version": INTERPRETER_VERSION,
        "synthetic": True,
        "disclaimer": "Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.",
        "steps": steps_out,
        "final_state": state,
        "evaluation": evaluation,
    }
