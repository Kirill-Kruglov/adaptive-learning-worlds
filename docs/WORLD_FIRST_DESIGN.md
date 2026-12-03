# World-first educational experience

Owner feedback supersedes the Pond play tray as the primary child-facing navigation. Preserve existing task models and tests; do not treat current UI as accepted Alpha.

## Owner requirements
- A coherent large interactive spatial world, rich animated objects, touch camera navigation (grab/swipe or two-finger gestures), embedded activities or spatial portals to dedicated views, gesture exit with configurable explicit navigation controls.
- Mini-games and sandboxes integrated into world interactions, including puzzles, memory, sorting, composition/decomposition, reproduction, hide-and-seek and age-appropriate strategy games. No assumption every three-year-old has the same skills.
- Persistent world state and inventory: collect, carry, use objects across locations; completed interactions visibly change the world; replay and related activities remain available. Adaptation changes world objects and activity views, not just a task menu.
- Progressive tools and representations (magnifier, microscope, binoculars, garden and workshop tools); complexity follows demonstrated capabilities and preferences, not age alone. Original naturalistic and minimalist representations with animation.
- Long-term curriculum includes electronics, circuits, programming/algorithms, mathematics, geometry, astronomy, mechanics, physics, chemistry, biology, ecology and geology. First demo demonstrates reusable design quality, not full curriculum coverage.

## Proposed prototype (requires owner review)
One continuous pond/garden/workshop map with camera and discoverable portals; inventory collect/carry/use loop; bird feeding with fictional safe tokens and alternative rules (color/count/rhythm); pond investigation; simple animated low-voltage fictional circuit or sequencing sandbox. Distinguish fictional rules from natural science; never encourage feeding wildlife berries or handling mains electricity. Preserve ten-module target in ALPHA_LEARNING_SCOPE.md but prioritize coherent vertical slice over count.

Separate world state, semantic objects, camera/input, inventory, activity instances, presentation and observation. Explicit gesture arbitration for tap/drag/pan/pinch and cancellation; visible accessible alternatives, no gesture-only requirement. Local versioned persistence, reset/replay without erasing observation provenance; no child data or telemetry. Adaptive changes should be predictable, non-coercive and reviewable. Shared observation contract remains Issue #11. No mastery inference or child pilot before existing gates.

Existing PRs #18–21 remain prototype evidence, not approved merges. Preserve review builds. Proposed new work should use isolated branches, coordinate shared interfaces and avoid duplicating runtimes.
