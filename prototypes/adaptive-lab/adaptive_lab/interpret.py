"""Interpretation layer: versioned rules that turn accepted observations into evidence items.

Every evidence item references its observations, names the rule that produced it, keeps its
competing explanations and carries uncertainty labels. Rules:

  R-EXT-01  extend trials        -> execution
  R-PRD-01  predict trials       -> prediction (only answers given before the outcome was revealed)
  R-REC-01  find-break trials    -> recognition
  R-APP-01  free play            -> application (weak at most; free play is not a test)
  R-MEN-01  mentor observation   -> execution / explanation / application / recognition
  R-TRF-01  first evidence in a context new for the concept, after independent support elsewhere -> transfer
  R-RET-01  evidence after a gap of >= retention_gap_days since the last independent support -> retention

Evidence from holdout experiences is produced the same way but routed to the evaluation ledger.
It is never added to the history that later rules or the planner use.
"""
from __future__ import annotations

from collections import defaultdict

from . import INTERPRETER_VERSION, canonical
from .catalog import Catalog, rule_answer
from .strategies import DESCRIPTIONS, STRATEGIES, chance_tails, consistent_with

TASK_DIMENSION = {"extend": "execution", "predict": "prediction", "find_break": "recognition"}
RESPONSE_FOR_TASK = {"extend": "item_placed", "predict": "prediction_submitted", "find_break": "item_selected"}
MENTOR_RULES = {
    "extended_pattern_correctly": ("execution", "supports"),
    "extended_pattern_incorrectly": ("execution", "contradicts"),
    "described_rule": ("explanation", "supports"),
    "demonstrated_rule_with_gesture": ("explanation", "supports"),
    "found_pattern_unprompted": ("application", "supports"),
    "pointed_out_break": ("recognition", "supports"),
}
CONTRADICT_EXPLANATIONS = [
    "unfamiliar materials, sounds or interface",
    "motor difficulty with the interaction (drag/tap)",
    "exploring the interface rather than attempting the task",
    "task instruction not understood",
]


def classify(k: int, option_counts: list[int]) -> tuple[str, str, float, float]:
    """Direction/strength from k rule-consistent answers vs a uniform-random null model."""
    upper, lower = chance_tails(k, option_counts)
    expected = sum(1 / m for m in option_counts)
    if k > expected and upper <= 0.05:
        return "supports", "moderate", upper, lower
    if k > expected and upper <= 0.25:
        return "supports", "weak", upper, lower
    if k < expected and lower <= 0.05:
        return "contradicts", "moderate", upper, lower
    if k < expected and lower <= 0.25:
        return "contradicts", "weak", upper, lower
    return "inconclusive", "none", upper, lower


