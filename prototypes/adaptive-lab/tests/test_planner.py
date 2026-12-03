import unittest

from helpers import CAT, Session, clone, decisions, final_dims, load_scenario, plan, replay, run

from adaptive_lab import planner, state

N = "nature.frog_lily_extend"


def blank_state():
    return state.build("syn-learner-90", CAT, [], [])


LEARNER = {"learner_ref": "syn-learner-90", "age_years": 4, "declared_interests": []}
SOLO = {"day": 0, "mode": "solo", "mentor_available": False}
FIXTURES = ("success", "difficulty", "uncertainty", "contradiction", "mentor_override", "pathway_a", "pathway_b", "invalid_events")


class DeterminismTest(unittest.TestCase):
    def test_same_inputs_same_decision(self):
        self.assertEqual(planner.plan(CAT, blank_state(), LEARNER, SOLO, [], []), planner.plan(CAT, blank_state(), LEARNER, SOLO, [], []))

    def test_replay_is_reproducible(self):
        sc = load_scenario("success")
        self.assertEqual(replay(sc, CAT), replay(clone(sc), CAT))


class ConstraintTest(unittest.TestCase):
    def test_holdout_never_selected(self):
        for name in FIXTURES:
            for d in decisions(replay(load_scenario(name), CAT)):
                sel = d["selected"].get("experience_id")
                if sel:
                    self.assertEqual(CAT.experience(sel)["evaluation_role"], "training")
                self.assertIn("holdout.laundry_line_extend", [x["experience_id"] for x in d["excluded"]])

    def test_holdout_records_never_reach_the_planner(self):
        sc = load_scenario("success")
        with_h, without_h = replay(sc, CAT), replay(sc, CAT, exclude_holdout_records=True)
        self.assertEqual([d["decision_id"] for d in decisions(with_h)], [d["decision_id"] for d in decisions(without_h)])
        self.assertEqual(with_h["final_state"], without_h["final_state"])
        self.assertTrue(with_h["evaluation"]["ledger"])
        self.assertFalse(without_h["evaluation"]["ledger"])
        self.assertNotIn("laundry", with_h["final_state"]["concepts"]["pattern.ab_alternation"]["contexts_seen"])

    def test_offline_needs_an_adult(self):
        d = planner.plan(CAT, blank_state(), LEARNER, SOLO, [], [])
        reasons = {x["experience_id"]: x["reasons"] for x in d["excluded"]}
        self.assertTrue(any(r.startswith("adult:") for r in reasons["offline.kitchen_table_pattern"]))

    def test_age_guidance(self):
        d = planner.plan(CAT, blank_state(), {**LEARNER, "age_years": 3}, SOLO, [], [])
        self.assertIn("construction.abb_tower_extend", [x["experience_id"] for x in d["excluded"]])

    def test_screen_budget(self):
        episodes = [{"experience_id": f"x{i}", "context": "nature", "setting": "digital", "day": 0} for i in range(3)]
        d = planner.plan(CAT, blank_state(), LEARNER, SOLO, episodes, [])
        self.assertEqual(d["selected"]["kind"], "break")
        d2 = planner.plan(CAT, blank_state(), LEARNER, {"day": 0, "mode": "co_play", "mentor_available": True}, episodes, [])
        self.assertEqual(CAT.experience(d2["selected"]["experience_id"])["setting"], "offline")


class AdaptationTest(unittest.TestCase):
    def test_no_blind_repetition_after_difficulty(self):
        first = decisions(replay(load_scenario("difficulty"), CAT))[0]
        self.assertNotEqual(CAT.experience(first["selected"]["experience_id"])["context"], "construction")
        comps = {c["experience_id"]: [x["rule"] for x in c["components"]] for c in first["candidates"]}
        self.assertIn("repeat", comps["construction.block_tower_extend"])
        self.assertIn("same_ctx", comps["construction.block_tower_extend"])
        self.assertIn("alt_repr", comps[first["selected"]["experience_id"]])

    def test_interest_is_a_soft_preference(self):
        steps = [Session("syn-t40", 0, verified=True).correct(N).step("n1"),
                 Session("syn-t41", 1, verified=True).correct("nature.leaf_path_predict").step("n2"),
                 Session("syn-t42", 2, verified=True).correct("nature.stepping_stone_break").step("n3"),
                 plan("next", 4)]
        d = decisions(run(steps, interests=["nature"]))[-1]
        for c in d["candidates"]:
            if c["experience_id"].startswith("nature."):
                self.assertIn("interest", [x["rule"] for x in c["components"]])
                self.assertEqual(c["score"] - c["evidence_score"], sum(x["points"] for x in c["components"] if x["rule"] in ("interest", "novelty", "offline")))

    def test_alternative_pathways_reach_comparable_states(self):
        a, b = replay(load_scenario("pathway_a"), CAT), replay(load_scenario("pathway_b"), CAT)
        self.assertIn(final_dims(a)["execution"]["status"], ("emerging", "observed"))
        self.assertIn(final_dims(b)["execution"]["status"], ("emerging", "observed"))
        for t in (a, b):
            self.assertEqual(final_dims(t)["transfer"]["status"], "emerging")
        self.assertNotEqual(a["final_state"]["concepts"]["pattern.ab_alternation"]["contexts_seen"],
                            b["final_state"]["concepts"]["pattern.ab_alternation"]["contexts_seen"])


class MentorOverrideTest(unittest.TestCase):
    def setUp(self):
        self.ds = decisions(replay(load_scenario("mentor_override"), CAT))

    def test_exclusion_has_mentor_reason(self):
        ex = {x["experience_id"]: x["reasons"] for x in self.ds[1]["excluded"]}
        self.assertTrue(any("directive d1" in r for r in ex["music.clap_stomp_predict"]))
        self.assertNotEqual(CAT.experience(self.ds[1]["selected"]["experience_id"])["context"], "music")

    def test_select_next_is_applied_but_computed_choice_kept(self):
        d = self.ds[2]
        self.assertTrue(d["mentor_override"]["applied"])
        self.assertEqual(d["selected"]["experience_id"], N)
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
