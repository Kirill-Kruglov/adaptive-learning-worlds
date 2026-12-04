# Authoring platform milestones
Owner direction 2026-12-04. Pause expansion of Living Pond; preserve PRs 18–24 as reference experiments. No requirement to inherit their UI. Three independent acceptance gates, human and agent authoring equally supported.

## M1 Asset Studio
Accept briefs and image/audio references; support animation/video references through explicit backend capabilities. Generate static images, animation, sound and speech; calibrate versioned style and character profiles. Review candidates, compare revisions, selectively regenerate, manually import/edit, approve and export. Voice synthesis requires explicit speaker permission and restricted reference storage. Record provenance, rights, model/config, input/output hashes, job status, failures, time and resource use. Reproducible packaging distinct from stochastic generation. Local GUI and CLI/API share operations; no AI required to use editor. Use existing Ubuntu models first. No large downloads or host changes without approval.
Acceptance: owner independently submits a brief with references, reviews actual media, requests targeted correction, retains previous revision and exports approved package; agent performs same workflow through API.

## M2 Object Studio
Assemble assets into reusable entities with layers, pivots, hit regions, state machine, event/action bindings, animation and audio timeline. Support interactive preview and noninteractive cutscenes with playback/scrubbing. Swap presentation without changing semantic behavior. Human-editable configuration and visual editor, sandboxed extension mechanism. Acceptance: owner assembles and modifies a character and a mechanical object, tests reactions and exports a cutscene without agent intervention.

## M3 World Studio
Spatial editor for static/interactive objects, camera, inventory, portals, persistence, cross-object rules and scenario composition. All child-facing task interaction occurs in the scene or a full dedicated scene, not a side task panel. Configurable navigation, touch and accessible alternatives. Visual event-condition-action editor and reusable templates; advanced scripts sandboxed. Acceptance: novice author can build, preview, edit and export a small world without writing application code. Independent usability review before claiming high-school accessibility.

## Proposed storage
Google Drive owner-created private root, media/reference packages and review artifacts; GitHub source, schemas, tests and manifests. Local cache/workspace for generation; no direct runtime dependency on Drive. Immutable revision IDs and SHA256, explicit upload/download and verified manifests; no shared mutable database or concurrent overwrite. Restricted voice references separate from general asset access. No credentials in Git. Provider abstraction and local filesystem backend first; Drive connection and quota policy pending owner setup. Never publish assets or change sharing without authorization.

## Sequence
M1 first; M2/M3 design interfaces only until M1 review. Existing educational research continues separately. No child data or pilot. No merge without owner approval.
