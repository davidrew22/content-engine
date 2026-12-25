# Make a short from your own footage

Choose one promising format in the research dashboard. Write down the opening question, the action viewers need to follow and the result they should see. Capture a new example in your app. Time the cuts to that recording.

Install Pillow with `python -m pip install -r requirements.txt`. The renderer also calls `ffmpeg` and `ffprobe` from PATH. Run these examples from the repository root.

## Change the timing

Copy [reaction.json](../examples/reaction.json) to `my-cut.json`. Set `duration` to the length of the cut, `brand` to your product and `beats` to an ordered list of captions. Start and end times are seconds from the beginning of the clip. Use brief phrases and six-digit hex colors. Leave gaps for reactions. Render a quick proof with a synthetic moving background first.

```sh
python studio.py my-cut.json --demo --width 360 --out runs/proof.mp4
python studio.py my-cut.json --video media/recording.mp4 --out runs/first.mp4
```

The default export is 1080 × 1920 at 30 fps. Choose width 360, 720, 1080 or 2160. The input starts at zero and must cover the full edit. Wide recordings get padding to preserve the whole picture. Shorten the plan or trim your recording first if needed. Each export needs a new filename.

## Sync sound effects

The original audio is muted. Use WAV files you created or have permission to use. Put the files in `media/sfx/` and edit the `effects` array. Each entry names a WAV basename, its onset in seconds and optionally a gain in dB. Remove cues you don't need. The supplied plan places the reveal at 0.53 seconds, a pause at 1.57, the action at 3.73, the surprise at 4.90 and the final callback at 6.33.

```sh
python studio.py my-cut.json --video media/recording.mp4 --effects media/sfx --width 2160 --out runs/final.mp4
```

Without `--effects` the output is silent. With effects the renderer mixes at 48 kHz, limits peaks and encodes AAC. Listen to the last second and the first second together before publishing. No content is posted automatically.

## Keep your work private

Keep recordings and effects in `media/`, and exported videos and scans in `runs/`. Both directories are ignored by Git. Review staged files before pushing. Never share browser profiles, session cookies, credentials, scans or assets without permission.

The bundled Barlow Condensed and Bungee fonts have their respective [Barlow](../fonts/barlowcondensed-OFL.txt) and [Bungee](../fonts/bungee-OFL.txt) license files.
