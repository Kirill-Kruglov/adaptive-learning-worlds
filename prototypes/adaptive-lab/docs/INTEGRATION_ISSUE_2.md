# Proposed integration fixture for Issue #2 (the pond prototype)

**Status:** proposal for coordination. Neither prototype depends on the other, and no live integration
is needed for the first spike (AGENTS.md). Nothing here changes Prototype A's code.

## What the pond runtime would emit

The fixture [`fixtures/integration/pond_runtime_sample.json`](../fixtures/integration/pond_runtime_sample.json)
is a frog-and-lily pattern row inside the pond scene, using the AGENTS.md envelope. In order:
- the child taps a frog (exploration);
- extends the first row correctly;
- gets an in-app hint on the second row and then answers.

```json
{"schema": "alw.observation.v0.1", "event_id": "local-pond-e003", "session_id": "local-pond-demo", "sequence": 3,
 "experience_id": "nature.frog_lily_extend", "experience_version": "0.1.0", "action": "item_placed",
 "object_id": "slot-5", "payload": {"trial_id": "t1", "item": "frog"}, "assistance": "none"}
```

A test (`tests/test_replay.py::IntegrationFixtureTest`) checks four things:
- the fixture passes ingest;
- the hinted answer is interpreted as *assisted*;
- the clean answer is *unknown*, because a runtime export carries no verified independence protocol;
- the frog taps are recorded but not interpreted.

**v0.2 lifecycle requirement.** A response is scored only inside its own open presentation, inside an
open episode of the same experience (`experience_started` → `trial_presented` → optional `hint_shown`
/ `outcome_revealed` → response → `experience_ended`). An answer given after `outcome_revealed` is
not scored. A sequence gap inside an attempt makes its independence unverifiable.

## Minimal action vocabulary needed by Adaptive Lab

| Action | When | Payload |
|---|---|---|
| `experience_started` / `experience_ended` | scene or activity boundaries | `{}` / `{reason: completed, exited or timeout}` |
| `trial_presented` | a pattern row becomes visible and answerable | `{trial_id}` |
| `item_placed` | child drags an item into the next slot (extend) | `{trial_id, item}`; item must be a displayed option |
| `item_selected` | child taps a position (find the break) | `{trial_id, index}` |
| `prediction_submitted` | child commits a guess **before** the reveal | `{trial_id, item}` |
| `outcome_revealed` | the scene shows or plays the answer | `{trial_id}` |
| `hint_shown` | the runtime gives a hint | `{trial_id, level}` |
| `free_sequence_built` | free play produced a sequence | `{items: [...]}` |
| `object_tapped` | exploratory taps outside a trial | `{}`, with `object_id` |

## Requests to Prototype A (to discuss in #2)

1. **Report actions, not judgments.** No `correct`, `score` or `mastery` fields. Interpretation belongs
   to Adaptive Lab (AGENTS.md).
2. **Order events reliably.** Emit `outcome_revealed` as its own event, so a prediction can be told
   apart from a reaction to what the child already saw.
3. **Be honest about assistance.** Default `assistance` to `unknown` in **every** mode, including solo.
   Solo, keyboard or touch input gives no basis for independence. Mark `assisted` when the runtime
   itself helps (hints are also events). Independence comes only from a separately verified
   protocol in session metadata. (This revises the v0.1 request, which said `none` in solo; see
   review finding 5.)
4. **Use the specification's trial ids** (`t1`, `t2`, …) and its option names. Responses outside the
   displayed options are rejected, which also keeps free text out of the record.
5. **No personal fields and no wall-clock timestamps.** Use a session id with a `syn-` or `local-`
   prefix and a per-session day offset. Payload keys that look like personal data are rejected.
6. **Version the experience.** `experience_version` must match the catalog. A mismatch is rejected,
   never guessed.

## Shared-contract proposals (Issue #11)

These are proposals for the shared contract, not decisions:
- a runtime-provided attempt/presentation id;
- an explicit cancellation transition;
- session metadata (`day` offset, `mode`, `assistance_verification`);
- the concept id migration (`pattern.repeat.ab` → `pattern.ab_alternation`).

See [ASSUMPTIONS Part 3](ASSUMPTIONS.md). Until they are agreed, the lab derives attempt
instances from event order.

## Open points

- Where the pond scene's pattern rows live in the shared content catalog, so both prototypes use one
  specification instead of two copies.
- Whether sound-only trials (music) need an extra `audio_played` action for accessibility analysis.
- Whether to use JSON Lines or arrays for transport. The lab accepts arrays today; JSON Lines is a
  trivial adapter.
