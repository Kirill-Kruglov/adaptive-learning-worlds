# Trace: mentor_override

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `1f953cf1ce4d`

## Step 0: plan — before any directive

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-39daa8b8f54e`, inputs `9522e837f1d0`.

- **Selected: music.clap_stomp_predict** (objective pattern.repeat.ab; targets pattern.repeat.ab:prediction)
  - prediction of pattern.repeat.ab is 'unknown' (confidence none)
  - mentor-declared interest in 'music' (soft preference)
  - 'music' not used in the last 3 episodes
- Tie between music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| music.clap_stomp_predict | 5 | need +3; interest +1; novelty +1 |
| music.drum_high_low_continue | 5 | need +3; interest +1; novelty +1 |
| music.free_rhythm | 5 | need +3; interest +1; novelty +1 |
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.block_tower_extend | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 1: mentor_directive — mentor exclude_context

Mentor (parent) directive `d1`: **exclude_context** music — loud sounds upset the child this week
Active directives: ['d1']

## Step 2: plan — music excluded by mentor

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-e0a6412c2b0f`, inputs `0b63c1ef924b`.

- **Selected: construction.bead_string_fix** (objective pattern.repeat.ab; targets pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Tie between construction.bead_string_fix, construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.block_tower_extend | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| nature.frog_lily_extend | 4 | need +3; novelty +1 |
| nature.leaf_path_predict | 4 | need +3; novelty +1 |
| nature.stepping_stone_break | 4 | need +3; novelty +1 |
| … 1 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor directive d1 (parent): loud sounds upset the child this week
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 3: mentor_directive — mentor picks next activity

Mentor (parent) directive `d2`: **select_next** nature.frog_lily_extend — we read a frog story today
Active directives: ['d1', 'd2']

## Step 4: plan — mentor-selected activity

**3 · Decided**

Request: day 0, mode co_play, adult available: True. Decision `dec-608e063983a5`, inputs `410616f0800f`.

- **Selected: nature.frog_lily_extend** (objective pattern.repeat.ab; targets —)
  - mentor override (parent): we read a frog story today
- Mentor override `d2`: applied — we read a frog story today
  - planner's own choice kept for review: offline.kitchen_table_pattern

| Candidate | Score | Components |
|---|---:|---|
| offline.kitchen_table_pattern | 6 | need +3; offline +1; adult_only +2 |
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.block_tower_extend | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| nature.frog_lily_extend | 4 | need +3; novelty +1 |
| nature.leaf_path_predict | 4 | need +3; novelty +1 |
| … 3 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor directive d1 (parent): loud sounds upset the child this week

## Step 5: mentor_directive — mentor tries a held-out activity

Mentor (parent) directive `d3`: **select_next** holdout.laundry_line_extend — the child likes laundry
Active directives: ['d1', 'd3']

## Step 6: plan — held-out selection must be refused

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-791873e4a29b`, inputs `6203b68ee79c`.

- **Selected: construction.bead_string_fix** (objective pattern.repeat.ab; targets pattern.repeat.ab:recognition)
  - recognition of pattern.repeat.ab is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Mentor override `d3`: NOT applied — rejected by hard constraints: reserved for held-out transfer evaluation; never selected during training
- Tie between construction.bead_string_fix, construction.block_tower_extend, construction.free_build, nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.block_tower_extend | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| nature.frog_lily_extend | 4 | need +3; novelty +1 |
| nature.leaf_path_predict | 4 | need +3; novelty +1 |
| nature.stepping_stone_break | 4 | need +3; novelty +1 |
| … 1 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- music.abb_rhythm_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.clap_stomp_predict: mentor directive d1 (parent): loud sounds upset the child this week
- music.drum_high_low_continue: mentor directive d1 (parent): loud sounds upset the child this week
- music.free_rhythm: mentor directive d1 (parent): loud sounds upset the child this week
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Step 7: mentor_directive — mentor revokes the exclusion

Mentor (parent) directive `d4`: **revoke** d1 — sounds are fine again
Active directives: []

## Step 8: plan — after revocation

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-6a3ce2d4c29f`, inputs `9e38a9cf77c7`.

- **Selected: music.clap_stomp_predict** (objective pattern.repeat.ab; targets pattern.repeat.ab:prediction)
  - prediction of pattern.repeat.ab is 'unknown' (confidence none)
  - mentor-declared interest in 'music' (soft preference)
  - 'music' not used in the last 3 episodes
- Tie between music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| music.clap_stomp_predict | 5 | need +3; interest +1; novelty +1 |
| music.drum_high_low_continue | 5 | need +3; interest +1; novelty +1 |
| music.free_rhythm | 5 | need +3; interest +1; novelty +1 |
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.block_tower_extend | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
