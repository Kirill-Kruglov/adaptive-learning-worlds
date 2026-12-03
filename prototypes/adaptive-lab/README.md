# Adaptive Lab — Prototype B (Issue #3)

An auditable adaptation loop over **synthetic** observations. It shows how raw events become
uncertain, context-dependent evidence, and how a deterministic rule planner picks the next experience
with explicit reasons. **It does not show that anyone learns anything.** All learners, sessions and
observations are invented, and no result here is a claim about pedagogical efficacy.

- Python 3.12, standard library only. No LLM, no network, no external packages.
- Owns `prototypes/adaptive-lab/` only (AGENTS.md).
- The observation envelope follows the provisional interoperability contract in AGENTS.md.

## Run

From `prototypes/adaptive-lab/`:

```bash
python3 -m adaptive_lab validate                                  # schemas, catalog, fixtures
python3 -m adaptive_lab replay fixtures/scenarios/success.json    # Markdown trace to stdout
python3 -m adaptive_lab replay-all --check                        # committed traces == fresh replay
python3 -m unittest discover -s tests                             # 56 tests
python3 fixtures/build_scenarios.py --check                       # fixtures == generator output
```

To regenerate fixtures or traces after an intentional change, run `python3 fixtures/build_scenarios.py`
and `python3 -m adaptive_lab replay-all`, then review the diff.

## Three layers, kept apart

| Layer | Question | Produced by | Never contains |
|---|---|---|---|
| **1 · Observed** | What happened? | `ingest.py`: validates raw runtime events and structured mentor observations | correctness, scores, inferred mastery, personal data |
| **2 · Interpreted** | What might it mean? | `interpret.py`: versioned rules (`R-EXT-01` …) produce evidence items with direction, strength, assistance, context, source and *competing explanations*. `state.py` aggregates them into per-dimension labels. | a single mastery score, fabricated probabilities |
| **3 · Decided** | What do we offer next, and why? | `planner.py`: deterministic rules with every point and exclusion recorded | hidden factors; any input not in the trace |

Each trace step shows these layers separately. See [`traces/`](traces/), where every scenario has a
`.trace.json` for machines and a `.trace.md` for reading:

| Scenario | Shows |
|---|---|
| [success](traces/success.trace.md) | independent success, a diagnostic ABB task, a new context (transfer), an offline explanation, retention after 8 days, and a held-out check the planner never sees |
| [difficulty](traces/difficulty.trace.md) | errors kept context-specific (no "cannot" label); an alternative presentation instead of repetition; assisted success kept apart; an adult's opinion stored but not used as evidence |
| [uncertainty](traces/uncertainty.trace.md) | one answer then exit, exploratory taps, a position preference that explains answers better than the rule, and diagnostic choices |
| [contradiction](traces/contradiction.trace.md) | app success and an adult's contrary report both retained as `context_dependent` |
| [mentor_override](traces/mentor_override.trace.md) | exclusion, selection, a refused held-out selection and a revocation, each beside the planner's own choice |
| [pathway_a](traces/pathway_a.trace.md) / [pathway_b](traces/pathway_b.trace.md) | two different routes (nature→music, construction→home) to the same evidence state |
| [invalid_events](traces/invalid_events.trace.md) | malformed, duplicate, out-of-order, gapped and personal-data input; a prediction made after the reveal |

## Model in one page

**Concepts** (`content/concepts.json`): `pattern.repeat.ab` (recognize and extend an alternating
pattern, all seven dimensions) and the related `pattern.repeat.abb`. The ABB concept is a separate
objective and also a diagnostic for AB (see "Challenged assumptions").

**Experiences** (`content/experiences/`, 14 drafts): AB tasks in nature, music and construction
(extend → execution, predict → prediction, find-the-break → recognition, free play → application);
two offline activities observed by an adult (execution, explanation, recognition, application); two
ABB tasks; and one **held-out** activity in a context (laundry) that no training experience uses. Trials
are declared in the specification with options in display order. Adaptive Lab computes correctness
from the specification, never from a runtime "correct" flag.

