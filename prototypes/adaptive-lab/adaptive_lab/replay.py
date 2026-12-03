"""Replay a synthetic scenario into a decision trace with three separated layers per step:
observed (accepted/rejected raw input), interpreted (evidence), decided (planner records).

Two views (review finding 12):
  evaluator view  (this module's output) includes the held-out evaluation ledger, its trial
                  outcomes and the reserved activity names. Assessor-only.
  training view   (views.training_view) strips everything evaluation-related; it is what a
                  caregiver-facing or training export may contain.
"""
from __future__ import annotations

from . import INTERPRETER_VERSION, PLANNER_VERSION, canonical, schema
from .catalog import Catalog
from .ingest import Ingestor
from .interpret import Interpreter
from .planner import plan
from .state import build
from .strategies import DESCRIPTIONS


class ScenarioError(ValueError):
    """Structured scenario error: the scenario envelope is invalid (records inside are checked by ingest)."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors[:5]))
        self.errors = errors


def _state_summary(state: dict) -> dict:
    def label(v):
        assisted = [n for n in v.get("notes", []) if n.startswith("assisted support")]
        return f"{v['status']} ({v['confidence']})" + ("; " + assisted[0] if assisted else "")
    return {cid: {"dimensions": {d: label(v) for d, v in c["dimensions"].items()}, "contexts_seen": c["contexts_seen"],
                  "families": {f: {"rule_fit": v["rule_fit"], "unresolved_rivals": v["unresolved_rivals"]}
                               for f, v in c["families"].items() if v["rule_fit"] != "0/0"}}
            for cid, c in state["concepts"].items()}


def _without_holdout(records: list, catalog: Catalog, key: str) -> list:
    out = []
    for r in records:
        ref = r.get(key) if isinstance(r, dict) else None
        exp = catalog.experience(ref) if isinstance(ref, str) else None
        if exp is not None and exp["evaluation_role"] == "holdout":
            continue
        out.append(r)
    return out


def _ledger_entry(item: dict, outcomes: list[dict], train: Interpreter) -> dict:
    anchors = [a for a in train.supports if a["concept"] == item["concept_id"] and a["dimension"] == item["dimension"]
               and a["context"] != item["context"] and a["day"] < item["day"]]
    outs = [o for o in outcomes if o["attempt_id"] in item.get("basis", {}).get("attempts", [])]
    scored = [o for o in outs if o["status"] == "scored"]
    practiced = sorted({o["structure"] for o in outs if o["structure"] in train.structures_seen})
    rivals = sorted({s for o in scored for s in o["strategies_consistent"]
                     if s != "rule" and all(s in x["strategies_consistent"] for x in scored)})
    candidate = bool(anchors) and item["assistance"] == "none" and item["support_unit"] == "first_exposure"
    return {
        "label": "held_out_transfer_candidate" if candidate else "held_out_performance",
        "evidence_id": item["evidence_id"], "experience_id": item["experience_id"], "context": item["context"],
        "dimension": item["dimension"], "day": item["day"], "direction": item["direction"], "strength": item["strength"],
        "assistance": item["assistance"],
        "rule_fit": f"{item['basis'].get('rule_consistent')}/{item['basis'].get('scored_trials')}",
        "training_anchor": anchors[0]["evidence_id"] if anchors else None,
        "structures_already_practiced_in_training": len(practiced),
        "rivals_explaining_all_answers": [DESCRIPTIONS[r] for r in rivals],
        "note": "held-out task performance; called a transfer candidate only with a chronologically earlier independent "
                "training anchor. " + ("Its item structures were practiced in training, so only context/surface novelty applies."
                                       if practiced else "No item structure from training was reused."),
    }


def replay(scenario: dict, catalog: Catalog, exclude_holdout_records: bool = False) -> dict:
    errs = schema.validate(scenario, "scenario")
    if errs:
        raise ScenarioError(errs)
    learner = scenario["learner"]
    ingest = Ingestor(catalog)
    train, hold = Interpreter(catalog, "training"), Interpreter(catalog, "holdout")
    evidence, outcomes, episodes, directives = [], [], [], []
    ledger, hold_outcomes = [], []
    steps_out = []
    last_recommendation = None
    max_day = None
    state = build(learner["learner_ref"], catalog, evidence, outcomes)

    for idx, step in enumerate(scenario["steps"]):
        label = step.get("label", "")
        if step["type"] == "session":
            meta = step["session"]
            day = meta["day"]
            verified = meta.get("assistance_verification", "unverified") == "verified_protocol"
            raw_events, raw_mentor = step["events"], step.get("mentor_observations", [])
            if exclude_holdout_records:
                raw_events = _without_holdout(raw_events, catalog, "experience_id")
                raw_mentor = _without_holdout(raw_mentor, catalog, "activity_id")
            warnings = []
            if max_day is not None and day < max_day:
                warnings.append({"warning": "session_day_before_previous_session", "day": day, "latest_day": max_day,
                                 "effect": "derived rules only use anchors from strictly earlier days"})
            max_day = day if max_day is None else max(max_day, day)
            res = ingest.session(raw_events, raw_mentor, meta["session_id"], day)
            t = train.session(day, verified, res.records["training"], res.mentor["training"])
            h = hold.session(day, verified, res.records["holdout"], res.mentor["holdout"])
            evidence += t["evidence"]
            outcomes += t["trial_outcomes"]
            hold_outcomes += h["trial_outcomes"]
            ledger += [_ledger_entry(e, h["trial_outcomes"], train) for e in h["evidence"]]
            played = []
            for kind, rec in res.records["training"]:
                if kind == "episode":
                    exp = catalog.experience(rec["experience_id"])
                    episodes.append({"experience_id": exp["id"], "context": exp["context"], "setting": exp["setting"],
                                     "day": day, "session_id": meta["session_id"], "episode_no": rec["episode_no"]})
                    played.append(exp["id"])
            for mo in res.mentor["training"]:
                if mo["activity_id"] not in played:
                    exp = catalog.experience(mo["activity_id"])
                    episodes.append({"experience_id": exp["id"], "context": exp["context"], "setting": exp["setting"],
                                     "day": day, "session_id": meta["session_id"], "episode_no": 1})
                    played.append(exp["id"])
            state = build(learner["learner_ref"], catalog, evidence, outcomes)
            followed = (last_recommendation in played) if (last_recommendation is not None and played) else None
            steps_out.append({
                "step": idx, "type": "session", "label": label, "session": meta,
                "followed_last_recommendation": followed,
                "observed": {
                    "accepted_events": [e["event_id"] for e in res.accepted["training"]],
                    "accepted_mentor_observations": [m["observation_id"] for m in res.mentor["training"]],
                    "rejected": res.rejected, "ignored": res.ignored,
                    "warnings": warnings + res.warnings["training"],
                },
                "interpreted": {"trial_outcomes": t["trial_outcomes"], "evidence": t["evidence"], "notes": t["notes"]},
                "state_after": _state_summary(state),
                "evaluation_intake": {"accepted_events": [e["event_id"] for e in res.accepted["holdout"]],
                                      "accepted_mentor_observations": [m["observation_id"] for m in res.mentor["holdout"]],
                                      "warnings": res.warnings["holdout"], "evidence": [e["evidence_id"] for e in h["evidence"]]},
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
            directives = [x for x in directives if x["action"] != "select_next"]   # one-shot
            last_recommendation = decision["selected"].get("experience_id")
            steps_out.append({"step": idx, "type": "plan", "label": label, "decision": decision})

    return {
        "schema": "alw.trace.v0.2", "view": "evaluator",
        "scenario_id": scenario["scenario_id"], "scenario_digest": canonical.digest(scenario),
        "catalog_digest": catalog.digest, "planner_version": PLANNER_VERSION, "interpreter_version": INTERPRETER_VERSION,
        "synthetic": True,
        "disclaimer": "Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.",
        "steps": steps_out,
        "final_state": state,
        "evaluation": {
            "note": "Evaluator view only. Held-out task performance, never used by the learner state or the planner. "
                    "Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.",
            "ledger": ledger, "trial_outcomes": hold_outcomes,
        },
    }
