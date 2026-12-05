# Owner walkthrough

## Try the mock workspace

1. Open `start-studio.cmd`, then choose **New project**. Name it `Lantern studies`.
2. Open **References** and import an image you made or have permission to use. Enter its source and rights. Try a short original WAV or MP4 clip and play it in the reference library.
3. Open **Style profiles**. Create a style named `Soft paper` with directions such as “Muted colors and broad silhouettes.” Use **Edit profile** to save a second version. Open **Version history** to see both.
4. In **Create**, enter `Evening lantern` as the asset name. Choose **Still image**, add a brief, pick `Soft paper` and select your image. Choose the reference role if more than one is available. **Save brief** lets you reopen the project before submitting.
5. Choose **Submit generation**. In **Jobs**, watch the job move from queued to ready. Open its candidate. The mock makes deterministic practice media. It uses reference hashes and settings for repeatability and does not interpret the reference content.
6. Choose **Request correction**, select **detail** under **File to change**, describe a change and queue it. Open the new revision from **Jobs**. Set **Compare file slot** to `detail`. Switch to `primary` to see that the earlier main file and its unchanged counterpart remain available.
7. Open **Provenance, licensing, and generation settings**. Check the media hashes and source. Reject one revision with a short note. Approve the revision you want to keep. For a manual change, choose **Replace a file** and select a previously imported reference or a new file. Studio makes a new revision that awaits its own decision.
8. In **Export approved work**, select the approved revision and choose **Download package**. Open the downloaded ZIP to find `manifest.json`, its checksum and the approved files. Reopen Studio and find the project and saved package again.

## Try an actual Ubuntu job

Use the [Ubuntu connection instructions](README.md#connect-the-ubuntu-worker) with the owner's existing private loopback connection. Select a backend that the **Ubuntu worker** dialog reports as available.

1. Import an original image with its rights and source. In **Create**, choose **Image Edit · Pillow Art** for a deterministic recolor, or choose the Qwen image editor if it is available. Attach the image in its `image` role. For Pillow, pick an accent color. For Qwen, describe a concrete edit in the brief.
2. Review the result and request a correction to `primary`. Change the accent color for Pillow or the edit instruction for Qwen. Open both revisions side by side. Verify the intended change and inspect the source and backend details before approval.
3. Approve the exact worker revision and download it from **Export approved work**. Studio labels it **Runtime**. The archive contains the shared manifest and runtime media. Keep mock or manual revisions out of this selection if you need a runtime package.

This prototype accepts ordered keyframe references when the worker advertises a compatible animation operation. Import keyframes in playback order. The Create form sends the selected references in their displayed order. For speech, the speaker's permission must cover synthesis, or the reference must have a suitable synthetic license. Review the recorded permission before creating the voice profile. A restricted speaker reference is separate from ordinary previewable audio.
