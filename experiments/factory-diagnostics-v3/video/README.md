# Supplementary Factory Observatory demo video

This video documents the supplementary interactive Factory Observatory experiment. It is separate from the already-submitted FL-200 project and its official YouTube video; it does not replace that submission.

Watch the [supplementary demo](factory-observatory-demo.mp4): approximately 92 seconds, H.264, 1440×900, with embedded captions and no audio. The complete MP4 was decoded successfully as a corruption check.

![Measured tuned results](results.png)

The sequence follows the requested story:

1. **Factory → logs and notes:** screen recording of the actual local Three.js app, animated bottles, timestamped evidence, maintenance notes, updated equipment logs and training-data provenance.
2. **Base performance:** actual published local evaluation metrics, clearly labeled **Balanced held-out subset: 120 runs, 240 views/model**. Each equipment cell has 120 observations.
3. **Distil fine-tuning:** a readable rendering of the actual successful Qwen3-4B job receipt, `1c9a71ab-3030-4742-9ce0-bd33699b730f`. Training used 2,144 rows (720 simulator seeds + 1,424 accepted teacher labels), three epochs and rank-64 LoRA. This is a completed-job receipt, not a reenactment of training progress.
4. **Tuned performance:** actual published metrics, the predeclared adaptation decision and the separate deployment-shift claim, followed by the local Results UI.

The score-card scenes reformat API values for readability without modifying them. Their captured frames are held longer in the edit; the factory and final app view are genuine animated screen recordings. The recorder refuses pending evaluation. No example was chosen to manufacture a success, no oracle answer substitutes for a prediction, and no real-factory validation is claimed. The final subset was defined before final inference; unused final families are not counted as evaluated.

## Capture and reproduce

Use an isolated Chrome/Playwright context so the user's tabs are unaffected. The local app must be available at `http://127.0.0.1:8787`. Install Playwright and make its module resolvable, or set `PLAYWRIGHT_MODULE` to an existing local installation. The capture script defaults to the macOS Google Chrome executable.

```sh
node capture.cjs factory
node capture.cjs training
# Run these only once the frozen local comparison is published complete:
node capture.cjs base
node capture.cjs tuned
python3 assemble.py --ffmpeg /path/to/ffmpeg
```

Early clips are trimmed and encoded as `factory-preview.mp4` (34 seconds) and `training-preview.mp4` (16 seconds); the assembly script combines those inspected clips with the final captures in the requested order and decodes the entire MP4 as a corruption check. Final metric screenshots and minimal source receipts remain local for verification.

Safe publication set: `factory-observatory-demo.mp4`, this README, `capture.cjs`, `assemble.py`, `.gitignore`, and the final measured-results still `results.png`. Intermediate recordings, capture timing files and local score receipts are ignored. No credentials, signed download URLs, browser profile, or raw final predictions belong in the video package.
