# Trace: difficulty

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `c25cc77e54a1`

## Step 0: session — construction: no rule-consistent answers

Session `syn-s11`, day 0, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-16c57bfe750e` | pattern.repeat.ab | execution | **contradicts** (weak) | construction | app, assistance none | R-EXT-01 — 0/3 rule-consistent, P(≤0) by chance 0.1667<br>competing: unfamiliar materials, sounds or interface; motor difficulty with the interaction (drag/tap); exploring the interface rather than attempting the task; task instruction not understood; consistent with: always picks the first (left-most) option (2/3); consistent with: repeats the last visible item (2/3) |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: difficulty_observed (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '0/3', 'position_bias': '2/3', 'repeat_last': '2/3', 'alternate_last': '0/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: plan — after difficulty in construction

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-3c98eb05ac59`, inputs `5af972afce95`.

- **Selected: music.clap_stomp_predict** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:prediction)
  - prediction of pattern.repeat.ab is 'unknown' (confidence none)
  - can separate the rule from position_bias, repeat_last for pattern.repeat.ab
  - difficulty observed in ['construction']; 'music' (auditory_temporal) is an alternative presentation
  - 'music' not used in the last 3 episodes
- Tie between music.clap_stomp_predict, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| music.clap_stomp_predict | 9 | need +3; diagnostic +3; alt_repr +2; novelty +1 |
| nature.leaf_path_predict | 9 | need +3; diagnostic +3; alt_repr +2; novelty +1 |
| nature.stepping_stone_break | 9 | need +3; diagnostic +3; alt_repr +2; novelty +1 |
| music.drum_high_low_continue | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| nature.frog_lily_extend | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| music.free_rhythm | 6 | need +3; alt_repr +2; novelty +1 |
| … 3 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age guidance 4-6 does not include 3
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: age guidance 4-6 does not include 3
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 2: session — music with an adult: rule-consistent, but assisted, hinted or unknown

Session `syn-s12`, day 1, mode co_play. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted events: 12; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-590ca6750455` | pattern.repeat.ab | prediction | **supports** (weak) | music | app, assistance assisted | R-PRD-01 — 2/2 rule-consistent, P(≥2) by chance 0.25<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.25); switches to the other item; enough for AB, but no repeating-unit idea; an adult or an in-app hint guided the answer |
| `ev-595c8e324886` | pattern.repeat.ab | prediction | **inconclusive** (none) | music | app, assistance unknown | R-PRD-01 — 1/1 rule-consistent, P(≥1) by chance 0.3333<br>competing: too few scored trials to separate from random choice among the displayed options; whether anyone helped is unknown |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: difficulty_observed (low), prediction: observed_with_assistance (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '0/3', 'position_bias': '2/3', 'repeat_last': '2/3', 'alternate_last': '0/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 3: plan — adult available

**3 · Decided**

Request: day 2, mode co_play, adult available: True. Decision `dec-da2560982afc`, inputs `27798584708a`.

- **Selected: nature.stepping_stone_break** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - can separate the rule from position_bias for pattern.repeat.ab
  - difficulty observed in ['construction']; 'nature' (visual_spatial) is an alternative presentation
  - 'nature' not used in the last 3 episodes

| Candidate | Score | Components |
|---|---:|---|
| nature.stepping_stone_break | 9 | need +3; diagnostic +3; alt_repr +2; novelty +1 |
| nature.frog_lily_extend | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| nature.leaf_path_predict | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| offline.kitchen_table_pattern | 8 | need +3; alt_repr +2; offline +1; adult_only +2 |
| music.drum_high_low_continue | 7 | need +2; diagnostic +3; alt_repr +2 |
| offline.pattern_walk | 6 | need +3; alt_repr +2; offline +1 |
| … 5 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age guidance 4-6 does not include 3
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: age guidance 4-6 does not include 3

## Step 4: session — offline: adult saw an incorrect extension

Session `syn-s13`, day 2, mode guided_offline. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted events: 0; mentor observations: 1

**2 · Interpreted** (evidence with competing explanations)

- note:  (mentor's own reading stored, not used: "she doesn't get patterns")

| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-bc4747f4f9b7` | pattern.repeat.ab | execution | **contradicts** (weak) | home | mentor, assistance none | R-MEN-01 — mentor saw 'extended_pattern_incorrectly'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: difficulty_observed (low), prediction: observed_with_assistance (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '0/3', 'position_bias': '2/3', 'repeat_last': '2/3', 'alternate_last': '0/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 5: plan — next day, solo

**3 · Decided**

Request: day 3, mode solo, adult available: False. Decision `dec-5d343f28105a`, inputs `c98d9054dec4`.

- **Selected: nature.stepping_stone_break** (objective pattern.repeat.ab; targets pattern.repeat.ab:competing_explanations, pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - can separate the rule from position_bias for pattern.repeat.ab
  - difficulty observed in ['construction', 'home']; 'nature' (visual_spatial) is an alternative presentation
  - 'nature' not used in the last 3 episodes

| Candidate | Score | Components |
|---|---:|---|
| nature.stepping_stone_break | 9 | need +3; diagnostic +3; alt_repr +2; novelty +1 |
| nature.frog_lily_extend | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| nature.leaf_path_predict | 8 | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 7 | need +2; diagnostic +3; alt_repr +2 |
| music.drum_high_low_continue | 7 | need +2; diagnostic +3; alt_repr +2 |
| construction.bead_string_fix | 5 | need +3; diagnostic +3; same_ctx -2; interest +1 |
| … 3 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age guidance 4-6 does not include 3
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: age guidance 4-6 does not include 3
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
