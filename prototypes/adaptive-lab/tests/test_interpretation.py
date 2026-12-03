import unittest

from helpers import AB, CAT, Session, all_evidence, final_dims, load_scenario, outcomes, replay, run

from adaptive_lab.interpret import classify
from adaptive_lab.strategies import chance_tails, consistent_with, discriminated, predict, spending_alpha, structure

N, STONE, LEAF, KITCHEN = "nature.frog_lily_extend", "nature.stepping_stone_break", "nature.leaf_path_predict", "offline.kitchen_table_pattern"


class NullModelTest(unittest.TestCase):
    def test_chance_tails_exact(self):
        self.assertEqual(chance_tails(3, [2, 2, 3]), (0.083333, 1.0))
        self.assertEqual(chance_tails(0, [2, 2]), (1.0, 0.25))
        self.assertEqual(chance_tails(0, [6, 6]), (1.0, 0.694444))

    def test_classify(self):
        self.assertEqual(classify(3, [2, 2, 3])[:2], ("supports", "weak"))
        self.assertEqual(classify(6, [2, 2, 3, 2, 2, 3])[:2], ("supports", "moderate"))
        self.assertEqual(classify(0, [2, 2, 3])[:2], ("contradicts", "weak"))
        self.assertEqual(classify(0, [6, 6])[:2], ("inconclusive", "none"))   # missing 1-in-6 items is what chance predicts

    def test_spending_thresholds_sum_to_alpha(self):
        self.assertAlmostEqual(sum(spending_alpha(L) for L in range(1, 100000)), 0.05, places=5)
        self.assertEqual(spending_alpha(1), 0.025)


class EvidenceRulesTest(unittest.TestCase):
    def test_unknown_is_not_failure(self):
        t = run([Session("syn-t10", 0, verified=True).play(N, {}, unanswered=("t1",)).step("presented only")])
        self.assertEqual(outcomes(t)[0]["status"], "no_response")
        self.assertEqual(all_evidence(t), [])
        self.assertTrue(all(v["status"] == "unknown" for v in final_dims(t).values()))

    def test_assisted_success_is_kept_apart(self):
        s = Session("syn-t11", 0, "co_play", verified=True).correct(N, assistance={"t1": "assisted", "t2": "assisted", "t3": "assisted"})
        dims = final_dims(run([s.step("assisted")]))
        self.assertEqual(dims["execution"]["status"], "observed_with_assistance")
        self.assertEqual(dims["transfer"]["status"], "unknown")

    def test_hint_makes_a_response_assisted(self):
        ev = all_evidence(run([Session("syn-t12", 0, verified=True).correct(N, hints=("t1", "t2", "t3")).step("hints")]))
        self.assertEqual({e["assistance"] for e in ev}, {"assisted"})
        self.assertIn("hint_before_response", ev[0]["flags"])

    def test_contradictory_sources_are_retained(self):
        ex = final_dims(replay(load_scenario("contradiction"), CAT))["execution"]
        self.assertEqual(ex["status"], "context_dependent")
        self.assertEqual(ex["by_source_context"], {"app": {"music": {"supports": 1}}, "mentor": {"home": {"contradicts": 1}}})
        self.assertEqual(len(ex["source_conflicts"]), 1)

    def test_errors_then_success_on_the_same_items(self):
        bad = Session("syn-t16", 0, verified=True).play("construction.block_tower_extend", {"t1": "blue_block", "t2": "blue_block", "t3": "green_block"}).step("bad")
        good = Session("syn-t17", 1, verified=True).correct("construction.block_tower_extend").step("same items again")
        t = run([bad, good])
        self.assertEqual(final_dims(t)["execution"]["status"], "difficulty_observed")   # the later success is practice
        self.assertEqual({o["support_unit"] for o in outcomes(t) if o["day"] == 1}, {"repeat_exposure"})

    def test_mixed_adult_reports_in_one_context(self):
        plus = Session("syn-t19", 0, "guided_offline").observe(KITCHEN, "extended_pattern_correctly").step("m+")
        minus = Session("syn-t20", 1, "guided_offline").observe(KITCHEN, "extended_pattern_incorrectly").step("m-")
        self.assertEqual(final_dims(run([plus, minus]))["execution"]["status"], "mixed")

    def test_mentor_interpretation_is_never_evidence(self):
        s = Session("syn-t21", 0, "guided_offline").observe(KITCHEN, "did_not_attempt", interpretation="she clearly understands it")
        t = run([s.step("no attempt")])
        self.assertEqual(all_evidence(t), [])
        note = t["steps"][0]["interpreted"]["notes"][0]
        self.assertIn("not failure", note["note"])
        self.assertEqual(note["mentor_interpretation_stored_not_used"], "she clearly understands it")

    def test_free_play_application_is_capped(self):
        ev = all_evidence(run([Session("syn-t22", 0, verified=True).free("music.free_rhythm", ["clap", "stomp"] * 4).step("free")]))
        self.assertEqual([(e["dimension"], e["strength"]) for e in ev], [("application", "weak")])
        short = Session("syn-t23", 0, verified=True).free("music.free_rhythm", ["clap", "stomp", "clap", "snap"])
        self.assertEqual(all_evidence(run([short.step("short")])), [])

    def test_transfer_needs_independent_support_elsewhere_first(self):
        assisted_first = Session("syn-t24", 0, verified=True).correct(N, assistance={"t1": "assisted", "t2": "assisted", "t3": "assisted"}).step("a")
        then = Session("syn-t25", 1, verified=True).correct("music.drum_high_low_continue").step("b")
        self.assertEqual(final_dims(run([assisted_first, then]))["transfer"]["status"], "unknown")
        indep = Session("syn-t26", 0, verified=True).correct(N).step("a")
        self.assertEqual(final_dims(run([indep, then]))["transfer"]["status"], "emerging")

    def test_observed_requires_passing_the_per_look_threshold(self):
        t = run([Session("syn-t27", 0, verified=True).correct(N).step("nature, one session")])
        self.assertEqual(final_dims(t)["execution"]["status"], "emerging")      # 3/3 with chance 0.083 is only weak
        self.assertIn("look 1, moderate threshold 0.02500", final_dims(t)["execution"]["notes"][0])