**Evidence** compares *k* rule-consistent answers with a uniform-random null model (exact
Poisson-binomial tail). That is a chance check, not a probability of mastery. Each item lists the
explanations it cannot exclude: chance, "always picks the first option", "repeats the last item",
"switches to the other item", adult or hint help, an exploratory change of answer. Derived rules add
**transfer** (first evidence in a context new for the concept, after independent support elsewhere) and
**retention** (evidence ≥ 7 days after the last independent support).

**Learner state** (`state.py`): for each concept × dimension, one of `unknown`, `inconclusive`,
`emerging`, `observed`, `observed_with_assistance`, `difficulty_observed`, `context_dependent` or `mixed`,
with confidence `none`/`low`/`medium` (no `high` until calibration). It also keeps a breakdown by context
and source, and records how well each response strategy fits the learner's answers. `unknown` means no
evidence. It never means failure.

**Planner** (`planner.py`, weights in `content/planner_config.json`):
- **Hard constraints,** each with a reason: the held-out activity is reserved; mentor exclusions; age
  guidance; mode and adult availability; a daily screen budget.
- **Soft rules,** each recorded as points: need from under-evidenced dimensions; diagnostic value
  against competing explanations; an alternative representation after difficulty; no blind
  repetition; transfer to new contexts; retention checks; declared interest (+1 only); novelty;
  soft prerequisites; off-screen activities and adult-only dimensions when an adult is present;
  resolving app-vs-adult disagreements.
- **Ties:** the more foundational objective wins, then experience id. Ties are recorded.
- **Mentor overrides** keep the planner's own choice in `computed_choice`. They cannot breach
  hard constraints such as the holdout.

**Held-out evaluation:** evidence from holdout experiences goes to a separate ledger (`evaluation`
in the trace). A test shows the planner's decisions and the learner state are byte-identical with
and without the holdout sessions.

## Layout

```
adaptive_lab/        ingest · interpret · strategies · state · planner · replay · render · cli · schema (stdlib validator)
schemas/             JSON Schema (2020-12 subset): observation, mentor_observation, concept, experience, evidence,
                     learner_state, decision, scenario
content/             concepts, 14 experience specs, planner_config (provisional weights)
fixtures/            build_scenarios.py (generator) · scenarios/*.json (synthetic learners)
                     integration/pond_runtime_sample.json (proposed fixture for Issue #2)
traces/              reproducible example traces (.json + .md)
tests/               unittest suite (56 tests)
docs/                ASSUMPTIONS.md · INTEGRATION_ISSUE_2.md · adr/0001-…
```

## Known limitations

- **Synthetic only.** Fixtures encode the behaviours the rules are designed to detect, so the tests
  show internal consistency, not validity. No claim about children or learning follows from them.
- **Uncalibrated weights.** Planner points and evidence thresholds (p ≤ 0.05 / 0.25 under the null
  model; a 7-day retention gap) are provisional. 16 of the 23 example decisions were settled by the
  tie-break, so the current scoring has low resolution. A sensitivity analysis is the obvious next step.
- **Unrealistic null model.** The uniform-random model ignores real response tendencies (position,
  salience, motor ease). For free play it is far too optimistic, which is why free-play evidence is
  capped at `weak`.
- **Sparse competing explanations.** There are only four response strategies. Others, such as
  imitation of an adult, misclick or fatigue, appear only as text.
- **Fragile mentor input.** Mentor observations are single structured behaviours. Their free-text
  fields are length-limited but cannot be checked for personal data automatically.
- **Narrow holdout.** One held-out activity in one context is too small for any real evaluation.
  Holdout sessions also sit outside the planner's screen-time accounting.
- **Small catalog.** Two concepts, so curriculum coverage is shown only between AB and ABB. Research
  capabilities (LEARNER_MODEL) are not modelled yet.
- **No persistence, consent, deletion/export or access control.** It is a replay tool, not a service.

See [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md) for the challenged assumptions and alternatives,
[docs/adr/0001-evidence-pipeline-and-rule-planner.md](docs/adr/0001-evidence-pipeline-and-rule-planner.md)
for the architecture decision, and [docs/INTEGRATION_ISSUE_2.md](docs/INTEGRATION_ISSUE_2.md) for the
proposed fixture for the pond prototype.

## Provenance

Code, content and fixtures were written with AI assistance (Claude) for Issue #3. They are
unreviewed drafts (`review_state: draft_unreviewed`), have no assets, and contain only synthetic data.
