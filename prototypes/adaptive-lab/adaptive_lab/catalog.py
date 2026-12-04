"""Content catalog: concepts, experiences and planner configuration, validated on load."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import canonical, schema

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"


class CatalogError(ValueError):
    pass


def rule_answer(trial: dict) -> str:
    """The answer implied by continuing the trial's repeating unit (the 'rule' strategy)."""
    unit, shown = trial["unit"], trial["shown"]
    if trial["task"] == "find_break":
        breaks = [i for i, x in enumerate(shown) if x != unit[i % len(unit)]]
        return str(breaks[0])
    return unit[len(shown) % len(unit)]


def _check_trial(exp_id: str, t: dict) -> list[str]:
    errs = []
    if t["task"] == "find_break":
        breaks = [i for i, x in enumerate(t["shown"]) if x != t["unit"][i % len(t["unit"])]]
        if len(breaks) != 1:
            errs.append(f"{exp_id}/{t['trial_id']}: find_break needs exactly one break, found {breaks}")
        if t["options"] != [str(i) for i in range(len(t["shown"]))]:
            errs.append(f"{exp_id}/{t['trial_id']}: find_break options must be positions 0..n-1")
    elif t["task"] in ("extend", "predict"):
        if t["shown"][: len(t["unit"])] != t["unit"]:
            errs.append(f"{exp_id}/{t['trial_id']}: shown must start with the unit")
        if rule_answer(t) not in t["options"]:
            errs.append(f"{exp_id}/{t['trial_id']}: rule answer missing from options")
    return errs


@dataclass(frozen=True)
class Catalog:
    concepts: dict
    experiences: dict
    config: dict
    digest: str

    def experience(self, exp_id: str) -> dict | None:
        return self.experiences.get(exp_id)

    def trial(self, exp_id: str, trial_id: str) -> dict | None:
        exp = self.experiences.get(exp_id)
        if not exp:
            return None
        return next((t for t in exp["trials"] if t["trial_id"] == trial_id), None)


def load(content_dir: Path = CONTENT) -> Catalog:
    errs: list[str] = []
    concepts = {}
    for c in canonical.load(content_dir / "concepts.json"):
        errs += [f"concept {c.get('id')}: {e}" for e in schema.validate(c, "concept")]
        concepts[c["id"]] = c
    experiences = {}
    for p in sorted((content_dir / "experiences").glob("*.json")):
        e = canonical.load(p)
        errs += [f"{p.name}: {x}" for x in schema.validate(e, "experience")]
        if e.get("id") != p.stem:
            errs.append(f"{p.name}: id must match file name")
        for t in e.get("trials", []):
            errs += _check_trial(e["id"], t)
            if t["concept_id"] not in concepts:
                errs.append(f"{p.name}: unknown concept {t['concept_id']}")
        for o in e.get("evidence_opportunities", []):
            if o["concept_id"] not in concepts:
                errs.append(f"{p.name}: unknown concept {o['concept_id']}")
        if e.get("setting") == "offline" and e.get("trials"):
            errs.append(f"{p.name}: offline activities are observed by mentors, not scored trials")
        experiences[e["id"]] = e
    for c in concepts.values():
        for pre in c["prerequisites"]:
            if pre not in concepts:
                errs.append(f"concept {c['id']}: unknown prerequisite {pre}")
    config = canonical.load(content_dir / "planner_config.json")
    if errs:
        raise CatalogError("; ".join(errs))
    d = canonical.digest({"concepts": concepts, "experiences": experiences, "config": config})
    return Catalog(concepts, experiences, config, d)
