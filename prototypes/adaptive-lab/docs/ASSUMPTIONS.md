# Assumptions, challenges and alternatives (Adaptive Lab v0.1)

This prototype implements the foundation documents as written. Where an assumption looks weak, it is
challenged here with alternatives. **No foundational requirement was changed.** Every item marked
*proposal* needs an owner decision.

## A. Challenged assumptions

### A1. "Recognize and extend an alternating pattern" cannot be identified on its own
On every AB trial in the catalog, a learner who simply "switches to the other item" gives exactly the
rule's answer (asserted in `tests/test_interpretation.py::test_ab_trials_cannot_separate_rule_from_switching`). AB success therefore cannot tell
*understands a repeating unit* from *alternates by habit*. For the stated objective, alternation is
enough, but any claim of a "pattern idea" or of transfer to other patterns is unsupported.
- **Done here:** a related objective `pattern.repeat.abb` whose trials separate the two. The planner
  marks ABB tasks as `diagnostic_for` AB and prefers them while "switch" remains as good an explanation as
  the rule.
- **Alternatives:** (a) redefine the objective as "repeating units (AB, ABB, AAB)"; (b) keep AB but never
  report AB evidence as evidence of pattern *understanding*; (c) add "what came before?" and gap-filling
  trials. *Proposal:* (b) now, (a) for the curriculum review.

### A2. Not all seven dimensions are observable in an app for ages 2–4
- **Explanation:** a 3-year-old cannot be asked "why?" reliably in-app. Here explanation comes only from
  an adult's structured observation, so a solo learner's explanation stays `unknown` forever.
  Coverage logic must not treat that as a gap the child must close, or solo use would be penalised. The
  planner adds an `adult_only` bonus only when an adult is actually present.
- **Independent application:** free play only weakly identifies it. A child who alternates may be copying
  an earlier screen. Free-play evidence is capped at `weak`.
- **Retention:** needs real elapsed time. Fixtures use synthetic day offsets.
- *Alternative:* in-app "show me" construction tasks as an explanation proxy. Rejected for now: it
  conflates explanation with execution.

### A3. "Transfer" depends on what counts as a different context
Context labels (nature, music, construction) are surface features. Music changes modality (sound
versus sight), but block towers and pond rows are both visual left-to-right rows. Two meanings are kept
apart here:
- **Training transfer** (`R-TRF-01`): first evidence in a new context after independent support
  elsewhere. The planner may use it.
- **Held-out transfer:** evidence from the reserved laundry activity. It goes to an evaluation ledger the
  planner never reads, as the issue requires.

*Alternatives:* require a modality change for transfer; measure transfer only on held-out tasks; rate
contexts on structural distance. *Proposal:* add a `structural_features` field to experiences before
any transfer claim.

### A4. Interest inferred from behaviour is confounded
Repeated choice of a context can reflect novelty, ease, adult choice, audio salience or habit. This
prototype uses only **mentor-declared** interests, worth +1 point. A novelty bonus also keeps interest
from becoming a silo, so an unmet need elsewhere always outweighs interest (tested).
*Alternative:* observed voluntary re-entry as an interest signal, shown separately and never as fact.

### A5. Labels instead of probabilities, but with a null-model check
LEARNER_MODEL asks for labels until calibration exists. The interpreter still computes an exact
chance-level tail probability for each group of trials. It is used only to decide direction and
strength, and it is printed in every evidence item. It is **not** a probability that the learner knows
anything. It also assumes uniformly random answers, which real children do not give. The thresholds
(0.05 and 0.25) are design choices.
*Alternatives:* Bayesian Knowledge Tracing or IRT once independent calibration data exist
(ADAPTIVE_ENGINE lists them as later research candidates).

### A6. Errors are not automatically evidence of difficulty
Missing a 1-in-6 "find the break" item twice is what chance predicts (lower tail 0.69). The
interpreter calls that `inconclusive`, not difficulty. Tasks with many options give strong evidence when
answered right and weak evidence when answered wrong. Two-option tasks are the reverse. Task designers
need this trade-off in front of them.

