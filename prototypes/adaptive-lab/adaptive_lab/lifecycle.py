"""Attempt lifecycle (review of PR #8, finding 2).

A response is only scorable inside the presentation it answers, inside an open episode of the
same experience. The state machine below is kept per (role, session) and survives across
batches, so a presentation and its response may arrive in different deliveries.

  experience_started   opens an episode (a still-open episode is closed as "superseded")
  trial_presented      opens a presentation (attempt) for that trial; a still-open presentation of
                       the same trial closes as unanswered ("re_presented")
  hint_shown           must belong to the open presentation of that trial
  outcome_revealed     must belong to the open presentation; marks the answer as visible
  response             must match the task and an open presentation of that trial; the first
                       response closes the attempt for scoring; later ones are revisions
  free_sequence_built  only inside an open episode of an experience that declares free play
  experience_ended     closes the episode; unanswered presentations close as "no_response"
  object_tapped        exploration: allowed anywhere, never evidence

Events that violate the lifecycle are rejected with a reason. A sequence gap inside an open
attempt marks the attempt `gap_within_attempt`: help or a reveal may have been lost, so the
attempt cannot count as verified independent evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field

RESPONSE_FOR_TASK = {"extend": "item_placed", "predict": "prediction_submitted", "find_break": "item_selected"}
RESPONSE_ACTIONS = set(RESPONSE_FOR_TASK.values())


@dataclass
class OpenAttempt:
    attempt_id: str
    trial_id: str
    episode_no: int
    presentation_ref: str
    presentation_seq: int
    day: int
    assistance_values: list = field(default_factory=list)
    hint_refs: list = field(default_factory=list)
    reveal_ref: str | None = None
    gap: bool = False
    answered: bool = False
    response_ref: str | None = None


class SessionLifecycle:
    def __init__(self, role: str, session_id: str, catalog):
        self.role, self.session_id, self.catalog = role, session_id, catalog
        self.episode = None                  # {"experience_id", "episode_no"}
        self.episode_counts: dict[str, int] = {}
        self.presentation_counts: dict[tuple, int] = {}
        self.open: dict[str, OpenAttempt] = {}
        self.last_seq: int | None = None

    # -------------------------------------------------------------- helpers
    def _close_unanswered(self, att: OpenAttempt, closed_by: str, day: int) -> list[tuple]:
        if att.answered:
            return []
        return [("attempt", self._record(att, None, closed_by, day))]

    def _record(self, att: OpenAttempt, response: dict | None, closed_by: str, day: int) -> dict:
        exp_id = self.episode["experience_id"]
        return {
            "attempt_id": att.attempt_id, "role": self.role, "session_id": self.session_id,
            "experience_id": exp_id, "episode_no": att.episode_no, "trial_id": att.trial_id,
            "day": day, "presentation_ref": att.presentation_ref, "presentation_seq": att.presentation_seq,
            "hint_refs": list(att.hint_refs), "reveal_ref": att.reveal_ref,
            "revealed_before_response": att.reveal_ref is not None and response is not None,
            "gap_within_attempt": att.gap, "assistance_values": list(att.assistance_values),
            "response": response, "closed_by": closed_by,
        }

    def _close_episode(self, reason: str, day: int) -> list[tuple]:
        out = []
        for tid in sorted(self.open):
            out += self._close_unanswered(self.open[tid], f"episode_{reason}", day)
        self.open.clear()
        if self.episode:
            out.append(("episode_closed", {**self.episode, "reason": reason}))
        self.episode = None
        return out

    # -------------------------------------------------------------- main
    def feed(self, ev: dict, day: int) -> tuple[list[tuple], str | None]:
        """Returns (records, rejection_reason). Records are ("attempt"|"revision"|"episode"|
        "episode_closed"|"free_play"|"exploration", payload)."""
        seq = ev["sequence"]
        if self.last_seq is not None and seq > self.last_seq + 1:
            for att in self.open.values():
                att.gap = True
        self.last_seq = seq if self.last_seq is None else max(self.last_seq, seq)
        action, exp_id, p = ev["action"], ev["experience_id"], ev["payload"]
        exp = self.catalog.experience(exp_id)

        if action == "object_tapped":
            return [("exploration", {"ref": ev["event_id"], "experience_id": exp_id})], None
        if action == "experience_started":
            out = self._close_episode("superseded", day) if self.episode else []
            n = self.episode_counts.get(exp_id, 0) + 1
            self.episode_counts[exp_id] = n
            self.episode = {"experience_id": exp_id, "episode_no": n, "start_ref": ev["event_id"],
                            "start_seq": seq, "day": day, "session_id": self.session_id}
            return out + [("episode", dict(self.episode))], None
        if self.episode is None or self.episode["experience_id"] != exp_id:
            return [], "outside_open_episode"
        if action == "experience_ended":
            return self._close_episode(p["reason"], day), None
        if action == "free_sequence_built":
            if not any(t["task"] == "free_build" for t in exp["trials"]):
                return [], "free_play_not_offered_by_experience"
            return [("free_play", {"ref": ev["event_id"], "experience_id": exp_id, "episode_no": self.episode["episode_no"],
                                   "items": p["items"], "assistance": ev["assistance"], "day": day})], None

        tid = p["trial_id"]
        trial = self.catalog.trial(exp_id, tid)
        if action == "trial_presented":
            out = []
            if tid in self.open:
                out += self._close_unanswered(self.open.pop(tid), "re_presented", day)
            key = (exp_id, self.episode["episode_no"], tid)
            k = self.presentation_counts.get(key, 0) + 1
            self.presentation_counts[key] = k
            self.open[tid] = OpenAttempt(
                attempt_id=f"{self.role}:{self.session_id}:{exp_id}#{self.episode['episode_no']}:{tid}#{k}",
                trial_id=tid, episode_no=self.episode["episode_no"], presentation_ref=ev["event_id"],
                presentation_seq=seq, day=day, assistance_values=[ev["assistance"]])
            return out, None
        att = self.open.get(tid)
        if att is None:
            return [], {"hint_shown": "hint_without_open_presentation", "outcome_revealed": "reveal_without_open_presentation"}.get(
                action, "response_without_open_presentation")
        if action == "hint_shown":
            att.hint_refs.append(ev["event_id"])
            att.assistance_values.append("assisted")
            return [], None
        if action == "outcome_revealed":
            att.reveal_ref = att.reveal_ref or ev["event_id"]
            return [], None
        if action in RESPONSE_ACTIONS:
            if RESPONSE_FOR_TASK.get(trial["task"]) != action:
                return [], "response_action_does_not_match_task"
            answer = p["item"] if trial["task"] != "find_break" else trial["options"][p["index"]]
            if att.answered:
                return [("revision", {"attempt_id": att.attempt_id, "ref": ev["event_id"], "answer": answer})], None
            att.answered = True
            att.response_ref = ev["event_id"]
            att.assistance_values.append(ev["assistance"])
            response = {"ref": ev["event_id"], "answer": answer, "seq": seq}
            return [("attempt", self._record(att, response, "response", day))], None
        return [], "unsupported_action"
