# Scorcery case study

These four Python templates show how to edit the same recording in different ways. The camera coordinates, words and scores refer to one specific play session. For a different game or an ordinary MP4, start with [Studio](../../docs/studio.md).

| Template | Timing | Editorial idea |
| --- | --- | --- |
| [one.py](one.py) | 7.5 s | Put a one-word constraint above the scene, then show the real score. |
| [quiz.py](quiz.py) | 9 s | Give the viewer five seconds to play before revealing your move. |
| [reaction.py](reaction.py) | 8 s | Freeze the wizard, punch in on the spell, then cut back for the joke. |
| [story.py](story.py) | 12 s | Compare three rounds in stacked panels. Reveal one result at a time. |

## Rebuild an edit

Supply your own 480 × 854 JPEG frames under `runs/scorcery/`. The original captures and sound files are excluded. Each folder starts at `000.jpg` with three-digit numbering. Align the following events before rendering. These are selected source frames, so their frame numbers differ from the 30 fps output.

| Directory | Files | Cast begins | Impact |
| --- | --- | --- | --- |
| round1 | 000–138 | 061 | 090 |
| round2 | 000–129 | 056 | 089 |
| round3 | 000–129 | 060 | 082 |

Update all captions, scores, prompts and crop boxes to match what actually happened. Replace the example site name when adapting the templates. In a CUDA-enabled Python environment with PyTorch, FFmpeg and ffprobe available, run the following from the repository root. A Colab T4 runtime can also run the same commands after you copy in the project and your frame folders.

```sh
python -m pip install Pillow numpy
python recipes/scorcery/master.py
```

The master script uses CUDA for source cleanup, resampling and color conversion. It selects NVENC if available and otherwise uses libx264 for encoding. Four silent 2160 × 3840 MP4 files and a ZIP are written to `runs/scorcery/`. The graphics are rendered at 4K and the captured gameplay is upscaled. Move earlier exports before running another batch.

If you have a finished eight-second stereo mix, add it to the reaction cut without recompressing the picture.

```sh
ffmpeg -n -i runs/scorcery/Scorcery-Reaction-4K.mp4 -i media/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -t 8 -movflags +faststart runs/reaction-sound.mp4
```

See the [cue sheet](../../examples/reaction.json) for the comedy edit’s sound timing.