### A7. Unknown assistance is not independence
When the runtime cannot tell whether an adult helped (`assistance: unknown`, typical in co-play), support
is kept but capped at `emerging`, and it cannot trigger transfer or retention.
*Alternatives:* treat unknown as independent (inflates) or as assisted (deflates). *Proposal for
Issue #2:* runtimes default to `unknown` in co-play and `none` only in solo mode.

### A8. Prerequisites are soft
An unevidenced prerequisite lowers priority (−3). It never blocks and never labels, because `unknown`
is not failure. *Alternative:* hard gating, which would contradict LEARNER_MODEL for learners with
little data.

### A9. Adult opinions are stored, never used as evidence
`mentor_interpretation` ("she clearly understands patterns") is kept for human review but never
becomes evidence (HUMAN_MENTOR: distinguish observation from interpretation). Only the structured
`observed_behavior` is interpreted, and single-observer reports are `weak`.

### A10. One holdout is not an evaluation
A single held-out activity in one context is too small, and it can leak:
- through adults who see results and practise the same thing at home;
- through surface similarity between the holdout and training contexts.

*Alternatives:* rotate held-out contexts across learners (counterbalancing); use independent assessors;
use delayed held-out tasks; pre-register outcomes (RESEARCH_PROGRAM).

### A11. Deterministic exploration
ADAPTIVE_ENGINE asks the planner to "periodically explore novel contexts". Here that is a deterministic
novelty bonus, not randomness, so every decision replays exactly. *Alternative:* seeded randomness with
the seed in the trace. It is auditable too, but harder to review by reading.

## B. Fixed policies that could reasonably be different

| Topic | Choice here | Alternatives |
|---|---|---|
| Out-of-order arrival | sort by `sequence`, warn | reject; buffer with timeout |
| Same sequence twice | reject the later arrival | keep both, flag the session |
| Sequence gap | accept, flag the session `possible_missing_events` | reject the session |
| Duplicate `event_id`, same content | ignore (idempotent) | count re-deliveries |
| Duplicate `event_id`, different content | reject the newcomer | quarantine both |
| Several answers to one trial | score the first, flag `revised_response` | score the last |
| Prediction after reveal | not scored as prediction | score as execution |
| Personal-data detection | key-name patterns; responses must be displayed options | allow-list payload keys only (stricter) |
| Retention gap | 7 days | spaced schedule per age |
| Screen budget | 3 digital episodes per day | from paediatric guidance; per-session minutes |
| Tie-break | more foundational objective, then id | least recently used context; seeded random |

## C. Proposed shared-contract changes (need coordination; not adopted unilaterally)

1. **Version marker.** The AGENTS.md envelope asks for "versioned JSON observations" but names no
   field. This prototype adds `"schema": "alw.observation.v0.1"`. *Proposal:* adopt this field name in
   the shared contract.
2. **Time without timestamps.** Retention needs elapsed days, but per-event wall-clock times add
   privacy risk. Here time comes from a per-session record (`session_id`, `day` offset, `mode`) kept
   outside the event envelope. *Proposal:* a session-metadata record next to observations; no
   timestamps on events.
3. **Trial-level actions.** Interpretation needs `trial_presented`, a response (`item_placed`,
   `item_selected`, `prediction_submitted`) and `outcome_revealed`, so the lab can tell a prediction from
   a reaction. See [INTEGRATION_ISSUE_2.md](INTEGRATION_ISSUE_2.md).
4. **No correctness from runtimes.** Runtimes report what was done. Adaptive Lab computes correctness
   from the versioned experience specification. A test enforces that fixtures contain no
   `correct`/`score`/`mastery` payload fields.

## D. Open questions for the owner

- Should AB evidence be reported as alternation only (A1 b), or should the objective be widened (A1 a)?
- Who sets the screen budget and retention schedules, and from which guidance?
- Should explanation be in the coverage target for solo learners at all?
- Is mentor-declared interest acceptable as the only interest signal for the MVP?
- What evaluation design (counterbalanced holdouts, independent assessor) is acceptable before any
  pilot? It needs ethics and consent review (SAFETY_AND_PRIVACY).
