import unittest

from helpers import CAT, Session, clone, load_scenario, replay, run

from adaptive_lab.ingest import Ingestor


def frog_events(sid="syn-t01"):
    return Session(sid, 0).correct("nature.frog_lily_extend").events


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.ing = Ingestor(CAT)

    def reasons(self, res):
        return [r["reason"] for r in res.rejected]

    def test_valid_events_accepted(self):
        res = self.ing.events(frog_events(), "syn-t01")
        self.assertEqual(len(res.accepted), 8)
        self.assertEqual(res.rejected, [])

    def test_invalid_schema_and_unknowns(self):
        ev = frog_events()
        bad = clone(ev[2]); bad["event_id"] = "x1"; bad["action"] = "jump"
        unk = clone(ev[0]); unk["event_id"] = "x2"; unk["experience_id"] = "space.rocket"
        ver = clone(ev[0]); ver["event_id"] = "x3"; ver["experience_version"] = "2.0.0"
        trial = clone(ev[1]); trial["event_id"] = "x4"; trial["payload"] = {"trial_id": "t7"}
        res = self.ing.events([bad, unk, ver, trial], "syn-t01")
        self.assertEqual(self.reasons(res), ["schema_invalid", "unknown_experience", "unsupported_experience_version", "unknown_trial"])

    def test_personal_data_rejected(self):
        ev = clone(frog_events()[2]); ev["payload"]["first_name"] = "x"
        self.assertEqual(self.reasons(self.ing.events([ev], "syn-t01")), ["personal_data_field"])
        free = clone(frog_events()[2]); free["payload"]["item"] = "someones_name"
        self.assertEqual(self.reasons(self.ing.events([free], "syn-t01")), ["response_not_in_options"])
        res = self.ing.mentor_observations([{"observation_id": "m1", "email": "x"}], "syn-t01")
        self.assertEqual(self.reasons(res), ["personal_data_field"])

    def test_session_id_must_be_synthetic_or_local(self):
        ev = clone(frog_events()[0]); ev["session_id"] = "child-123"
        self.assertEqual(self.reasons(self.ing.events([ev], "child-123")), ["schema_invalid"])

    def test_duplicates(self):
        ev = frog_events()
        res = self.ing.events(ev + [clone(ev[2])], "syn-t01")
        self.assertEqual(len(res.accepted), 8)
        self.assertEqual([i["reason"] for i in res.ignored], ["duplicate_identical"])
        conflict = clone(ev[4]); conflict["payload"]["item"] = "frog"
        res2 = self.ing.events([conflict], "syn-t01")
        self.assertEqual(self.reasons(res2), ["conflicting_duplicate_event_id"])

    def test_ordering_by_sequence_and_conflicts(self):
        ev = frog_events()
        res = self.ing.events(list(reversed(ev)), "syn-t01")
        self.assertEqual([e["sequence"] for e in res.accepted], list(range(8)))
        self.assertIn("reordered_by_sequence", [w["warning"] for w in res.warnings])
        ing2 = Ingestor(CAT)
        clash = clone(ev[3]); clash["event_id"] = "x9"
        res2 = ing2.events(ev + [clash], "syn-t01")
        self.assertEqual(self.reasons(res2), ["sequence_conflict"])

    def test_gap_and_later_batches(self):
        ev = frog_events()
        res = self.ing.events(ev[:3] + ev[4:], "syn-t01")
        self.assertIn("sequence_gap", [w["warning"] for w in res.warnings])
        late = clone(ev[3]); late["event_id"] = "late-1"
        self.assertEqual(self.reasons(self.ing.events([late], "syn-t01")), ["sequence_not_after_previous_batch"])

    def test_arrival_order_does_not_change_interpretation(self):
        ordered = Session("syn-t02", 0).correct("music.drum_high_low_continue").step("ordered")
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


if __name__ == "__main__":
    unittest.main()
