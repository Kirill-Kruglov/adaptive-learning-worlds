"""Regression tests for the independent adversarial review of PR #8 (Issue #10).

Each class reproduces one reviewer finding with the reviewer's counterexample (or the closest
form the corrected lifecycle allows) and asserts the corrected behaviour.
"""
import json
import random
import unittest

from helpers import SCENARIOS
from helpers import (AB, ABB, CAT, ScenarioError, Session, all_evidence, canonical, decisions, directive, families,
                     final_dims, outcomes, plan, rejected, run, scenario_of, training_signature, training_view)

from adaptive_lab.catalog import Catalog
from adaptive_lab.interpret import classify
from adaptive_lab.planner import plan as plan_fn
from adaptive_lab.replay import replay
from adaptive_lab.state import build

N, C, H = "nature.frog_lily_extend", "construction.bead_string_fix", "holdout.laundry_line_extend"
STONE, LEAF, KITCHEN = "nature.stepping_stone_break", "nature.leaf_path_predict", "offline.kitchen_table_pattern"


def holdout_answers():
    return {"t1": "sock", "t2": "sock"}


# ----------------------------------------------------------------------------------------- F1
class F1HoldoutIsolation(unittest.TestCase):
    def test_reviewer_snippet_holdout_tap_reusing_training_event_id(self):
        training = Session("syn-training", 0)
        target = training.ev(C, "trial_presented", {"trial_id": "t1"})
        holdout = Session("syn-holdout", 0)
        holdout.ev(H, "object_tapped")["event_id"] = target["event_id"]
        request = plan("next", 0)
        a = run([training.step("training"), request])
        b = run([holdout.step("held out"), training.step("training"), request])
        self.assertEqual(training_signature(a), training_signature(b))

    def test_collision_cannot_change_recognition(self):
        train = Session("syn-tr", 0, verified=True).correct(STONE)
        response_id = next(e["event_id"] for e in train.events if e["action"] == "item_selected")
        hold = Session("syn-ho", 0, verified=True).correct(H)
        hold.events[0]["event_id"] = response_id
        a = run([train.step("training")])
        b = run([hold.step("held out"), train.step("training")])
        self.assertEqual(final_dims(a)["recognition"], final_dims(b)["recognition"])
        self.assertEqual(training_signature(a), training_signature(b))

    def test_holdout_sequence_in_reused_session_does_not_block_training(self):
        hold = Session("syn-shared", 0, verified=True)
        hold.seq = 50
        hold.correct(H)
        train = Session("syn-shared", 0, verified=True).correct(N)
        a = run([train.step("training")])
        b = run([hold.step("held out first"), train.step("training")])
        self.assertEqual(len(b["steps"][1]["observed"]["accepted_events"]), len(train.events))
        self.assertEqual(training_signature(a), training_signature(b))

    def test_mentor_observation_id_collision_across_roles(self):
        train = Session("syn-m1", 0, "guided_offline").observe(KITCHEN, "extended_pattern_correctly")
        hold = Session("syn-m1", 0, "guided_offline").observe(H, "extended_pattern_correctly")
        a = run([train.step("training")])
        b = run([hold.step("held out"), train.step("training")])
        self.assertEqual(training_signature(a), training_signature(b))
        self.assertIn("activity_has_no_mentor_evidence_opportunity", [r["reason"] for r in rejected(b)])

    def test_mixed_batch_is_split_without_losing_training_events(self):
        s = Session("syn-mix", 0, verified=True).correct(N).correct(H).correct(STONE)
        mixed = run([s.step("mixed")])
        filtered = run([s.step("mixed")], exclude_holdout_records=True)
        self.assertEqual(training_signature(mixed), training_signature(filtered))
        self.assertTrue(mixed["evaluation"]["ledger"])
        self.assertEqual(final_dims(filtered)["recognition"]["status"], final_dims(mixed)["recognition"]["status"])
        self.assertGreater(len(filtered["steps"][0]["observed"]["accepted_events"]), 0)

    def test_invariance_over_all_fixture_scenarios(self):
        """Clean, mixed, colliding and malformed held-out input never changes the training side."""
        rng = random.Random(8)
        for path in sorted(SCENARIOS.glob("*.json")):
            base = canonical.load(path)
            want = training_signature(replay(base, CAT))
            sessions = [i for i, s in enumerate(base["steps"]) if s["type"] == "session" and s["events"]]
            if not sessions:
                continue
            i = sessions[0]
            sid = base["steps"][i]["session"]["session_id"]
            day = base["steps"][i]["session"]["day"]
            variants = {}
            clean = json.loads(json.dumps(base))
            clean["steps"].insert(i, Session("syn-hold-clean", day, verified=True).play(H, holdout_answers()).step("clean"))
            variants["clean"] = clean
            mixed = json.loads(json.dumps(base))
            h = Session(sid, day, verified=True)
            h.seq = 900
            h.play(H, holdout_answers())
            mixed["steps"][i]["events"] = mixed["steps"][i]["events"] + h.events
            variants["mixed"] = mixed
            coll = json.loads(json.dumps(base))
            h2 = Session(sid, day, verified=True)
            h2.seq = 700
            h2.play(H, holdout_answers())
            train_ids = [e["event_id"] for e in base["steps"][i]["events"] if isinstance(e, dict) and isinstance(e.get("event_id"), str)]
            for e, tid in zip(h2.events, rng.sample(train_ids, min(len(train_ids), len(h2.events)))):
                e["event_id"] = tid
            coll["steps"].insert(i, {"type": "session", "label": "colliding", "session": {"session_id": sid, "day": day, "mode": "solo"},
                                     "events": h2.events})
            variants["colliding"] = coll
            bad = json.loads(json.dumps(base))
            bad["steps"][i]["events"] = bad["steps"][i]["events"] + [{"experience_id": [H]}, {"experience_id": H, "event_id": 5}]
            variants["malformed"] = bad
            for name, sc in variants.items():
                self.assertEqual(training_signature(replay(sc, CAT)), want, (path.name, name))


