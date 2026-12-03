"""Adaptive Lab prototype (Issue #3).

An auditable adaptation loop over synthetic observations. Three layers are kept apart:

1. observations  — raw, validated runtime events and mentor observations (what happened);
2. interpretation — evidence items derived by versioned rules (what it might mean, with
   competing explanations and uncertainty);
3. decisions     — deterministic planner choices with explicit reasons (what to offer next).

Nothing here measures real learning; fixtures are synthetic.
"""

PLANNER_VERSION = "0.2.0"
INTERPRETER_VERSION = "0.2.0"
