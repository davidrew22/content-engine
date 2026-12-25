"""Offline checks for bulk checkpoints, deduplication and source isolation."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from bulk_topics import expand


class BulkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.multiple(app, HOME=Path(tmp.name), JOBS={}, PROCESSES={}, SAMPLE=Path(tmp.name)/'missing')
        env.start()
        self.addCleanup(env.stop)
        data = dict(url='https://example.org/', platforms=['TikTok','Instagram'], bridge=True, target=10000)
        with patch.object(app.threading, 'Thread'):
            key = app.start(data)
        self.job = app.JOBS[key]
        self.job.update(queries=['daily games'], category='spells')
        app.bulk_start(self.job)
        self.source = self.job['sources']['TikTok']

    def batch(self, cursor=0, attempt=0, message='', handle='tester'):
        profile = dict(platform='TikTok', account=handle, followers='101', posts=[['123','50K','Daily challenge']])
        app.submit(self.job, dict(platform='TikTok', profiles=[profile], cursor=cursor, attempt=attempt, message=message))

    def test_replays(self):
        self.batch()
        self.batch()
        self.assertEqual(self.source['cursor'], 1)
        self.source['ready'] = 1
        app.summary(self.job)
        self.assertEqual(self.source['state'], 'Waiting')
        self.batch(cursor=1, handle='renamed')
        self.assertEqual(self.source['count'], 1)
        self.assertEqual(len(app.report(self.job)['rows']), 1)
        self.assertEqual(self.source['cursor'], 2)

    def test_partial_pause_resume(self):
        self.batch(message='Verification or rate limit')
        self.assertEqual(self.source['state'], 'Paused')
        self.assertTrue(app.active(self.job))
        self.assertEqual(self.source['count'], 1)
        app.resume(self.job)
        self.batch()
        self.assertEqual(self.source['cursor'], 0)
        self.batch(attempt=1)
        self.assertEqual(self.source['cursor'], 1)
        app.JOBS.clear()
        app.init()
        restored = app.JOBS[self.job['id']]
        self.assertFalse(app.active(restored))
        self.assertEqual(app.summary(restored)['count'], 1)
        app.resume(restored)
        self.assertEqual(restored['sources']['TikTok']['query'], restored['topics'][1])

    def test_goal_and_queue(self):
        self.job['target'] = 1
        self.batch()
        self.assertEqual(self.source['state'], 'Complete')
        self.assertTrue(app.active(self.job))
        queue = expand(['daily games'], 'spells')
        self.assertEqual(len(set(queue)), 1500)
        self.assertTrue(all(0 < len(q) <= 70 for q in queue))

    def test_continuous_success_counts_unique_and_schedules_next(self):
        app.continuous_mode(self.job, True)
        self.batch()
        self.assertEqual(app.seen_accounts(app.HOME, self.job, 'TikTok'), ['tester'])
        self.assertLessEqual(self.source['ready']-self.source['updated'], 6)
        for cursor in range(1, 5):
            self.source['ready'] = 1
            app.bulk_expire(self.job)
            self.batch(cursor=cursor)
        self.assertEqual(self.source['count'], 1)
        self.assertEqual(self.source['empty'], 4)
        self.assertEqual(self.source['cursor'], 5)
        self.assertAlmostEqual(self.source['ready'] - self.source['updated'], 40, delta=1)
        self.assertEqual(self.source['state'], 'Searching')

    def test_profile_results_are_distinct_from_unavailable_search(self):
        app.continuous_mode(self.job, True)
        self.source['empty'] = 5
        data = dict(platform='TikTok', cursor=0, attempt=0)
        app.submit(self.job, dict(data, progress='Reading @tester'))
        app.submit(self.job, dict(data, profiles=[], message='Could not read post view counts.'))
        self.assertEqual(self.source['lastBatch']['inspected'], 1)
        self.assertLessEqual(self.source['ready'] - self.source['updated'], 60)
        self.source['ready'] = 1
        app.bulk_expire(self.job)
        data.update(cursor=1)
        app.submit(self.job, dict(data, progress='Searching for a new game'))
        app.submit(self.job, dict(data, profiles=[], message='Could not read search results.'))
        self.assertAlmostEqual(self.source['ready'] - self.source['updated'], 15, delta=1)
        self.assertEqual(self.source['missingSearch'], 1)

    def test_rate_limit_and_challenge(self):
        app.continuous_mode(self.job, True)
        self.batch(message='Temporary rate limit on TikTok')
        self.assertEqual(self.source['count'], 1)
        self.assertGreater(self.source['ready'] - self.source['updated'], 890)
        ready = self.source['ready']
        app.stop(self.job, 'Interrupted')
        app.restore_continuous(self.job)
        self.assertEqual(self.source['ready'], ready)
        app.bulk_expire(self.job)
        self.assertEqual(self.source['cursor'], 0)
        self.source['ready'] = 1
        app.bulk_expire(self.job)
        self.assertEqual(self.source['cursor'], 1)
        self.assertEqual(self.source['query'], self.job['topics'][1])
        self.assertEqual(self.source['failures'], 1)
        self.batch(cursor=1, attempt=self.source['attempt'], message='Verification required on TikTok')
        self.assertEqual(self.source['state'], 'Paused')
        app.restore_continuous(self.job)
        self.assertEqual(self.source['state'], 'Paused')
        self.assertTrue(app.active(self.job))

    def test_legacy_ambiguous_block_rechecks_once(self):
        warning = 'Verification or rate limit on TikTok.'
        self.batch(message=warning)
        self.assertEqual(self.source['state'], 'Paused')
        app.continuous_mode(self.job, True)
        self.assertEqual(self.source['state'], 'Searching')
        self.source['ready'] = 1
        app.bulk_expire(self.job)
        self.batch(attempt=1, message=warning)
        self.assertEqual(self.source['state'], 'Paused')

    def test_manual_stop_is_respected(self):
        app.continuous_mode(self.job, True)
        self.source['updated'] = 1
        app.bulk_expire(self.job)
        self.assertEqual(self.source['attempt'], 1)
        self.assertGreater(self.source['ready'], 1)
        app.stop(self.job)
        app.restore_continuous(self.job)
        app.bulk_expire(self.job)
        self.assertFalse(app.active(self.job))

    def test_transient_windows_file_lock(self):
        with patch.object(Path, 'replace', side_effect=[PermissionError(), None]) as rename:
            app.save(self.job)
            self.assertEqual(rename.call_count, 2)


if __name__ == '__main__':
    unittest.main()