# ----------------------------------------------------------------------------------------- F2
class F2AttemptLifecycle(unittest.TestCase):
    def test_responses_after_the_episode_ended_are_rejected(self):
        s = Session("syn-l1", 0, verified=True)
        s.ev(STONE, "experience_started")
        s.ev(STONE, "trial_presented", {"trial_id": "t1"})
        s.ev(STONE, "experience_ended", {"reason": "timeout"})
        s.ev(STONE, "item_selected", {"trial_id": "t1", "index": 3})
        s.ev(STONE, "trial_presented", {"trial_id": "t2"})
        s.ev(STONE, "outcome_revealed", {"trial_id": "t2"})
        s.ev(STONE, "item_selected", {"trial_id": "t2", "index": 4})
        t = run([s.step("after end")])
        self.assertEqual(final_dims(t)["recognition"]["status"], "unknown")
        self.assertEqual([r["reason"] for r in rejected(t)], ["outside_open_episode"] * 4)
        self.assertEqual([o["status"] for o in outcomes(t)], ["no_response"])

    def test_restart_creates_a_new_attempt_not_a_revision(self):
        s = Session("syn-l2", 0, verified=True)
        s.play(N, {"t1": "lily"}, end="exited")
        s.play(N, {"t1": "frog"})
        outs = outcomes(run([s.step("retry")]))
        self.assertEqual([(o["consistent"], o["support_unit"]) for o in outs], [(False, "first_exposure"), (True, "repeat_exposure")])
        self.assertFalse(any("revised_response" in o["flags"] for o in outs))

    def test_presentation_and_response_in_different_batches(self):
        s = Session("syn-l3", 0, verified=True)
        s.ev(N, "experience_started")
        s.ev(N, "trial_presented", {"trial_id": "t1"})
        first = s.step("presentation")
        s2 = Session("syn-l3", 0, verified=True)
        s2.seq = 2
        s2.ev(N, "item_placed", {"trial_id": "t1", "item": "frog"})
        s2.ev(N, "experience_ended", {"reason": "completed"})
        outs = outcomes(run([first, s2.step("response")]))
        self.assertEqual([o["status"] for o in outs], ["scored"])
        self.assertEqual(outs[0]["assistance"], "none")

    def _leaf(self, fill_with_reveal: bool):
        s = Session("syn-l4", 0, verified=True)
        s.ev(LEAF, "experience_started")
        for t in CAT.experience(LEAF)["trials"]:
            s.ev(LEAF, "trial_presented", {"trial_id": t["trial_id"]})
            if fill_with_reveal:
                s.ev(LEAF, "outcome_revealed", {"trial_id": t["trial_id"]})
            else:
                s.seq += 1                      # an event is missing here
            s.ev(LEAF, "prediction_submitted", {"trial_id": t["trial_id"], "item": "yellow_leaf"})
        s.ev(LEAF, "experience_ended", {"reason": "completed"})
        return run([s.step("leaf")])

    def test_gap_inside_attempt_is_not_verified_independence(self):
        t = self._leaf(fill_with_reveal=False)
        self.assertEqual(final_dims(t)["prediction"]["status"], "unverified_performance")
        self.assertTrue(all("gap_within_attempt" in o["flags"] for o in outcomes(t)))

    def test_reveal_before_prediction_is_not_scored(self):
        t = self._leaf(fill_with_reveal=True)
        self.assertEqual(final_dims(t)["prediction"]["status"], "unknown")
        self.assertEqual({o["reason"] for o in outcomes(t)}, {"prediction_after_reveal"})

    def test_reveal_before_extend_or_find_break_answer_is_not_scored(self):
        s = Session("syn-l5", 0, verified=True).correct(STONE, reveal_first=("t1", "t2"))
        t = run([s.step("visible answers")])
        self.assertEqual({o["reason"] for o in outcomes(t)}, {"answer_visible_before_response"})
        self.assertEqual(final_dims(t)["recognition"]["status"], "unknown")


