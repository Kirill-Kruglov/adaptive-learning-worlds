# Architecture v0.1 — provisional

## Separation of concerns
1. Knowledge core: concept IDs, relationships, curriculum coverage and prerequisite graph.
2. Experience registry: versioned learning contracts, approved assets and composition rules.
3. Interactive runtime: touch, animation, audio, scene graph, bounded simulation and offline execution.
4. Evidence layer: deterministic event collection, event validation, contextual interpretations kept separate.
5. Learner model: uncertain per-person knowledge and research capability estimates.
6. Adaptive planner: selects experiences under curriculum and safety constraints; explainable audit log.
7. Mentor/teacher app: paired context, feedback, group management.
8. Studio and publication pipeline: AI-assisted authoring, tests, expert review, provenance and signed releases.

## Candidate technologies (not selected)
Web-first TypeScript runtime, React for surrounding UI, PixiJS or Phaser for 2D; compare Godot with a representative prototype. Rive or Spine for animation; Web Audio/Howler for audio; Matter.js/Rapier for bounded physics; Three.js/Babylon.js later; Capacitor for app packaging. Python/FastAPI services and PostgreSQL for relational storage; avoid premature graph DB adoption. WebSocket pairing, IndexedDB and service workers for offline experience.

## Monorepo sketch
```
apps/{kids,parent,mentor,studio}/
packages/{runtime,sdk,knowledge-core,experience-registry,evidence-engine,learner-model,adaptive-engine,content-validator}/
content/{knowledge,experiences,worlds,assets,curricula}/
research/{adaptive-learning,transfer,assessment}/
prototypes/{living-world,adaptive-lab}/
docs/
```

## Platform integrity
Runtime must treat every experience as untrusted data: declared capabilities, strict parameter schemas, compatible versioned behaviors, approved sources and integrity checks. Never conflate model-generated explanation with verified scientific source data.

## First architecture decision
Prefer documenting contracts and testing one interaction scene plus one adaptation loop before committing to full package structure.
