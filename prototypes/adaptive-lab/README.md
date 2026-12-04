# Adaptive Lab — Prototype B (Issue #3)

An auditable adaptation loop over **synthetic** observations. It shows how raw events become
uncertain, context-dependent evidence, and how a deterministic rule planner picks the next experience
with explicit reasons. **It does not show that anyone learns anything.** All learners, sessions and
observations are invented, and no result here is a claim about pedagogical efficacy.

- Python 3.12, standard library only. No LLM, no network, no external packages.
- Owns `prototypes/adaptive-lab/` only (AGENTS.md).
- The observation envelope (`alw.observation.v0.1`) follows the provisional contract in AGENTS.md.
- **v0.2** corrects the 12 findings of the independent review (Issue #10); see
  [docs/REVIEW_RESOLUTION.md](docs/REVIEW_RESOLUTION.md).

## Run

From `prototypes/adaptive-lab/`:

```bash
python3 -m adaptive_lab validate                                                # schemas, catalog, fixtures
python3 -m adaptive_lab replay fixtures/scenarios/success.json                  # training view (shareable)
python3 -m adaptive_lab replay fixtures/scenarios/success.json --view evaluator # incl. held-out ledger
python3 -m adaptive_lab replay-all --check                                      # committed traces == fresh replay
python3 -m unittest discover -s tests                                           # 104 tests
python3 fixtures/build_scenarios.py --check                                     # fixtures == generator output
python3 docs/review/counterexamples_after.py                                    # review counterexamples, v0.2
```

To regenerate after an intentional change, run `python3 fixtures/build_scenarios.py` and
`python3 -m adaptive_lab replay-all`, then review the diff.

## Three layers, kept apart

| Layer | Question | Produced by | Never contains |
|---|---|---|---|
| **1 · Observed** | What happened? | `ingest.py` validates records and routes them by role (training / holdout) before touching any state. `lifecycle.py` enforces episode → presentation → hint/reveal → response order across batches. | correctness, scores, inferred mastery, personal data |
| **2 · Interpreted** | What might it mean? | `interpret.py`: versioned rules turn **attempts** into evidence with direction, strength, assistance provenance, support unit and competing explanations. `state.py` aggregates per concept × dimension and keeps rivals per task family. | a single mastery score, probabilities of knowing, a general-skill claim |
| **3 · Decided** | What do we offer next, and why? | `planner.py`: one hard-eligibility check; soft components each citing evidence ids; disclosure when evidence does not separate the choice | hidden factors; inputs not in the trace |

### Views
- **Evaluator view** (`*.trace.json/.md`): includes the held-out evaluation ledger, held-out outcomes
  and reserved activity names. Assessor-only.
- **Training view** (`*.training.json/.md`, the CLI default): `views.training_view` removes all of
  that. This is what a caregiver-facing or training export may contain.

### Scenarios (`traces/`)

| Scenario | Shows |
|---|---|
| [success](traces/success.training.md) | verified first exposures; transfer only to genuinely new contexts; an adult-observed explanation; retention after 10 days without exposure (structural repeats, same context); narrow claims with open rivals |
| [difficulty](traces/difficulty.training.md) | errors kept context-specific; an alternative presentation; assisted and unverified success kept apart |
| [uncertainty](traces/uncertainty.training.md) | one answer then exit, exploratory taps, a position preference that fits better than the rule, and repeated items treated as practice |
| [contradiction](traces/contradiction.training.md) | app support and an adult's contrary report retained as `context_dependent`, with source attribution |
| [mentor_override](traces/mentor_override.training.md) | exclusion, selection, a refused reserved selection, revocation |
| [pathway_a](traces/pathway_a.training.md) / [pathway_b](traces/pathway_b.training.md) | two routes to comparable evidence |
| [invalid_events](traces/invalid_events.training.md) | malformed, duplicate, out-of-order, gapped, personal-data and lifecycle-violating input |

## Model in one page

**Concepts** are named as narrow skills:
- `pattern.ab_alternation`: continue and recognize an AB alternation;
- `pattern.abb_extension`: continue an ABB pattern.

General repeating-unit understanding is **not supported** by this catalog (Sprint 1 decision 1) and
the state says so for every learner.

**Experiences** (14 drafts):
- AB tasks in nature, music and construction (extend → execution, predict → prediction,
  find-the-break → recognition, free play → application);
- two adult-observed offline activities;
- two ABB tasks;
- one held-out activity.

Correctness is computed from the specification, never from a runtime flag.

**Attempts and evidence**
- Only answers inside their own open presentation are scored. Answers given after the outcome was
  revealed are not.
- **Assistance.** An attempt is independent only if every event in it says `none`, nothing is
  missing, and the session runs under a verified protocol. Otherwise it is `assisted` or `unknown`.
- **Support units.**

  | Unit | Meaning | Pooled? |
  |---|---|---|
  | `first_exposure` | the item's structure was never presented before | yes |
  | `structural_repeat` | same structure, new symbols or context | no; can be a transfer or retention target |
  | `repeat_exposure` | the identical item again | no; practice history |

- **Pooling.** Verified first-exposure answers are pooled per context. The pool is re-checked each
  session against α_L = 0.05 / (L(L+1)). See ASSUMPTIONS S1 for what this does and does not show.
- **Rivals.** Each task family compares the rule with rival strategies: position, repeat-last,
  switching, short-window, run-center. A rival is ruled out only by a verified independent answer
  that separates it from the rule. Rivals the catalog cannot separate remain listed, and decisions
  report them as `diagnostic_gaps`.
- **Transfer** needs an earlier-dated anchor and a context with no prior exposure.
- **Retention** needs a delay since any exposure, not a new context.

  Both are capped at `weak` and cite anchor and target.

**Learner state.** Per concept × dimension, one of: `unknown`, `inconclusive`,
`unverified_performance`, `emerging`, `observed`, `observed_with_assistance`, `difficulty_observed`,
`context_dependent` or `mixed`. Confidence is at most `medium`. The state also keeps a
source × context matrix and source conflicts.

**Planner.**
- **Hard eligibility:** reserved activities, mentor exclusions (revocation required), age,
  declared modes (offline included), adult availability, screen budget. The budget is a
  caregiver/institution policy in the request; otherwise a flagged placeholder.
- **Soft components:** each cites evidence ids.
- **Disclosure:** `decision_basis` says whether evidence, or a preference or the tie-break,
  decided. Weights are unchanged from v0.1, apart from one value for the new label.

## Layout

```
adaptive_lab/        ingest · lifecycle · interpret · strategies · state · planner · replay · views · render · cli · schema
schemas/             JSON Schema (2020-12 subset): observation v0.1, mentor_observation v0.2, concept, experience,
                     evidence v0.2, learner_state v0.2, decision v0.2, scenario v0.2 (tagged steps)
content/             concepts, 14 experience specs, planner_config (provisional weights)
fixtures/            build_scenarios.py (generator) · scenarios/*.json · integration/pond_runtime_sample.json
traces/              evaluator (*.trace.*) and training (*.training.*) views, reproducible
tests/               unittest suite (104), incl. test_review_findings.py (one class per review finding)
docs/                ASSUMPTIONS · REVIEW_RESOLUTION · INTEGRATION_ISSUE_2 · adr/ · review/ (before/after harness)
```

## Known limitations

- **Synthetic only.** The tests check internal consistency, not validity.
- **Uncalibrated.** Thresholds, the per-look rule and planner weights are uncalibrated. Most example
  decisions are ties or preference-driven, and are disclosed as such.
- **Unseparated rivals.** The catalog cannot separate key rivals (switching on AB, short-window on
  ABB, run-center on find-the-break), so every claim is narrow. Diagnostic task design is Issue #12.
- **Synthetic verification.** "Verified protocol" is a synthetic flag here. How to verify
  independence for young children is open.
- **Weak holdout.** One held-out activity reuses a practiced structure and is solvable by switching.
- **Not a service.** No persistence, consent, deletion/export or access control.

See [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md) (Part 2: unresolved scientific assumptions; Part 3:
shared-contract proposals for Issue #11), [ADR 0002](docs/adr/0002-review-corrections.md) and
[docs/INTEGRATION_ISSUE_2.md](docs/INTEGRATION_ISSUE_2.md).

## Provenance

Code, content and fixtures were written with AI assistance (Claude) for Issues #3 and #10. They are
unreviewed drafts (`review_state: draft_unreviewed`), contain no assets, and use only synthetic data.