# ----------------------------------------------------------------------------------------- F3
def sequential_false_positive(n: int, alpha_for_look) -> float:
    """Exact P(a fair 2-option guesser is EVER classified 'supports/moderate' when the pool is re-checked
    after every trial) for trial counts 1..n."""
    dist = {0: 1.0}          # k -> probability, among paths that have not crossed yet
    crossed = 0.0
    for look in range(1, n + 1):
        nxt = {}
        for k, p in dist.items():
            for kk, pp in ((k, p / 2), (k + 1, p / 2)):
                nxt[kk] = nxt.get(kk, 0.0) + pp
        dist = {}
        for k, p in nxt.items():
            d, s, *_ = classify(k, [2] * look, moderate_alpha=alpha_for_look(look))
            if d == "supports" and s == "moderate":
                crossed += p
            else:
                dist[k] = p
    return crossed


class F3DependenceAndSequentialChecks(unittest.TestCase):
    def test_one_cached_guess_repeated_five_times_is_not_observed(self):
        steps = [Session(f"syn-repeat-{i}", i, verified=True).play(N, {"t1": "frog"}).step("same item") for i in range(5)]
        t = run(steps)
        self.assertEqual(final_dims(t)["execution"]["status"], "inconclusive")
        units = [o["support_unit"] for o in outcomes(t)]
        self.assertEqual(units, ["first_exposure"] + ["repeat_exposure"] * 4)

    def test_cosmetic_variation_is_not_a_new_independent_success(self):
        """frog/lily t1 and red/blue block t1 have the same structure: the second is a structural repeat."""
        s = Session("syn-cos", 0, verified=True).play(N, {"t1": "frog"}).play("construction.block_tower_extend", {"t1": "red_block"})
        outs = outcomes(run([s.step("two surfaces, one structure")]))
        self.assertEqual([o["support_unit"] for o in outs], ["first_exposure", "structural_repeat"])
        self.assertNotEqual(final_dims(run([s.step("x")]))["execution"]["status"], "observed")

    def test_reviewer_sequential_figures_and_the_corrected_bound(self):
        old = sequential_false_positive(20, lambda look: 0.05)
        self.assertAlmostEqual(old, 0.0987, places=3)       # reviewer: 9.87 % by trial 20 with re-checks
        from adaptive_lab.strategies import chance_tails
        fixed = sum(1 for k in range(21) if classify(k, [2] * 20)[:2] == ("supports", "moderate"))
        self.assertGreater(fixed, 0)
        self.assertAlmostEqual(chance_tails(15, [2] * 20)[0], 0.0207, places=4)   # reviewer: 2.07 % at the fixed endpoint
        from adaptive_lab.strategies import spending_alpha
        new = sequential_false_positive(20, spending_alpha)
        self.assertLessEqual(new, 0.05)
        self.assertLessEqual(sequential_false_positive(60, spending_alpha), 0.05)


