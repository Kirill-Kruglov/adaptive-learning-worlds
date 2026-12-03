# ADR 0004 — Life cycle, spatial routes and water research

**Status** · Proposed for Issue #13 owner review.

## Decisions

- Keep life-cycle stages, route rules and water experiment state in pure local models. DOM views consume them through the same optional tray as the earlier activities. PixiJS and Phaser consume the same projected water state.
- Represent frog development with manually selectable ordered snapshots. A prediction is an optional picture selected before the model shows the next snapshot. A reference order can be shown beside a separate reconstruction. Record the biological scope, sources and pending review alongside the prototype.
- Use an orthogonal board with selectable one- or two-cell hops for the fictional route. A learner places steps in order, can turn on a landing and can test alternative paths. The board shows the planned and visited directions. A result describes what the toy route did.
- Keep the water research loop inside the water tray. Between successive tests, allow a change to distance or max spread. Hold expansion rate constant. An unchanged run is also available. Preserve the two most recent experiments for comparison and use the same reach calculation for the pond animation.
- Keep all new activity state in memory. Preserve the existing observation recorder and keep shared event decisions in Issue #11.

## Tradeoffs

- An ordinal slider supports comparison and replay, and real elapsed time is outside the model. A species-specific continuous simulation would require reviewed development data and stronger biological assumptions.
- A small board gives touch targets predictable positions and permits an outcome without moving the pointer continuously. Spatial movement on the full pond would add renderer-dependent hit regions. The route uses immediate tracing so the same interaction works with reduced motion.
- Two water result cards make comparisons easy to revisit. Holding only the latest pair bounds state and keeps the display small. Recording a long investigation will need a separate contract and a privacy decision.
- Previews on the trusted LAN bind to the selected private address and loopback. The extra configurable port keeps existing owner previews available. Physical-device offline validation uses a separate secure-context route.
