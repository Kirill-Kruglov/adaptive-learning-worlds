# Trace: difficulty (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `c274c30cff98`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: session — construction: no rule-consistent answers

Session `syn-s11`, day 0, mode solo, independence verified protocol.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-57cafaefd139` | pattern.ab_alternation | execution | **contradicts** (weak) | construction | app, assistance none, first_exposure | R-EXT-01 — 0/3 rule-consistent, P(≤0) by chance 0.166667<br>competing: unfamiliar materials, sounds or interface; motor difficulty with the interaction (drag/tap); exploring the interface rather than attempting the task; task instruction not understood; consistent with: always picks the first (left-most) option (2/3); consistent with: repeats the last visible item (2/3); consistent with: looks only at the last two items: repeat if they differ, switch if they match (2/3) |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: difficulty_observed (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 0/3; unresolved rivals: position_bias, repeat_last, alternate_last, short_window
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: plan — after difficulty in construction

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-5fbb8a243a56`, inputs `52a11596327f`.

- **Selected: music.drum_high_low_continue** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'difficulty_observed' (confidence low)
  - can separate the rule from position_bias, repeat_last, short_window in pattern.ab_alternation:extend
  - difficulty observed in ['construction']; 'music' (auditory_temporal) is an alternative presentation
  - 'music' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from nature.frog_lily_extend; preference components or the tie-break decided
- Tie between music.drum_high_low_continue, nature.frog_lily_extend: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| music.drum_high_low_continue | 8 (7) | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| nature.frog_lily_extend | 8 (7) | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| music.clap_stomp_predict | 6 (5) | need +3; alt_repr +2; novelty +1 |
| music.free_rhythm | 6 (5) | need +3; alt_repr +2; novelty +1 |
| nature.leaf_path_predict | 6 (5) | need +3; alt_repr +2; novelty +1 |
| nature.stepping_stone_break | 6 (5) | need +3; alt_repr +2; novelty +1 |
| … 3 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age: guidance 4-6 does not include 3
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: age: guidance 4-6 does not include 3
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 2: session — music with an adult: rule-consistent, but assisted, hinted or unknown

Session `syn-s12`, day 1, mode co_play, independence unverified. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 12; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- `syn-s12:music.clap_stomp_predict#1:t1#1`: scored — first_exposure, assistance assisted
- `syn-s12:music.clap_stomp_predict#1:t2#1`: scored — first_exposure, assistance assisted [hint_before_response]
- `syn-s12:music.clap_stomp_predict#1:t3#1`: scored — first_exposure, assistance unknown [assistance_reported_unknown]

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-aa85e46d7d34` | pattern.ab_alternation | prediction | **supports** (weak) | music | app, assistance assisted, first_exposure | R-PRD-01 — 2/2 rule-consistent, P(≥2) by chance 0.25<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.25); switches to the other item (alternation only, no repeating-unit idea); an adult or an in-app hint guided the answer |
| `ev-621f2097e619` | pattern.ab_alternation | prediction | **inconclusive** (none) | music | app, assistance unknown, first_exposure | R-PRD-01 — 1/1 rule-consistent, P(≥1) by chance 0.333333<br>competing: too few scored trials to separate from random choice among the displayed options; independence not verified: help may have been given |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: difficulty_observed (low), prediction: observed_with_assistance (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 0/3; unresolved rivals: position_bias, repeat_last, alternate_last, short_window
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 3: plan — adult available

**3 · Decided**

Request: day 2, mode co_play, adult available: True. Decision `dec-d53547cba1ee`, inputs `f4b5cf857e84`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'difficulty_observed' (confidence low)
  - can separate the rule from position_bias, repeat_last, short_window in pattern.ab_alternation:extend
  - difficulty observed in ['construction']; 'nature' (visual_spatial) is an alternative presentation
  - 'nature' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from offline.kitchen_table_pattern, music.drum_high_low_continue; preference components or the tie-break decided
- Tie between nature.frog_lily_extend, offline.kitchen_table_pattern: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| nature.frog_lily_extend | 8 (7) | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| offline.kitchen_table_pattern | 8 (7) | need +3; alt_repr +2; offline +1; adult_only +2 |
| music.drum_high_low_continue | 7 (7) | need +2; diagnostic +3; alt_repr +2 |
| nature.stepping_stone_break | 6 (5) | need +3; alt_repr +2; novelty +1 |
| offline.pattern_walk | 6 (5) | need +3; alt_repr +2; offline +1 |
| music.free_rhythm | 5 (5) | need +3; alt_repr +2 |
| … 5 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age: guidance 4-6 does not include 3
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: age: guidance 4-6 does not include 3
- check screen_budget: 0/3 digital episodes on day 2; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 4: session — offline: adult saw an incorrect extension

Session `syn-s13`, day 2, mode guided_offline, independence unverified. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 0; mentor observations: 1

**2 · Interpreted** (evidence with competing explanations)

- note:  (adult's own reading stored, not used: "she doesn't get patterns")

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-2ac6810b3e93` | pattern.ab_alternation | execution | **contradicts** (weak) | home | mentor, assistance none, observation | R-MEN-01 — adult saw 'extended_pattern_incorrectly'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea; setting, tiredness or interest at that moment |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: difficulty_observed (low), prediction: observed_with_assistance (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 0/3; unresolved rivals: position_bias, repeat_last, alternate_last, short_window
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 5: plan — next day, solo

**3 · Decided**

Request: day 3, mode solo, adult available: False. Decision `dec-3102cd2aa688`, inputs `3958246e941d`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'difficulty_observed' (confidence low)
  - can separate the rule from position_bias, repeat_last, short_window in pattern.ab_alternation:extend
  - difficulty observed in ['construction', 'home']; 'nature' (visual_spatial) is an alternative presentation
  - 'nature' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from music.drum_high_low_continue; preference components or the tie-break decided
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 2 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| nature.frog_lily_extend | 8 (7) | need +2; diagnostic +3; alt_repr +2; novelty +1 |
| music.drum_high_low_continue | 7 (7) | need +2; diagnostic +3; alt_repr +2 |
| nature.stepping_stone_break | 6 (5) | need +3; alt_repr +2; novelty +1 |
| music.free_rhythm | 5 (5) | need +3; alt_repr +2 |
| nature.leaf_path_predict | 5 (4) | need +2; alt_repr +2; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +2; diagnostic +3; same_ctx -2; interest +1 |
| … 3 more in JSON | | |

Excluded:
- construction.abb_tower_extend: age: guidance 4-6 does not include 3
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: age: guidance 4-6 does not include 3
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 3; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- (no held-out results in this scenario)
