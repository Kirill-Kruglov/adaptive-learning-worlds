"""Interpretation layer: versioned rules that turn lifecycle-validated attempts into evidence items.

Rules
  R-EXT-01  extend attempts        -> execution
  R-PRD-01  predict attempts       -> prediction
  R-REC-01  find-break attempts    -> recognition
  R-APP-01  free play              -> application (weak at most)
  R-MEN-01  mentor observation     -> the dimension the activity declares for that behaviour
  R-TRF-01  transfer: target evidence in a context with no prior exposure to the concept, linked to an
            independent anchor for the same dimension in another context on an EARLIER day
  R-RET-01  retention: target evidence after >= retention_gap_days without ANY exposure to that
            concept x dimension (practice, reveals, hints and unanswered presentations count), linked
            to an independent anchor at least that old

Conservative defaults (review of PR #8):
  * Assistance (finding 5): an attempt is independent ("none") only if every event in it says
    "none", nothing in it was assisted or hinted, no events are missing inside it, AND the session
    declares a verified protocol. Otherwise it is "assisted" or "unknown". Solo mode alone proves nothing.
  * Dependence (finding 3): each attempt gets a support unit.
      first_exposure     the item's structure has never been presented to this learner: pooled as support
      structural_repeat  a new surface (symbols/context) on a structure already presented: kept, can be a
                         transfer or retention target, but NOT pooled as another independent success
      repeat_exposure    the identical item was presented before: practice history only

  * A response given after the answer was revealed is not scored (finding 2).
  * Derived transfer/retention are capped at "weak" and cite anchor and target observations (finding 6).
"""
from __future__ import annotations

from collections import defaultdict

from . import INTERPRETER_VERSION, canonical
from .catalog import Catalog, rule_answer
from .strategies import DESCRIPTIONS, STRATEGIES, chance_tails, consistent_with, family, item_key, predict, structure_key

TASK_DIMENSION = {"extend": "execution", "predict": "prediction", "find_break": "recognition"}
ASSESSED = ("execution", "prediction", "recognition")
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


def classify(k: int, option_counts: list[int], moderate_alpha: float = 0.05) -> tuple[str, str, float, float]:
    """Direction/strength from k rule-consistent answers vs a uniform-random null model."""
    upper, lower = chance_tails(k, option_counts)
    expected = sum(1 / m for m in option_counts)
    if k > expected and upper <= moderate_alpha:
        return "supports", "moderate", upper, lower
    if k > expected and upper <= 0.25:
        return "supports", "weak", upper, lower
    if k < expected and lower <= moderate_alpha:
        return "contradicts", "moderate", upper, lower
    if k < expected and lower <= 0.25:
        return "contradicts", "weak", upper, lower
    return "inconclusive", "none", upper, lower


def attempt_assistance(values: list[str], gap: bool, verified: bool) -> tuple[str, list[str]]:
    if "assisted" in values:
        return "assisted", []
    if gap:
        return "unknown", ["gap_within_attempt"]
    if "unknown" in values:
        return "unknown", ["assistance_reported_unknown"]
    if not verified:
        return "unknown", ["independence_unverified"]
    return "none", []


