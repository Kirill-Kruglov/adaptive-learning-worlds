# Activity events for Issue #11

This document proposes an extension for [Issue #11](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/11). The prototype keeps activity state in memory and emits none of the events below. Existing free-play exports retain their envelope, IDs, actions and assistance value. Adaptive Lab PR #8 remains blocked.

## Activity vocabulary

| Proposed action | Observable record |
| --- | --- |
| `activity_entered` / `activity_exited` | Activity ID and revision, entry or exit, and an exit reason if known. Closing the tray is a valid exit. |
| `trial_presented` | Optional attempt ID for a future structured presentation, stimulus reference and presentation variant. Re-presenting the same stimulus opens another attempt. This prototype opens no scored trials. |
| `object_selected` / `object_placed` / `object_removed` | Local item instance ID and semantic kind. A placement includes a slot or basket and the prior location if known. Undo and returning an item to the tray remain visible actions. |
| `ripple_demo_requested` | Selected comparison preset. A preset button supplies model coordinates, so those coordinates are distinct from a measured pointer location. |
| `sequence_playback_started` / `sequence_playback_stopped` | Reference to the row presented, and its visual or sound representation. A playback request establishes that playback was requested. Audible delivery and attention are separate observations. |
| `hint_shown` / `outcome_revealed` / `trial_cancelled` | Explicit attempt boundaries for a future structured activity. Browsing a starter, extending a row and choosing a grouping are open play in this prototype. |

Semantic kinds are `frog`, `lily_pad`, `stone`, `leaf` and `water`. A sprite key, a local instance ID and a future attempt ID have different roles. The art alias `lily` belongs to presentation.

## Contract questions

- Choose an activity catalog namespace and agree which records belong in the shared envelope. Keep event order and dropped-record accounting explicit across batches. Distinguish a reused starter from a new presentation and associate any hint or reveal with the correct attempt.
- Define how an interrupted session closes an attempt and when a missing record leaves provenance unknown. Store measured input modality separately from assistance. Assistance defaults to unknown, and the local UI cannot verify independence.
- Specify whether changing a starter or playing the reference exposes a response before any future scored task. Agree on what an exact repeat and a presentation variant mean before using them in analysis.
- Agree on a browser-to-lab fixture with cancellation, missing records, assistance, repeated presentations and a legitimate response once the shared contract is approved. These optional interactions provide no basis to infer mastery, transfer or independence.
