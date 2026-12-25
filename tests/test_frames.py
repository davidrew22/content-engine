import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import frame_lab
from scripts.frame_notes import NOTES,review


class FrameLabTests(unittest.TestCase):
    def test_source_boundaries(self):
        for job,ids in [('..', ['xxxxxx']), ('a'*32, ['../abc']), ('a'*32,['abcde']*6)]:
            with self.assertRaises(ValueError):
                frame_lab.select_rows(job,ids)

    def test_cached_lookup_and_membership(self):
        job='a'*32
        with tempfile.TemporaryDirectory() as d, patch.multiple(frame_lab, HOME=Path(d),CACHE=Path(d),STATE={}):
            row=dict(platform='Instagram',url='https://www.instagram.com/a/reel/Dg5osAQKPpS/',views=100000,followers=20)
            Path(d,job+'.json').write_text(json.dumps(dict(url='https://scorcery.io/',rows=[row])))
            Path(d,'Dg5osAQKPpS.json').write_text(json.dumps(dict(duration=20.2)))
            with self.assertRaises(ValueError):
                frame_lab.request_analysis(job,['notInSample'])
            self.assertEqual(frame_lab.request_analysis(job,['Dg5osAQKPpS'])['items'][0]['status'],'ready')
            self.assertEqual(frame_lab.result_for('Dg5osAQKPpS')['review']['title'],'Let viewers guess the spell')

    def test_notes(self):
        for key,(duration,notes) in NOTES.items():
            times=[b['t'] for b in notes['beats']]
            self.assertEqual(times,sorted(times))
            self.assertLess(max(times),duration)
            self.assertTrue(notes['plan'] and notes['test'])
        try:
            import PIL
        except ImportError:
            self.skipTest("Optional image support missing")
        unknown=review('Dg5osAQKPpS',dict(duration=9,method='reel',series=[[0,0],[1,.1],[1.1,.5],[2,.01],[4,.2],[5,.01],[7,.01]]))
        self.assertEqual([b['t'] for b in unknown['beats']],[0,1.1,4])
        self.assertNotIn('drawing',unknown['summary'])
