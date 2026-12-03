import re
import subprocess
import sys
import unittest

from helpers import CAT, ROOT, all_evidence, canonical, decisions, load_scenario, replay

from adaptive_lab.ingest import Ingestor
from adaptive_lab.interpret import Interpreter

SCENARIOS = sorted(p.stem for p in (ROOT / "fixtures" / "scenarios").glob("*.json"))


def cli(*args):
    return subprocess.run([sys.executable, "-m", "adaptive_lab", *args], cwd=ROOT, capture_output=True, text=True)


class ReproducibilityTest(unittest.TestCase):
    def test_committed_traces_match_fresh_replay(self):
        r = cli("replay-all", "--check")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_fixtures_match_generator(self):
        r = subprocess.run([sys.executable, "fixtures/build_scenarios.py", "--check"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_cli_validate(self):
        r = cli("validate")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class LayerSeparationTest(unittest.TestCase):
    def test_evidence_references_accepted_observations_only(self):
        for name in SCENARIOS:
            trace = replay(load_scenario(name), CAT)
            accepted = set()
            for s in trace["steps"]:
                if s["type"] == "session":
                    accepted |= set(s["observed"]["accepted_events"]) | set(s["observed"]["accepted_mentor_observations"])
            for ev in all_evidence(trace):
                self.assertTrue(set(ev["observation_refs"]) <= accepted, (name, ev["evidence_id"]))

    def test_decisions_cite_existing_evidence(self):
        for name in SCENARIOS:
            trace = replay(load_scenario(name), CAT)
            ids = {e["evidence_id"] for e in all_evidence(trace)}
            for d in decisions(trace):
                self.assertTrue(set(d["evidence_considered"]) <= ids, (name, d["decision_id"]))

    def test_every_decision_explains_itself(self):
        for name in SCENARIOS:
            for d in decisions(replay(load_scenario(name), CAT)):
                self.assertTrue(d["selected"]["reasons"])
                for c in d["candidates"]:
                    self.assertEqual(c["score"], sum(x["points"] for x in c["components"]))
                for x in d["excluded"]:
                    self.assertTrue(x["reasons"])

    def test_runtime_never_asserts_correctness(self):
        """Observation payloads carry what was done, never whether it was right."""
        for name in SCENARIOS:
            for step in load_scenario(name)["steps"]:
                for ev in step.get("events", []):
                    if isinstance(ev, dict):
                        self.assertFalse({"correct", "score", "mastery"} & set(ev.get("payload", {})))


class ViewTest(unittest.TestCase):
    def test_committed_training_views_contain_no_evaluation_material(self):
        for p in (ROOT / "traces").glob("*.training.json"):
            text = p.read_text(encoding="utf-8")
            for forbidden in ("holdout", "laundry", "evaluation_intake", "ledger", "sock"):
                self.assertNotIn(forbidden, text, (p.name, forbidden))


class PrivacyTest(unittest.TestCase):
    def test_traces_contain_only_synthetic_ids(self):
        for p in (ROOT / "traces").glob("*.json"):
            text = p.read_text(encoding="utf-8")
            self.assertTrue(canonical.load(p)["synthetic"])
            self.assertIsNone(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}", text), p.name)
            for sid in re.findall(r'"session_id": "([^"]+)"', text):
                self.assertRegex(sid, r"^(syn|local)-")


class IntegrationFixtureTest(unittest.TestCase):
    """Proposed fixture for Issue #2: what a pond runtime would emit."""

    def test_pond_runtime_sample_is_accepted_and_interpreted(self):
        doc = canonical.load(ROOT / "fixtures" / "integration" / "pond_runtime_sample.json")
        res = Ingestor(CAT).session(doc["events"], [], doc["session"]["session_id"], doc["session"]["day"])
        self.assertEqual(res.rejected, [])
        out = Interpreter(CAT, "training").session(doc["session"]["day"], False, res.records["training"], [])
        # no verified protocol in a runtime export: the clean answer is 'unknown', the hinted one 'assisted'
        self.assertEqual({e["assistance"] for e in out["evidence"]}, {"unknown", "assisted"})
        self.assertTrue(any("exploratory tap" in n["note"] for n in out["notes"]))


if __name__ == "__main__":
    unittest.main()
