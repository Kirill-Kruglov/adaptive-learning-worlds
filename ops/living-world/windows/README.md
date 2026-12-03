# Living World on Windows

This launcher serves a production build of Living World for [Issue #15](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/15). Run it from a dedicated checkout or worktree. Generated releases and process state stay under the ignored `build/living-world/` directory in that checkout.

## Prerequisites

- An existing PowerShell 7 installation or the PowerShell 7 binary in the Codex runtime cache. Use an execution policy that already permits the checked-out script. Windows PowerShell 5.1 on the verified machine blocked this script under its current policy.
- Node.js 24. The launcher checks the Node in the Codex runtime cache, on PATH or in the standard Node.js installation directory. Pass `-NodePath` or set `POND_NODE` for another existing executable.
- pnpm 11.25.0 and Git for builds and updates. The launcher checks the pnpm module next to Node, in the Codex runtime cache and on PATH. Pass `-PnpmPath` or set `POND_PNPM` for another existing pnpm module or executable. npm is unnecessary.

If PowerShell 7 is missing from PATH and the Codex runtime cache is present, select its PowerShell executable in your terminal.

```powershell
$ps7 = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe'
$launcher = Resolve-Path .\ops\living-world\windows\preview.ps1
& $ps7 -NoProfile -File $launcher Build -Offline
& $ps7 -NoProfile -File $launcher Start
```

If PowerShell 7 is already open, run the script directly as `& $launcher Start` and use the same syntax for the other actions. `Build -Offline` uses an existing pnpm store. Omit `-Offline` when the project needs to fetch locked dependencies from its registry.

## Operate and update

| Action | Behavior |
| --- | --- |
| `Build` | Prepare the currently fetched `origin/main`. Export just the Living World source and build it using the frozen lockfile. An already complete build is reused. |
| `Start` | Serve the selected production build on [loopback port 4173](http://127.0.0.1:4173/). A repeated start reports the running instance. |
| `Status` | Print the running source commit, PID, URLs and log location, or show the prepared revision when stopped. |
| `Stop` | Stop this checkout's preview. The launcher checks the process ID and start time before stopping it. |
| `Restart` | Restart the selected build. While running, existing port, LAN and TLS options carry over unless overridden. |
| `Update` | Fetch main and automatically restore frozen dependencies and build a new revision. If a preview is running, switch it after the build succeeds and restore the previous preview on startup failure. An unchanged running revision stays up. |

```powershell
& $ps7 -NoProfile -File $launcher Status
& $ps7 -NoProfile -File $launcher Restart
& $ps7 -NoProfile -File $launcher Stop
& $ps7 -NoProfile -File $launcher Start
& $ps7 -NoProfile -File $launcher Update
```

Start and restart reuse the existing build and its local preview dependencies. They do not contact the registry. Use `-Port 4174` on Start or Restart if another process owns port 4173. Build releases and failed build attempts remain under `build/living-world/releases/` for inspection.

## LAN and physical-device checks

For an owner-only visual smoke test on a trusted LAN, find this PC's private IPv4 address with `ipconfig`. Pass that address explicitly. A second listener binds only to that address and restricts requests to the interface's IPv4 subnet. Windows Firewall and router policy still apply.

```powershell
& $ps7 -NoProfile -File $launcher Restart -LanAddress 192.168.1.132
```

For a fresh start, the Windows launcher also accepts the companion workflow's [`POND_PREVIEW_HOST` setting](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/17). Set it in the current shell to a specific RFC 1918 IPv4 address. An explicit `-LanAddress` takes precedence. The Windows launcher defaults to loopback when neither is supplied. Both previews default to port 4173. The Windows launcher reuses the staged release and manages a background process. The companion `pnpm run start:lan` command builds from its current checkout and runs in the foreground.

Use the LAN URL printed by the launcher. To return to loopback-only mode, run Stop followed by Start with `POND_PREVIEW_HOST` unset. The LAN IP can change with DHCP.

Plain LAN HTTP supports a visual smoke test. To test service workers and offline reload on a physical device, use one of these secure-context routes.

- **Trusted LAN HTTPS.** Add `-TlsCertificate path\to\certificate.pem -TlsKey path\to\key.pem` with the LAN address. The PEM certificate must cover that IP and be trusted by the test browser. Keep the key outside Git and use the printed HTTPS URL.
- **Already authorized Android USB debugging.** With the device connected via USB, run `adb reverse tcp:4173 tcp:4173` and open `http://127.0.0.1:4173/` on Android. When finished, run `adb reverse --remove tcp:4173`. The desktop preview can stay loopback-only.

The launcher does not adjust execution policy, certificate trust, firewall rules or router settings. Use the private endpoint without forwarding it externally.

## Windows verification

Source revision `315737db88f5920220f243aaa92dcaf7e3486836`. PowerShell 7 found the cached Node.js 24.22.1 and pnpm 11.25.0 with Node and pnpm absent from the shell PATH. The launcher's frozen offline build reused all 32 packages from the existing store. The prototype's 8 unit and 17 Chrome browser tests passed. On the live preview Chrome rendered the pond, opened the caregiver panel and reloaded offline on loopback. The LAN address rendered from the Windows host. Start, stop, restart and unchanged update were exercised. The LAN HTTPS path returned HTTP 200 using a temporary certificate trusted for one test request, with no trust-store change.

In a separate checkout on port 4189, the environment option bound the expected LAN address and returned the source revision. An explicit empty `-LanAddress` kept it on loopback, and a wildcard environment value was rejected before binding.

This verification did not use a separate LAN client or an owner-controlled physical device. Keep Issue #15's physical-device evidence separate from these Windows results.
