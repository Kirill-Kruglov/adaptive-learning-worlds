"""Shared test helpers. Tests run with: python3 -m unittest discover -s tests (from prototypes/adaptive-lab)."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fixtures"))

from adaptive_lab import canonical, catalog  # noqa: E402
from adaptive_lab.replay import ScenarioError, replay  # noqa: E402
from adaptive_lab.views import training_view  # noqa: E402
from build_scenarios import Session, directive, plan, scenario  # noqa: E402

CAT = catalog.load()
SCENARIOS = ROOT / "fixtures" / "scenarios"
AB = "pattern.ab_alternation"
ABB = "pattern.abb_extension"


def load_scenario(name: str) -> dict:
    return canonical.load(SCENARIOS / f"{name}.json")


def scenario_of(steps, learner="syn-learner-90", age=4, interests=()):
    return scenario("test_case", "unit test", learner, age, list(interests), steps)


def run(steps, learner="syn-learner-90", age=4, interests=(), **kw):
    return replay(scenario_of(steps, learner, age, interests), CAT, **kw)


def final_dims(trace, concept=AB):
    return trace["final_state"]["concepts"][concept]["dimensions"]


def families(trace, concept=AB):
    return trace["final_state"]["concepts"][concept]["families"]


def decisions(trace):
    return [s["decision"] for s in trace["steps"] if s["type"] == "plan"]


def all_evidence(trace):
    return [e for s in trace["steps"] if s["type"] == "session" for e in s["interpreted"]["evidence"]]


def outcomes(trace):
    return [o for s in trace["steps"] if s["type"] == "session" for o in s["interpreted"]["trial_outcomes"]]


def rejected(trace):
    return [r for s in trace["steps"] if s["type"] == "session" for r in s["observed"]["rejected"]]


def training_signature(trace):
    """Everything in the training view that a held-out record must never change."""
    trace = training_view(trace, CAT)
    return {
        "final_state": trace["final_state"],
        "decisions": [d["decision_id"] for d in decisions(trace)],
        "evidence": [e["evidence_id"] for e in all_evidence(trace)],
        "accepted": [s["observed"]["accepted_events"] for s in trace["steps"] if s["type"] == "session"],
        "warnings": [s["observed"]["warnings"] for s in trace["steps"] if s["type"] == "session"],
    }


def clone(x):
    return copy.deepcopy(x)


__all__ = ["CAT", "AB", "ABB", "Session", "plan", "directive", "scenario", "scenario_of", "load_scenario", "run",
           "final_dims", "families", "decisions", "all_evidence", "outcomes", "rejected", "training_signature", "clone",
           "replay", "canonical", "training_view", "ScenarioError"]
