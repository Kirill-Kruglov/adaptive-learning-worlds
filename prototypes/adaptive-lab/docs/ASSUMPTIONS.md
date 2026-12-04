# Assumptions, challenges and alternatives (Adaptive Lab v0.2)

This prototype implements the foundation documents and the Sprint 1 decisions as written.
**No foundational requirement was changed.** Items marked *proposal* need an owner decision.

The document has three parts, kept apart on purpose:
- **Part 1** lists implementation defects found by the independent review (Issue #10) and corrected
  in v0.2. Details and tests are in [REVIEW_RESOLUTION.md](REVIEW_RESOLUTION.md).
- **Part 2** lists the **scientific assumptions that remain unresolved**. Fixing code does not
  resolve them.
- **Part 3** lists the shared-contract proposals routed through Issue #11.

---

## Part 1 · Corrected implementation defects (summary)

| # | Defect in v0.1 | Correction in v0.2 |
|---|---|---|
| 1 | Holdout records shared ingestion state with training | Per-role namespaces after stateless validation; mixed batches split; training-only export view |
| 2 | Scoring ignored attempt boundaries, reveals, gaps and batch splits | Attempt lifecycle (`lifecycle.py`) persisting across batches; reveals make an answer unscorable; gaps make independence unverifiable |
| 3 | Repeated items counted as new independent successes; repeated checking inflated false positives | Support units (first exposure / structural repeat / exact repeat); only first exposures pooled; per-look threshold |
| 4 | Shortcut strategies not represented; ABB success retired AB rivals | Short-window and run-center rivals; rivals compared per task family; narrow concept names and claims |
| 5 | A response's own "none" asserted independence | Attempt-level provenance; `none` only under a verified protocol; unknown by default |
| 6 | Transfer/retention from context labels and file order | Chronological anchors, novelty from exposure history, retention from delay since any exposure; anchor and target cited |
| 7 | Mentor `select_next` bypassed exclusions; offline modes unchecked | One hard-eligibility check for computed choices and overrides; declared modes for offline; explicit mode transition |
| 8 | Free play and mentor reports accepted outside declared opportunities | Free play only where declared; mentor behaviour must match a declared mentor opportunity; corroboration needs a link |
| 9 | Conflict reasons used a union of sources; decisions cited no evidence | Source × direction × context matrix; every planner component carries evidence ids |
| 10 | Untagged scenario steps and Python equality let malformed input crash replay | Tagged step schema (`oneOf`); JSON-type-sensitive `const`/`enum`; IDs type-checked before role routing |
| 11 | Episode history from sorted ids; ties not disclosed as such | Chronological episodes from lifecycle; `decision_basis` states when evidence does not separate the choice |
| 12 | Ledger overlabelled "transfer" and exposed answers | `held_out_performance` vs `held_out_transfer_candidate`; evaluator and training views |

---

## Part 2 · Unresolved scientific assumptions

These remain open after v0.2. None is a claim about children, and synthetic experiments here
cannot settle any of them.

### S1. The per-look statistical threshold (Part 1, item 3)
- **What it is.** Within one context, verified first-exposure app answers for a
  concept × dimension are pooled. Each time the pool gains a session, it is re-checked ("look" L).
  `observed` requires the chance tail at look L to be ≤ α_L = 0.05 / (L (L + 1)).
- **What it guarantees.** The α_L sum to 0.05. By the union bound, a responder choosing uniformly
  at random among the displayed options reaches `observed` from one pool with probability ≤ 0.05,
  however many looks happen.
- **Exact check** (`tests/test_review_findings.py`), 2-option items re-checked after every trial:

  | Rule | 10 trials | 20 trials | 60 trials |
  |---|---|---|---|
  | v0.1 rule | 5.1% | 9.9% | 17.1% |
  | v0.2 rule | 0.0% | 0.03% | 0.05% |

- **Assumptions it depends on.**
  - Pooled attempts are conditionally independent Bernoulli trials with the declared option
    counts. Uniform guessing is the null.
  - One pool per context. Several contexts and dimensions are separate pools, and nothing
    controls error across pools.
  - A "look" is a session that adds to the pool. A different look schedule changes the realised
    error rate, but stays under the bound.
- **Limitations.**
  - It is conservative and costs power. With 2-option items, an all-correct pool needs 6 answers
    at look 1, 7 at look 2, 8 at look 3 and 10 at look 5.
  - It is uncalibrated. A validated sequential design (for example a pre-registered fixed
    assessment window) may be better. Choosing one is research (Issue #12).
  - The null is unrealistic. Real non-understanding responders are not uniform (position,
    salience, the shortcut strategies), so beating chance is a much weaker claim than it sounds.
- **What it does NOT establish.**
  - It is a sequential-testing correction against chance and repeated checking. It does not
    establish independence: that comes only from attempt provenance (S3).
  - It does not establish understanding, or which strategy produced the answers: that is S2.
  - It does not establish a general skill.

### S2. Competing explanations stay visible even when nothing can separate them
- Each task family (concept × task) keeps its own rival comparison. A rival is **ruled out** only
  by a verified independent answer that follows the rule on a trial where that rival predicts
  something else. A rival that does not apply to a trial is "not applicable", not a miss.
- **What the current catalog cannot separate** (shown in every decision as `diagnostic_gaps`):
  - AB extend/predict versus `alternate_last` (switching);
  - ABB versus `short_window`;
  - find-the-break versus `run_center`.

  These rivals stay listed as unresolved in the state, in evidence `competing_explanations` and in
  the ledger. They are never silently dropped.
- **Consequence for claims.** Concepts are named as narrow skills (`pattern.ab_alternation`,
  `pattern.abb_extension`). The general repeating-unit claim is always "not supported" (Sprint 1
  decision 1).
- **Unresolved.**
  - Which matched tasks (ABB/AAB/ABC, counterbalanced break positions, structure-mapping) would
    separate the rivals.
  - Whether mixed or conditional strategies (alternate on AB, short-window on ABB) should be
    modelled explicitly.

  Both are Issue #12.

### S3. Assistance and the meaning of "verified independence"
- An attempt is independent only if:
  - every event in it (presentation, hints, response) reports `none`;
  - nothing is missing inside it;
  - the session declares `assistance_verification: verified_protocol`.

  Otherwise it is `assisted` or `unknown`. Solo, keyboard or touch modes give no basis for
  inferring independence (agreed in Issue #11).
- **Unresolved.** What protocol could actually verify independence for a 3-year-old at home: an
  assessor present, a recorded session reviewed by an adult, or something else? In the fixtures
  the flag is a synthetic stand-in. Unlogged adult prompting can never be excluded from the data
  alone.
- Mentor reports of `none` are accepted as observer-attested and are always single-source. The
  observer could be wrong.

### S4. Item identity versus structural identity
- **Item identity** means identical content: same symbols, sequence and option order. Showing the
  same item again is a `repeat_exposure`, practice only.
- **Structural identity** means the item with its symbols renamed by first appearance, keeping the
  option order (which matters for position strategies). For example "frog lily frog lily ?
  [frog, lily]" ≡ "red blue red blue ? [red, blue]". A new surface on a known structure is a
  `structural_repeat`. It is kept, it can be a transfer or retention target, but it is **not
  pooled** as another independent success.
- **Unresolved.**
  - Whether structure should also ignore option order, distractors or sequence length.
  - Whether modality changes (sound versus picture) make a structure "new" for a young child.
  - How many structurally distinct items a family needs before pooled evidence means anything.

  The catalog has 7 structure groups shared across experiences, including one shared between a
  held-out and two training trials.

### S5. Transfer and retention have different requirements
- **Transfer (R-TRF-01)** needs three things:
  - a verified independent anchor for the same dimension, in a different context, on a strictly
    earlier day;
  - a target context with **no earlier exposure of any kind** to the concept (presentations,
    reveals, hints and unanswered items count; the target's own episode does not);
  - a target that is verified, independent and not an exact repeat.
- **Retention (R-RET-01)** needs:
  - an anchor at least `retention_gap_days` old;
  - no exposure of that concept × dimension, in any context, within the gap.

  It does **not** need a new context: delayed re-elicitation in the same context, including on
  structurally repeated items, is a retention check, not a transfer check.
- Both are capped at `weak`. They cite anchor and target observations, and inherit the target's
  competing explanations.
- **Unresolved.**
  - Training-context labels are surface features, so "near" versus "far" transfer is not modelled.
  - The 7-day gap is arbitrary. Retention scheduling is an adaptive decision (Sprint 1 decision 2)
    whose numeric defaults remain research questions.
  - Out-of-app practice between sessions is unknown.
  - Derived transfer of a narrow behaviour is not transfer of understanding (S2).

### S6. Adult observations
- **Behaviours.** Only behaviours that the activity declares a mentor opportunity for are accepted.
- **Strength.** A single-observer report is `weak`. `moderate` needs `observer_count ≥ 2` or an
  `artifact_ref`. Even then the link is only recorded; the artifact itself is never checked.
- **The adult's own interpretation** is stored and never used as evidence.
- **Unresolved.** Inter-rater reliability, expectation effects and how to calibrate adult reports
  against app evidence.

### S7. Null model, thresholds and planner weights
- The direction and strength thresholds (0.05 / 0.25), the 7-day retention gap and all planner
  points are provisional and uncalibrated.
- v0.2 changes **no** weights. The only addition is a need value for the new
  `unverified_performance` label, set equal to `inconclusive` because verified evidence is still
  missing.
- Most example decisions are still ties or preference-driven, and are now disclosed as such
  (`decision_basis`). Sensitivity analysis belongs to Issue #12.
- The screen budget is a **placeholder**. Sprint 1 makes it a caregiver/institution policy,
  supplied in the request as `screen_budget_per_day`.

### S8. Held-out evaluation
- The single held-out activity:
  - reuses a structure practiced in training (S4);
  - can be solved by switching (S2);
  - is a candidate measure only.
- A held-out result is `held_out_transfer_candidate` only with a chronologically earlier verified
  training anchor. Otherwise it is `held_out_performance`.
- **Unresolved.**
  - An independently varied, restricted test bank.
  - Counterbalanced held-out contexts and an independent assessor.
  - Pre-registered outcomes (RESEARCH_PROGRAM, Sprint 1 evaluation sequence).

### Still-valid v0.1 assumptions
- **A2.** Explanation is adult-observed only. Under Sprint 1 decision 3 it remains a dimension for
  solo learners, where it stays `unknown`, never failure.
- **A4.** Mentor-declared interest is the only interest signal, sufficient for this spike only
  (Sprint 1 decision 4).
- **A6.** Errors on many-option items are not automatically difficulty.
- **A8.** Prerequisites are soft.
- **A11.** Exploration is deterministic, via a novelty bonus.

The A7 proposal of v0.1 ("runtimes default to `none` in solo") is **withdrawn**: it encoded the
confound found in review finding 5.

---

## Part 3 · Shared-contract proposals and migration (coordinated in Issue #11)

The proposals are posted to Issue #11, and **no shared file is changed by this PR**. Everything
below is local to `prototypes/adaptive-lab/`.

| Proposal | Local implementation in v0.2 | Migration impact |
|---|---|---|
| Concept ids name narrow skills | `pattern.repeat.ab` → `pattern.ab_alternation`; `pattern.repeat.abb` → `pattern.abb_extension` | Lab fixtures and traces regenerated. External consumers of v0.1 traces must map the ids. Observation events carry no concept id, so runtime exports are unaffected. |
| Attempt / presentation instance id | Derived by the lab lifecycle (`role:session:experience#episode:trial#n`) | A runtime-provided `attempt_id` would replace derivation. Until then, the lab requires `experience_started` / `trial_presented` order. |
| Assistance `unknown` by default; independence from a verified protocol | Session metadata `assistance_verification` (`unverified` / `verified_protocol`) in the scenario fixture | Proposed as local session metadata next to observations. Pond (#7) exports would arrive as `unverified`. |
| Session metadata record | Fixture `session` object: `session_id`, `day` offset, `mode`, `assistance_verification` | No per-event timestamps. |
| Mentor corroboration fields | `observer_count`, `artifact_ref` (mentor observation schema v0.2) | v0.1 mentor records lack them and are treated as single-observer (weak). |
| Evidence / state / decision / scenario schema v0.2 | New fields: `support_unit`, `families`, `by_source_context`, `source_conflicts`, `decision_basis`, `diagnostic_gaps`, tagged steps | Lab-internal outputs; v0.1 traces are not forward-compatible and were regenerated. |
| Evaluator vs training export views | `views.training_view` | Training exports must never contain holdout ids, answers or ledgers. |

The observation envelope itself (`alw.observation.v0.1`) is unchanged.
