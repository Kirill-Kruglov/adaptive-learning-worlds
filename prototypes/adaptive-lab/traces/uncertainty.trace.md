# Trace: uncertainty

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `fa0ddb6c918d`

## Step 0: session — one answered trial, then exit; taps on the frog

Session `syn-s21`, day 0, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 7; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- nature.frog_lily_extend/t2: no_response — presented but not answered: missing evidence, not failure
- note: exploratory taps outside trials: recorded, not interpreted

| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-03e3ef861b67` | pattern.repeat.ab | execution | **inconclusive** (none) | nature | app, assistance none | R-EXT-01 — 1/1 rule-consistent, P(≥1) by chance 0.5<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: inconclusive (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '1/1', 'position_bias': '1/1', 'repeat_last': '0/1', 'alternate_last': '1/1'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: plan — after one answer

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-e966f291f60a`, inputs `46c2de12720a`.

- **Selected: construction.bead_string_fix** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - can separate the rule from position_bias for pattern.repeat.ab
  - 'construction' not used in the last 3 episodes
- Tie between construction.bead_string_fix, construction.block_tower_extend, music.clap_stomp_predict, music.drum_high_low_continue: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.bead_string_fix | 7 | need +3; diagnostic +3; novelty +1 |
| construction.block_tower_extend | 7 | need +3; diagnostic +3; novelty +1 |
| music.clap_stomp_predict | 7 | need +3; diagnostic +3; novelty +1 |
| music.drum_high_low_continue | 7 | need +3; diagnostic +3; novelty +1 |
| nature.leaf_path_predict | 6 | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 | need +3; diagnostic +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 2: session — always taps the first bead

Session `syn-s22`, day 1, mode solo. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-9d8357860efd` | pattern.repeat.ab | recognition | **inconclusive** (none) | construction | app, assistance none | R-REC-01 — 0/2 rule-consistent, P(≥0) by chance 1.0<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.repeat.ab** — recognition: inconclusive (low), execution: inconclusive (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '1/3', 'position_bias': '3/3', 'repeat_last': '0/3', 'alternate_last': '1/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 3: plan — position preference suspected

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-1744432627d2`, inputs `0b23e9126229`.

- **Selected: music.clap_stomp_predict** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:prediction)
  - prediction of pattern.repeat.ab is 'unknown' (confidence none)
  - can separate the rule from position_bias for pattern.repeat.ab
  - 'music' not used in the last 3 episodes
- Tie between music.clap_stomp_predict, music.drum_high_low_continue: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| music.clap_stomp_predict | 7 | need +3; diagnostic +3; novelty +1 |
| music.drum_high_low_continue | 7 | need +3; diagnostic +3; novelty +1 |
| construction.block_tower_extend | 6 | need +3; diagnostic +3 |
| nature.frog_lily_extend | 6 | need +3; diagnostic +3 |
| nature.leaf_path_predict | 6 | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 | need +3; diagnostic +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 4: session — predictions: again always the first option

Session `syn-s23`, day 2, mode solo. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted events: 11; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-d4e959d76975` | pattern.repeat.ab | prediction | **inconclusive** (none) | music | app, assistance none | R-PRD-01 — 1/3 rule-consistent, P(≥1) by chance 0.8333<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.repeat.ab** — recognition: inconclusive (low), execution: inconclusive (low), prediction: inconclusive (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '2/6', 'position_bias': '6/6', 'repeat_last': '1/6', 'alternate_last': '2/6'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 5: plan — position preference now explains more than the rule

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-d4663706309d`, inputs `6d4b43bbc0bc`.

- **Selected: construction.bead_string_fix** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'inconclusive' (confidence low)
  - can separate the rule from position_bias for pattern.repeat.ab
- Tie between construction.bead_string_fix, construction.block_tower_extend, music.drum_high_low_continue, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.bead_string_fix | 6 | need +3; diagnostic +3 |
| construction.block_tower_extend | 6 | need +3; diagnostic +3 |
| music.drum_high_low_continue | 6 | need +3; diagnostic +3 |
| nature.frog_lily_extend | 6 | need +3; diagnostic +3 |
| nature.leaf_path_predict | 6 | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 | need +3; diagnostic +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 6: session — finds the break although it is not the first bead

Session `syn-s24`, day 3, mode solo. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-acbe3244337b` | pattern.repeat.ab | recognition | **supports** (moderate) | construction | app, assistance none | R-REC-01 — 2/2 rule-consistent, P(≥2) by chance 0.0278<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.0278) |

State after this step:

- **pattern.repeat.ab** — recognition: emerging (low), execution: inconclusive (low), prediction: inconclusive (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '4/8', 'position_bias': '6/8', 'repeat_last': '1/8', 'alternate_last': '2/8'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 7: plan — after reordered-options success

**3 · Decided**

Request: day 3, mode solo, adult available: False. Decision `dec-78f7ac5390af`, inputs `e9049a4dd1d2`.

- **Selected: nature.frog_lily_extend** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:execution)
  - execution of pattern.repeat.ab is 'inconclusive' (confidence low)
  - can separate the rule from position_bias for pattern.repeat.ab
  - 'nature' not used in the last 3 episodes
- Tie between nature.frog_lily_extend, nature.leaf_path_predict: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| nature.frog_lily_extend | 7 | need +3; diagnostic +3; novelty +1 |
| nature.leaf_path_predict | 7 | need +3; diagnostic +3; novelty +1 |
| construction.block_tower_extend | 6 | need +3; diagnostic +3 |
| music.clap_stomp_predict | 6 | need +3; diagnostic +3 |
| music.drum_high_low_continue | 6 | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 | need +2; diagnostic +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