# ----------------------------------------------------------------------------------------- F4
class F4ShortcutsAndNarrowClaims(unittest.TestCase):
    def test_run_center_solves_recognition_and_stays_an_open_rival(self):
        steps = [Session("syn-rc1", 0, verified=True).play(STONE, {"t1": 3, "t2": 4}).step("nature"),
                 Session("syn-rc2", 1, verified=True).play(C, {"t1": 4, "t2": 2}).step("construction")]
        t = run(steps)
        fam = families(t)[f"{AB}:find_break"]
        self.assertIn("run_center", fam["unresolved_rivals"])
        self.assertIn("only this narrow task behaviour is supported", fam["claim"])
        self.assertTrue(t["final_state"]["concepts"][AB]["general_repeating_unit"].startswith("not supported"))
        self.assertEqual(fam["rivals"]["repeat_last"]["state"], "not_applicable")

    def test_abb_success_cannot_retire_an_ab_rival(self):
        steps = [Session("syn-mx1", 0, verified=True).correct(N).step("AB by alternation (= rule)"),
                 Session("syn-mx2", 1, verified=True).correct("construction.abb_tower_extend").step("ABB by short window (= rule)"),
                 Session("syn-mx3", 2, verified=True).correct("music.abb_rhythm_predict").step("ABB predict"),
                 plan("next", 3)]
        t = run(steps, age=5)
        ab = families(t)[f"{AB}:extend"]
        self.assertEqual(ab["rivals"]["alternate_last"], {"state": "unresolved", "fit": "3/3", "ruled_out_by": []})
        self.assertIn("short_window", families(t, ABB)[f"{ABB}:extend"]["unresolved_rivals"])
        gaps = {g["family"]: g["rivals_no_catalog_task_can_separate"] for g in decisions(t)[-1]["diagnostic_gaps"]}
        self.assertIn("alternate_last", gaps[f"{AB}:extend"])
        self.assertIn("short_window", gaps[f"{ABB}:extend"])
        for d in decisions(t):
            for c in d["candidates"]:
                for comp in c["components"]:
                    if comp["rule"] == "diagnostic":
                        self.assertNotIn("alternate_last", comp["reason"])


# ----------------------------------------------------------------------------------------- F5
class F5AssistanceProvenance(unittest.TestCase):
    def _cued(self, mode, verified=True):
        s = Session("syn-as", 0, mode, verified=verified)
        s.correct(STONE, presentation_assistance={"t1": "assisted", "t2": "assisted"})
        return run([s.step("cued presentation, response says none")])

    def test_cueing_on_the_presentation_carries_to_the_response(self):
        for mode in ("solo", "co_play"):
            t = self._cued(mode)
            self.assertEqual({o["assistance"] for o in outcomes(t)}, {"assisted"}, mode)
            self.assertEqual(final_dims(t)["recognition"]["status"], "observed_with_assistance", mode)

    def test_solo_mode_without_a_verified_protocol_is_not_independence(self):
        t = run([Session("syn-as2", 0, "solo").correct(STONE).step("solo, unverified")])
        self.assertEqual({o["assistance"] for o in outcomes(t)}, {"unknown"})
        self.assertEqual(final_dims(t)["recognition"]["status"], "unverified_performance")

    def test_unknown_response_assistance_is_not_independence(self):
        t = run([Session("syn-as3", 0, verified=True).correct(STONE, assistance={"t1": "unknown", "t2": "unknown"}).step("unknown")])
        self.assertEqual(final_dims(t)["recognition"]["status"], "unverified_performance")

    def test_verified_protocol_with_clean_attempts_is_independent(self):
        t = run([Session("syn-as4", 0, verified=True).correct(STONE).step("verified")])
        self.assertEqual({o["assistance"] for o in outcomes(t)}, {"none"})


