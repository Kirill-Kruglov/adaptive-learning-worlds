"""Observation layer: validate raw events and mentor observations. No interpretation happens here.

Policies (see docs/ASSUMPTIONS.md for alternatives):
- schema-invalid, unknown experience/version, unknown trial, session mismatch -> rejected with reason
- a field that looks like personal data -> rejected ("personal_data_field"), even inside free text keys
- identical re-delivery of an event_id -> ignored (idempotent); same id, different content -> rejected
- arrival order does not matter: events are ordered by `sequence`; reordering is reported as a warning
- two events with the same sequence in a session -> the later arrival is rejected
- a sequence must be greater than anything already ingested for that session in an earlier batch
- gaps in sequence are accepted with a warning: some events may be missing, so episodes are flagged
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import canonical, schema
from .catalog import Catalog

PERSONAL_KEY = re.compile(r"(name|email|e_mail|phone|address|birth|dob|photo|image|audio|voice|location|gps|ip_addr|school|surname)", re.I)
RESPONSE_ACTIONS = {"item_placed", "item_selected", "prediction_submitted"}


@dataclass
class IngestResult:
    accepted: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    ignored: list[dict] = field(default_factory=list)


class Ingestor:
    """Keeps cross-batch memory (seen ids, last sequence per session) so replays are idempotent."""

    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.seen_events: dict[str, str] = {}      # event_id -> content digest
        self.seen_mentor: dict[str, str] = {}
        self.last_sequence: dict[str, int] = {}     # session_id -> max sequence accepted so far

    @staticmethod
    def _personal_keys(obj, path="") -> list[str]:
        hits = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                if PERSONAL_KEY.search(k):
                    hits.append(f"{path}{k}")
                hits += Ingestor._personal_keys(v, f"{path}{k}.")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                hits += Ingestor._personal_keys(v, f"{path}{i}.")
        return hits

    def events(self, raw_events: list, session_id: str) -> IngestResult:
        res = IngestResult()
        candidates = []
        for pos, ev in enumerate(raw_events):
            eid = ev.get("event_id", f"<arrival {pos}>") if isinstance(ev, dict) else f"<arrival {pos}>"
            if not isinstance(ev, dict):
                res.rejected.append({"event_id": eid, "reason": "not_an_object"})
                continue
            personal = self._personal_keys(ev.get("payload", {})) + [k for k in ev if PERSONAL_KEY.search(k)]
            if personal:
                res.rejected.append({"event_id": eid, "reason": "personal_data_field", "detail": sorted(set(personal))})
                continue
            errs = schema.validate(ev, "observation")
            if not errs:
                payload_schema = schema.load_schema("observation")["$defs"]["payloads"][ev["action"]]
                errs = schema.errors(ev["payload"], payload_schema, path="$.payload")
            if errs:
                res.rejected.append({"event_id": eid, "reason": "schema_invalid", "detail": errs[:3]})
                continue
            if ev["session_id"] != session_id:
                res.rejected.append({"event_id": eid, "reason": "session_mismatch", "detail": f"batch is {session_id}"})
                continue
            exp = self.catalog.experience(ev["experience_id"])
            if exp is None:
                res.rejected.append({"event_id": eid, "reason": "unknown_experience"})
                continue
            if exp["version"] != ev["experience_version"]:
                res.rejected.append({"event_id": eid, "reason": "unsupported_experience_version", "detail": f"catalog has {exp['version']}"})
                continue
            tid = ev["payload"].get("trial_id")
            trial = self.catalog.trial(ev["experience_id"], tid) if tid is not None else None
            if tid is not None and trial is None:
                res.rejected.append({"event_id": eid, "reason": "unknown_trial", "detail": tid})
                continue
            # Responses must be one of the displayed options: keeps free strings (and anything
            # personal typed into them) out of the record.
            p = ev["payload"]
            bad = None
            if ev["action"] in ("item_placed", "prediction_submitted") and p["item"] not in trial["options"]:
                bad = p["item"]
            elif ev["action"] == "item_selected" and not 0 <= p["index"] < len(trial["options"]):
                bad = p["index"]
            elif ev["action"] == "free_sequence_built":
                palette = {o for t in exp["trials"] for o in t["options"]}
                bad = next((x for x in p["items"] if x not in palette), None)
            if bad is not None:
                res.rejected.append({"event_id": eid, "reason": "response_not_in_options", "detail": str(bad)})
                continue
            d = canonical.digest(ev)
            if eid in self.seen_events:
                if self.seen_events[eid] == d:
                    res.ignored.append({"event_id": eid, "reason": "duplicate_identical"})
                else:
                    res.rejected.append({"event_id": eid, "reason": "conflicting_duplicate_event_id"})
                continue
            prior = self.last_sequence.get(session_id)
            if prior is not None and ev["sequence"] <= prior:
                res.rejected.append({"event_id": eid, "reason": "sequence_not_after_previous_batch", "detail": f"last accepted {prior}"})
                continue
            self.seen_events[eid] = d
            candidates.append((pos, ev))

        arrival = [ev["event_id"] for _, ev in candidates]
        candidates.sort(key=lambda pe: (pe[1]["sequence"], pe[0]))
        if [ev["event_id"] for _, ev in candidates] != arrival:
            res.warnings.append({"warning": "reordered_by_sequence", "session_id": session_id})
        last = None
        for _, ev in candidates:
            if last is not None and ev["sequence"] == last["sequence"]:
                res.rejected.append({"event_id": ev["event_id"], "reason": "sequence_conflict", "detail": f"sequence {ev['sequence']} already used by {last['event_id']}"})
                del self.seen_events[ev["event_id"]]
                continue
            if last is not None and ev["sequence"] > last["sequence"] + 1:
                res.warnings.append({"warning": "sequence_gap", "session_id": session_id, "after": last["sequence"], "next": ev["sequence"]})
            res.accepted.append(ev)
            last = ev
        if res.accepted:
            self.last_sequence[session_id] = res.accepted[-1]["sequence"]
        return res

    def mentor_observations(self, raw: list, session_id: str) -> IngestResult:
        res = IngestResult()
        for pos, mo in enumerate(raw):
            oid = mo.get("observation_id", f"<arrival {pos}>") if isinstance(mo, dict) else f"<arrival {pos}>"
            if not isinstance(mo, dict):
                res.rejected.append({"observation_id": oid, "reason": "not_an_object"})
                continue
            personal = [k for k in mo if PERSONAL_KEY.search(k)]
            if personal:
                res.rejected.append({"observation_id": oid, "reason": "personal_data_field", "detail": personal})
                continue
            errs = schema.validate(mo, "mentor_observation")
            if errs:
                res.rejected.append({"observation_id": oid, "reason": "schema_invalid", "detail": errs[:3]})
                continue
            if mo["session_id"] != session_id:
                res.rejected.append({"observation_id": oid, "reason": "session_mismatch"})
                continue
            act = self.catalog.experience(mo["activity_id"])
            if act is None or act["version"] != mo["activity_version"]:
                res.rejected.append({"observation_id": oid, "reason": "unknown_activity_or_version"})
                continue
            d = canonical.digest(mo)
            if oid in self.seen_mentor:
                res.ignored.append({"observation_id": oid, "reason": "duplicate_identical"}) if self.seen_mentor[oid] == d else \
                    res.rejected.append({"observation_id": oid, "reason": "conflicting_duplicate_observation_id"})
                continue
            self.seen_mentor[oid] = d
            res.accepted.append(mo)
        return res
