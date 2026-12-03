# Willow Pond owner walkthrough

This is the world-first vertical slice for [Issue #22](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22). Start in the garden, with the pond to the east. The reference previews on 4173, 4186 and 4190 stay separate. Willow Pond uses port 4210 and its own browser-origin save.

## Open the preview

Use Node 24 and pnpm 11.25.0 from `prototypes/living-world/`.

```sh
pnpm install --frozen-lockfile
pnpm run build:world
pnpm run preview:world
```

Open [Willow Pond](http://127.0.0.1:4210/). On Windows, the existing Codex cache also works when Node and pnpm are absent from the ordinary terminal PATH.

```powershell
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies'
$node = Join-Path $runtime 'node\bin\node.exe'
$pnpm = Join-Path $runtime 'node\node_modules\pnpm\bin\pnpm.mjs'
& $node $pnpm install --offline --frozen-lockfile
& $node node_modules/vite/bin/vite.js build world-first
& $node node_modules/vite/bin/vite.js preview world-first --host 127.0.0.1 --port 4210 --strictPort
```

## Owner review sequence

1. **Explore the map.** Grab and drag the scene. Use two fingers to pan or pinch to zoom. Alternatively use the camera controls, focus the map and use arrow keys and plus/minus, or open **Places** to move the camera to a landmark. Places only repositions the map.
2. **Collect and carry.** Tap the four marked paper tokens in the garden. The basket carries two leaf marks and two wave marks. Try dragging across a token without collecting it. The leaf in the pond is movable, and the leaf's own arrow keys are an alternative to dragging.
3. **Use the tokens across locations.** Follow the trail east or use **Places → Bird grove**. Tap the nest hotspot. Pick a basket token and tap a nest space, or drag the token from the basket to the space. Group alike marks in pairs. Tap a placed token to take it back. With both pairs filled, the bird moves closer in the activity and on the map. The paper-token nest is make-believe play.
4. **Return and replay.** Use **Back to world**, Escape, or a two-finger right swipe beginning on the activity illustration. The same map position comes back. Reopen the nest to see its state. **Replay nest** starts another local instance and returns placed tokens to the garden. Tokens still carried remain in the basket.
5. **Investigate at the pond.** Tap **Water’s edge** to control near/far and short/wide ripple conditions. Optionally choose a picture before making a ripple. Repeat a setup and then vary one condition. The two most recent results remain available. This is a simplified model.
6. **Try the workshop.** Tap its hotspot. Cycle three connection tiles, then test the switch. The fictional lantern and workshop window glow when the path is joined. The toy is a local sandbox.
7. **Check local state.** Open **Controls** to hide or show the camera buttons, switch gesture return, or use reduced motion. Reload the page to restore the versioned save. **Save now**, **Restore saved**, and **Reset world** are in Controls. Reset requires confirmation and applies only to Willow Pond on this browser and origin.

## Evidence and boundaries

The desktop production build and synthetic Chrome interactions cover the cross-location loop, gesture cancellation, and local saves. Physical-device and screen-reader review remain pending. Use a separate checkout to run browser tests while the owner preview is running in this checkout. This prototype has no child testing, external requests, learner profile or observation export. Gameplay state and the small set of model results are held in the browser save. Review actions alone do not warrant claims about counting, reasoning, independence or mastery.

The world and activity art uses original procedural placeholders. A/B art and biological/rights review remain with the owner. See the [architecture decision](adr/0005-world-first-runtime.md) and [Windows–Ubuntu handoff](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/22#issuecomment-7389989823).
