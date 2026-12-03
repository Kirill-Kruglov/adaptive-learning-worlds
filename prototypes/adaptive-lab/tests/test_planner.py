import unittest

from helpers import CAT, Session, clone, decisions, final_dims, load_scenario, plan, replay, run

from adaptive_lab import planner, state


def blank_state():
    return state.build("syn-learner-90", CAT, [], [])


LEARNER = {"learner_ref": "syn-learner-90", "age_years": 4, "declared_interests": []}
SOLO = {"day": 0, "mode": "solo", "mentor_available": False}


class DeterminismTest(unittest.TestCase):
    def test_same_inputs_same_decision(self):
        a = planner.plan(CAT, blank_state(), LEARNER, SOLO, [], [])
        b = planner.plan(CAT, blank_state(), LEARNER, SOLO, [], [])
        self.assertEqual(a, b)

    def test_replay_is_reproducible(self):
        sc = load_scenario("success")
        self.assertEqual(replay(sc, CAT), replay(clone(sc), CAT))


class ConstraintTest(unittest.TestCase):
    def test_holdout_never_selected(self):
        for name in ("success", "difficulty", "uncertainty", "contradiction", "mentor_override", "pathway_a", "pathway_b", "invalid_events"):
            for d in decisions(replay(load_scenario(name), CAT)):
                self.assertNotEqual(CAT.experience(d["selected"].get("experience_id", "nature.frog_lily_extend"))["evaluation_role"], "holdout")
                self.assertIn("holdout.laundry_line_extend", [x["experience_id"] for x in d["excluded"]])

    def test_holdout_evidence_never_reaches_the_planner(self):
        sc = load_scenario("success")
        with_h = replay(sc, CAT)
        without_h = replay(sc, CAT, exclude_holdout_sessions=True)
        self.assertEqual([d["decision_id"] for d in decisions(with_h)], [d["decision_id"] for d in decisions(without_h)])
        self.assertEqual(with_h["final_state"], without_h["final_state"])
        self.assertTrue(with_h["evaluation"]["evidence"])
        self.assertFalse(without_h["evaluation"]["evidence"])
        self.assertNotIn("laundry", with_h["final_state"]["concepts"]["pattern.repeat.ab"]["contexts_seen"])

    def test_offline_needs_an_adult(self):
        d = planner.plan(CAT, blank_state(), LEARNER, SOLO, [], [])
        reasons = {x["experience_id"]: x["reasons"] for x in d["excluded"]}
        self.assertIn("off-screen activity needs an adult, and none is available", reasons["offline.kitchen_table_pattern"])

    def test_age_guidance(self):
        d = planner.plan(CAT, blank_state(), {**LEARNER, "age_years": 3}, SOLO, [], [])
        self.assertIn("construction.abb_tower_extend", [x["experience_id"] for x in d["excluded"]])

    def test_screen_budget(self):
        episodes = [{"experience_id": f"x{i}", "context": "nature", "setting": "digital", "day": 0} for i in range(3)]
        d = planner.plan(CAT, blank_state(), LEARNER, {"day": 0, "mode": "solo", "mentor_available": False}, episodes, [])
        self.assertEqual(d["selected"]["kind"], "break")
        d2 = planner.plan(CAT, blank_state(), LEARNER, {"day": 0, "mode": "co_play", "mentor_available": True}, episodes, [])
        self.assertEqual(CAT.experience(d2["selected"]["experience_id"])["setting"], "offline")


class AdaptationTest(unittest.TestCase):
    def test_no_blind_repetition_after_difficulty(self):
        trace = replay(load_scenario("difficulty"), CAT)
        first = decisions(trace)[0]
        self.assertNotEqual(first["selected"]["experience_id"], "construction.block_tower_extend")
        self.assertNotEqual(CAT.experience(first["selected"]["experience_id"])["context"], "construction")
        comps = {c["experience_id"]: [x["rule"] for x in c["components"]] for c in first["candidates"]}
        self.assertIn("repeat", comps["construction.block_tower_extend"])
        self.assertIn("same_ctx", comps["construction.block_tower_extend"])
        self.assertIn("alt_repr", comps[first["selected"]["experience_id"]])

    def test_interest_is_a_soft_preference(self):
        # nature is the declared interest, but its execution/prediction/recognition are all observed:
        # an unmet need elsewhere outweighs the interest bonus
        steps = [Session("syn-t40", 0).correct("nature.frog_lily_extend").step("n1"),
                 Session("syn-t41", 1).correct("nature.leaf_path_predict").step("n2"),
                 Session("syn-t42", 2).correct("nature.stepping_stone_break").step("n3"),
                 Session("syn-t43", 3).correct("nature.frog_lily_extend").step("n4"),
                 plan("next", 4)]
        d = decisions(run(steps, interests=["nature"]))[-1]
        self.assertNotEqual(CAT.experience(d["selected"]["experience_id"])["context"], "nature")
        nature_scores = [c for c in d["candidates"] if c["experience_id"].startswith("nature.")]
        self.assertTrue(all(any(x["rule"] == "interest" for x in c["components"]) for c in nature_scores))

    def test_diagnostic_preferred_when_explanations_compete(self):
        trace = replay(load_scenario("success"), CAT)
        d = decisions(trace)[1]  # after the first AB success: 'switch' still explains everything
        self.assertEqual(d["selected"]["experience_id"], "construction.abb_tower_extend")
        self.assertIn("can separate the rule from alternate_last", " ".join(d["selected"]["reasons"]))

    def test_alternative_pathways_both_reach_observed(self):
        a = replay(load_scenario("pathway_a"), CAT)
        b = replay(load_scenario("pathway_b"), CAT)
        for t in (a, b):
            self.assertEqual(final_dims(t)["execution"]["status"], "observed")
            self.assertIn(final_dims(t)["transfer"]["status"], ("emerging", "observed"))
        self.assertNotEqual(a["final_state"]["concepts"]["pattern.repeat.ab"]["contexts_seen"],
                            b["final_state"]["concepts"]["pattern.repeat.ab"]["contexts_seen"])
        self.assertEqual(decisions(a)[-1]["selected"]["experience_id"], decisions(b)[-1]["selected"]["experience_id"])


class MentorOverrideTest(unittest.TestCase):
    def setUp(self):
        self.trace = replay(load_scenario("mentor_override"), CAT)
        self.ds = decisions(self.trace)

    def test_exclusion_has_mentor_reason(self):
        ex = {x["experience_id"]: x["reasons"] for x in self.ds[1]["excluded"]}
        self.assertTrue(any("mentor directive d1" in r for r in ex["music.clap_stomp_predict"]))
        self.assertNotEqual(CAT.experience(self.ds[1]["selected"]["experience_id"])["context"], "music")

    def test_select_next_is_applied_but_computed_choice_kept(self):
        d = self.ds[2]
        self.assertTrue(d["mentor_override"]["applied"])
        self.assertEqual(d["selected"]["experience_id"], "nature.frog_lily_extend")
        self.assertIn("experience_id", d["computed_choice"])
        self.assertNotEqual(d["computed_choice"]["experience_id"], d["selected"]["experience_id"])

    def test_override_cannot_breach_holdout(self):
        d = self.ds[3]
        self.assertFalse(d["mentor_override"]["applied"])
        self.assertNotEqual(d["selected"]["experience_id"], "holdout.laundry_line_extend")

    def test_select_next_is_one_shot_and_revoke_works(self):
        d = self.ds[4]
        self.assertNotIn("mentor_override", d)
        self.assertEqual(CAT.experience(d["selected"]["experience_id"])["context"], "music")


if __name__ == "__main__":
    unittest.main()
