# ADR 0001: Three-layer evidence pipeline with a deterministic rule planner

- **Status:** proposed (prototype; owner review required, per AGENTS.md no final engine selection)
- **Date:** 2026-12-03
- **Issue:** #3 · **Scope:** `prototypes/adaptive-lab/` only

## Context

Prototype B must show an auditable adaptation loop: replayable from fixtures, reproducible, with
separated observations, evidence and decisions. Evidence must be multidimensional and uncertain, and
must keep competing explanations. A held-out transfer context must stay invisible to the planner. The
foundations rule out single mastery scores, fixed learning styles, unreviewed runtime generation and
child data.

## Decision

1. **Three layers with one-way data flow:** `ingest` (observations) → `interpret` + `state`
   (evidence, labels) → `planner` (decisions). No layer reads anything produced by a later one. The
   runtime never reports correctness; the lab derives it from the versioned experience specification.
2. **Versioned, inspectable rules,** not learned models. Each evidence item names its rule id and
   interpreter version. Each decision names the planner version, the config digest (through
   `catalog_digest`) and an input digest.
3. **Competing explanations are explicit:** four response strategies plus a uniform-random null model
   (exact Poisson-binomial). This is what lets the planner choose *diagnostic* experiences.
4. **Labels, not probabilities, in the learner state.** Confidence is capped at `medium`.
5. **The state is a pure function of all training evidence.** It is recomputed from scratch at each
   step, with no incremental mutation, which makes replay trivially reproducible.
6. **Holdout isolation by construction:** holdout evidence goes to a separate ledger, and a test checks
   that decisions are identical with and without holdout sessions.
7. **Deterministic tie-breaks** (foundational objective, then id) and a deterministic novelty bonus
   instead of random exploration.
8. **Python standard library only,** with a small JSON Schema subset validator. The schemas are
   standard JSON Schema 2020-12, so a full validator can replace it later.
9. **Canonical JSON** (sorted keys) and content-hash ids, so traces are byte-reproducible and
   diffable. Committed traces are checked against a fresh replay in the tests.

## Alternatives considered

| Option | Why not now |
|---|---|
| Bayesian Knowledge Tracing / IRT | Need calibration data and independent validation (ADAPTIVE_ENGINE lists them as later research). Their probabilities would look more precise than the evidence allows. |
| Contextual bandits / POMDP planners | Optimise a proxy reward; risk of reward hacking and of optimising on the same signal used for evaluation (EPISTEMOLOGY). Not auditable by reading. |
| `jsonschema` / `pydantic` | Would be a first dependency for little gain at this size. The schemas stay compatible, so this is a drop-in later. |
| TypeScript, shared with the runtime (#2) | Runtime technology is undecided. A language-neutral JSON contract plus fixtures avoids coupling. Porting the rules is straightforward if the runtime language is chosen. |
| Storing incremental state | Faster, but harder to audit. At prototype scale, recomputing from evidence is cheap and removes a class of replay bugs. |
| Event timestamps for retention | Privacy cost. A per-session day offset is enough for the rules (see ASSUMPTIONS C2). |

## Consequences

- Every number and decision traces back to concrete observations and named rules, which suits
  adult review and mentor override.
- Rules and weights are provisional and **uncalibrated**. In the example scenarios 16 of 23 decisions
  were ties, so weight sensitivity must be studied before any comparison with a fixed sequence (R3).
- Synthetic fixtures check internal consistency, not validity. Validity needs pre-registered studies
  with independent outcome measures, and ethics and consent review before any child pilot.
- Changing a rule or weight changes traces. Each such change is a reviewable diff of `traces/`.
