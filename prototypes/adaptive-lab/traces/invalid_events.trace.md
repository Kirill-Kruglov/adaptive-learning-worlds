# Trace: invalid_events

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `a8cd2e1dbda1`

## Step 0: session — messy delivery

Session `syn-s61`, day 0, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 7; mentor observations: 1
- rejected `syn-s61-e004`: conflicting_duplicate_event_id
- rejected `syn-s61-x01`: personal_data_field (['child_name'])
- rejected `syn-s61-x02`: schema_invalid (["$.action: 'jump' not in ['experience_started', 'experience_ended', 'trial_presented', 'item_placed', 'item_selected', 'prediction_submitted', 'outcome_revealed', 'hint_shown', 'free_sequence_built', 'object_tapped']"])
- rejected `syn-s61-x03`: schema_invalid (["$.payload: missing required 'item'"])
- rejected `syn-s61-x04`: unknown_experience
- rejected `syn-s61-x05`: unsupported_experience_version (catalog has 0.1.0)
- rejected `syn-s61-x06`: session_mismatch (batch is syn-s61)
- rejected `syn-s61-x07`: unknown_trial (t9)
- rejected `syn-s61-x08`: response_not_in_options (alice)
- rejected `<arrival 18>`: not_an_object
- rejected `syn-s61-x09`: sequence_conflict (sequence 5 already used by syn-s61-e005)
- rejected `syn-s61-m01`: personal_data_field (['home_address'])
- ignored `syn-s61-e002`: duplicate_identical
- warning: reordered_by_sequence
- warning: sequence_gap (after 2, next 4)

**2 · Interpreted** (evidence with competing explanations)

- nature.frog_lily_extend/t2: not_scored — response_without_presentation
- note: 'did_not_attempt' records no attempt; that is missing evidence, not failure

| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-98f0563414c5` | pattern.repeat.ab | execution | **supports** (weak) | nature | app, assistance none | R-EXT-01 — 2/2 rule-consistent, P(≥2) by chance 0.1667<br>competing: random choice among the displayed options (P≥2/2 by chance = 0.1667); switches to the other item; enough for AB, but no repeating-unit idea |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '2/2', 'position_bias': '1/2', 'repeat_last': '0/2', 'alternate_last': '2/2'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: session — prediction after reveal; response without presentation

Session `syn-s62`, day 1, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 6; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)

- nature.leaf_path_predict/t1: not_scored — prediction_after_reveal
- nature.leaf_path_predict/t2: not_scored — response_without_presentation

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '2/2', 'position_bias': '1/2', 'repeat_last': '0/2', 'alternate_last': '2/2'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — planner still works with partial evidence

**3 · Decided**

Request: day 1, mode solo, adult available: False. Decision `dec-0a64d14e097f`, inputs `f77098d65b76`.

- **Selected: construction.abb_tower_extend** (objective pattern.repeat.abb; targets pattern.repeat.ab:competing_explanations, pattern.repeat.abb:execution)
  - execution of pattern.repeat.abb is 'unknown' (confidence none)
  - can separate the rule from alternate_last for pattern.repeat.ab
  - 'construction' not used in the last 3 episodes
- Tie between construction.abb_tower_extend, music.abb_rhythm_predict: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.abb_tower_extend | 7 | need +3; diagnostic +3; novelty +1 |
| music.abb_rhythm_predict | 7 | need +3; diagnostic +3; novelty +1 |
| construction.bead_string_fix | 4 | need +3; novelty +1 |
| construction.free_build | 4 | need +3; novelty +1 |
| music.clap_stomp_predict | 4 | need +3; novelty +1 |
| music.free_rhythm | 4 | need +3; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
