# Trace: mentor_override (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `73ce7254a06d`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: plan — before any directive

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-7b8588cc97b3`, inputs `1c8bcec966c1`.

- **Selected: music.clap_stomp_predict** (objective pattern.ab_alternation; targets pattern.ab_alternation:prediction)
  - prediction of pattern.ab_alternation is 'unknown' (confidence none)
  - mentor-declared interest in 'music' (soft preference, not evidence)
  - 'music' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from music.drum_high_low_continue, music.free_rhythm, construction.bead_string_fix, construction.block_tower_extend, construction.free_build …; preference components or the tie-break decided
- Tie between music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm: more foundational objective first (prerequisite depth), then experience id
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| music.clap_stomp_predict | 5 (3) | need +3; interest +1; novelty +1 |
| music.drum_high_low_continue | 5 (3) | need +3; interest +1; novelty +1 |
| music.free_rhythm | 5 (3) | need +3; interest +1; novelty +1 |
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 1: mentor_directive — mentor exclude_context

Mentor (parent) directive `d1`: **exclude_context** music — loud sounds upset the child this week
Active directives: ['d1']

## Step 2: plan — music excluded by mentor

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-3e749e0cce7f`, inputs `4ed4f42eb4e3`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition)
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| nature.frog_lily_extend | 4 (3) | need +3; novelty +1 |
| nature.leaf_path_predict | 4 (3) | need +3; novelty +1 |
| nature.stepping_stone_break | 4 (3) | need +3; novelty +1 |
| … 1 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 3: mentor_directive — mentor picks next activity

Mentor (parent) directive `d2`: **select_next** nature.frog_lily_extend — we read a frog story today
Active directives: ['d1', 'd2']

## Step 4: plan — mentor-selected activity

**3 · Decided**

Request: day 0, mode co_play, adult available: True. Decision `dec-99061d0687dd`, inputs `53f458a7338f`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets —)
  - mentor override (parent): we read a frog story today
- Basis: **evidence** — evidence-based components alone rank the selected option first
- Mentor override `d2`: applied — we read a frog story today
  - planner's own choice kept for review: offline.kitchen_table_pattern
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| offline.kitchen_table_pattern | 6 (5) | need +3; offline +1; adult_only +2 |
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| nature.frog_lily_extend | 4 (3) | need +3; novelty +1 |
| nature.leaf_path_predict | 4 (3) | need +3; novelty +1 |
| … 3 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- check screen_budget: 0/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 5: mentor_directive — mentor tries a held-out activity

Mentor (parent) directive `d3`: **select_next** holdout.laundry_line_extend — the child likes laundry
Active directives: ['d1', 'd3']

## Step 6: plan — held-out selection must be refused

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-9474b0b3b58e`, inputs `03c6dfd34067`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition)
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Mentor override `d3`: NOT applied — rejected by hard eligibility: holdout: reserved for held-out evaluation; never selected during training
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| nature.frog_lily_extend | 4 (3) | need +3; novelty +1 |
| nature.leaf_path_predict | 4 (3) | need +3; novelty +1 |
| nature.stepping_stone_break | 4 (3) | need +3; novelty +1 |
| … 1 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- music.abb_rhythm_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor_exclusion: directive d1 (parent): loud sounds upset the child this week
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 1; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 7: mentor_directive — mentor revokes the exclusion

Mentor (parent) directive `d4`: **revoke** d1 — sounds are fine again
Active directives: []

## Step 8: plan — after revocation

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-b9e5d57cfad2`, inputs `4259a63b1ded`.

- **Selected: music.clap_stomp_predict** (objective pattern.ab_alternation; targets pattern.ab_alternation:prediction)
  - prediction of pattern.ab_alternation is 'unknown' (confidence none)
  - mentor-declared interest in 'music' (soft preference, not evidence)
  - 'music' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from music.drum_high_low_continue, music.free_rhythm, construction.bead_string_fix, construction.block_tower_extend, construction.free_build …; preference components or the tie-break decided
- Tie between music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm: more foundational objective first (prerequisite depth), then experience id
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| music.clap_stomp_predict | 5 (3) | need +3; interest +1; novelty +1 |
| music.drum_high_low_continue | 5 (3) | need +3; interest +1; novelty +1 |
| music.free_rhythm | 5 (3) | need +3; interest +1; novelty +1 |
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 2; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- (no held-out results in this scenario)
