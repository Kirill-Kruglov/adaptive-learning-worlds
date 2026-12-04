#!/usr/bin/env python3
"""Generate the synthetic replay scenarios in fixtures/scenarios/ (deterministic).

The JSON files are committed and are the fixtures; this script documents how they were made and
lets tests check that they are unchanged. Every learner, session and observation is invented.

  python3 fixtures/build_scenarios.py          # rewrite fixtures/scenarios/*.json
  python3 fixtures/build_scenarios.py --check  # exit 1 if a committed fixture differs
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from adaptive_lab import canonical, catalog  # noqa: E402

CAT = catalog.load()
OUT = ROOT / "fixtures" / "scenarios"


class Session:
    """Builds raw events for one session with a monotonic sequence."""

    def __init__(self, sid: str, day: int, mode: str = "solo", verified: bool = False):
        """verified=True marks the session as run under a verified independence protocol
        (synthetic stand-in for e.g. an assessor-observed check). Default: unverified."""
        self.sid, self.day, self.mode, self.verified = sid, day, mode, verified
        self.events, self.mentor, self.seq = [], [], 0

    def ev(self, exp_id, action, payload=None, assistance="none", object_id=None):
        exp = CAT.experience(exp_id)
        e = {"schema": "alw.observation.v0.1", "event_id": f"{self.sid}-e{self.seq:03d}", "session_id": self.sid,
             "sequence": self.seq, "experience_id": exp_id, "experience_version": exp["version"], "action": action,
             "payload": payload or {}, "assistance": assistance}
        if object_id:
            e["object_id"] = object_id
        self.events.append(e)
        self.seq += 1
        return e

    def play(self, exp_id, answers: dict, assistance=None, hints=(), reveal_first=(), end="completed", unanswered=(),
             presentation_assistance=None):
        """answers: trial_id -> item (extend/predict) or position index (find_break)."""
        assistance = assistance or {}
        presentation_assistance = presentation_assistance or {}
        exp = CAT.experience(exp_id)
        self.ev(exp_id, "experience_started")
        for t in exp["trials"]:
            tid = t["trial_id"]
            if tid not in answers and tid not in unanswered:
                continue
            self.ev(exp_id, "trial_presented", {"trial_id": tid}, assistance=presentation_assistance.get(tid, "none"), object_id=f"row-{tid}")
            if tid in unanswered:
                break
            if tid in hints:
                self.ev(exp_id, "hint_shown", {"trial_id": tid, "level": 1})
            a = assistance.get(tid, "none")
            if tid in reveal_first:
                self.ev(exp_id, "outcome_revealed", {"trial_id": tid})
            if t["task"] == "extend":
                self.ev(exp_id, "item_placed", {"trial_id": tid, "item": answers[tid]}, assistance=a)
            elif t["task"] == "predict":
                self.ev(exp_id, "prediction_submitted", {"trial_id": tid, "item": answers[tid]}, assistance=a)
                if tid not in reveal_first:
                    self.ev(exp_id, "outcome_revealed", {"trial_id": tid})
            elif t["task"] == "find_break":
                self.ev(exp_id, "item_selected", {"trial_id": tid, "index": answers[tid]}, assistance=a)
        self.ev(exp_id, "experience_ended", {"reason": end})
        return self

    def correct(self, exp_id, **kw):
        exp = CAT.experience(exp_id)
        ans = {t["trial_id"]: (int(catalog.rule_answer(t)) if t["task"] == "find_break" else catalog.rule_answer(t))
               for t in exp["trials"] if t["task"] != "free_build"}
        ans.update(kw.pop("override", {}))
        return self.play(exp_id, ans, **kw)

    def free(self, exp_id, items, assistance="none"):
        self.ev(exp_id, "experience_started")
        self.ev(exp_id, "free_sequence_built", {"items": items}, assistance=assistance)
        self.ev(exp_id, "experience_ended", {"reason": "completed"})
        return self

    def observe(self, activity_id, behavior, role="parent", assistance="none", reliability="single_observer", note=None, interpretation=None,
                observer_count=None, artifact_ref=None):
        act = CAT.experience(activity_id)
        mo = {"schema": "alw.mentor_observation.v0.2", "observation_id": f"{self.sid}-m{len(self.mentor):02d}", "session_id": self.sid,
              "activity_id": activity_id, "activity_version": act["version"], "observer_role": role, "observed_behavior": behavior,
              "assistance": assistance, "reliability": reliability}
        if note:
            mo["context_note"] = note
        if interpretation:
            mo["mentor_interpretation"] = interpretation
        if observer_count is not None:
            mo["observer_count"] = observer_count
        if artifact_ref is not None:
            mo["artifact_ref"] = artifact_ref
        self.mentor.append(mo)
        return self

    def step(self, label):
        s = {"type": "session", "label": label,
             "session": {"session_id": self.sid, "day": self.day, "mode": self.mode,
                         "assistance_verification": "verified_protocol" if self.verified else "unverified"},
             "events": self.events}
        if self.mentor:
            s["mentor_observations"] = self.mentor
        return s


def plan(label, day, mode="solo", adult=False):
    return {"type": "plan", "label": label, "request": {"day": day, "mode": mode, "mentor_available": adult}}


def directive(did, action, target, reason, role="parent", label=""):
    d = {"directive_id": did, "action": action, "mentor_role": role, "reason": reason}
    if target:
        d["target"] = target
    return {"type": "mentor_directive", "label": label or f"mentor {action}", "directive": d}


def scenario(sid, desc, learner, age, interests, steps):
    return {"schema": "alw.scenario.v0.2", "scenario_id": sid, "description": desc, "synthetic": True,
            "learner": {"learner_ref": learner, "age_years": age, "declared_interests": interests}, "steps": steps}


def build() -> dict[str, dict]:
    S = {}
    S["success"] = scenario(
        "success", "Verified independent success in one context, recognition, predictions in a new context (transfer), an adult-observed "
        "explanation, a delayed check on structurally repeated items (retention without novelty), and a held-out check the planner never sees. "
        "Narrow claims only: AB alternation; rivals that the catalog cannot separate stay listed.",
        "syn-learner-01", 4, ["nature"], [
            plan("first decision: nothing known yet", 0),
            Session("syn-s01", 0, verified=True).correct("nature.frog_lily_extend").step("nature: three extend trials, rule-consistent"),
            plan("after first success", 1),
            Session("syn-s02", 1, verified=True).correct("construction.bead_string_fix").step("construction: recognition (run-center rival stays open)"),
            plan("after recognition", 2),
            Session("syn-s03", 2, verified=True).correct("music.clap_stomp_predict").step("music: predictions in a new context"),
            plan("adult available at home", 3, mode="co_play", adult=True),
            Session("syn-s04", 3, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_correctly")
            .observe("offline.kitchen_table_pattern", "described_rule", note="said: it goes cup, spoon, cup, spoon, so cup",
                     interpretation="I think she really understands patterns now").step("offline: adult observations (single observer)"),
            plan("nine days later", 12),
            Session("syn-s05", 12, verified=True).correct("nature.leaf_path_predict")
            .step("predictions after 10 days without exposure: same structures as the music items (retention, not new evidence)"),
            Session("syn-h01", 13, verified=True).correct("holdout.laundry_line_extend").step("held-out check (evaluation only)"),
            plan("final decision", 13),
        ])
    S["difficulty"] = scenario(
        "difficulty", "Errors in one context, then assisted success in another, then an adult's observation at home. Shows "
        "difficulty kept context-specific, an alternative presentation instead of repetition, and assisted success kept apart.",
        "syn-learner-02", 3, ["construction"], [
            Session("syn-s11", 0, verified=True).play("construction.block_tower_extend", {"t1": "blue_block", "t2": "blue_block", "t3": "green_block"})
            .step("construction: no rule-consistent answers"),
            plan("after difficulty in construction", 0),
            Session("syn-s12", 1, "co_play").correct("music.clap_stomp_predict", assistance={"t1": "assisted", "t3": "unknown"}, hints=("t2",))
            .step("music with an adult: rule-consistent, but assisted, hinted or unknown"),
            plan("adult available", 2, mode="co_play", adult=True),
            Session("syn-s13", 2, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_incorrectly",
                                                             note="copied my last item", interpretation="she doesn't get patterns")
            .step("offline: adult saw an incorrect extension"),
            plan("next day, solo", 3),
        ])
    s21 = Session("syn-s21", 0, verified=True)
    s21.ev("nature.frog_lily_extend", "experience_started")
    s21.ev("nature.frog_lily_extend", "object_tapped", object_id="frog-1")
    s21.ev("nature.frog_lily_extend", "object_tapped", object_id="frog-1")
    s21.ev("nature.frog_lily_extend", "trial_presented", {"trial_id": "t1"}, object_id="row-t1")
    s21.ev("nature.frog_lily_extend", "item_placed", {"trial_id": "t1", "item": "frog"})
    s21.ev("nature.frog_lily_extend", "trial_presented", {"trial_id": "t2"}, object_id="row-t2")
    s21.ev("nature.frog_lily_extend", "experience_ended", {"reason": "exited"})
    S["uncertainty"] = scenario(
        "uncertainty", "Too few answers, exploratory taps and a position preference: the same correct first answer has several "
        "explanations, and the planner looks for experiences that separate them.",
        "syn-learner-03", 4, [], [
            s21.step("one answered trial, then exit; taps on the frog"),
            plan("after one answer", 0),
            Session("syn-s22", 1, verified=True).play("construction.bead_string_fix", {"t1": 0, "t2": 0}).step("always taps the first bead"),
            plan("position preference suspected", 1),
            Session("syn-s23", 2, verified=True).play("music.clap_stomp_predict", {"t1": "stomp", "t2": "clap", "t3": "snap"})
            .step("predictions: again always the first option"),
            plan("position preference now explains more than the rule", 2),
            Session("syn-s24", 3, verified=True).correct("construction.bead_string_fix").step("the same bead items again: practice, not new evidence"),
            plan("after reordered-options success", 3),
        ])
    S["contradiction"] = scenario(
        "contradiction", "Independent success in the app (music) and an adult's report of an incorrect extension at home. "
        "Both are kept; the state becomes context-dependent instead of averaging them away.",
        "syn-learner-04", 5, ["music"], [
            Session("syn-s31", 0, verified=True).correct("music.drum_high_low_continue").step("music: all rule-consistent"),
            Session("syn-s32", 1, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_incorrectly",
                                                             interpretation="can do it on the tablet but not with real things")
            .step("offline: adult saw an incorrect extension"),
            plan("adult available", 1, mode="co_play", adult=True),
            plan("solo", 2),
        ])
    S["mentor_override"] = scenario(
        "mentor_override", "A mentor excludes a context, picks the next activity, tries to pick a held-out activity (refused) "
        "and revokes the exclusion. Every override is visible next to the planner's own choice.",
        "syn-learner-05", 4, ["music"], [
            plan("before any directive", 0),
            directive("d1", "exclude_context", "music", "loud sounds upset the child this week"),
            plan("music excluded by mentor", 0),
            directive("d2", "select_next", "nature.frog_lily_extend", "we read a frog story today", label="mentor picks next activity"),
            plan("mentor-selected activity", 0, mode="co_play", adult=True),
            directive("d3", "select_next", "holdout.laundry_line_extend", "the child likes laundry", label="mentor tries a held-out activity"),
            plan("held-out selection must be refused", 1),
            directive("d4", "revoke", "d1", "sounds are fine again", label="mentor revokes the exclusion"),
            plan("after revocation", 2),
        ])
    S["pathway_a"] = scenario(
        "pathway_a", "Alternative pathway A: nature then music.", "syn-learner-06", 4, ["nature"], [
            Session("syn-s41", 0, verified=True).correct("nature.frog_lily_extend").step("nature"),
            Session("syn-s42", 1, verified=True).correct("music.drum_high_low_continue").step("music"),
            plan("after pathway A", 2),
        ])
    S["pathway_b"] = scenario(
        "pathway_b", "Alternative pathway B: construction then an offline activity observed by an adult.", "syn-learner-07", 4, ["construction"], [
            Session("syn-s51", 0, verified=True).correct("construction.block_tower_extend").step("construction"),
            Session("syn-s52", 1, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_correctly",
                                                             reliability="multiple_observers", observer_count=2).step("home, two adults observed"),
            plan("after pathway B", 2),
        ])
    bad = Session("syn-s61", 0, verified=True)
    bad.correct("nature.frog_lily_extend")
    ev = bad.events
    dup_identical = json.loads(json.dumps(ev[2]))
    dup_conflict = {**json.loads(json.dumps(ev[4])), "payload": {"trial_id": "t2", "item": "frog"}}
    invalid = [
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x01", "session_id": "syn-s61", "sequence": 100,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "item_placed",
         "payload": {"trial_id": "t1", "item": "frog", "child_name": "X"}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x02", "session_id": "syn-s61", "sequence": 101,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "jump", "payload": {}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x03", "session_id": "syn-s61", "sequence": 102,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "item_placed", "payload": {"trial_id": "t1"}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x04", "session_id": "syn-s61", "sequence": 103,
         "experience_id": "space.rocket_count", "experience_version": "0.1.0", "action": "experience_started", "payload": {}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x05", "session_id": "syn-s61", "sequence": 104,
         "experience_id": "nature.frog_lily_extend", "experience_version": "9.0.0", "action": "experience_started", "payload": {}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x06", "session_id": "syn-s99", "sequence": 105,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "experience_started", "payload": {}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x07", "session_id": "syn-s61", "sequence": 106,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "trial_presented", "payload": {"trial_id": "t9"}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x08", "session_id": "syn-s61", "sequence": 107,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "item_placed", "payload": {"trial_id": "t1", "item": "alice"}, "assistance": "none"},
        {"schema": "alw.observation.v0.1", "event_id": "syn-s61-x09", "session_id": "syn-s61", "sequence": 5,
         "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "object_tapped", "payload": {}, "assistance": "none"},
        "not an object",
    ]
    # arrival order: shuffled valid events (reordered by sequence), plus a gap: sequence 3 (t2 presented) never arrives
    valid = [e for e in ev if e["sequence"] != 3]
    arrival = valid[5:] + valid[:5]
    s61_events = arrival + [dup_identical, dup_conflict] + invalid
    pred = Session("syn-s62", 1, verified=True)
    pred.ev("nature.leaf_path_predict", "experience_started")
    pred.ev("nature.leaf_path_predict", "trial_presented", {"trial_id": "t1"})
    pred.ev("nature.leaf_path_predict", "outcome_revealed", {"trial_id": "t1"})
    pred.ev("nature.leaf_path_predict", "prediction_submitted", {"trial_id": "t1", "item": "yellow_leaf"})
    pred.ev("nature.leaf_path_predict", "prediction_submitted", {"trial_id": "t2", "item": "yellow_leaf"})
    pred.ev("nature.leaf_path_predict", "experience_ended", {"reason": "exited"})
    S["invalid_events"] = scenario(
        "invalid_events", "Malformed, duplicate, out-of-order, gapped and personal-data events; a prediction made after the reveal "
        "and a response with no presented trial. Valid events still produce evidence.", "syn-learner-08", 4, [], [
            {"type": "session", "label": "messy delivery", "session": {"session_id": "syn-s61", "day": 0, "mode": "solo"}, "events": s61_events,
             "mentor_observations": [
                 {"schema": "alw.mentor_observation.v0.2", "observation_id": "syn-s61-m00", "session_id": "syn-s61",
                  "activity_id": "offline.kitchen_table_pattern", "activity_version": "0.1.0", "observer_role": "parent",
                  "observed_behavior": "did_not_attempt", "assistance": "none", "reliability": "single_observer"},
                 {"schema": "alw.mentor_observation.v0.2", "observation_id": "syn-s61-m01", "session_id": "syn-s61",
                  "activity_id": "offline.kitchen_table_pattern", "activity_version": "0.1.0", "observer_role": "parent",
                  "observed_behavior": "described_rule", "assistance": "none", "reliability": "single_observer", "home_address": "x"}]},
            pred.step("prediction after reveal; response without presentation"),
            plan("planner still works with partial evidence", 1),
        ])
    return S


def main() -> int:
    check = "--check" in sys.argv
    stale = []
    for name, sc in build().items():
        path = OUT / f"{name}.json"
        text = canonical.dumps(sc)
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if check:
        print("fixtures up to date" if not stale else f"stale: {stale}")
        return 1 if stale else 0
    print(f"wrote {len(build())} scenarios to {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
