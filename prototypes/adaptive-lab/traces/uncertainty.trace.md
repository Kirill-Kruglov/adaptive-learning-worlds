# Trace: uncertainty (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `63b0c07bb8b2`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: session — one answered trial, then exit; taps on the frog

Session `syn-s21`, day 0, mode solo, independence verified protocol.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 7; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- `syn-s21:nature.frog_lily_extend#1:t2#1`: no_response — presented but not answered (episode_exited): missing evidence, not failure
- note: exploratory tap: recorded, not interpreted
- note: exploratory tap: recorded, not interpreted

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-6f7fd147cd90` | pattern.ab_alternation | execution | **inconclusive** (none) | nature | app, assistance none, first_exposure | R-EXT-01 — 1/1 rule-consistent, P(≥1) by chance 0.5<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: inconclusive (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 1/1; unresolved rivals: position_bias, alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: plan — after one answer

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-b67380682a4f`, inputs `2af641fdeb37`.

- **Selected: construction.block_tower_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'inconclusive' (confidence low)
  - can separate the rule from position_bias in pattern.ab_alternation:extend
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from music.drum_high_low_continue; preference components or the tie-break decided
- Tie between construction.block_tower_extend, music.drum_high_low_continue: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.block_tower_extend | 7 (6) | need +3; diagnostic +3; novelty +1 |
| music.drum_high_low_continue | 7 (6) | need +3; diagnostic +3; novelty +1 |
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| music.clap_stomp_predict | 4 (3) | need +3; novelty +1 |
| music.free_rhythm | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 2: session — always taps the first bead

Session `syn-s22`, day 1, mode solo, independence verified protocol. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-46787d7d396e` | pattern.ab_alternation | recognition | **inconclusive** (none) | construction | app, assistance none, first_exposure | R-REC-01 — 0/2 rule-consistent, P(≥0) by chance 1.0<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.ab_alternation** — recognition: inconclusive (low), execution: inconclusive (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 1/1; unresolved rivals: position_bias, alternate_last
  - pattern.ab_alternation:find_break: rule fit 0/2; unresolved rivals: position_bias, run_center
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 3: plan — position preference suspected

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-f5413a9db44f`, inputs `11ece7100929`.

- **Selected: music.drum_high_low_continue** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'inconclusive' (confidence low)
  - can separate the rule from position_bias in pattern.ab_alternation:extend
  - 'music' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.block_tower_extend, nature.frog_lily_extend, nature.stepping_stone_break; preference components or the tie-break decided
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| music.drum_high_low_continue | 7 (6) | need +3; diagnostic +3; novelty +1 |
| construction.block_tower_extend | 6 (6) | need +3; diagnostic +3 |
| nature.frog_lily_extend | 6 (6) | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 (6) | need +3; diagnostic +3 |
| music.clap_stomp_predict | 4 (3) | need +3; novelty +1 |
| music.free_rhythm | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 1; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 4: session — predictions: again always the first option

Session `syn-s23`, day 2, mode solo, independence verified protocol. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 11; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-94c1f8a6bf98` | pattern.ab_alternation | prediction | **inconclusive** (none) | music | app, assistance none, first_exposure | R-PRD-01 — 1/3 rule-consistent, P(≥1) by chance 0.833333<br>competing: too few scored trials to separate from random choice among the displayed options |

State after this step:

- **pattern.ab_alternation** — recognition: inconclusive (low), execution: inconclusive (low), prediction: inconclusive (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 1/1; unresolved rivals: position_bias, alternate_last
  - pattern.ab_alternation:find_break: rule fit 0/2; unresolved rivals: position_bias, run_center
  - pattern.ab_alternation:predict: rule fit 1/3; unresolved rivals: position_bias, alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 5: plan — position preference now explains more than the rule

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-4a5423be3410`, inputs `0077762ec05f`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition, pattern.ab_alternation:rivals:pattern.ab_alternation:find_break)
  - recognition of pattern.ab_alternation is 'inconclusive' (confidence low)
  - can separate the rule from position_bias in pattern.ab_alternation:find_break
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.block_tower_extend, music.drum_high_low_continue, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.block_tower_extend, music.drum_high_low_continue, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Open rivals no catalog task can separate in pattern.ab_alternation:predict: alternate_last
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 6 (6) | need +3; diagnostic +3 |
| construction.block_tower_extend | 6 (6) | need +3; diagnostic +3 |
| music.drum_high_low_continue | 6 (6) | need +3; diagnostic +3 |
| nature.frog_lily_extend | 6 (6) | need +3; diagnostic +3 |
| nature.leaf_path_predict | 6 (6) | need +3; diagnostic +3 |
| nature.stepping_stone_break | 6 (6) | need +3; diagnostic +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 2; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 6: session — the same bead items again: practice, not new evidence

Session `syn-s24`, day 3, mode solo, independence verified protocol. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- `syn-s24:construction.bead_string_fix#1:t1#1`: scored — repeat_exposure, assistance none [repeat_exposure]
- `syn-s24:construction.bead_string_fix#1:t2#1`: scored — repeat_exposure, assistance none [repeat_exposure]

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-40b1615ef773` | pattern.ab_alternation | recognition | **supports** (none) | construction | app, assistance none, repeat_exposure | R-REC-01 — 2/2 rule-consistent, P(≥2) by chance 0.027778<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.027778); taps the middle of a run of three identical items; identical item seen before: memory of an earlier answer, not a new success |

State after this step:

- **pattern.ab_alternation** — recognition: inconclusive (low), execution: inconclusive (low), prediction: inconclusive (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 1/1; unresolved rivals: position_bias, alternate_last
  - pattern.ab_alternation:find_break: rule fit 0/2; unresolved rivals: position_bias, run_center
  - pattern.ab_alternation:predict: rule fit 1/3; unresolved rivals: position_bias, alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 7: plan — after reordered-options success

**3 · Decided**

Request: day 3, mode solo, adult available: False. Decision `dec-a0cd8e82ca16`, inputs `512c30395333`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:rivals:pattern.ab_alternation:extend)
  - execution of pattern.ab_alternation is 'inconclusive' (confidence low)
  - can separate the rule from position_bias in pattern.ab_alternation:extend
  - 'nature' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from nature.leaf_path_predict, nature.stepping_stone_break, construction.block_tower_extend, music.clap_stomp_predict, music.drum_high_low_continue; preference components or the tie-break decided
- Tie between nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Open rivals no catalog task can separate in pattern.ab_alternation:predict: alternate_last
- Evidence considered: 1 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| nature.frog_lily_extend | 7 (6) | need +3; diagnostic +3; novelty +1 |
| nature.leaf_path_predict | 7 (6) | need +3; diagnostic +3; novelty +1 |
| nature.stepping_stone_break | 7 (6) | need +3; diagnostic +3; novelty +1 |
| construction.block_tower_extend | 6 (6) | need +3; diagnostic +3 |
| music.clap_stomp_predict | 6 (6) | need +3; diagnostic +3 |
| music.drum_high_low_continue | 6 (6) | need +3; diagnostic +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 3; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- (no held-out results in this scenario)