# ----------------------------------------------------------------------------------------- F6
class F6TransferAndRetentionProvenance(unittest.TestCase):
    def test_coached_exposure_yields_neither_transfer_nor_retention(self):
        d0 = Session("syn-c0", 0, verified=True).play(N, {"t1": "frog", "t2": "lily"})
        d6 = Session("syn-c6", 6, verified=True)
        d6.ev(C, "experience_started")
        for tid in ("t1", "t2"):
            d6.ev(C, "trial_presented", {"trial_id": tid})
            d6.ev(C, "outcome_revealed", {"trial_id": tid})
        d6.ev(C, "experience_ended", {"reason": "completed"})
        d7 = Session("syn-c7", 7, verified=True).play(C, {"t1": 4, "t2": 2})
        t = run([d0.step("anchor"), d6.step("coached exposure"), d7.step("assessment")])
        dims = final_dims(t)
        self.assertEqual(dims["transfer"]["status"], "unknown")
        self.assertEqual(dims["retention"]["status"], "unknown")
        self.assertEqual({o["support_unit"] for o in outcomes(t) if o["day"] == 7}, {"repeat_exposure"})

    def test_transfer_respects_dates_not_file_order(self):
        later_anchor = Session("syn-f9", 9, verified=True).correct(N).step("nature on day 9, listed first")
        earlier_target = Session("syn-f1", 1, verified=True).correct("music.drum_high_low_continue").step("music on day 1, listed second")
        t = run([later_anchor, earlier_target])
        self.assertEqual(final_dims(t)["transfer"]["status"], "unknown")
        self.assertIn("session_day_before_previous_session", [w["warning"] for w in t["steps"][1]["observed"]["warnings"]])

    def test_derived_items_cite_anchor_and_target(self):
        t = run([Session("syn-p0", 0, verified=True).correct(N).step("anchor"),
                 Session("syn-p1", 1, verified=True).correct("music.drum_high_low_continue").step("target")])
        tr = [e for e in all_evidence(t) if e["dimension"] == "transfer"]
        self.assertTrue(tr)
        for e in tr:
            b = e["basis"]
            self.assertTrue(b["anchor_observation_refs"] and b["target_observation_refs"])
            self.assertLess(b["anchor_day"], b["target_day"])
            self.assertTrue(set(b["anchor_observation_refs"]) | set(b["target_observation_refs"]) <= set(e["observation_refs"]))

    def test_retention_needs_delay_since_exposure_but_not_a_new_context(self):
        base = Session("syn-r0", 0, verified=True).correct("music.clap_stomp_predict").step("music predictions")
        soon = Session("syn-r3", 3, verified=True).correct(LEAF).step("nature after 3 days")
        late = Session("syn-r10", 10, verified=True).correct(LEAF).step("nature after 10 days")
        self.assertEqual(final_dims(run([base, soon]))["retention"]["status"], "unknown")
        t = run([base, late])
        self.assertNotEqual(final_dims(t)["retention"]["status"], "unknown")
        ret = [e for e in all_evidence(t) if e["dimension"] == "retention"][0]
        self.assertEqual(ret["basis"]["days_since_last_exposure"], 10)
        same_ctx = run([Session("syn-r0b", 0, verified=True).correct(LEAF).step("nature"),
                        Session("syn-r9b", 9, verified=True).correct("music.clap_stomp_predict").step("music, same structures")])
        self.assertNotEqual(final_dims(same_ctx)["retention"]["status"], "unknown")


# ----------------------------------------------------------------------------------------- F7
class F7HardExclusions(unittest.TestCase):
    def test_select_next_cannot_defeat_an_active_exclusion(self):
        t = run([directive("x1", "exclude_experience", N, "too loud for today"),
                 directive("x2", "select_next", N, "educator wants it", role="educator"),
                 plan("solo", 0)])
        d = decisions(t)[0]
        self.assertFalse(d["mentor_override"]["applied"])
        self.assertIn("revoke the exclusion first", d["mentor_override"]["reason"])
        self.assertNotEqual(d["selected"].get("experience_id"), N)
        self.assertIn(N, [x["experience_id"] for x in d["excluded"]])

    def test_offline_activities_respect_declared_modes(self):
        d = decisions(run([plan("classroom", 0, mode="classroom", adult=True)]))[0]
        self.assertNotEqual(d["selected"].get("experience_id"), KITCHEN)
        reasons = {x["experience_id"]: x["reasons"] for x in d["excluded"]}
        self.assertTrue(any(r.startswith("mode:") for r in reasons[KITCHEN]))

    def test_guided_offline_transition_is_explicit(self):
        t = run([Session("syn-g0", 0, verified=True).correct(N).step("a"), plan("co-play with adult", 1, mode="co_play", adult=True)])
        cands = {c["experience_id"]: c for c in decisions(t)[0]["candidates"]}
        self.assertEqual(cands["offline.pattern_walk"]["proposed_mode"], "guided_offline")


