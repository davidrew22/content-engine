import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    import studio
except ModuleNotFoundError as exc:
    if exc.name != "PIL":
        raise
    raise unittest.SkipTest("Install Pillow for Studio tests") from exc


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / "examples/reaction.json").read_text())

    def test_plan(self):
        studio.validate(self.plan)
        self.plan["beats"][1]["start"] = .1
        with self.assertRaises(ValueError):
            studio.validate(self.plan)

    def test_cue_path(self):
        self.plan["effects"][0]["file"] = "../private.wav"
        with self.assertRaises(ValueError):
            studio.validate(self.plan)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_recording_and_wav(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "source.mp4"
            target = folder / "audio.mp4"
            plan = dict(duration=1, brand="Sample", beats=[dict(text="TRY THIS", start=0, end=1)],
                        effects=[dict(file="click.wav", at=.25)])
            with wave.open(str(folder / "click.wav"), "wb") as wav:
                wav.setparams((1, 2, 48000, 0, "NONE", ""))
                wav.writeframes(b"\x00\x20" * 40 + b"\x00\x00" * 4800)
            studio.render(plan, None, None, source, 360, True)
            studio.render(plan, source, folder, target, 360, False)
            streams = json.loads(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(target)]))["streams"]
            self.assertEqual([s["codec_name"] for s in streams], ["h264", "aac"])
            self.assertEqual((streams[0]["width"], streams[0]["height"]), (360, 640))
            self.assertEqual(int(streams[0]["nb_frames"]), 30)
            with self.assertRaises(ValueError):
                studio.render(plan, source, folder, target, 360, False)
