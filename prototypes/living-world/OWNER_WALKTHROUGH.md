# Living Pond owner walkthrough

This is an owner-operated prototype for [Issue #13](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/13). Review whether the pond invites exploration and whether the optional activities are understandable by looking and trying.

## Open the preview

For a fresh checkout, use Node 24 and pnpm 11.25.0. Run these from `prototypes/living-world/`. Port 4186 separates this preview from the existing owner deployment on 4173.

```sh
pnpm install --frozen-lockfile
pnpm run build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 4186 --strictPort
```

Open [Living Pond](http://127.0.0.1:4186/) in a WebGL-capable browser. The [Phaser comparison](http://127.0.0.1:4186/?engine=phaser) uses the same activity tray. Once the selected renderer is cached, the tray should open on an offline reload from this same loopback origin.

## Explore

1. Start in the pond. Tap water, tap the frog and drag the leaf. Leave **Pond play** closed as long as you like.
2. Open **Pond play → Ripples**. Try **Near**, **Far** and **Out of reach**. Watch where the ring starts, when it reaches the leaf and when it falls short. **Reduce motion** uses a still footprint and a contact outline. The leaf's simulated bob never changes its draggable position.
3. Open **Pattern path**. Try the starter pictures with two kinds of objects, then the starter with a frog, a lily pad and a stone. Put any object in the next slot. Use **Undo** to try another continuation. Turn on **Sound** and choose **Play pattern** to hear the row. The highlight follows the row with sound muted too.
4. Open **Sort baskets**. Tap a small frog and a basket. Then put a small stone in the same basket. Try regrouping by shape or size. Tap a placed object to move it again or send it **Back to tray**.
5. Open **Make a row**. Compose a visual sequence and tap **Play your row**. Change the sequence and replay it. A second tap of the playback button stops the sequence. **Back to pond** closes the tray and preserves the draft on the current page.
6. Open **Caregiver** for a question and an away-from-screen activity tied to the selected tray. For a quick observation check, start a fresh page, use only the tray, and export local JSON. The activity actions should be absent. Tap the pond frog and export again to see the existing free-play observation with assistance `unknown`.

## Review notes

- Pattern starters are fixed AB, ABB, AAB and ABC examples. Baskets and rows are open-ended, and the prototype assigns no correctness or learning status. There are no tasks required to reach any part of the pond.
- Frog, lily pad and stone have distinct silhouettes and synthetic cues. Day and night still use the original runtime placeholders. The tray works with mouse, keyboard and emulated touch in Chrome.
- Remaining Sprint 1 Alpha work includes physical-device testing of this branch, A/B art-pack integration, shared contract approval, runtime-to-evidence replay and owner acceptance. Observation interpretation stays with Adaptive Lab.