# ----------------------------------------------------------------------------------------- F8
class F8ScopedEvidenceEntryPoints(unittest.TestCase):
    def test_free_play_only_where_declared(self):
        s = Session("syn-fp", 0, verified=True)
        s.ev(N, "experience_started")
        s.ev(N, "free_sequence_built", {"items": ["frog", "lily"] * 3})
        t = run([s.step("free sequence on a scored activity")])
        self.assertIn("free_play_not_offered_by_experience", [r["reason"] for r in rejected(t)])
        self.assertEqual(final_dims(t)["application"]["status"], "unknown")

    def test_mentor_behaviour_must_match_a_declared_opportunity(self):
        s = Session("syn-me", 0, "guided_offline").observe(N, "described_rule", reliability="recorded_artifact")
        t = run([s.step("report on a digital activity")])
        self.assertIn("activity_has_no_mentor_evidence_opportunity", [r["reason"] for r in rejected(t)])
        self.assertEqual(final_dims(t)["explanation"]["status"], "unknown")

    def test_reliability_label_needs_linked_corroboration(self):
        unlinked = run([Session("syn-ml", 0, "guided_offline").observe(KITCHEN, "described_rule", reliability="recorded_artifact").step("x")])
        ev = all_evidence(unlinked)[0]
        self.assertEqual(ev["strength"], "weak")
        self.assertIn("unlinked_corroboration_claim", ev["flags"])
        self.assertEqual(final_dims(unlinked)["explanation"]["status"], "emerging")
        linked = run([Session("syn-mk", 0, "guided_offline").observe(KITCHEN, "described_rule", reliability="recorded_artifact",
                                                                      artifact_ref="syn-artifact-001").step("x")])
        self.assertEqual(all_evidence(linked)[0]["strength"], "moderate")


# ----------------------------------------------------------------------------------------- F9
class F9AttributionAndReferences(unittest.TestCase):
    def test_mentor_only_disagreement_is_not_called_app_versus_adult(self):
        t = run([Session("syn-at0", 0, verified=True).play(N, {"t1": "frog"}).step("app, inconclusive"),
                 Session("syn-at1", 1, "guided_offline").observe(KITCHEN, "extended_pattern_correctly").step("adult +"),
                 Session("syn-at2", 2, "guided_offline").observe(KITCHEN, "extended_pattern_incorrectly").step("adult -"),
                 plan("adult available", 3, mode="co_play", adult=True)])
        ex = final_dims(t)["execution"]
        self.assertEqual([c for c in ex["source_conflicts"] if {c["supports"]["source"], c["contradicts"]["source"]} == {"app", "mentor"}], [])
        for c in decisions(t)[0]["candidates"]:
            self.assertNotIn("resolve", [x["rule"] for x in c["components"]])

    def test_every_component_cites_existing_evidence(self):
        steps = [Session(f"syn-ev{i}", i, verified=True).correct(ex).step(ex) for i, ex in
                 enumerate((N, "music.drum_high_low_continue", STONE, "music.clap_stomp_predict"))]
        t = run(steps + [plan("a week later", 11)])
        ids = {e["evidence_id"] for e in all_evidence(t)}
        d = decisions(t)[0]
        self.assertTrue(set(d["evidence_considered"]) <= ids)
        for c in d["candidates"]:
            for comp in c["components"]:
                self.assertTrue(set(comp["evidence_refs"]) <= ids)
                if comp["rule"] in ("transfer", "retention", "diagnostic"):
                    self.assertTrue(comp["evidence_refs"], comp)
        top = next(c for c in d["candidates"] if c["experience_id"] == d["computed_choice"]["experience_id"])
        if any(comp["evidence_refs"] for comp in top["components"]):
            self.assertTrue(d["evidence_considered"])


