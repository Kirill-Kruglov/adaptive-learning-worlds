# Trace: success (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `1053c69127bf`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: plan — first decision: nothing known yet

**3 · Decided**

Request: day 0, mode solo, adult available: False. Decision `dec-08ef3eb684d7`, inputs `b0d956e68076`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution)
  - execution of pattern.ab_alternation is 'unknown' (confidence none)
  - mentor-declared interest in 'nature' (soft preference, not evidence)
  - 'nature' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from nature.leaf_path_predict, nature.stepping_stone_break, construction.bead_string_fix, construction.block_tower_extend, construction.free_build …; preference components or the tie-break decided
- Tie between nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| nature.frog_lily_extend | 5 (3) | need +3; interest +1; novelty +1 |
| nature.leaf_path_predict | 5 (3) | need +3; interest +1; novelty +1 |
| nature.stepping_stone_break | 5 (3) | need +3; interest +1; novelty +1 |
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 0; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 1: session — nature: three extend trials, rule-consistent

Session `syn-s01`, day 0, mode solo, independence verified protocol. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-4bed6cd6bd68` | pattern.ab_alternation | execution | **supports** (weak) | nature | app, assistance none, first_exposure | R-EXT-01 — 3/3 rule-consistent, P(≥3) by chance 0.083333<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.083333); switches to the other item (alternation only, no repeating-unit idea) |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — after first success

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-746f149a07b8`, inputs `4e6db600e5f1`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition)
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.free_build, music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, nature.stepping_stone_break …; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.free_build, music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, nature.stepping_stone_break, construction.abb_tower_extend, music.abb_rhythm_predict: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| music.clap_stomp_predict | 4 (3) | need +3; novelty +1 |
| music.free_rhythm | 4 (3) | need +3; novelty +1 |
| nature.leaf_path_predict | 4 (3) | need +3; interest +1 |
| nature.stepping_stone_break | 4 (3) | need +3; interest +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 1; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 3: session — construction: recognition (run-center rival stays open)

Session `syn-s02`, day 1, mode solo, independence verified protocol. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-e34871e0ceeb` | pattern.ab_alternation | recognition | **supports** (moderate) | construction | app, assistance none, first_exposure | R-REC-01 — 2/2 rule-consistent, P(≥2) by chance 0.027778<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.027778); taps the middle of a run of three identical items |

State after this step:

- **pattern.ab_alternation** — recognition: emerging (low), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
  - pattern.ab_alternation:find_break: rule fit 2/2; unresolved rivals: run_center
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 4: plan — after recognition

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-34280a4d6802`, inputs `60913a04a1e2`.

- **Selected: music.clap_stomp_predict** (objective pattern.ab_alternation; targets pattern.ab_alternation:prediction)
  - prediction of pattern.ab_alternation is 'unknown' (confidence none)
  - 'music' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from music.free_rhythm, nature.leaf_path_predict, music.abb_rhythm_predict, construction.free_build, construction.abb_tower_extend; preference components or the tie-break decided
- Tie between music.clap_stomp_predict, music.free_rhythm, nature.leaf_path_predict, music.abb_rhythm_predict: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| music.clap_stomp_predict | 4 (3) | need +3; novelty +1 |
| music.free_rhythm | 4 (3) | need +3; novelty +1 |
| nature.leaf_path_predict | 4 (3) | need +3; interest +1 |
| music.abb_rhythm_predict | 4 (3) | need +3; novelty +1 |
| construction.free_build | 3 (3) | need +3 |
| music.drum_high_low_continue | 3 (2) | need +2; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 2; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 5: session — music: predictions in a new context

