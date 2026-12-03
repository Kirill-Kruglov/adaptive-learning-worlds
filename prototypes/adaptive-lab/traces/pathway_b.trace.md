# Trace: pathway_b

> Synthetic fixture replay. Demonstrates the auditability of the adaptation loop; says nothing about real learning.

Planner 0.1.0 · interpreter 0.1.0 · catalog `7c5a6febaba6` · scenario `f1745c730d6d`

## Step 0: session — construction

Session `syn-s51`, day 0, mode solo.

**1 · Observed** (raw input, no interpretation)

- accepted events: 8; mentor observations: 0

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-0e9b4682ef64` | pattern.repeat.ab | execution | **supports** (weak) | construction | app, assistance none | R-EXT-01 — 3/3 rule-consistent, P(≥3) by chance 0.0833<br>competing: random choice among the displayed options (P≥3/3 by chance = 0.0833); switches to the other item; enough for AB, but no repeating-unit idea |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: emerging (low), prediction: unknown (none), transfer: unknown (none), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '3/3', 'position_bias': '1/3', 'repeat_last': '0/3', 'alternate_last': '3/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 1: session — home, two adults observed

Session `syn-s52`, day 1, mode guided_offline.

**1 · Observed** (raw input, no interpretation)

- accepted events: 0; mentor observations: 1

**2 · Interpreted** (evidence with competing explanations)


| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |
|---|---|---|---|---|---|---|
| `ev-05e3a0536e54` | pattern.repeat.ab | execution | **supports** (moderate) | home | mentor, assistance none | R-MEN-01 — mentor saw 'extended_pattern_correctly'<br>competing: adult cueing during the activity; a familiar home routine rather than the pattern idea |
| `ev-e4e4e2d54d88` | pattern.repeat.ab | transfer | **supports** (moderate) | home | mentor, assistance none | R-TRF-01 — from construction to home<br>competing: the new context may share surface features with earlier ones; adult cueing during the activity; a familiar home routine rather than the pattern idea |

State after this step:

- **pattern.repeat.ab** — recognition: unknown (none), execution: observed (medium), prediction: unknown (none), transfer: observed (low), explanation: unknown (none), application: unknown (none), retention: unknown (none); strategy fit {'rule': '3/3', 'position_bias': '1/3', 'repeat_last': '0/3', 'alternate_last': '3/3'}
- **pattern.repeat.abb** — recognition: unknown (none), execution: unknown (none), prediction: unknown (none), transfer: unknown (none)

## Step 2: plan — after pathway B

**3 · Decided**

Request: day 2, mode solo, adult available: False. Decision `dec-5267070c37eb`, inputs `09ba82c9d420`.

- **Selected: construction.abb_tower_extend** (objective pattern.repeat.abb; targets pattern.repeat.ab:competing_explanations, pattern.repeat.abb:execution)
  - execution of pattern.repeat.abb is 'unknown' (confidence none)
  - can separate the rule from alternate_last for pattern.repeat.ab
  - mentor-declared interest in 'construction' (soft preference)
- Tie between construction.abb_tower_extend, music.abb_rhythm_predict: more foundational objective first (prerequisite depth), then experience id

| Candidate | Score | Components |
|---|---:|---|
| construction.abb_tower_extend | 7 | need +3; diagnostic +3; interest +1 |
| music.abb_rhythm_predict | 7 | need +3; diagnostic +3; novelty +1 |
| music.clap_stomp_predict | 6 | need +3; transfer +2; novelty +1 |
| music.free_rhythm | 6 | need +3; transfer +2; novelty +1 |
| nature.leaf_path_predict | 6 | need +3; transfer +2; novelty +1 |
| nature.stepping_stone_break | 6 | need +3; transfer +2; novelty +1 |
| … 5 more in JSON | | |

Excluded:
- holdout.laundry_line_extend: reserved for held-out transfer evaluation; never selected during training
- offline.kitchen_table_pattern: off-screen activity needs an adult, and none is available
- offline.pattern_walk: off-screen activity needs an adult, and none is available

## Held-out evaluation ledger

Held-out transfer evidence. Never used by the learner state or the planner; reported for evaluation only.

- (no held-out sessions in this scenario)