# ----------------------------------------------------------------------------------------- F10
class F10StructuredValidation(unittest.TestCase):
    def test_step_bodies_are_required(self):
        for bad in ({"type": "plan"}, {"type": "session"}, {"type": "mentor_directive"}):
            with self.assertRaises(ScenarioError):
                replay(scenario_of([bad]), CAT)

    def test_boolean_marker_is_type_sensitive(self):
        sc = scenario_of([plan("x", 0)])
        sc["synthetic"] = 1
        with self.assertRaises(ScenarioError):
            replay(sc, CAT)

    def test_non_string_ids_are_rejected_not_crashing(self):
        s = Session("syn-v0", 0)
        s.events.append({"experience_id": []})
        s.mentor.append({"activity_id": []})
        t = run([s.step("bad ids")])
        self.assertEqual([r["reason"] for r in rejected(t)], ["schema_invalid", "schema_invalid"])


# ----------------------------------------------------------------------------------------- F11
class F11ChronologyAndDisclosure(unittest.TestCase):
    def test_repeat_penalty_follows_actual_presentation_order(self):
        tower = "construction.block_tower_extend"
        a = Session("syn-o1", 0, verified=True).correct(N).correct(tower)
        b = Session("syn-o2", 0, verified=True).correct(tower).correct(N)
        for sess, last in ((a, tower), (b, N)):
            d = decisions(run([sess.step("two experiences"), plan("next", 1)]))[0]
            penalised = [c["experience_id"] for c in d["candidates"] if any(x["rule"] == "repeat" for x in c["components"])]
            self.assertEqual(penalised, [last])

    def test_ties_and_preferences_are_disclosed(self):
        cold = decisions(run([plan("cold start", 0)]))[0]
        self.assertEqual(cold["decision_basis"]["kind"], "preference_or_tie")
        self.assertIn("tie_break", cold)
        nature = decisions(run([plan("cold start", 0)], interests=["nature"]))[0]
        self.assertEqual(nature["selected"]["experience_id"], N)
        self.assertEqual(nature["decision_basis"]["kind"], "preference_or_tie")

    def test_catalog_order_does_not_change_decisions(self):
        state = build("syn-learner-90", CAT, [], [])
        learner = {"learner_ref": "syn-learner-90", "age_years": 4, "declared_interests": []}
        req = {"day": 0, "mode": "solo", "mentor_available": False}
        flipped = Catalog(CAT.concepts, dict(reversed(list(CAT.experiences.items()))), CAT.config, CAT.digest)
        self.assertEqual(plan_fn(CAT, state, learner, req, [], []), plan_fn(flipped, state, learner, req, [], []))

    def test_screen_budget_placeholder_is_flagged_and_policy_is_used(self):
        d = decisions(run([plan("x", 0)]))[0]
        self.assertIn("PLACEHOLDER", next(c["result"] for c in d["constraint_checks"] if c["check"] == "screen_budget"))
        p = plan("x", 0)
        p["request"]["screen_budget_per_day"] = 0
        d2 = decisions(run([p]))[0]
        self.assertTrue(all(CAT.experience(x["experience_id"])["setting"] == "offline" or
                            any(r.startswith("screen_budget") or r.startswith("holdout") for r in x["reasons"])
                            for x in d2["excluded"] if CAT.experience(x["experience_id"])["setting"] == "digital"))


# ----------------------------------------------------------------------------------------- F12
class F12EvaluationLedgerAndExports(unittest.TestCase):
    def test_standalone_holdout_is_performance_not_transfer(self):
        t = run([Session("syn-h0", 0, verified=True).play(H, {"t1": "sock", "t2": "sock"}).step("holdout only")])
        (entry,) = t["evaluation"]["ledger"]
        self.assertEqual(entry["label"], "held_out_performance")
        self.assertEqual(entry["dimension"], "execution")
        self.assertIn("switches to the other item (alternation only, no repeating-unit idea)", entry["rivals_explaining_all_answers"])
        self.assertEqual(final_dims(t)["execution"]["status"], "unknown")

    def test_training_view_exposes_nothing_evaluation_related(self):
        t = run([Session("syn-h1", 0, verified=True).correct(N).step("training"),
                 Session("syn-h2", 1, verified=True).correct(H).step("holdout"), plan("next", 2)])
        view = canonical.dumps(training_view(t, CAT))
        for forbidden in ("holdout", "laundry", "sock", "shirt", "evaluation_intake", "ledger"):
            self.assertNotIn(forbidden, view)
        self.assertIn("evaluation-reserved", view)


if __name__ == "__main__":
    unittest.main()