Session `syn-s03`, day 2, mode solo, independence verified protocol. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 11; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-2451454e0f29` | pattern.ab_alternation | prediction | **supports** (weak) | music | app, assistance none, first_exposure | R-PRD-01 — 3/3 rule-consistent, P(≥3) by chance 0.083333<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.083333); switches to the other item (alternation only, no repeating-unit idea) |

State after this step:

- **pattern.ab_alternation** — recognition: emerging (low), execution: emerging (low), prediction: emerging (low), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
  - pattern.ab_alternation:find_break: rule fit 2/2; unresolved rivals: run_center
  - pattern.ab_alternation:predict: rule fit 3/3; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 6: plan — adult available at home

**3 · Decided**

Request: day 3, mode co_play, adult available: True. Decision `dec-dd3bc1019cae`, inputs `35b00935b987`.

- **Selected: offline.kitchen_table_pattern** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution, pattern.ab_alternation:explanation)
  - explanation of pattern.ab_alternation is 'unknown' (confidence none)
  - an adult is available: off-screen activity meets a need
  - pattern.ab_alternation:explanation can only be evidenced with an adult present
- Basis: **evidence** — evidence-based components alone rank the selected option first
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Open rivals no catalog task can separate in pattern.ab_alternation:predict: alternate_last
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| offline.kitchen_table_pattern | 6 (5) | need +3; offline +1; adult_only +2 |
| offline.pattern_walk | 4 (3) | need +3; offline +1 |
| construction.free_build | 3 (3) | need +3 |
| music.free_rhythm | 3 (3) | need +3 |
| nature.frog_lily_extend | 3 (2) | need +2; interest +1 |
| nature.leaf_path_predict | 3 (2) | need +2; interest +1 |
| … 7 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- check screen_budget: 0/3 digital episodes on day 3; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 7: session — offline: adult observations (single observer)

Session `syn-s04`, day 3, mode guided_offline, independence unverified. Followed the last recommendation: **yes** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 0; mentor observations: 2

**2 · Interpreted** (evidence with competing explanations)

- note:  (adult's own reading stored, not used: "I think she really understands patterns now")

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-bd1e9ebef27b` | pattern.ab_alternation | execution | **supports** (weak) | home | mentor, assistance none, observation | R-MEN-01 — adult saw 'extended_pattern_correctly'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea |
| `ev-c09176a61677` | pattern.ab_alternation | explanation | **supports** (weak) | home | mentor, assistance none, observation | R-MEN-01 — adult saw 'described_rule'<br>competing: single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea |
| `ev-718bbaa00c23` | pattern.ab_alternation | transfer | **supports** (weak) | home | mentor, assistance none, derived | R-TRF-01 — anchor `ev-4bed6cd6bd68` (nature, day 0) → home day 3<br>competing: the new context may share surface features with earlier ones; single adult's observation (observer expectation); adult cueing during the activity; a familiar home routine rather than the pattern idea |

State after this step:

- **pattern.ab_alternation** — recognition: emerging (low), execution: emerging (low), prediction: emerging (low), transfer: emerging (low), explanation: emerging (low), application: unknown (none), retention: unknown (none)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
  - pattern.ab_alternation:find_break: rule fit 2/2; unresolved rivals: run_center
  - pattern.ab_alternation:predict: rule fit 3/3; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 8: plan — nine days later

**3 · Decided**

Request: day 12, mode solo, adult available: False. Decision `dec-e8af92db5a2d`, inputs `5af07817231f`.

- **Selected: nature.frog_lily_extend** (objective pattern.ab_alternation; targets pattern.ab_alternation:execution)
  - execution of pattern.ab_alternation is 'emerging' (confidence low)
  - mentor-declared interest in 'nature' (soft preference, not evidence)
  - 'nature' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from nature.leaf_path_predict, nature.stepping_stone_break, construction.free_build, music.free_rhythm, construction.abb_tower_extend …; preference components or the tie-break decided
- Tie between nature.frog_lily_extend, nature.leaf_path_predict, nature.stepping_stone_break: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Open rivals no catalog task can separate in pattern.ab_alternation:predict: alternate_last
- Evidence considered: 2 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| nature.frog_lily_extend | 4 (2) | need +2; interest +1; novelty +1 |
| nature.leaf_path_predict | 4 (2) | need +2; interest +1; novelty +1 |
| nature.stepping_stone_break | 4 (2) | need +2; interest +1; novelty +1 |
| construction.free_build | 3 (3) | need +3 |
| music.free_rhythm | 3 (3) | need +3 |
| construction.abb_tower_extend | 3 (3) | need +3 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 12; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Step 9: session — predictions after 10 days without exposure: same structures as the music items (retention, not new evidence)

