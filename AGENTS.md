# Agent collaboration

Read README.md, docs/PRINCIPLES.md, docs/MVP_SPEC.md and the assigned issue before editing. Foundation requirements are binding; candidate technologies and research hypotheses are not decisions.

- One issue and isolated branch/worktree per assignment; do not merge or overwrite another agent's work. Open a PR with scope, tests, limitations, evidence and unresolved decisions.
- Keep code, content and scientific claims separate. Use original placeholder assets; record provenance and licenses. No child data, secrets, telemetry or unreviewed generated content in prototypes.
- Do not change host configuration, install system packages, download large models or stop existing services without owner approval. Project-local dependencies may be proposed with lockfiles and documented commands.
- Prefer small reproducible tests, deterministic seeds, offline execution and explicit failure states. Never report unrun tests as passed.
- Record architecture alternatives and tradeoffs in ADRs; no final engine or model selection without owner review.
- Prototype A owns prototypes/living-world/; Prototype B owns prototypes/adaptive-lab/. Shared contract changes require explicit coordination through an issue/PR. Do not build a full platform yet.
- Minimal provisional interoperability: versioned JSON observations with event_id, session_id (synthetic/local), sequence, experience_id, experience_version, action, object_id (optional), payload and assistance (unknown/none/assisted). Sequence is monotonic within session; no personal identifiers. Runtime records observable actions, not inferred mastery. Evidence interpretation belongs to Adaptive Lab. Both prototypes may use fixtures; no live integration required for first spike.
- Use English for repository documentation and identifiers unless an issue specifies otherwise. Preserve user-facing localization capability.
- Independent review should check behavior and evidence, not merely style. Owner approves merges.