class CompetingExplanationsTest(unittest.TestCase):
    def test_identical_actions_have_several_explanations(self):
        self.assertEqual(consistent_with(CAT.trial(N, "t1"), "frog"), ["rule", "position_bias", "alternate_last"])
        ev = all_evidence(run([Session("syn-t30", 0, verified=True).correct(N).step("ab")]))[0]
        self.assertTrue(any("switches to the other item" in c for c in ev["competing_explanations"]))
        self.assertTrue(any("random choice" in c for c in ev["competing_explanations"]))

    def test_catalog_shortcuts(self):
        """Switching solves every AB extend/predict trial, short-window every ABB trial, run-center every find-break trial."""
        for e in CAT.experiences.values():
            for t in e["trials"]:
                if t["task"] == "free_build":
                    continue
                rule = predict("rule", t)
                if t["concept_id"] == AB and t["task"] in ("extend", "predict"):
                    self.assertEqual(predict("alternate_last", t), rule)
                if t["concept_id"] != AB:
                    self.assertEqual(predict("short_window", t), rule)
                if t["task"] == "find_break":
                    self.assertEqual(predict("run_center", t), rule)
                    self.assertIsNone(predict("repeat_last", t))
                    self.assertNotIn("repeat_last", discriminated(t))

    def test_structure_ignores_surface(self):
        self.assertEqual(structure(CAT.trial(N, "t1")), structure(CAT.trial("construction.block_tower_extend", "t1")))
        self.assertNotEqual(structure(CAT.trial(N, "t1")), structure(CAT.trial("music.drum_high_low_continue", "t2")))

    def test_position_preference_detected(self):
        t = replay(load_scenario("uncertainty"), CAT)
        fam = t["final_state"]["concepts"][AB]["families"][f"{AB}:predict"]
        self.assertEqual(fam["rivals"]["position_bias"]["fit"], "3/3")
        self.assertEqual(fam["rule_fit"], "1/3")
        self.assertIn("fit some rivals better than the rule", fam["claim"])


if __name__ == "__main__":
    unittest.main()
