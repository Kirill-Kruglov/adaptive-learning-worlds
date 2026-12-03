"""Observation layer: validate raw events and mentor observations. No interpretation happens here.

Order of checks for every record (stateless first, so a rejected record never mutates state):
  1. shape and personal-data guard; schema and payload schema
  2. references: session, experience/activity and version, trial, displayed options,
     free-play support, declared mentor evidence opportunity
  3. ROLE (training / holdout) from the referenced experience; only now is any state touched
  4. per-role duplicate check, per-role sequence ordering and gaps
  5. per-role attempt lifecycle (lifecycle.py)

Training and holdout records live in separate namespaces (review finding 1): an evaluation
record can never consume a training event id, block a training sequence number, or add a gap
warning to training data. A mixed batch is split by role without losing either side.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import canonical, schema
from .catalog import Catalog
from .lifecycle import SessionLifecycle

PERSONAL_KEY = re.compile(r"(name|email|e_mail|phone|address|birth|dob|photo|image|audio|voice|location|gps|ip_addr|school|surname)", re.I)
ROLES = ("training", "holdout")
MENTOR_DIMENSION = {
    "extended_pattern_correctly": "execution", "extended_pattern_incorrectly": "execution",
    "described_rule": "explanation", "demonstrated_rule_with_gesture": "explanation",
    "found_pattern_unprompted": "application", "pointed_out_break": "recognition",
}


@dataclass
class IngestResult:
    accepted: dict = field(default_factory=lambda: {r: [] for r in ROLES})          # role -> events
    mentor: dict = field(default_factory=lambda: {r: [] for r in ROLES})            # role -> observations
    records: dict = field(default_factory=lambda: {r: [] for r in ROLES})           # role -> lifecycle records
    rejected: list = field(default_factory=list)
    ignored: list = field(default_factory=list)
    warnings: dict = field(default_factory=lambda: {r: [] for r in ROLES})


@dataclass
class _Stream:
    seen_events: dict = field(default_factory=dict)
    seen_mentor: dict = field(default_factory=dict)
    last_sequence: dict = field(default_factory=dict)
    lifecycles: dict = field(default_factory=dict)


def _personal_keys(obj, path="") -> list[str]:
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if PERSONAL_KEY.search(str(k)):
                hits.append(f"{path}{k}")
            hits += _personal_keys(v, f"{path}{k}.")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += _personal_keys(v, f"{path}{i}.")
    return hits


def _rid(rec, key, pos):
    v = rec.get(key) if isinstance(rec, dict) else None
    return v if isinstance(v, str) else f"<arrival {pos}>"


class Ingestor:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.streams = {r: _Stream() for r in ROLES}

    def role_of(self, exp_id) -> str | None:
        """Role of a referenced experience, or None if the reference is not a known id string."""
        if not isinstance(exp_id, str):
            return None
        exp = self.catalog.experience(exp_id)
        return exp["evaluation_role"] if exp else None

    # ------------------------------------------------------------------ events
    def _check_event(self, ev, pos, session_id) -> tuple[str | None, dict | None]:
        """Stateless checks. Returns (role, None) or (None, rejection)."""
        eid = _rid(ev, "event_id", pos)
        if not isinstance(ev, dict):
            return None, {"event_id": eid, "reason": "not_an_object"}
        personal = _personal_keys(ev.get("payload", {})) + [k for k in ev if PERSONAL_KEY.search(str(k))]
        if personal:
            return None, {"event_id": eid, "reason": "personal_data_field", "detail": sorted(set(personal))}
        errs = schema.validate(ev, "observation")
        if not errs:
            payload_schema = schema.load_schema("observation")["$defs"]["payloads"][ev["action"]]
            errs = schema.errors(ev["payload"], payload_schema, path="$.payload")
        if errs:
            return None, {"event_id": eid, "reason": "schema_invalid", "detail": errs[:3]}
        if ev["session_id"] != session_id:
            return None, {"event_id": eid, "reason": "session_mismatch", "detail": f"batch is {session_id}"}
        exp = self.catalog.experience(ev["experience_id"])
        if exp is None:
            return None, {"event_id": eid, "reason": "unknown_experience"}
        role = exp["evaluation_role"]      # known from here on: rejections are attributed to their role
        if exp["version"] != ev["experience_version"]:
            return None, {"event_id": eid, "reason": "unsupported_experience_version", "detail": f"catalog has {exp['version']}", "role": role}
        p = ev["payload"]
        tid = p.get("trial_id")
        trial = self.catalog.trial(ev["experience_id"], tid) if tid is not None else None
        if tid is not None and trial is None:
            return None, {"event_id": eid, "reason": "unknown_trial", "detail": tid, "role": role}
        bad = None
        if ev["action"] in ("item_placed", "prediction_submitted") and p["item"] not in trial["options"]:
            bad = p["item"]
        elif ev["action"] == "item_selected" and not 0 <= p["index"] < len(trial["options"]):
            bad = p["index"]
        elif ev["action"] == "free_sequence_built":
            free = [t for t in exp["trials"] if t["task"] == "free_build"]
            if not free:
                return None, {"event_id": eid, "reason": "free_play_not_offered_by_experience", "role": role}
            palette = set(free[0]["options"])
            bad = next((x for x in p["items"] if x not in palette), None)
        if bad is not None:
            return None, {"event_id": eid, "reason": "response_not_in_options", "detail": str(bad), "role": role}
        return role, None

    def session(self, raw_events: list, raw_mentor: list, session_id: str, day: int) -> IngestResult:
        res = IngestResult()
        by_role: dict[str, list] = {r: [] for r in ROLES}
        for pos, ev in enumerate(raw_events):
            role, rej = self._check_event(ev, pos, session_id)
            if rej:
                res.rejected.append(rej)
            else:
                by_role[role].append((pos, ev))
        for role in ROLES:
            self._events_for_role(role, by_role[role], session_id, day, res)
        self._mentor(raw_mentor, session_id, res)
        return res

    def _events_for_role(self, role, candidates, session_id, day, res: IngestResult) -> None:
        st = self.streams[role]
        kept, batch = [], {}
        for pos, ev in candidates:
            eid, d = ev["event_id"], canonical.digest(ev)
            known = st.seen_events.get(eid, batch.get(eid))
            if known is not None:
                if known == d:
                    res.ignored.append({"event_id": eid, "reason": "duplicate_identical", "role": role})
                else:
                    res.rejected.append({"event_id": eid, "reason": "conflicting_duplicate_event_id", "role": role})
                continue
            prior = st.last_sequence.get(session_id)
            if prior is not None and ev["sequence"] <= prior:
                res.rejected.append({"event_id": eid, "reason": "sequence_not_after_previous_batch", "detail": f"last accepted {prior}", "role": role})
                continue
            batch[eid] = d
            kept.append((pos, ev))
        arrival = [ev["event_id"] for _, ev in kept]
        kept.sort(key=lambda pe: (pe[1]["sequence"], pe[0]))
        if [ev["event_id"] for _, ev in kept] != arrival:
            res.warnings[role].append({"warning": "reordered_by_sequence", "session_id": session_id})
        lc = st.lifecycles.setdefault(session_id, SessionLifecycle(role, session_id, self.catalog))
        last = None
        for _, ev in kept:
            if last is not None and ev["sequence"] == last["sequence"]:
                res.rejected.append({"event_id": ev["event_id"], "reason": "sequence_conflict",
                                     "detail": f"sequence {ev['sequence']} already used by {last['event_id']}", "role": role})
                continue
            prev = last["sequence"] if last is not None else st.last_sequence.get(session_id)
            if prev is not None and ev["sequence"] > prev + 1:
                res.warnings[role].append({"warning": "sequence_gap", "session_id": session_id, "after": prev, "next": ev["sequence"]})
            st.seen_events[ev["event_id"]] = canonical.digest(ev)
            st.last_sequence[session_id] = ev["sequence"]
            last = ev
            records, reason = lc.feed(ev, day)
            if reason:
                res.rejected.append({"event_id": ev["event_id"], "reason": reason, "role": role})
                continue
            res.accepted[role].append(ev)
            res.records[role] += records

    # ------------------------------------------------------------------ mentor
    def _mentor(self, raw: list, session_id: str, res: IngestResult) -> None:
        for pos, mo in enumerate(raw):
            oid = _rid(mo, "observation_id", pos)
            if not isinstance(mo, dict):
                res.rejected.append({"observation_id": oid, "reason": "not_an_object"})
                continue
            personal = [k for k in mo if PERSONAL_KEY.search(str(k))]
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
            if act is None:
                res.rejected.append({"observation_id": oid, "reason": "unknown_activity_or_version"})
                continue
            role = act["evaluation_role"]
            if act["version"] != mo["activity_version"]:
                res.rejected.append({"observation_id": oid, "reason": "unknown_activity_or_version", "role": role})
                continue
            dim = MENTOR_DIMENSION.get(mo["observed_behavior"])
            declared = {(o["concept_id"], o["dimension"]) for o in act["evidence_opportunities"] if o["source"] == "mentor"}
            if not any(o["source"] == "mentor" for o in act["evidence_opportunities"]):
                res.rejected.append({"observation_id": oid, "reason": "activity_has_no_mentor_evidence_opportunity", "role": role})
                continue
            if dim is not None and (act["objectives"][0], dim) not in declared:
                res.rejected.append({"observation_id": oid, "reason": "behavior_not_declared_for_activity", "detail": dim, "role": role})
                continue
            st = self.streams[role]
            d = canonical.digest(mo)
            if oid in st.seen_mentor:
                if st.seen_mentor[oid] == d:
                    res.ignored.append({"observation_id": oid, "reason": "duplicate_identical", "role": role})
                else:
                    res.rejected.append({"observation_id": oid, "reason": "conflicting_duplicate_observation_id", "role": role})
                continue
            st.seen_mentor[oid] = d
            res.mentor[role].append(mo)
