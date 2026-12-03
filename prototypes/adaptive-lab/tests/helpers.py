"""Shared test helpers. Tests run with: python3 -m unittest discover -s tests (from prototypes/adaptive-lab)."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "fixtures"))

from adaptive_lab import canonical, catalog  # noqa: E402
from adaptive_lab.replay import replay  # noqa: E402
from build_scenarios import Session, plan, scenario  # noqa: E402

CAT = catalog.load()
SCENARIOS = ROOT / "fixtures" / "scenarios"


def load_scenario(name: str) -> dict:
    return canonical.load(SCENARIOS / f"{name}.json")


def run(steps, learner="syn-learner-90", age=4, interests=()):
    return replay(scenario("test_case", "unit test", learner, age, list(interests), steps), CAT)


def final_dims(trace, concept="pattern.repeat.ab"):
    return trace["final_state"]["concepts"][concept]["dimensions"]


def decisions(trace):
    return [s["decision"] for s in trace["steps"] if s["type"] == "plan"]


def all_evidence(trace):
    return [e for s in trace["steps"] if s["type"] == "session" for e in s["interpreted"]["evidence"]]


def clone(x):
    return copy.deepcopy(x)


__all__ = ["CAT", "Session", "plan", "scenario", "load_scenario", "run", "final_dims", "decisions", "all_evidence", "clone", "replay", "canonical"]
