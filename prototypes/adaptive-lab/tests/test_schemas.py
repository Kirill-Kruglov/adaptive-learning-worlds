import unittest

from helpers import CAT, all_evidence, decisions, load_scenario, replay

from adaptive_lab import schema
from adaptive_lab.catalog import CatalogError, _check_trial


class SchemaValidatorTest(unittest.TestCase):
    def test_basic_keywords(self):
        s = {"type": "object", "required": ["a"], "additionalProperties": False,
             "properties": {"a": {"type": "integer", "minimum": 1}, "b": {"enum": ["x"]}}}
        self.assertEqual(schema.errors({"a": 2}, s), [])
        self.assertTrue(schema.errors({}, s))                        # missing required
        self.assertTrue(schema.errors({"a": 0}, s))                  # minimum
        self.assertTrue(schema.errors({"a": True}, s))               # bool is not an integer
        self.assertTrue(schema.errors({"a": 1, "c": 1}, s))          # additionalProperties
        self.assertTrue(schema.errors({"a": 1, "b": "y"}, s))        # enum

    def test_json_constants_are_type_sensitive(self):
        self.assertTrue(schema.errors(1, {"const": True}))
        self.assertTrue(schema.errors(True, {"enum": [1]}))
        self.assertEqual(schema.errors(True, {"const": True}), [])

    def test_one_of_requires_exactly_one(self):
        s = {"oneOf": [{"type": "integer"}, {"type": "number"}]}
        self.assertTrue(schema.errors(1, s))          # matches both
        self.assertEqual(schema.errors(1.5, s), [])

    def test_all_schema_files_load(self):
        for name in ("observation", "mentor_observation", "concept", "experience", "evidence", "learner_state", "decision", "scenario"):
            self.assertIn("$id", schema.load_schema(name))


class CatalogTest(unittest.TestCase):
    def test_catalog_is_valid_and_sized(self):
        self.assertEqual(len(CAT.concepts), 2)
        self.assertGreaterEqual(len(CAT.experiences), 10)
        self.assertLessEqual(len(CAT.experiences), 15)
        contexts = {e["context"] for e in CAT.experiences.values() if e["evaluation_role"] == "training"}
        self.assertTrue({"nature", "music", "construction"} <= contexts)
        self.assertTrue(any(e["setting"] == "offline" for e in CAT.experiences.values()))
        self.assertEqual([e["id"] for e in CAT.experiences.values() if e["evaluation_role"] == "holdout"], ["holdout.laundry_line_extend"])

    def test_holdout_context_unused_in_training(self):
        holdout_ctx = {e["context"] for e in CAT.experiences.values() if e["evaluation_role"] == "holdout"}
        train_ctx = {e["context"] for e in CAT.experiences.values() if e["evaluation_role"] == "training"}
        self.assertFalse(holdout_ctx & train_ctx)

    def test_trial_checks_catch_bad_specs(self):
        bad_break = {"trial_id": "t1", "task": "find_break", "concept_id": "pattern.ab_alternation", "unit": ["a", "b"],
                     "shown": ["a", "b", "a", "b"], "options": ["0", "1", "2", "3"]}
        self.assertTrue(_check_trial("x", bad_break))                # no break at all
        bad_extend = {"trial_id": "t1", "task": "extend", "concept_id": "pattern.ab_alternation", "unit": ["a", "b"],
                      "shown": ["a", "b"], "options": ["b"]}
        self.assertTrue(_check_trial("x", bad_extend))               # rule answer missing from options
        self.assertTrue(issubclass(CatalogError, ValueError))


class OutputsValidateTest(unittest.TestCase):
    """Everything the pipeline emits validates against its schema."""

    def test_trace_objects_validate(self):
        for name in ("success", "difficulty", "uncertainty", "contradiction", "mentor_override", "pathway_a", "pathway_b", "invalid_events"):
            trace = replay(load_scenario(name), CAT)
            hold_ids = {e for s in trace["steps"] if s["type"] == "session" for e in s["evaluation_intake"]["evidence"]}
            for ev in all_evidence(trace):
                self.assertEqual(schema.validate(ev, "evidence"), [], ev["evidence_id"])
            self.assertEqual(len(hold_ids), len(trace["evaluation"]["ledger"]))
            for d in decisions(trace):
                self.assertEqual(schema.validate(d, "decision"), [], d["decision_id"])
            self.assertEqual(schema.validate(trace["final_state"], "learner_state"), [])


if __name__ == "__main__":
    unittest.main()