class Interpreter:
    """One instance per role; the holdout interpreter never writes training history."""

    def __init__(self, catalog: Catalog, role: str):
        self.catalog, self.role, self.cfg = catalog, role, catalog.config
        self.pos = 0
        self.items_seen: set[str] = set()
        self.structures_seen: set[str] = set()
        self.exposures: list[dict] = []          # {concept, dimension, context, day, pos, kind, ref}
        self.supports: list[dict] = []           # independent verified support anchors

    # ------------------------------------------------------------------ helpers
    def _evidence(self, **kw) -> dict:
        item = {"schema": "alw.evidence.v0.2", "interpreter_version": INTERPRETER_VERSION, "flags": [],
                "competing_explanations": [], "evaluation_role": self.role, **kw}
        key = {k: item[k] for k in ("rule_id", "concept_id", "dimension", "assistance", "observation_refs", "experience_id", "support_unit")}
        item["evidence_id"] = "ev-" + canonical.digest(key)
        return item

    def _expose(self, concept, dimension, context, day, kind, ref, episode):
        self.pos += 1
        self.exposures.append({"concept": concept, "dimension": dimension, "context": context, "day": day,
                               "pos": self.pos, "kind": kind, "ref": ref, "episode": episode})
        return self.pos

    # ------------------------------------------------------------------ attempts
    def _outcome(self, att: dict, verified: bool) -> dict:
        exp = self.catalog.experience(att["experience_id"])
        trial = self.catalog.trial(att["experience_id"], att["trial_id"])
        concept, dim = trial["concept_id"], TASK_DIMENSION[trial["task"]]
        key, skey = item_key(trial), structure_key(trial)
        unit = "repeat_exposure" if key in self.items_seen else ("structural_repeat" if skey in self.structures_seen else "first_exposure")
        self.items_seen.add(key)
        self.structures_seen.add(skey)
        episode = f"{att['session_id']}:{exp['id']}#{att['episode_no']}"
        first_pos = self._expose(concept, dim, exp["context"], att["day"], "presentation", att["presentation_ref"], episode)
        for h in att["hint_refs"]:
            self._expose(concept, dim, exp["context"], att["day"], "hint", h, episode)
        if att["reveal_ref"]:
            self._expose(concept, dim, exp["context"], att["day"], "reveal", att["reveal_ref"], episode)
        refs = [att["presentation_ref"], *att["hint_refs"]] + ([att["reveal_ref"]] if att["reveal_ref"] else [])
        base = {"attempt_id": att["attempt_id"], "experience_id": exp["id"], "trial_id": att["trial_id"], "task": trial["task"],
                "concept_id": concept, "dimension": dim, "family": family(trial), "context": exp["context"], "day": att["day"],
                "support_unit": unit, "first_pos": first_pos, "structure": skey, "episode": episode,
                "flags": [] if unit == "first_exposure" else [unit]}
        if att["response"] is None:
            return {**base, "status": "no_response", "observation_refs": refs,
                    "note": f"presented but not answered ({att['closed_by']}): missing evidence, not failure"}
        refs.append(att["response"]["ref"])
        if att["revealed_before_response"]:
            reason = "prediction_after_reveal" if trial["task"] == "predict" else "answer_visible_before_response"
            return {**base, "status": "not_scored", "reason": reason, "observation_refs": refs,
                    "note": "the outcome was already visible: practice exposure, not independent evidence"}
        assistance, aflags = attempt_assistance(att["assistance_values"], att["gap_within_attempt"], verified)
        answer = att["response"]["answer"]
        return {**base, "status": "scored", "answer": answer, "rule_answer": rule_answer(trial),
                "consistent": answer == rule_answer(trial), "options": len(trial["options"]),
                "assistance": assistance, "flags": base["flags"] + aflags + (["hint_before_response"] if att["hint_refs"] else []),
                "strategies_consistent": consistent_with(trial, answer),
                "strategies_applicable": [s for s in STRATEGIES if predict(s, trial) is not None],
                "observation_refs": refs}

    def _trial_evidence(self, outcomes: list[dict]) -> list[dict]:
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for o in outcomes:
            if o["status"] == "scored":
                groups[(o["experience_id"], o["concept_id"], o["dimension"], o["assistance"], o["support_unit"])].append(o)
        items = []
        for (exp_id, concept, dim, assistance, unit), outs in sorted(groups.items()):
            exp = self.catalog.experience(exp_id)
            k = sum(o["consistent"] for o in outs)
            counts = [o["options"] for o in outs]
            direction, strength, upper, lower = classify(k, counts)
            fams = sorted({o["family"] for o in outs})
            strat = {s: {"applicable": sum(s in o["strategies_applicable"] for o in outs),
                         "consistent": sum(s in o["strategies_consistent"] for o in outs)} for s in STRATEGIES}
            competing = []
            if direction == "supports":
                if upper > 0.01:
                    competing.append(f"{DESCRIPTIONS['chance']} (P≥{k}/{len(outs)} by chance = {upper})")
                competing += [DESCRIPTIONS[s] for s in STRATEGIES[1:]
                              if strat[s]["applicable"] == len(outs) and strat[s]["consistent"] == strat["rule"]["consistent"]]
            elif direction == "contradicts":
                competing += CONTRADICT_EXPLANATIONS
                competing += [f"consistent with: {DESCRIPTIONS[s]} ({strat[s]['consistent']}/{strat[s]['applicable']})"
                              for s in STRATEGIES[1:] if strat[s]["consistent"] > k]
            else:
                competing.append(f"too few scored trials to separate from {DESCRIPTIONS['chance']}")
            if assistance == "assisted":
                competing.append("an adult or an in-app hint guided the answer")
            if assistance == "unknown":
                competing.append("independence not verified: help may have been given")
            flags = sorted({f for o in outs for f in o["flags"]})
            if unit == "repeat_exposure":
                competing.append("identical item seen before: memory of an earlier answer, not a new success")
                strength = "none"
            elif unit == "structural_repeat":
                competing.append("same structure seen before with other symbols: not an additional independent success")
            rule_id = {"execution": "R-EXT-01", "prediction": "R-PRD-01", "recognition": "R-REC-01"}[dim]
            items.append(self._evidence(
                concept_id=concept, dimension=dim, direction=direction, strength=strength, context=exp["context"],
                experience_id=exp_id, experience_version=exp["version"], source="app", assistance=assistance,
                day=outs[0]["day"], session_id=outs[0]["attempt_id"].split(":")[1],
                observation_refs=[r for o in outs for r in o["observation_refs"]], rule_id=rule_id, support_unit=unit,
                competing_explanations=competing, flags=flags,
                basis={"scored_trials": len(outs), "rule_consistent": k, "options_per_trial": counts,
                       "chance_tail_upper": upper, "chance_tail_lower": lower, "task_families": fams,
                       "attempts": [o["attempt_id"] for o in outs], "first_pos": min(o["first_pos"] for o in outs),
                       "episodes": sorted({o["episode"] for o in outs}),
                       "strategy_fit": {s: f"{v['consistent']}/{v['applicable']}" for s, v in strat.items()}}))
        return items

    def _free_play(self, rec: dict, verified: bool) -> list[dict]:
        exp = self.catalog.experience(rec["experience_id"])
        free = next(t for t in exp["trials"] if t["task"] == "free_build")
        seq = rec["items"]
        best = cur = 1 if seq else 0
        for i in range(1, len(seq)):
            ok = seq[i] != seq[i - 1] and (i < 2 or seq[i] == seq[i - 2])
            cur = cur + 1 if ok else (2 if seq[i] != seq[i - 1] else 1)
            best = max(best, cur)
        self._expose(free["concept_id"], "application", exp["context"], rec["day"], "free_play", rec["ref"],
                     f"{rec['ref']}:free_play")
        if best < 6:
            return []
        p = len(free["options"])
        chance = round(p * (p - 1) / p ** best, 6)
        assistance, aflags = attempt_assistance([rec["assistance"]], False, verified)
        return [self._evidence(
            concept_id=free["concept_id"], dimension="application", direction="supports", strength="weak",
            context=exp["context"], experience_id=exp["id"], experience_version=exp["version"], source="app",
            assistance=assistance, day=rec["day"], session_id=None, observation_refs=[rec["ref"]], rule_id="R-APP-01",
            support_unit="observation",
            competing_explanations=[f"{DESCRIPTIONS['chance']} under a uniform null model (≈{chance}); real free play is not uniform",
                                    "copying a pattern seen earlier, rather than choosing to use one", "an adult suggested the arrangement"],
            flags=["capped_weak_free_play", *aflags],
            basis={"alternating_run": best, "palette": free["options"], "uniform_null_probability": chance})]

    def _mentor(self, mo: dict, day: int) -> tuple[list[dict], list[dict]]:
        act = self.catalog.experience(mo["activity_id"])
        concept = act["objectives"][0]
        rule = MENTOR_RULES.get(mo["observed_behavior"])
        stored = {"observation_refs": [mo["observation_id"]], "mentor_interpretation_stored_not_used": mo.get("mentor_interpretation")}
        if rule is None:
            for o in act["evidence_opportunities"]:
                self._expose(concept, o["dimension"], act["context"], day, "mentor_activity", mo["observation_id"], f"mentor:{mo['observation_id']}")
            return [], [{**stored, "rule_id": "R-MEN-01",
                         "note": f"'{mo['observed_behavior']}' records no attempt; that is missing evidence, not failure"}]
        dim, direction = rule
        first_pos = self._expose(concept, dim, act["context"], day, "mentor_activity", mo["observation_id"], f"mentor:{mo['observation_id']}")
        corroborated = (mo["reliability"] == "multiple_observers" and mo.get("observer_count", 1) >= 2) or \
                       (mo["reliability"] == "recorded_artifact" and bool(mo.get("artifact_ref")))
        flags = [f"observer:{mo['observer_role']}", f"reliability:{mo['reliability']}"]
        if mo["reliability"] != "single_observer" and not corroborated:
            flags.append("unlinked_corroboration_claim")
        competing = [] if corroborated else ["single adult's observation (observer expectation)"]
        competing += ["adult cueing during the activity", "a familiar home routine rather than the pattern idea"]
        if direction == "contradicts":
            competing += ["setting, tiredness or interest at that moment"]
        notes = [stored] if mo.get("mentor_interpretation") else []
        basis = {"observed_behavior": mo["observed_behavior"], "corroborated": corroborated, "first_pos": first_pos,
                 "episodes": [f"mentor:{mo['observation_id']}"]}
        if mo.get("artifact_ref"):
            basis["artifact_ref"] = mo["artifact_ref"]
        return [self._evidence(
            concept_id=concept, dimension=dim, direction=direction, strength="moderate" if corroborated else "weak",
            context=act["context"], experience_id=act["id"], experience_version=act["version"], source="mentor",
            assistance=mo["assistance"], day=day, session_id=mo["session_id"], observation_refs=[mo["observation_id"]],
            rule_id="R-MEN-01", support_unit="observation", competing_explanations=competing, flags=flags, basis=basis)], notes

    # ------------------------------------------------------------------ derived
    def _derived(self, items: list[dict], day: int) -> tuple[list[dict], list[dict]]:
        out, notes = [], []
        gap = self.cfg["retention_gap_days"]
        for it in items:
            if it["assistance"] != "none" or it["direction"] == "inconclusive" or it["dimension"] not in ASSESSED:
                continue
            if it["support_unit"] not in ("first_exposure", "structural_repeat", "observation"):
                continue
            c, d, ctx, pos = it["concept_id"], it["dimension"], it["context"], it["basis"]["first_pos"]
            own = set(it["basis"].get("episodes", []))   # the target's own assessment episode is not "prior" exposure
            target_refs = it["observation_refs"]
            # ---- transfer
            anchors = [a for a in self.supports if a["concept"] == c and a["dimension"] == d and a["context"] != ctx and a["day"] < day]
            prior_ctx_exposure = [e for e in self.exposures if e["concept"] == c and e["context"] == ctx and e["pos"] < pos
                                  and e["episode"] not in own]
            if anchors and not prior_ctx_exposure:
                a = anchors[0]
                out.append(self._evidence(
                    concept_id=c, dimension="transfer", direction=it["direction"], strength="weak", context=ctx,
                    experience_id=it["experience_id"], experience_version=it["experience_version"], source=it["source"],
                    assistance="none", day=day, session_id=it.get("session_id"), observation_refs=a["refs"] + target_refs,
                    rule_id="R-TRF-01", support_unit="derived",
                    competing_explanations=["the new context may share surface features with earlier ones", *it["competing_explanations"]],
                    flags=["derived", f"transfer_of:{d}"],
                    basis={"anchor_evidence": a["evidence_id"], "anchor_context": a["context"], "anchor_day": a["day"],
                           "anchor_observation_refs": a["refs"], "target_evidence": it["evidence_id"], "target_context": ctx,
                           "target_day": day, "target_observation_refs": target_refs}))
            elif anchors or prior_ctx_exposure:
                why = "the target context was seen before" if prior_ctx_exposure else ""
                notes.append({"observation_refs": target_refs, "rule_id": "R-TRF-01",
                              "note": f"transfer not derived for {c}:{d} in '{ctx}': {why or 'no earlier independent anchor in another context'}"
                                      + (f" (first exposure there: day {prior_ctx_exposure[0]['day']}, {prior_ctx_exposure[0]['kind']})" if prior_ctx_exposure else "")})
            # ---- retention
            earlier = [e for e in self.exposures if e["concept"] == c and e["dimension"] == d and e["pos"] < pos
                       and e["episode"] not in own]
            old_anchors = [a for a in self.supports if a["concept"] == c and a["dimension"] == d and day - a["day"] >= gap]
            if earlier:
                last_exposure_day = max(e["day"] for e in earlier)
                if old_anchors and day - last_exposure_day >= gap:
                    a = max(old_anchors, key=lambda x: x["day"])
                    out.append(self._evidence(
                        concept_id=c, dimension="retention", direction=it["direction"], strength="weak", context=ctx,
                        experience_id=it["experience_id"], experience_version=it["experience_version"], source=it["source"],
                        assistance="none", day=day, session_id=it.get("session_id"), observation_refs=a["refs"] + target_refs,
                        rule_id="R-RET-01", support_unit="derived",
                        competing_explanations=["practice outside the app in between is unknown", *it["competing_explanations"]],
                        flags=["derived", f"retention_of:{d}"],
                        basis={"anchor_evidence": a["evidence_id"], "anchor_day": a["day"], "anchor_observation_refs": a["refs"],
                               "target_evidence": it["evidence_id"], "target_observation_refs": target_refs,
                               "days_since_last_exposure": day - last_exposure_day, "days_since_anchor": day - a["day"]}))
                elif old_anchors or day - last_exposure_day >= gap:
                    notes.append({"observation_refs": target_refs, "rule_id": "R-RET-01",
                                  "note": f"retention not derived for {c}:{d}: last exposure {day - last_exposure_day} day(s) earlier"
                                          + ("" if old_anchors else "; no independent anchor that old")})
        return out, notes

    def _register_supports(self, items: list[dict]) -> None:
        for it in items:
            if it["assistance"] == "none" and it["direction"] == "supports" and it["dimension"] in ASSESSED \
                    and it["support_unit"] in ("first_exposure", "observation"):
                self.supports.append({"concept": it["concept_id"], "dimension": it["dimension"], "context": it["context"],
                                      "day": it["day"], "evidence_id": it["evidence_id"], "refs": it["observation_refs"]})

    # ------------------------------------------------------------------ public
    def session(self, day: int, verified: bool, records: list[tuple], mentor_obs: list[dict]) -> dict:
        outcomes, items, notes = [], [], []
        exposure_mark = self.pos
        for kind, rec in records:
            if kind == "attempt":
                outcomes.append(self._outcome(rec, verified))
            elif kind == "free_play":
                items += self._free_play(rec, verified)
            elif kind == "revision":
                notes.append({"observation_refs": [rec["ref"]], "note": f"revised answer after {rec['attempt_id']} was scored: not re-scored"})
            elif kind == "exploration":
                notes.append({"observation_refs": [rec["ref"]], "note": "exploratory tap: recorded, not interpreted"})
        items = self._trial_evidence(outcomes) + items
        for mo in mentor_obs:
            m_items, m_notes = self._mentor(mo, day)
            items += m_items
            notes += m_notes
        derived, d_notes = self._derived(items, day)
        self._register_supports(items)
        return {"trial_outcomes": outcomes, "evidence": items + derived, "notes": notes + d_notes, "exposures_from": exposure_mark}