Session `syn-s05`, day 12, mode solo, independence verified protocol. Followed the last recommendation: **no** (fixtures are scripted).

**1 · Observed** (raw input, no interpretation)

- accepted training events: 11; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- `syn-s05:nature.leaf_path_predict#1:t1#1`: scored — structural_repeat, assistance none [structural_repeat]
- `syn-s05:nature.leaf_path_predict#1:t2#1`: scored — structural_repeat, assistance none [structural_repeat]
- `syn-s05:nature.leaf_path_predict#1:t3#1`: scored — structural_repeat, assistance none [structural_repeat]
- note: transfer not derived for pattern.ab_alternation:prediction in 'nature': the target context was seen before (first exposure there: day 0, presentation)

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-ed56ccd88a50` | pattern.ab_alternation | prediction | **supports** (weak) | nature | app, assistance none, structural_repeat | R-PRD-01 — 3/3 rule-consistent, P(≥3) by chance 0.083333<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.083333); switches to the other item (alternation only, no repeating-unit idea); same structure seen before with other symbols: not an additional independent success |
| `ev-07981992ffde` | pattern.ab_alternation | retention | **supports** (weak) | nature | app, assistance none, derived | R-RET-01 — 10 days without exposure; anchor `ev-2451454e0f29` (day 2)<br>competing: practice outside the app in between is unknown; random choice among the displayed options (P≥3/3 by chance = 0.083333); switches to the other item (alternation only, no repeating-unit idea); same structure seen before with other symbols: not an additional independent success |

State after this step:

- **pattern.ab_alternation** — recognition: emerging (low), execution: emerging (low), prediction: emerging (low), transfer: emerging (low), explanation: emerging (low), application: unknown (none), retention: emerging (low)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
  - pattern.ab_alternation:find_break: rule fit 2/2; unresolved rivals: run_center
  - pattern.ab_alternation:predict: rule fit 6/6; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 10: session — held-out check (evaluation only)

Session `syn-h01`, day 13, mode solo, independence verified protocol.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 0; mentor observations: 0
- evaluation intake (separate namespace, invisible to training): 6 events

**2 · Interpreted** (evidence with competing explanations)


State after this step:

- **pattern.ab_alternation** — recognition: emerging (low), execution: emerging (low), prediction: emerging (low), transfer: emerging (low), explanation: emerging (low), application: unknown (none), retention: emerging (low)
  - pattern.ab_alternation:extend: rule fit 3/3; unresolved rivals: alternate_last
  - pattern.ab_alternation:find_break: rule fit 2/2; unresolved rivals: run_center
  - pattern.ab_alternation:predict: rule fit 6/6; unresolved rivals: alternate_last
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 11: plan — final decision

**3 · Decided**

Request: day 13, mode solo, adult available: False. Decision `dec-edf0228cf359`, inputs `f0f87eca8cea`.

- **Selected: construction.free_build** (objective pattern.ab_alternation; targets pattern.ab_alternation:application)
  - application of pattern.ab_alternation is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.abb_tower_extend, music.free_rhythm, music.abb_rhythm_predict; preference components or the tie-break decided
- Tie between construction.free_build, construction.abb_tower_extend: more foundational objective first (prerequisite depth), then experience id
- Open rivals no catalog task can separate in pattern.ab_alternation:extend: alternate_last
- Open rivals no catalog task can separate in pattern.ab_alternation:find_break: run_center
- Open rivals no catalog task can separate in pattern.ab_alternation:predict: alternate_last
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.free_build | 4 (3) | need +3; novelty +1 |
| construction.abb_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.bead_string_fix | 3 (2) | need +2; novelty +1 |
| construction.block_tower_extend | 3 (2) | need +2; novelty +1 |
| music.free_rhythm | 3 (3) | need +3 |
| nature.frog_lily_extend | 3 (2) | need +2; interest +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 0/3 digital episodes on day 13; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- **held_out_transfer_candidate** — holdout.laundry_line_extend (laundry, day 13, execution): supports (weak), assistance none, rule fit 2/2; anchor ev-4bed6cd6bd68; structures practiced in training: 1; rivals explaining all answers: switches to the other item (alternation only, no repeating-unit idea)
