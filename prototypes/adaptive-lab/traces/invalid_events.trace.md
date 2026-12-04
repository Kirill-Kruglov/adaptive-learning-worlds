# Trace: invalid_events (evaluator view)

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.2.0 · interpreter 0.2.0 · catalog `1a7e4ee7eb0c` · scenario `73815824efca`

> Evaluator view: contains held-out results and reserved activity names. Share only the training view.

## Step 0: session — messy delivery

Session `syn-s61`, day 0, mode solo, independence unverified.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 6; mentor observations: 1
- rejected `syn-s61-x01`: personal_data_field (['child_name'])
- rejected `syn-s61-x02`: schema_invalid (["$.action: 'jump' not in ['experience_started', 'experience_ended', 'trial_presented', 'item_placed', 'item_selected', 'prediction_submitted', 'outcome_revealed', 'hint_shown', 'free_sequence_built', 'object_tapped']"])
- rejected `syn-s61-x03`: schema_invalid (["$.payload: missing required 'item'"])
- rejected `syn-s61-x04`: unknown_experience
- rejected `syn-s61-x05`: unsupported_experience_version (catalog has 0.1.0) [training]
- rejected `syn-s61-x06`: session_mismatch (batch is syn-s61)
- rejected `syn-s61-x07`: unknown_trial (t9) [training]
- rejected `syn-s61-x08`: response_not_in_options (alice) [training]
- rejected `<arrival 18>`: not_an_object
- rejected `syn-s61-e004`: conflicting_duplicate_event_id [training]
- rejected `syn-s61-e004`: response_without_open_presentation [training]
- rejected `syn-s61-x09`: sequence_conflict (sequence 5 already used by syn-s61-e005) [training]
- rejected `syn-s61-m01`: personal_data_field (['home_address'])
- ignored `syn-s61-e002`: duplicate_identical
- warning: reordered_by_sequence
- warning: sequence_gap (after 2, next 4)

**2 · Interpreted** (evidence with competing explanations)

- `syn-s61:nature.frog_lily_extend#1:t1#1`: scored — first_exposure, assistance unknown [independence_unverified]
- `syn-s61:nature.frog_lily_extend#1:t3#1`: scored — first_exposure, assistance unknown [independence_unverified]
- note: 'did_not_attempt' records no attempt; that is missing evidence, not failure

| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-f7afb57aa058` | pattern.ab_alternation | execution | **supports** (weak) | nature | app, assistance unknown, first_exposure | R-EXT-01 — 2/2 rule-consistent, P(≥2) by chance 0.166667<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.166667); switches to the other item (alternation only, no repeating-unit idea); independence not verified: help may have been given |

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: unverified_performance (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: session — prediction after reveal; response without presentation

Session `syn-s62`, day 1, mode solo, independence verified protocol.

**1 · Observed** (raw input, no interpretation)

- accepted training events: 5; mentor observations: 0
- rejected `syn-s62-e004`: response_without_open_presentation [training]

**2 · Interpreted** (evidence with competing explanations)

- `syn-s62:nature.leaf_path_predict#1:t1#1`: not_scored — prediction_after_reveal

State after this step:

- **pattern.ab_alternation** — recognition: unknown (none), execution: unverified_performance (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none)
- **pattern.abb_extension** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — planner still works with partial evidence

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-03d38ef67b19`, inputs `7126afa1a659`.

- **Selected: construction.bead_string_fix** (objective pattern.ab_alternation; targets pattern.ab_alternation:recognition)
  - recognition of pattern.ab_alternation is 'unknown' (confidence none)
  - 'construction' not used in the last 3 episodes
- Basis: **preference_or_tie** — evidence does not separate the selected option from construction.block_tower_extend, construction.free_build, music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm …; preference components or the tie-break decided
- Tie between construction.bead_string_fix, construction.block_tower_extend, construction.free_build, music.clap_stomp_predict, music.drum_high_low_continue, music.free_rhythm: more foundational objective first (prerequisite depth), then experience id
- Evidence considered: 0 item(s)

| Candidate | Score (evidence) | Components |
|---|---:|---|
| construction.bead_string_fix | 4 (3) | need +3; novelty +1 |
| construction.block_tower_extend | 4 (3) | need +3; novelty +1 |
| construction.free_build | 4 (3) | need +3; novelty +1 |
| music.clap_stomp_predict | 4 (3) | need +3; novelty +1 |
| music.drum_high_low_continue | 4 (3) | need +3; novelty +1 |
| music.free_rhythm | 4 (3) | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: holdout: reserved for held-out evaluation; never selected during training
- offline.kitchen_table_pattern: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline', 'co_play']
- offline.pattern_walk: adult: off-screen activity needs an adult, and none is available; mode: 'solo' is not a declared mode ['guided_offline']
- check screen_budget: 1/3 digital episodes on day 1; source: PLACEHOLDER default (Sprint 1: needs caregiver/institution policy)

## Evaluation ledger (evaluator only)

Evaluator view only. Held-out task performance, never used by the learner state or the planner. Labels are provisional; 'transfer candidate' needs an earlier independent training anchor.

- (no held-out results in this scenario)
