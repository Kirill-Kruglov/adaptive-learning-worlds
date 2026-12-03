"""Export views (review finding 12).

`training_view` removes everything an assessor keeps private: the evaluation ledger, held-out
trial outcomes and answers, held-out intake, held-out rejections and warnings, and the names of
evaluation-reserved activities in planner exclusions. What remains is what a training or
caregiver-facing export may show.
"""
from __future__ import annotations

import copy

from .catalog import Catalog


def training_view(trace: dict, catalog: Catalog) -> dict:
    reserved = {e for e, x in catalog.experiences.items() if x["evaluation_role"] == "holdout"}
    t = copy.deepcopy(trace)
    t["view"] = "training"
    t.pop("evaluation", None)
    kept = []
    for s in t["steps"]:
        intake = s.pop("evaluation_intake", None)
        if s["type"] == "session":
            obs = s["observed"]
            obs["rejected"] = [r for r in obs["rejected"] if r.get("role") != "holdout"]
            obs["ignored"] = [r for r in obs["ignored"] if r.get("role") != "holdout"]
            training_content = obs["accepted_events"] or obs["accepted_mentor_observations"] or obs["rejected"] or obs["ignored"]
            had_evaluation = intake and (intake["accepted_events"] or intake["accepted_mentor_observations"])
            if not training_content and not s["interpreted"]["evidence"]:
                # an evaluation-only (or empty) session is not part of the training record
                if had_evaluation or any(r.get("role") == "holdout" for r in trace["steps"][s["step"]]["observed"]["rejected"]):
                    continue
        if s["type"] == "mentor_directive" and s["directive"].get("target") in reserved:
            s["directive"] = {**s["directive"], "target": "evaluation-reserved activity",
                              "reason": "(withheld: refers to an evaluation-reserved activity)"}
            s["label"] = "mentor directive about an evaluation-reserved activity"
        kept.append(s)
        if s["type"] == "plan":
            d = s["decision"]
            d["constraint_checks"] = [c for c in d["constraint_checks"] if c["check"] != "holdout_reserved"]
            hidden = [x for x in d["excluded"] if x["experience_id"] in reserved]
            d["excluded"] = [x for x in d["excluded"] if x["experience_id"] not in reserved]
            if hidden:
                d["constraint_checks"].append({"check": "evaluation_reserved",
                                               "result": f"{len(hidden)} evaluation-reserved activit{'y' if len(hidden) == 1 else 'ies'} withheld from this view"})
            mo = d.get("mentor_override")
            if mo and not mo["applied"] and "holdout" in mo["reason"]:
                mo["reason"] = "rejected by hard eligibility: reserved for evaluation"
    t["steps"] = kept
    return t
