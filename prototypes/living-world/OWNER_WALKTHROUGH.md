# Living Pond owner walkthrough

This is an owner-operated prototype for [Issue #13](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/13). Review whether the pond invites exploration and whether the optional activities are understandable by looking and trying.

## Open the preview

For a fresh checkout, use Node 24 and pnpm 11.25.0. Run these from `prototypes/living-world/`. Port 4190 separates this follow-up from the owner previews on 4173 and 4186.

```sh
pnpm install --frozen-lockfile
pnpm run build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 4190 --strictPort
```

Open [Living Pond](http://127.0.0.1:4190/) in a WebGL-capable browser. The [Phaser comparison](http://127.0.0.1:4190/?engine=phaser) uses the same activity tray. After the selected renderer is cached, try an offline reload from this same loopback origin.

For trusted LAN review, start the LAN preview instead of the loopback-only command. On this Windows machine the cached Node and pnpm can be used from ordinary PowerShell.

```powershell
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies'
$node = Join-Path $runtime 'node\bin\node.exe'
$pnpm = Join-Path $runtime 'node\node_modules\pnpm\bin\pnpm.mjs'
& $node $pnpm install --offline --frozen-lockfile
$env:POND_PREVIEW_HOST = '192.168.1.132'
$env:POND_PREVIEW_PORT = '4190'
& $node scripts/start-lan.mjs
```

On an owner-operated phone or tablet connected to the same trusted Wi-Fi, open [the LAN preview](http://192.168.1.132:4190/). Use the address shown by the launcher if DHCP changes it. The preview listens on loopback and the assigned private IPv4 address. Network and firewall rules still apply. Plain LAN HTTP is suitable for interaction review. For the separate offline check, use an approved HTTPS or trusted Android USB loopback route. Keep this review adult-only.

## Explore

1. Start in the pond. Tap water, tap the frog and drag the leaf. Leave **Pond play** closed as long as you like.
2. Open **Pond play → Ripples**. Try **Near**, **Far** and **Out of reach**. Watch where the ring starts, when it reaches the leaf and when it falls short. **Reduce motion** uses a still footprint and a contact outline. The leaf's simulated bob never changes its draggable position.
3. Open **Pattern path**. Try the starter pictures with two kinds of objects, then the starter with a frog, a lily pad and a stone. Put any object in the next slot. Use **Undo** to try another continuation. Turn on **Sound** and choose **Play pattern** to hear the row. The highlight follows the row with sound muted too.
4. Open **Sort baskets**. Tap a small frog and a basket. Then put a small stone in the same basket. Try regrouping by shape or size. Tap a placed object to move it again or send it **Back to tray**.
5. Open **Make a row**. Compose a visual sequence and tap **Play your row**. Change the sequence and replay it. A second tap of the playback button stops the sequence. **Back to pond** closes the tray and preserves the draft on the current page.
6. Open **Caregiver** for a question and an away-from-screen activity tied to the selected tray. For a quick observation check, start a fresh page, use only the tray, and export local JSON. The activity actions should be absent. Tap the pond frog and export again to see the existing free-play observation with assistance `unknown`.

## Try the follow-up modules

1. **Frog life cycle.** Move the model time slider or tap a stage picture. Compare tails and legs in two pictures. In **Build the order**, place four pictures and optionally show the model order beside your own. Return to model time, choose an image for what might come next, then reveal the next model stage. Slider steps jump between snapshots and do not show elapsed biological time. [Science sources and review status](ALPHA_MODULES_REVIEW.md)
2. **Build a route.** Choose lily pads or stones, then tap open cells to place them in order. Start at the marked left bank and work toward the landing on the right. Try an upper route and a lower route around the reeds. Change **Near hop** or **Far hop**, then use **Try route** to see where the game frog reaches or stops. The arrows show directions, and keyboard users can move between cells with arrow keys. The frog's hop range is a game rule.
3. **Ripples → Try an experiment.** Explore with the free ripple buttons first. Start at **Far** with **Wide spread**. Before pressing **Run experiment**, point to the picture where the ring reaches the leaf or the picture with a gap. You can also run without a prediction. Repeat the same setup, then change only to **Short spread** and run again. Compare the two cards and try changing distance next. **Reduce motion** still shows reach and contact. Caregiver prompts offer a supervised off-screen comparison.

## Review notes

- Pattern starters are fixed AB, ABB, AAB and ABC examples. Baskets and rows are open-ended, and the prototype assigns no correctness or learning status. There are no tasks required to reach any part of the pond.
- Frog, lily pad and stone have distinct silhouettes and synthetic cues. Day and night still use the original runtime placeholders. The tray works with mouse, keyboard and emulated touch in Chrome.
- Remaining Sprint 1 Alpha work includes physical-device testing of this branch, scientific and accessibility review, A/B art-pack integration, shared contract approval, runtime-to-evidence replay and owner acceptance. Observation interpretation stays with Adaptive Lab.
