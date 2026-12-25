"""Offline YouTube storyboard tests. No network, audio or playable clips."""
import base64
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from scripts import storyboard
except ModuleNotFoundError as exc:
    if exc.name != 'PIL':
        raise
    raise unittest.SkipTest('Optional image support missing') from exc


VID = 'abcdefghijk'
ROW = dict(account='channel', url='https://www.youtube.com/shorts/'+VID)
BASE = 'https://i.ytimg.com/sb/'+VID+'/storyboard3_L$L/$N.jpg?key=test'


def watch(*levels, base=BASE, duration=4, status='OK'):
    player = dict(videoDetails=dict(lengthSeconds=str(duration), channelId='channel', videoId=VID),
                  playabilityStatus=dict(status=status),
                  storyboards=dict(playerStoryboardSpecRenderer=dict(spec='|'.join([base, *levels]))))
    return io.BytesIO(('var ytInitialPlayerResponse = ' + json.dumps(player) + ';').encode())


def tile(width, height, color):
    stream = io.BytesIO()
    storyboard.Image.new('RGB', (width,height), color).save(stream, 'JPEG')
    stream.seek(0)
    return stream


class StoryboardTests(unittest.TestCase):
    def test_densest_preview_track_and_tile_order(self):
        with patch.object(storyboard, 'fetch', side_effect=[
            watch('10#10#8#2#2#0#M$M#test', '20#20#4#2#2#1000#M$M#test'),
            tile(20,20,'red'), tile(20,20,'green'), tile(40,40,'blue')]) as get:
            result = storyboard.analyze(ROW)
        self.assertEqual(result['frames'],8)
        self.assertEqual(result['interval'],0.5)
        self.assertEqual(result['method'],'storyboard')
        self.assertEqual([s['t'] for s in result['samples']], [i/2 for i in range(8)])
        self.assertIn('_L0/M1.jpg', get.call_args_list[-2][0][0])
        self.assertIn('_L1/M0.jpg', get.call_args_list[-1][0][0])
        self.assertEqual([s['t'] for s in result['detail']], [0,1,2,3])
        image = base64.b64decode(result['detail'][0]['thumb'].split(',')[1])
        self.assertEqual(storyboard.Image.open(io.BytesIO(image)).size,(20,20))
        data = base64.b64decode(result['samples'][-1]['thumb'].split(',')[1])
        self.assertGreater(storyboard.Image.open(io.BytesIO(data)).getpixel((0,0))[1], 100)
        json.dumps(result)

    def test_unavailable_detail_preserves_dense_samples(self):
        with patch.object(storyboard, 'fetch', side_effect=[
            watch('10#10#4#2#2#0#M$M#test','20#20#2#2#1#2000#M$M#test'),
            tile(20,20,'green'), OSError('Unavailable')]):
            result = storyboard.analyze(ROW)
        self.assertNotIn('detail', result)
        self.assertEqual(result['frames'], 4)

    def test_reject_unavailable_or_mismatched_channels_and_hosts(self):
        for row, page in [
            (dict(ROW,account='wrong'),watch('10#10#4#2#2#0#M$M#test')),
            (ROW,watch('10#10#4#2#2#0#M$M#test',status='LOGIN_REQUIRED')),
            (ROW,watch('10#10#4#2#2#0#M$M#test',base=BASE.replace('i.ytimg.com','other.example'))),
            (ROW,watch('10#10#4#2#2#0#M$M#test',base=BASE.replace(VID,'wrong'))),
            (ROW,watch('10000#10000#4#2#2#0#M$M#test')),
            (ROW,watch()),
        ]:
            with patch.object(storyboard, 'fetch', return_value=page) as get:
                with self.assertRaises(ValueError):
                    storyboard.analyze(row)
                self.assertEqual(get.call_count,1)

    def test_even_sampling_clamps_at_150_and_ignores_padding(self):
        with patch.object(storyboard, 'fetch', side_effect=[
            watch('10#10#200#20#10#20#M$M#test',duration=4),tile(200,100,'red')]):
            result = storyboard.analyze(ROW)
        self.assertEqual(result['frames'],150)
        self.assertEqual(result['samples'][0]['t'],0)
        self.assertEqual(result['samples'][-1]['t'],3.98)
        with patch.object(storyboard, 'fetch', side_effect=[
            watch('10#10#5#5#1#1000#M$M#test',duration=4),tile(50,10,'red')]):
            result = storyboard.analyze(ROW)
        self.assertEqual(result['frames'],4)
