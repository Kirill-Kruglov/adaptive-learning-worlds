# Trace: contradiction (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `01025276d545`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: session — music: all rule-consistent

Session `syn-s31`, day 0, mode solo, independence verified protocol.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-8b59f302687a` | pattern.ab_alternation | execution | **supports** (weak) | music | app, assistance none, first_exposure | R-EXT-01 — 3/3 rule-consistent, P(≥3) by chance 0.083333<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.083333); switches to the other item (alternation only, no repeating-unit idea) |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: session — offline: adult saw an incorrect extension

Session `syn-s32`, day 1, mode guided_offline, independence unverified.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 0; mentor observations: 1

**2 · Interpreted** (evidence with competing explanations)

- note:  (adult's own reading stored, not used: "can do it on the tablet but not with real things")

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-44fd72cb3f1d` | pattern.ab_alternation | execution | **contradicts** (weak) | home | mentor, assistance none, observation | R-MEN-01 — adult saw 'extended_pattern_incorrectly'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |
| `ev-d4c74a14ed85` | pattern.ab_alternation | transfer | **contradicts** (weak) | home | mentor, assistance none, derived | R-TRF-01 — anchor `ev-8b59f302687a` (music, day 0) → home day 1<br>competing: the new context may share surface features with earlier ones; single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: context_dependent (low), prediction: unknown (none), transfer: difficulty_observed (low), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — adult available

**3 · Decided**

Request: day 1, mode co_play, adult available: True. Decision `dec-024fdd104bc7`, inputs `27cd6f4962ad`.

- **Selected: offline.pattern_walk** (objective pattern.ab_alternation; targets pattern.ab_alternation:application, pattern.ab_alternation:recognition); proposed mode guided_offline
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - app evidence and adult observations of pattern.ab_alternation point in opposite directions; another adult observation in 'home' can help tell context effects from observation effects
  - an adult is available: off-screen activity meets a need
  - proposes switching to guided off-screen mode with the available adult
- Basis: **evidence** — evidence-based components alone rank the selected option first
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 2 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| offline.pattern_walk | 7 (6) | need +3; resolve +3; offline +1 |
| construction.bead_string_fix | 6 (5) | need +3; alt_repr +2; novelty +1 |
| construction.free_build | 6 (5) | need +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 6 (5) | need +3; alt_repr +2; interest +1 |
| music.free_rhythm | 6 (5) | need +3; alt_repr +2; interest +1 |
| nature.leaf_path_predict | 6 (5) | need +3; alt_repr +2; novelty +1 |
| … 7 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- check screen_budget: 0/3 digital episodes on day 1; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 3: plan — solo

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-0dbe7bc625db`, inputs `958098762242`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition)
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - difficulty observed in ['home']; 'construction' (physical_manipulative) is an alternative presentation
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.free_build, music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, nature.stepping_stone_break; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.free_build, music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 3 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 6 (5) | need +3; alt_repr +2; novelty +1 |
| construction.free_build | 6 (5) | need +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 6 (5) | need +3; alt_repr +2; interest +1 |
| music.free_rhythm | 6 (5) | need +3; alt_repr +2; interest +1 |
| nature.leaf_path_predict | 6 (5) | need +3; alt_repr +2; novelty +1 |
| nature.stepping_stone_break | 6 (5) | need +3; alt_repr +2; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 2; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- (no held-out results in this scenario)
