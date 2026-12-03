import unittest

from helpers import CAT, Session, clone, load_scenario, replay, run

from adaptive_lab.ingest import Ingestor

N = "nature.frog_lily_extend"


def frog_events(sid="syn-t01"):
    return Session(sid, 0, verified=True).correct(N).events


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.ing = Ingestor(CAT)

    def session(self, events, sid="syn-t01", mentor=()):
        return self.ing.session(events, list(mentor), sid, 0)

    def reasons(self, res):
        return [r["reason"] for r in res.rejected]

    def test_valid_events_accepted(self):
        res = self.session(frog_events())
        self.assertEqual(len(res.accepted["training"]), 8)
        self.assertEqual(res.rejected, [])
        self.assertEqual([k for k, _ in res.records["training"]].count("attempt"), 3)

    def test_invalid_schema_and_unknowns(self):
        ev = frog_events()
        bad = clone(ev[2]); bad["event_id"] = "x1"; bad["action"] = "jump"
        unk = clone(ev[0]); unk["event_id"] = "x2"; unk["experience_id"] = "space.rocket"
        ver = clone(ev[0]); ver["event_id"] = "x3"; ver["experience_version"] = "2.0.0"
        trial = clone(ev[1]); trial["event_id"] = "x4"; trial["payload"] = {"trial_id": "t7"}
        res = self.session([bad, unk, ver, trial])
        self.assertEqual(self.reasons(res), ["schema_invalid", "unknown_experience", "unsupported_experience_version", "unknown_trial"])

    def test_personal_data_rejected(self):
        ev = clone(frog_events()[2]); ev["payload"]["first_name"] = "x"
        self.assertEqual(self.reasons(self.session([ev])), ["personal_data_field"])
        free = clone(frog_events()[2]); free["payload"]["item"] = "someones_name"
        self.assertEqual(self.reasons(self.session([free])), ["response_not_in_options"])
        res = self.session([], mentor=[{"observation_id": "m1", "email": "x"}])
        self.assertEqual(self.reasons(res), ["personal_data_field"])

    def test_session_id_must_be_synthetic_or_local(self):
        ev = clone(frog_events()[0]); ev["session_id"] = "child-123"
        self.assertEqual(self.reasons(self.session([ev], sid="child-123")), ["schema_invalid"])

    def test_duplicates(self):
        ev = frog_events()
        res = self.session(ev + [clone(ev[2])])
        self.assertEqual(len(res.accepted["training"]), 8)
        self.assertEqual([i["reason"] for i in res.ignored], ["duplicate_identical"])
        conflict = clone(ev[4]); conflict["payload"]["item"] = "frog"
        self.assertEqual(self.reasons(self.session([conflict])), ["conflicting_duplicate_event_id"])

    def test_ordering_by_sequence_and_conflicts(self):
        ev = frog_events()
        res = self.session(list(reversed(ev)))
        self.assertEqual([e["sequence"] for e in res.accepted["training"]], list(range(8)))
        self.assertIn("reordered_by_sequence", [w["warning"] for w in res.warnings["training"]])
        clash = clone(ev[3]); clash["event_id"] = "x9"
        self.assertEqual(self.reasons(Ingestor(CAT).session(ev + [clash], [], "syn-t01", 0)), ["sequence_conflict"])

    def test_gap_and_later_batches(self):
        ev = frog_events()
        res = self.session(ev[:3] + ev[4:])
        self.assertIn("sequence_gap", [w["warning"] for w in res.warnings["training"]])
        late = clone(ev[3]); late["event_id"] = "late-1"
        self.assertEqual(self.reasons(self.session([late])), ["sequence_not_after_previous_batch"])

    def test_arrival_order_does_not_change_interpretation(self):
        ordered = Session("syn-t02", 0, verified=True).correct("music.drum_high_low_continue").step("ordered")
        shuffled = clone(ordered); shuffled["events"] = shuffled["events"][::-1]
        a = run([ordered])["steps"][0]["interpreted"]["evidence"]
        b = run([shuffled])["steps"][0]["interpreted"]["evidence"]
        self.assertEqual(a, b)

    def test_invalid_events_fixture_covers_every_reason(self):
        trace = replay(load_scenario("invalid_events"), CAT)
        obs = trace["steps"][0]["observed"]
        reasons = {r["reason"] for r in obs["rejected"]}
        self.assertTrue({"personal_data_field", "schema_invalid", "unknown_experience", "unsupported_experience_version",
                         "session_mismatch", "unknown_trial", "response_not_in_options", "not_an_object",
                         "sequence_conflict", "conflicting_duplicate_event_id"} <= reasons, reasons)
        self.assertEqual([i["reason"] for i in obs["ignored"]], ["duplicate_identical"])
        self.assertEqual({w["warning"] for w in obs["warnings"]}, {"reordered_by_sequence", "sequence_gap"})
        second = {r["reason"] for r in trace["steps"][1]["observed"]["rejected"]}
        self.assertIn("response_without_open_presentation", second)


class LifecycleTest(unittest.TestCase):
    def reasons(self, events):
        return [r["reason"] for r in Ingestor(CAT).session(events, [], events[0]["session_id"], 0).rejected]

    def test_hint_and_reveal_need_an_open_presentation(self):
        s = Session("syn-lc1", 0)
        s.ev(N, "experience_started")
        s.ev(N, "hint_shown", {"trial_id": "t1", "level": 1})
        s.ev(N, "outcome_revealed", {"trial_id": "t1"})
        self.assertEqual(self.reasons(s.events), ["hint_without_open_presentation", "reveal_without_open_presentation"])

    def test_response_action_must_match_task(self):
        s = Session("syn-lc2", 0)
        s.ev(N, "experience_started")
        s.ev(N, "trial_presented", {"trial_id": "t1"})
        s.ev(N, "prediction_submitted", {"trial_id": "t1", "item": "frog"})
        self.assertEqual(self.reasons(s.events), ["response_action_does_not_match_task"])

    def test_events_for_another_experience_than_the_open_one(self):
        s = Session("syn-lc3", 0)
        s.ev(N, "experience_started")
        s.ev("music.drum_high_low_continue", "trial_presented", {"trial_id": "t1"})
        self.assertEqual(self.reasons(s.events), ["outside_open_episode"])

    def test_second_answer_is_a_revision_not_a_new_score(self):
        s = Session("syn-lc4", 0, verified=True)
        s.ev(N, "experience_started")
        s.ev(N, "trial_presented", {"trial_id": "t1"})
        s.ev(N, "item_placed", {"trial_id": "t1", "item": "lily"})
        s.ev(N, "item_placed", {"trial_id": "t1", "item": "frog"})
        s.ev(N, "experience_ended", {"reason": "completed"})
        t = run([s.step("revision")])
        outs = t["steps"][0]["interpreted"]["trial_outcomes"]
        self.assertEqual([(o["answer"], o["consistent"]) for o in outs], [("lily", False)])
        self.assertTrue(any("revised answer" in n["note"] for n in t["steps"][0]["interpreted"]["notes"]))


if __name__ == "__main__":
    unittest.main()
