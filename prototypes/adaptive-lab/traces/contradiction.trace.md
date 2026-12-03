# Trace: contradiction

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `fa77ea8f4d91`

## Step 0: session — music: all rule-consistent

Session `syn-s31`, day 0, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-df62de621371` | pattern.repeat.ab | execution | **supports** (weak) | music | app, assistance none | R-EXT-01 — 3/3 rule-consistent, P(≥3) by chance 0.0833<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.0833); switches to the other item; enough for AB, but no repeating-unit idea |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '3/3', 'position_bias': '1/3', 'repeat_last': '0/3', 'alternate_last': '3/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: session — offline: adult saw an incorrect extension

Session `syn-s32`, day 1, mode guided_offline.

**1 · Observed** (raw input, no interpretation)

- accepted events: 0; mentor observations: 1

**2 · Interpreted** (evidence with competing explanations)

- note:  (mentor's own reading stored, not used: "can do it on the tablet but not with real things")

| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-f2f8bc80b52b` | pattern.repeat.ab | execution | **contradicts** (weak) | home | mentor, assistance none | R-MEN-01 — mentor saw 'extended_pattern_incorrectly'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |
| `ev-b4130769a7dd` | pattern.repeat.ab | transfer | **contradicts** (weak) | home | mentor, assistance none | R-TRF-01 — from music to home<br>competing: the new context may share surface features with earlier ones; single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: context_dependent (low), prediction: unknown (none), transfer: difficulty_observed (low), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '3/3', 'position_bias': '1/3', 'repeat_last': '0/3', 'alternate_last': '3/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — adult available

**3 · Decided**

Request: day 1, mode co_play, adult available: True. Decision `dec-601cf7652925`, inputs `0fe5f7c8af4a`.

- **Selected: offline.pattern_walk** (objective pattern.repeat.ab; targets pattern.repeat.ab:application, pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - app and adult observations of pattern.repeat.ab disagree; another adult observation in 'home' can help tell context from observation effects
  - an adult is available: off-screen activity meets a need

| Candidate | Score | Components |
|---|---:|---|
| offline.pattern_walk | 7 | need +3; resolve +3; offline +1 |
| construction.bead_string_fix | 6 | need +3; alt_repr +2; novelty +1 |
| construction.free_build | 6 | need +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 6 | need +3; alt_repr +2; interest +1 |
| music.free_rhythm | 6 | need +3; alt_repr +2; interest +1 |
| nature.leaf_path_predict | 6 | need +3; alt_repr +2; novelty +1 |
| … 7 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training

## Step 3: plan — solo

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-94a9861d44ad`, inputs `57bfe88db13a`.

- **Selected: construction.bead_string_fix** (objective pattern.repeat.ab; targets pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - difficulty observed in ['home']; 'construction' (physical_manipulative) is an alternative presentation
  - 'construction' not used in the last 3 episodes
- Tie between construction.bead_string_fix, construction.free_build, music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.bead_string_fix | 6 | need +3; alt_repr +2; novelty +1 |
| construction.free_build | 6 | need +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 6 | need +3; alt_repr +2; interest +1 |
| music.free_rhythm | 6 | need +3; alt_repr +2; interest +1 |
| nature.leaf_path_predict | 6 | need +3; alt_repr +2; novelty +1 |
| nature.stepping_stone_break | 6 | need +3; alt_repr +2; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
