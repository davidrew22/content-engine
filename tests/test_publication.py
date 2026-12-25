"""Publication dates must belong to the post, independent of collection time."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import publication as pub


class PublicationTests(unittest.TestCase):
    def test_instagram_requires_matching_creator(self):
        page = ('<meta property="og:description" content="43 likes - games on December 11, 2026: &quot;game&quot;">'
                '<meta property="article:published_time" content="2026-12-24">')
        self.assertEqual(pub.parse_day('Instagram', 'games', 'xyz', page), '2026-12-11')
        self.assertEqual(pub.parse_day('Instagram', 'other', 'xyz', page), '')
        self.assertEqual(pub.parse_day('Instagram', 'games', 'xyz', page.replace('games', 'more.games')), '')

    def test_youtube(self):
        page = '<meta content="2026-12-13" itemprop="datePublished"><meta itemprop="videoId" content="abc">'
        self.assertEqual(pub.parse_day('YouTube', 'mygame', 'abc', page), '2026-12-13')
        self.assertEqual(pub.parse_day('YouTube', 'mygame', 'other', page), '')
        self.assertEqual(pub.parse_day('YouTube', 'mygame', 'abc', ''), '')

    def test_tiktok(self):
        page = ('<script type="application/ld+json">{"@type":"VideoObject",'
                '"url":"https://www.tiktok.com/@game/video/123",'
                '"uploadDate":"2026-12-13T01:00:00Z"}</script>')
        local_date = dt.datetime.fromisoformat('2026-12-13T01:00:00+00:00').astimezone().date()
        self.assertEqual(pub.parse_day('TikTok', 'game', '123', page), str(local_date))
        self.assertEqual(pub.parse_day('TikTok', 'game', '12', page), '')

    def test_candidate_and_storage(self):
        rows = app.social_rows('Instagram', [dict(platform='Instagram', account='games', followers='25000',
            posts=[[str(i), str(v)] for i, v in enumerate([1,2,3,20000,85000,91000,94000,100000])])])
        self.assertFalse(list(pub.candidates(rows, 24999)))
        self.assertFalse(list(pub.candidates(rows[1:], 25000)))
        hit, = pub.candidates(rows, 25000)
        self.assertEqual(hit['views'], 100000)
        with tempfile.TemporaryDirectory() as d, patch.object(app, 'HOME', Path(d)):
            job = dict(id='a'*32, sources={'Instagram':dict(state='Searching')}, version=1, target=10000)
            app.inventory(app.HOME, job, rows)
            app.record_date(job, hit, '2026-12-13')
            saved = app.inventory(app.HOME, job, read=True)
            self.assertEqual([r['published'] for r in saved if r['published']], ['2026-12-13'])
            self.assertFalse(list(pub.candidates(saved, 25000)))
            self.assertEqual(job['datedVersion'], 1)
            self.assertTrue(app.can_date(job, 'Instagram'))
            job['sources']['Instagram']['failures'] = 1
            self.assertFalse(app.can_date(job, 'Instagram'))
