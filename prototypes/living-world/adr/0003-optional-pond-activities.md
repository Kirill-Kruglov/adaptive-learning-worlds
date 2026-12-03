# ADR 0003 — Optional Pond activities

**Status** · Proposed for owner review in [Issue #13](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/13).

## Decision

Keep the existing interactive pond as the default. An optional tray exposes a ripple comparison, pattern extension, sorting and free composition. The activity model owns starter rows, semantic object kinds and reversible arrangements. DOM controls and the illustration map present the model. PixiJS and Phaser consume the same pond frame. The rhythm player maps the same object order to synthesized cues and visual beat highlights.

Water contact uses the same outer ellipse as the visible ripple. Distance changes when contact occurs and sufficiently distant rings fall short. This is a simplified screen-space model with a fixed spread and an anchor captured at emission. Leaf lift and emphasis affect display only. Reduced motion uses a still footprint and a contact outline.

The local tray state stays in memory. Existing pond interactions may still reach the existing recorder. Tray actions cannot enter that path, including the water comparison buttons. Proposed activity events are documented in [the Issue #11 proposal](../ACTIVITY_EVENTS_PROPOSAL.md).

## Tradeoffs

- A tray supports tap and keyboard input and can close without disturbing the pond. In compact layouts it may require scrolling. World-space dragging and embedding each activity in the art pack would make the scene more integrated and introduce additional touch and renderer coupling.
- Starter rows and size variants are fixed for reproducible review. They provide specific distinctions for adult discussion. The prototype keeps choices reversible and leaves correctness, assessment and generalization to future research.
- Existing original placeholder art makes both renderers testable while the Ubuntu art samples are in progress. New contact cues and small tiles need readability checks in both A and B presentations before an owner Alpha.
