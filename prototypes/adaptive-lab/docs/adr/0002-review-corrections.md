# ADR 0002: Conservative evidence pipeline after independent review

- **Status:** proposed (supersedes the relevant parts of ADR 0001; owner review required)
- **Date:** 2026-12-03
- **Issues:** #3, #10 (review), #11 (shared contract), #12 (diagnostic research)

## Context

The independent review of `64f5f29` showed that the v0.1 pipeline could change the educational
record or the next activity for a synthetic learner who had acquired no new capability:
- holdout records leaked into training;
- trial lifecycle was ignored;
- repeats were treated as independent successes;
- unverified "none" was taken as independence;
- coached exposure counted as transfer;
- overrides bypassed exclusions.

## Decision

1. **Role isolation at intake.** Records are validated statelessly, then routed by the role of the
   referenced experience. Each role has its own duplicate, sequence and lifecycle state and its own
   interpreter. Exports have an evaluator view and a training view.
2. **Attempts, not events, are the unit of interpretation.** A per-session state machine across
   batches decides what is scorable. Reveals and gaps remove independent eligibility.
3. **Independence is positive provenance**, never a default. It needs a verified protocol (session
   metadata) and clean attempt events. Unknown is not verified independence.
4. **Dependence-aware support units**:
   - only first exposures of an item *structure* are pooled;
   - structural repeats and exact repeats are retained but not pooled.
5. **Per-look threshold** α_L = 0.05 / (L(L+1)) for re-checking a growing pool. It is a guard
   against chance and repeated looks, explicitly not evidence of independence or understanding.
6. **Rivals per task family**:
   - the shortcut strategies the review found are represented;
   - unresolved rivals stay visible;
   - concept ids name narrow skills, and the general claim is reported as unsupported.
7. **Chronological, cited derivations.**
   - Transfer needs an earlier-dated anchor and a novel context.
   - Retention needs a delay since any exposure.
   - Both are capped weak and cite anchor and target.
8. **One hard-eligibility function** for computed choices and mentor overrides. Exclusions are
   lifted only by revocation.
9. **Planner transparency without tuning**: evidence refs on every component, and `decision_basis`
   to disclose preference or tie decisions. Weights are unchanged.

## Alternatives considered

| Option | Why not now |
|---|---|
| Fixed pre-registered assessment windows instead of per-look spending | Cleaner inference, but needs a study design and window definitions per task family. A research decision (#12). |
| Bayesian knowledge tracing with a guess/slip model | Would hide the rival-strategy question inside parameters, and needs calibration data. |
| Treat structural repeats as fully independent | Cosmetic variation would inflate support (review finding 3). |
| Treat structural repeats as exact repeats (practice only) | Would forbid near-transfer and same-context retention checks entirely. |
| Require runtimes to send `attempt_id` now | A shared-contract change. Proposed in #11; derived locally until agreed. |
| Reject mixed-role sessions | Would lose valid training records. Splitting gives the same training result, as tested. |

## Consequences

- Labels are slower to reach `observed`. Most synthetic fixtures end at `emerging`, and every claim
  is narrow. This is intended.
- A verified-independence protocol becomes a prerequisite for any independent evidence. Defining it
  is an open research and ethics question.
- v0.1 traces and concept ids are not forward-compatible (migration notes in ASSUMPTIONS Part 3).
