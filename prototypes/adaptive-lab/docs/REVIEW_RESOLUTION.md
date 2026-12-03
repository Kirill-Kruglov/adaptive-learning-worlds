# Resolution of the independent review of PR #8 (Issue #10)

Reviewed revision: `64f5f29`. Corrections: Adaptive Lab v0.2 (planner 0.2.0, interpreter 0.2.0).
The reviewer verifies the corrections independently; nothing here claims they are accepted.

**Reproduction**
- `docs/review/counterexamples_before_64f5f29.py` runs every reviewer counterexample against the
  reviewed commit. Run it from `prototypes/adaptive-lab/` of a `64f5f29` checkout.
- `docs/review/counterexamples_after.py` runs the same cases on this branch.
- `tests/test_review_findings.py` turns each counterexample into a regression test (42 tests).
  The whole suite has 104 tests.

## Finding-by-finding matrix

| # | Finding (severity) | Reviewed commit `64f5f29` (reproduced) | v0.2 behaviour | Correction | Regression tests (`tests/test_review_findings.py`) |
|---|---|---|---|---|---|
| 1 | Holdout records can change the training route (High) | Colliding holdout tap changes the decision: `music.clap_stomp_predict` → `construction.bead_string_fix` | Same decision with and without the tap; training view identical | Stateless validation first, then role routing; separate dedup, sequence and lifecycle state per role; mixed batches split; `exclude_holdout_records` filters records, not whole sessions | `F1HoldoutIsolation` (6), incl. invariance over all 8 fixtures × {clean, mixed, colliding, malformed} holdout input |
| 2 | Trial scoring ignores attempt boundaries, reveals, incomplete streams (High) | Answers after `experience_ended` score; recognition `observed` | Rejected `outside_open_episode`; recognition `unknown` | `lifecycle.py`: episodes and presentations with transitions; state persists across batches; reveal → not scored; gap inside an attempt → independence unverifiable | `F2AttemptLifecycle` (6); `test_ingest.LifecycleTest` (4) |
| 3 | One cached guess becomes five successes; repeated checks inflate false positives (High) | 5 × same guess → execution `observed`; sequential false-positive rate 9.87% by trial 20 | `inconclusive` (1 first exposure + 4 practice); per-look bound ≤ 5% (exact: 0.03% at 20 looks) | Support units `first_exposure` / `structural_repeat` / `repeat_exposure`; only first exposures pooled; α_L = 0.05 / (L(L+1)) per look | `F3DependenceAndSequentialChecks` (3), incl. exact reproduction of 9.87% and 2.07% |
| 4 | Shortcuts survive the catalog; ABB retires AB rivals (High) | Run-center gives recognition `observed/medium`; ABB results make AB `alternate_last` look refuted (5/9 in our run) | Run-center listed as unresolved; AB `alternate_last` stays `unresolved 3/3`; general claim "not supported"; decisions list `diagnostic_gaps` | Short-window and run-center rivals; per-family rival analysis; non-applicable ≠ miss; narrow concept ids and claims; `diagnostic_for` removed | `F4ShortcutsAndNarrowClaims` (2); `test_interpretation.CompetingExplanationsTest` |
| 5 | A copied response can be marked independent (High) | Assisted presentation + `none` response → recognition `observed` | `observed_with_assistance`; solo/unverified → `unverified_performance` | Attempt-level provenance; `none` only with `assistance_verification: verified_protocol`; A7 proposal withdrawn | `F5AssistanceProvenance` (4) |
| 6 | Recent coached exposure qualifies as transfer/retention (High) | Coached case: transfer `observed`, retention `emerging`; file-order case: transfer `emerging` | Both `unknown`; file-order case `unknown` plus a chronology warning | Exposure history (presentations, reveals, hints, unanswered) separate from support; transfer needs an earlier-dated anchor and a context with no prior exposure; retention needs a delay since any exposure; anchor and target refs cited; capped `weak` | `F6TransferAndRetentionProvenance` (4) |
| 7 | `select_next` defeats a hard exclusion; offline modes unchecked (High) | Target both excluded and selected; classroom → kitchen activity | Override refused ("revoke the exclusion first"); classroom → break | One `hard_eligibility()` for computed choices and overrides; declared modes for offline; explicit `proposed_mode: guided_offline` | `F7HardExclusions` (3) |
| 8 | Unsupported evidence entry points (Medium) | Free play on a scored activity → application `emerging`; `recorded_artifact` on a digital activity → explanation `observed` | Both rejected; unlinked `recorded_artifact` stays weak | Free play only in an open free-play episode; mentor behaviour must match a declared mentor opportunity; corroboration needs `observer_count ≥ 2` or `artifact_ref` | `F8ScopedEvidenceEntryPoints` (3) |
| 9 | Conflict reasons and evidence refs can mislead (Medium) | "App and adult disagree" with mentor-only directional evidence | No `resolve` claim; conflicts listed only for opposing sources | Source × direction × context matrix (`by_source_context`, `source_conflicts`); evidence ids on every planner component; `evidence_considered` = union | `F9AttributionAndReferences` (2) |
| 10 | Accepted malformed inputs abort replay (Medium) | `{"type":"plan"}` → `KeyError`; `synthetic: 1` accepted | `ScenarioError` with structured errors; non-string ids rejected as `schema_invalid` | Tagged `oneOf` step schema; JSON-type-sensitive `const`/`enum`; role routing only after type checks | `F10StructuredValidation` (3); `test_schemas` |
| 11 | Planning depends on id order and weakly differentiated scores (Medium) | Repeat penalty on `frog_lily_extend` in both orders | Penalty on the actually-last experience; cold start disclosed as `preference_or_tie` | Chronological episode history from lifecycle records; `decision_basis`; ties still recorded; screen budget flagged as a placeholder or taken from caregiver policy. **No weights tuned.** | `F11ChronologyAndDisclosure` (4) |
| 12 | Ledger can expose answers and overlabel first exposure (Medium) | "Held-out transfer evidence"; `rule_answer` in the shared trace | `held_out_performance` / `held_out_transfer_candidate`; training view has no holdout ids, answers, ledger or reserved names | Evaluator view vs `training_view`; the ledger lists practiced structures and rivals; holdout opportunity declared as execution | `F12EvaluationLedgerAndExports` (2); `test_replay.ViewTest` |

## Additional checks run before publishing

- `python3 -m unittest discover -s tests` → 104 tests OK.
- `python3 -m adaptive_lab replay-all --check` → evaluator and training traces reproducible (32 files).
- `python3 fixtures/build_scenarios.py --check` → fixtures equal generator output.
- `python3 -m adaptive_lab validate` → catalog and 8 scenarios valid.
- Mutation check (scratch copies, not committed). Each mutant made the suite fail:

  | Mutant | Failures |
  |---|---|
  | Shared role state | 5 |
  | Solo implies independence | 3 |
  | Repeats pooled | 5 |
  | Override skips eligibility | 4 |

## Corrected defects versus open science

The table above covers **implementation defects**. The **scientific assumptions that remain
unresolved** are listed separately in [ASSUMPTIONS.md Part 2](ASSUMPTIONS.md):
- S1: per-look threshold assumptions and power cost;
- S2: rivals the catalog cannot separate;
- S3: what "verified protocol" means in practice;
- S4: item versus structural identity;
- S5: transfer versus retention requirements;
- S6: adult reports;
- S7: uncalibrated weights and placeholder policies;
- S8: the held-out design.

Broader diagnostic tasks and sensitivity analysis are Issue #12. Shared-contract changes are
proposed in Issue #11 (ASSUMPTIONS Part 3); no shared file is modified by this PR.
