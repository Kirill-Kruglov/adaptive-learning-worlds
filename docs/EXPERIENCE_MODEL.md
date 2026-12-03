# Learning experience model v0.1

## Three conceptual graphs
**Knowledge graph**: concepts, relations, prerequisites and cross-domain links.
**Learning experience graph**: scenarios, interactions, objectives, evidence opportunities and composability contracts.
**Learner graph**: uncertain individualized state based on observations.

## Experience layers
- L0 primitives: validated visual/audio assets, object behaviors, simulations, constraints.
- L1 learning experiences: reviewable modular interactive scenes and real-world instructions.
- L2 scenarios: bounded compositions of known experiences and parameters.
- L3 trajectories: personalized sequences pursuing coverage and understanding.

## Suggested contract (proposal)
```yaml
id: science.shadows.intro
version: 0.1.0
age_guidance: [3, 5]
objectives: [physics.light.shadow_prediction]
prerequisites: []
modes: [solo, co_play, classroom]
interaction: [drag, predict, compare]
real_world_extension: true
parameters:
  light_position: {min: 0, max: 1}
  object_shape: {choices: [circle, square, tree]}
evidence:
  - dimension: prediction
    event: prediction_submitted_before_reveal
  - dimension: transfer
    event: new_shape_prediction
scientific_model_ref: models/light-ray-approximation
fiction_overlay: optional
status: draft
```

## Executable composition
Compatibility must be checked via declared inputs/outputs, objective semantics, allowed parameter ranges, content and dependency versions, safety, accessibility and runtime permissions. A valid combination is **not automatically pedagogically useful**.

## Offline activities
A module may describe activities with parent or educator, physical materials, safety instructions and later evidence collection. Digital-first should not imply screen-only.
