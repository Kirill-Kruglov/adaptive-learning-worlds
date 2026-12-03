import unittest

from helpers import CAT, Session, all_evidence, final_dims, load_scenario, replay, run

from adaptive_lab.interpret import classify
from adaptive_lab.strategies import chance_tails, consistent_with


class NullModelTest(unittest.TestCase):
    def test_chance_tails_exact(self):
        self.assertEqual(chance_tails(3, [2, 2, 3]), (0.0833, 1.0))
        self.assertEqual(chance_tails(0, [2, 2]), (1.0, 0.25))
        self.assertEqual(chance_tails(0, [6, 6]), (1.0, 0.6944))

    def test_classify(self):
        self.assertEqual(classify(3, [2, 2, 3])[:2], ("supports", "weak"))
        self.assertEqual(classify(6, [2, 2, 3, 2, 2, 3])[:2], ("supports", "moderate"))
        self.assertEqual(classify(0, [2, 2, 3])[:2], ("contradicts", "weak"))
        # missing a 1-in-6 find-the-break item twice is what chance predicts: not evidence of difficulty
        self.assertEqual(classify(0, [6, 6])[:2], ("inconclusive", "none"))
        self.assertEqual(classify(1, [2])[:2], ("inconclusive", "none"))


class EvidenceRulesTest(unittest.TestCase):
    def test_unknown_is_not_failure(self):
        trace = run([Session("syn-t10", 0).play("nature.frog_lily_extend", {}, unanswered=("t1",)).step("presented only")])
        outcome = trace["steps"][0]["interpreted"]["trial_outcomes"][0]
        self.assertEqual(outcome["status"], "no_response")
        self.assertEqual(trace["steps"][0]["interpreted"]["evidence"], [])
        self.assertTrue(all(v["status"] == "unknown" and v["confidence"] == "none" for v in final_dims(trace).values()))

    def test_assisted_success_is_kept_apart(self):
        s = Session("syn-t11", 0, "co_play").correct("nature.frog_lily_extend", assistance={"t1": "assisted", "t2": "assisted", "t3": "assisted"})
        dims = final_dims(run([s.step("assisted")]))
        self.assertEqual(dims["execution"]["status"], "observed_with_assistance")
        self.assertEqual(dims["transfer"]["status"], "unknown")

    def test_hint_makes_a_response_assisted(self):
        s = Session("syn-t12", 0).correct("nature.frog_lily_extend", hints=("t1", "t2", "t3"))
        ev = all_evidence(run([s.step("hints")]))
        self.assertEqual({e["assistance"] for e in ev}, {"assisted"})
        self.assertIn("hint_before_response", ev[0]["flags"])

    def test_unknown_assistance_caps_status(self):
        s = Session("syn-t13", 0).correct("nature.frog_lily_extend", assistance={"t1": "unknown", "t2": "unknown", "t3": "unknown"})
        dims = final_dims(run([s.step("unknown help")]))
        self.assertEqual(dims["execution"]["status"], "emerging")
        self.assertIn("support only with unknown assistance", dims["execution"]["notes"])

    def test_prediction_after_reveal_is_not_a_prediction(self):
        s = Session("syn-t14", 0).correct("nature.leaf_path_predict", reveal_first=("t1", "t2", "t3"))
        trace = run([s.step("late predictions")])
        self.assertEqual({o["reason"] for o in trace["steps"][0]["interpreted"]["trial_outcomes"]}, {"prediction_after_reveal"})
        self.assertEqual(final_dims(trace)["prediction"]["status"], "unknown")

    def test_contradictory_sources_are_retained(self):
        trace = replay(load_scenario("contradiction"), CAT)
        ex = final_dims(trace)["execution"]
        self.assertEqual(ex["status"], "context_dependent")
        self.assertEqual(ex["by_context"], {"home": {"contradicts": 1}, "music": {"supports": 1}})
        self.assertEqual(ex["sources"], ["app", "mentor"])

    def test_mixed_within_one_context(self):
        good = Session("syn-t15", 0).correct("construction.block_tower_extend").step("good")
        bad = Session("syn-t16", 1).play("construction.block_tower_extend", {"t1": "blue_block", "t2": "blue_block", "t3": "green_block"}).step("bad")
        good2 = Session("syn-t17", 2).correct("construction.block_tower_extend").step("good again")
        bad2 = Session("syn-t18", 3).play("construction.block_tower_extend", {"t1": "blue_block", "t2": "blue_block", "t3": "green_block"}).step("bad")
        # pooled 6/12 in one context: neither supports nor contradicts -> inconclusive, not an average "score"
        self.assertEqual(final_dims(run([good, bad, good2, bad2]))["execution"]["status"], "inconclusive")
        mentor_good = Session("syn-t19", 4, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_correctly").step("m+")
        mentor_bad = Session("syn-t20", 5, "guided_offline").observe("offline.kitchen_table_pattern", "extended_pattern_incorrectly").step("m-")
        self.assertEqual(final_dims(run([mentor_good, mentor_bad]))["execution"]["status"], "mixed")

    def test_mentor_interpretation_is_never_evidence(self):
        s = Session("syn-t21", 0, "guided_offline").observe("offline.kitchen_table_pattern", "did_not_attempt",
                                                            interpretation="she clearly understands it")
        trace = run([s.step("no attempt")])
        self.assertEqual(all_evidence(trace), [])
        note = trace["steps"][0]["interpreted"]["notes"][0]
        self.assertIn("not failure", note["note"])
        self.assertEqual(note["mentor_interpretation_stored_not_used"], "she clearly understands it")

    def test_free_play_application_is_capped(self):
        s = Session("syn-t22", 0).free("music.free_rhythm", ["clap", "stomp"] * 4)
        ev = all_evidence(run([s.step("free play")]))
        self.assertEqual([(e["dimension"], e["strength"]) for e in ev], [("application", "weak")])
        short = Session("syn-t23", 0).free("music.free_rhythm", ["clap", "stomp", "clap", "snap"])
        self.assertEqual(all_evidence(run([short.step("short")])), [])

    def test_transfer_needs_independent_support_elsewhere_first(self):
        assisted_first = Session("syn-t24", 0).correct("nature.frog_lily_extend", assistance={"t1": "assisted", "t2": "assisted", "t3": "assisted"}).step("a")
        then = Session("syn-t25", 1).correct("music.drum_high_low_continue").step("b")
        self.assertEqual(final_dims(run([assisted_first, then]))["transfer"]["status"], "unknown")
        indep = Session("syn-t26", 0).correct("nature.frog_lily_extend").step("a")
        self.assertEqual(final_dims(run([indep, then]))["transfer"]["status"], "emerging")

    def test_retention_requires_gap(self):
        a = Session("syn-t27", 0).correct("nature.frog_lily_extend").step("day 0")
        soon = Session("syn-t28", 3).correct("nature.leaf_path_predict").step("day 3")
        later = Session("syn-t29", 7).correct("nature.leaf_path_predict").step("day 7")
        self.assertEqual(final_dims(run([a, soon]))["retention"]["status"], "unknown")
        self.assertNotEqual(final_dims(run([a, later]))["retention"]["status"], "unknown")


class CompetingExplanationsTest(unittest.TestCase):
    def test_identical_actions_have_several_explanations(self):
        t1 = CAT.trial("nature.frog_lily_extend", "t1")
        self.assertEqual(consistent_with(t1, "frog"), ["rule", "position_bias", "alternate_last"])
        ev = all_evidence(run([Session("syn-t30", 0).correct("nature.frog_lily_extend").step("ab")]))[0]
        self.assertTrue(any("switches to the other item" in c for c in ev["competing_explanations"]))
        self.assertTrue(any("random choice" in c for c in ev["competing_explanations"]))

    def test_same_first_answer_different_follow_up(self):
        """Two learners give the identical first answer; only later, discriminating trials separate them."""
        first = lambda sid: Session(sid, 0).play("nature.frog_lily_extend", {"t1": "frog"}).step("t1 only")
        rule = run([first("syn-t31"), Session("syn-t32", 1).correct("construction.abb_tower_extend").step("abb rule")])
        switch = run([first("syn-t33"), Session("syn-t34", 1).play("construction.abb_tower_extend",
                                                                     {"t1": "red_block", "t2": "red_block", "t3": "blue_block"}).step("abb switch")])
        alt_rule = rule["final_state"]["concepts"]["pattern.repeat.ab"]["alternative_explanations"]
        alt_switch = switch["final_state"]["concepts"]["pattern.repeat.ab"]["alternative_explanations"]
        self.assertEqual(alt_rule["rule"], "4/4")
        self.assertEqual(alt_rule["alternate_last"], "2/4")       # ruled out by the ABB trials
        self.assertEqual(alt_switch["alternate_last"], "4/4")     # switching explains everything
        self.assertEqual(alt_switch["rule"], "2/4")

    def test_ab_trials_cannot_separate_rule_from_switching(self):
        """ASSUMPTIONS A1: only ABB trials discriminate 'rule' from 'alternate_last'."""
        from adaptive_lab.strategies import discriminated
        ab = [t for e in CAT.experiences.values() for t in e["trials"] if t["concept_id"] == "pattern.repeat.ab" and t["task"] in ("extend", "predict")]
        abb = [t for e in CAT.experiences.values() for t in e["trials"] if t["concept_id"] == "pattern.repeat.abb"]
        self.assertTrue(ab and abb)
        self.assertFalse(any("alternate_last" in discriminated(t) for t in ab))
        self.assertTrue(any("alternate_last" in discriminated(t) for t in abb))

    def test_position_preference_detected(self):
        trace = replay(load_scenario("uncertainty"), CAT)
        after_preds = trace["steps"][4]["state_after"]["pattern.repeat.ab"]["alternative_explanations"]
        self.assertEqual(after_preds["position_bias"], "6/6")
        self.assertLess(int(after_preds["rule"].split("/")[0]), 6)


if __name__ == "__main__":
    unittest.main()