class Interpreter:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.cfg = catalog.config
        # training-only history per concept
        self.contexts_with_evidence: dict[str, set] = defaultdict(set)
        self.indep_support_contexts: dict[str, set] = defaultdict(set)
        self.last_indep_support_day: dict[str, int] = {}

    # ------------------------------------------------------------------ helpers
    def _evidence(self, **kw) -> dict:
        item = {
            "schema": "alw.evidence.v0.1",
            "interpreter_version": INTERPRETER_VERSION,
            "flags": [],
            "competing_explanations": [],
            **kw,
        }
        key = {k: item[k] for k in ("rule_id", "concept_id", "dimension", "assistance", "observation_refs", "experience_id")}
        item["evidence_id"] = "ev-" + canonical.digest(key)
        return item

    # ------------------------------------------------------------------ trials
    def _trial_outcomes(self, exp: dict, events: list[dict], session_flags: list[str]) -> list[dict]:
        by_trial: dict[str, list[dict]] = defaultdict(list)
        for ev in events:
            tid = ev["payload"].get("trial_id")
            if tid:
                by_trial[tid].append(ev)
        outcomes = []
        for trial in exp["trials"]:
            if trial["task"] == "free_build":
                continue
            evs = by_trial.get(trial["trial_id"], [])
            presented = [e for e in evs if e["action"] == "trial_presented"]
            if not evs:
                continue
            responses = [e for e in evs if e["action"] == RESPONSE_FOR_TASK[trial["task"]]]
            base = {"experience_id": exp["id"], "trial_id": trial["trial_id"], "task": trial["task"], "concept_id": trial["concept_id"],
                    "flags": list(session_flags)}
            if not responses:
                outcomes.append({**base, "status": "no_response", "observation_refs": [e["event_id"] for e in evs],
                                 "note": "presented but not answered: missing evidence, not failure"})
                continue
            resp = responses[0]
            refs = [e["event_id"] for e in presented] + [resp["event_id"]]
            if not presented or presented[0]["sequence"] > resp["sequence"]:
                outcomes.append({**base, "status": "not_scored", "reason": "response_without_presentation", "observation_refs": refs})
                continue
            reveals = [e for e in evs if e["action"] == "outcome_revealed"]
            if trial["task"] == "predict" and reveals and reveals[0]["sequence"] < resp["sequence"]:
                outcomes.append({**base, "status": "not_scored", "reason": "prediction_after_reveal",
                                 "observation_refs": refs + [reveals[0]["event_id"]],
                                 "note": "outcome was already visible, so this is not a prediction"})
                continue
            answer = resp["payload"]["item"] if trial["task"] != "find_break" else trial["options"][resp["payload"]["index"]]
            hints = [e for e in evs if e["action"] == "hint_shown" and e["sequence"] < resp["sequence"]]
            if resp["assistance"] == "assisted" or hints:
                assistance = "assisted"
            elif resp["assistance"] == "unknown":
                assistance = "unknown"
            else:
                assistance = "none"
            flags = list(base["flags"])
            if hints:
                flags.append("hint_before_response")
                refs += [h["event_id"] for h in hints]
            if len(responses) > 1:
                flags.append("revised_response")
            outcomes.append({**base, "flags": flags, "status": "scored", "answer": answer, "rule_answer": rule_answer(trial),
                             "consistent": answer == rule_answer(trial), "options": len(trial["options"]),
                             "assistance": assistance, "strategies_consistent": consistent_with(trial, answer),
                             "observation_refs": refs})
        return outcomes

    def _trial_evidence(self, exp: dict, outcomes: list[dict], day: int, role: str) -> list[dict]:
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for o in outcomes:
            if o["status"] == "scored":
                groups[(o["concept_id"], TASK_DIMENSION[o["task"]], o["assistance"])].append(o)
        items = []
        for (concept, dim, assistance), outs in sorted(groups.items()):
            k = sum(o["consistent"] for o in outs)
            counts = [o["options"] for o in outs]
            direction, strength, upper, lower = classify(k, counts)
            strat = {s: f"{sum(s in o['strategies_consistent'] for o in outs)}/{len(outs)}" for s in STRATEGIES}
            competing = []
            if direction == "supports":
                if upper > 0.01:
                    competing.append(f"{DESCRIPTIONS['chance']} (P≥{k}/{len(outs)} by chance = {upper})")
                competing += [DESCRIPTIONS[s] for s in STRATEGIES[1:] if strat[s] == strat["rule"]]
            elif direction == "contradicts":
                competing += CONTRADICT_EXPLANATIONS
                competing += [f"consistent with: {DESCRIPTIONS[s]} ({strat[s]})" for s in STRATEGIES[1:]
                              if int(strat[s].split('/')[0]) > k]
            else:
                competing.append(f"too few scored trials to separate from {DESCRIPTIONS['chance']}")
            if assistance == "assisted":
                competing.append("an adult or an in-app hint guided the answer")
            if assistance == "unknown":
                competing.append("whether anyone helped is unknown")
            flags = sorted({f for o in outs for f in o["flags"]})
            if "revised_response" in flags:
                competing.append("exploratory placement (the answer was changed)")
            rule_id = {"execution": "R-EXT-01", "prediction": "R-PRD-01", "recognition": "R-REC-01"}[dim]
            items.append(self._evidence(
                concept_id=concept, dimension=dim, direction=direction, strength=strength, context=exp["context"],
                experience_id=exp["id"], experience_version=exp["version"], source="app", assistance=assistance,
                evaluation_role=role, day=day, observation_refs=[r for o in outs for r in o["observation_refs"]],
                rule_id=rule_id, competing_explanations=competing, flags=flags,
                basis={"scored_trials": len(outs), "rule_consistent": k, "options_per_trial": counts,
                       "chance_tail_upper": upper, "chance_tail_lower": lower, "strategy_consistency": strat}))
        return items

    def _free_play(self, exp: dict, events: list[dict], day: int, role: str) -> tuple[list[dict], list[dict]]:
        items, notes = [], []
        palette = sorted({o for t in exp["trials"] for o in t["options"]})
        for ev in events:
            if ev["action"] != "free_sequence_built":
                continue
            seq = ev["payload"]["items"]
            best = cur = 1 if seq else 0
            for i in range(1, len(seq)):
                ok = seq[i] != seq[i - 1] and (i < 2 or seq[i] == seq[i - 2])
                cur = cur + 1 if ok else (2 if seq[i] != seq[i - 1] else 1)
                best = max(best, cur)
            if best < 6:
                notes.append({"observation_refs": [ev["event_id"]], "rule_id": "R-APP-01",
                              "note": f"longest alternating run {best} (< 6): free play is not a test, so no evidence either way"})
                continue
            p = len(palette)
            chance = round(p * (p - 1) / p ** best, 4)
            competing = [f"{DESCRIPTIONS['chance']} under a uniform null model (≈{chance}); real free play is not uniform",
                         "copying a pattern seen earlier, rather than choosing to use one",
                         "an adult suggested the arrangement"]
            if ev["assistance"] != "none":
                competing.append("assistance during free play")
            items.append(self._evidence(
                concept_id=exp["objectives"][0], dimension="application", direction="supports", strength="weak",
                context=exp["context"], experience_id=exp["id"], experience_version=exp["version"], source="app",
                assistance=ev["assistance"], evaluation_role=role, day=day, observation_refs=[ev["event_id"]],
                rule_id="R-APP-01", competing_explanations=competing, flags=["capped_weak_free_play"],
                basis={"alternating_run": best, "palette": palette, "uniform_null_probability": chance}))
        return items, notes

    def _mentor(self, mo: dict, day: int) -> tuple[list[dict], list[dict]]:
        act = self.catalog.experience(mo["activity_id"])
        rule = MENTOR_RULES.get(mo["observed_behavior"])
        stored = {"observation_refs": [mo["observation_id"]], "mentor_interpretation_stored_not_used": mo.get("mentor_interpretation")}
        if rule is None:
            return [], [{**stored, "rule_id": "R-MEN-01",
                         "note": f"'{mo['observed_behavior']}' records no attempt; that is missing evidence, not failure"}]
        dim, direction = rule
        strength = "weak" if mo["reliability"] == "single_observer" else "moderate"
        competing = ["single adult's observation (observer expectation)"] if mo["reliability"] == "single_observer" else []
        competing += ["adult cueing during the activity", "a familiar home routine rather than the pattern idea"]
        if direction == "contradicts":
            competing += ["setting, tiredness or interest at that moment"]
        notes = [stored] if mo.get("mentor_interpretation") else []
        return [self._evidence(
            concept_id=act["objectives"][0], dimension=dim, direction=direction, strength=strength, context=act["context"],
            experience_id=act["id"], experience_version=act["version"], source="mentor", assistance=mo["assistance"],
            evaluation_role=act["evaluation_role"], day=day, observation_refs=[mo["observation_id"]], rule_id="R-MEN-01",
            competing_explanations=competing, flags=[f"observer:{mo['observer_role']}", f"reliability:{mo['reliability']}"],
            basis={"observed_behavior": mo["observed_behavior"]})], notes

    def _derived(self, items: list[dict], day: int) -> list[dict]:
        out = []
        gap = self.cfg["retention_gap_days"]
        for it in items:
            if it["evaluation_role"] != "training" or it["assistance"] != "none" or it["direction"] == "inconclusive":
                continue
            if it["dimension"] not in ("execution", "prediction", "recognition"):
                continue
            c = it["concept_id"]
            prior_ctx = self.indep_support_contexts[c] - {it["context"]}
            if it["context"] not in self.contexts_with_evidence[c] and prior_ctx:
                out.append(self._evidence(
                    concept_id=c, dimension="transfer", direction=it["direction"], strength=it["strength"], context=it["context"],
                    experience_id=it["experience_id"], experience_version=it["experience_version"], source=it["source"],
                    assistance="none", evaluation_role="training", day=day, observation_refs=it["observation_refs"], rule_id="R-TRF-01",
                    competing_explanations=["the new context may share surface features with earlier ones",
                                            *it["competing_explanations"]],
                    flags=["derived"], basis={"from_contexts": sorted(prior_ctx), "to_context": it["context"], "base_evidence": it["evidence_id"]}))
            last = self.last_indep_support_day.get(c)
            if last is not None and day - last >= gap:
                out.append(self._evidence(
                    concept_id=c, dimension="retention", direction=it["direction"], strength="weak", context=it["context"],
                    experience_id=it["experience_id"], experience_version=it["experience_version"], source=it["source"],
                    assistance="none", evaluation_role="training", day=day, observation_refs=it["observation_refs"], rule_id="R-RET-01",
                    competing_explanations=["practice outside the app in between is unknown", *it["competing_explanations"]],
                    flags=["derived"], basis={"days_since_last_independent_support": day - last, "base_evidence": it["evidence_id"]}))
        return out

    def _update_history(self, items: list[dict], day: int) -> None:
        for it in items:
            if it["evaluation_role"] != "training":
                continue
            c = it["concept_id"]
            self.contexts_with_evidence[c].add(it["context"])
            if it["assistance"] == "none" and it["direction"] == "supports" and it["dimension"] in ("execution", "prediction", "recognition"):
                self.indep_support_contexts[c].add(it["context"])
                self.last_indep_support_day[c] = max(day, self.last_indep_support_day.get(c, day))

    # ------------------------------------------------------------------ public
    def session(self, day: int, events: list[dict], mentor_obs: list[dict], warnings: list[dict]) -> dict:
        session_flags = ["possible_missing_events"] if any(w.get("warning") == "sequence_gap" for w in warnings) else []
        by_exp: dict[str, list[dict]] = defaultdict(list)
        for ev in events:
            by_exp[ev["experience_id"]].append(ev)
        outcomes, items, notes, unscored = [], [], [], []
        for exp_id in sorted(by_exp):
            exp = self.catalog.experience(exp_id)
            evs = by_exp[exp_id]
            role = exp["evaluation_role"]
            outs = self._trial_outcomes(exp, evs, session_flags)
            outcomes += outs
            items += self._trial_evidence(exp, outs, day, role)
            fp_items, fp_notes = self._free_play(exp, evs, day, role)
            items += fp_items
            notes += fp_notes
            taps = [e["event_id"] for e in evs if e["action"] == "object_tapped"]
            if taps:
                unscored.append({"observation_refs": taps, "note": "exploratory taps outside trials: recorded, not interpreted"})
        for mo in mentor_obs:
            m_items, m_notes = self._mentor(mo, day)
            items += m_items
            notes += m_notes
        derived = self._derived(items, day)
        all_items = items + derived
        self._update_history(all_items, day)
        return {
            "trial_outcomes": outcomes,
            "evidence": [i for i in all_items if i["evaluation_role"] == "training"],
            "holdout_evidence": [i for i in all_items if i["evaluation_role"] == "holdout"],
            "notes": notes + unscored,
        }
