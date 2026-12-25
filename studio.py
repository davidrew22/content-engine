"""Assemble a vertical short from a local recording and a JSON timing sheet."""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FPS = 30


def number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"Expected a number between {low} and {high}")
    return value


def validate(plan):
    duration = number(plan["duration"], 0.5, 180)
    beats = plan["beats"]
    if not 1 <= len(beats) <= 24:
        raise ValueError("Use 1 to 24 non-overlapping caption beats")
    end = 0
    for beat in beats:
        start = number(beat["start"], end, duration)
        end = number(beat["end"], start, duration)
        if end - start < 1 / FPS or not 1 <= len(beat["text"].strip()) <= 64:
            raise ValueError("Each beat needs a short caption and at least one frame")
        if not re.fullmatch("#[a-fA-F0-9]{6}", beat.get("color", "#ffffff")):
            raise ValueError("Use six-digit hex colors")
    if not 1 <= len(plan["brand"].strip()) <= 48:
        raise ValueError("Set a brand name of 1 to 48 characters")
    if len(plan.get("effects", [])) > 32:
        raise ValueError("Use up to 32 sound cues")
    for cue in plan.get("effects", []):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+[.]wav", cue["file"]):
            raise ValueError("Effect names must be local WAV basenames")
        number(cue["at"], 0, duration - 1 / FPS)
        number(cue.get("gain_db", 0), -60, 6)


def label(path, text, color, width, size):
    face = ROOT / "fonts" / "BarlowCondensed-ExtraBold.ttf"
    font = ImageFont.truetype(str(face), size)
    size = min(size, int(size * width * .86 / max(1, font.getlength(text))))
    font = ImageFont.truetype(str(face), size)
    pad = max(3, size // 14)
    image = Image.new("RGBA", (width, size * 2))
    draw = ImageDraw.Draw(image)
    draw.text((width // 2, size), text, font=font, fill=color, anchor="mm",
              stroke_width=pad, stroke_fill="#110e25")
    image.save(path)


def render(plan, video, effects, output, width, demo):
    validate(plan)
    height = width * 16 // 9
    duration = plan["duration"]
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError("Choose a new .mp4 output path")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("Install ffmpeg and ffprobe on PATH")
    args = ["ffmpeg", "-v", "error", "-nostdin", "-n"]
    if demo:
        # Deterministic test pattern with motion. No platform or media access.
        args += ["-f", "lavfi", "-i", f"testsrc2=size={width}x{height}:rate={FPS}:duration={duration}"]
    else:
        if not video.is_file():
            raise ValueError("Supply an existing video")
        source = str(video.resolve())
        length = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                          "-show_entries", "stream=duration", "-of", "csv=p=0", source])
        if float(length) + .001 < duration:
            raise ValueError("The recording is shorter than the plan")
        args += ["-i", source]
    with tempfile.TemporaryDirectory() as tmp:
        filters = [f"[0:v]setpts=PTS-STARTPTS,fps={FPS},scale={width}:{height}:"
                   f"force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:"
                   "color=0x160d2e,setsar=1[v0]"]
        items = [*plan["beats"], dict(text=plan["brand"], start=0, end=duration, color="#ffda67")]
        for index, item in enumerate(items, 1):
            footer = index == len(items)
            strip = Path(tmp) / f"{index}.png"
            label(strip, item["text"], item.get("color", "#ffffff"), width,
                  width // (15 if footer else 8))
            args += ["-i", str(strip)]
            y = "H*0.8-h/2" if footer else "H*0.18-h/2"
            enable = f"gte(t,{item['start']})*lt(t,{item['end']})"
            filters.append(f"[v{index-1}][{index}:v]overlay=0:{y}:enable='{enable}'[v{index}]")
        tracks = []
        if effects:
            for index, cue in enumerate(plan.get("effects", []), 1):
                wav = (effects / cue["file"]).resolve()
                if wav.parent != effects.resolve() or not wav.is_file():
                    raise ValueError(f"Missing local sound file {cue['file']}")
                args += ["-i", str(wav)]
                delay = round(cue["at"] * 48000)
                gain = cue.get("gain_db", 0)
                filters.append(f"[{len(items)+index}:a]aresample=48000,volume={gain}dB,"
                               f"adelay={delay}S:all=1[a{index}]")
                tracks.append(f"[a{index}]")
        if tracks:
            filters.append("".join(tracks) + f"amix=inputs={len(tracks)}:normalize=0,"
                           f"alimiter=limit=0.84:latency=1,apad,atrim=duration={duration}[audio]")
        args += ["-filter_complex", ";".join(filters), "-map", f"[v{len(items)}]"]
        if tracks:
            args += ["-map", "[audio]", "-c:a", "aac", "-b:a", "256k", "-ac", "2"]
        output.parent.mkdir(parents=True, exist_ok=True)
        args += ["-t", str(duration), "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output.resolve())]
        subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--video", type=Path, help="Your local MP4. Its audio is omitted.")
    source.add_argument("--demo", action="store_true", help="Generate a moving test pattern.")
    parser.add_argument("--effects", type=Path, help="Directory of local WAV files listed in the plan")
    parser.add_argument("--width", type=int, choices=[360, 720, 1080, 2160], default=1080)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        render(plan, args.video, args.effects, args.out, args.width, args.demo)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(args.out)


if __name__ == "__main__":
    main()
