"""Offline dashboard integration tests. Run with python tests/test_web.py."""
import csv
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


def new_job():
    return dict(id='a'*32, created=app.stamp(), url='https://example.com/', name='Puzzle',
                description='A daily puzzle game', version=1, rows=[], queries=['puzzle games'],
                sources={p: dict(state='Waiting', detail='') for p in app.PLATFORMS},
                cap=25000, floor=10000, multiple=3)


def profiles(p='TikTok'):
    posts = [[str(100+i), '20K' if i < 3 else '200', 'Daily challenge'] for i in range(8)]
    return [dict(platform=p, account='DailyPuzzle', followers='2K', posts=posts+[posts[1]])]


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name)
        env = patch.multiple(app, HOME=home, SAMPLE=home/'private.csv', JOBS={}, PROCESSES={})
        env.start()
        self.addCleanup(env.stop)
        self.j = new_job()
        app.JOBS[self.j['id']] = self.j

    def test_social_end_to_end(self):
        app.submit(self.j, dict(platform='TikTok', progress='Searching'))
        self.assertEqual(self.j['sources']['TikTok']['state'], 'Searching')
        app.submit(self.j, dict(platform='TikTok', profiles=profiles()))
        app.submit(self.j, dict(platform='Instagram', profiles=profiles('Instagram')))
        # IDs overlap on the two platforms. Within-platform duplicates should collapse.
        self.assertEqual(app.summary(self.j)['count'], 16)
        report = app.report(self.j)
        self.assertEqual(len(report['accounts']), 2)
        for rec in report['accounts']:
            self.assertEqual((rec['status'], rec['hits'], rec['posts']), ('Repeat', 3, 8))
        self.assertEqual(len(report['patterns']), 2)
        for pat in report['patterns']:
            self.assertTrue(pat['idea']['hook'])
            self.assertEqual(len(pat['idea']['steps']), 3)
        app.stop(self.j)
        app.submit(self.j, dict(platform='TikTok', profiles=[]))
        self.assertEqual(self.j['sources']['TikTok']['state'], 'Complete')
        self.assertEqual(self.j['sources']['YouTube']['state'], 'Stopped')
        self.assertFalse(app.active(self.j))

    def test_invalid_profile_is_atomic(self):
        for bad in [
            dict(platform='Instagram', account='tester', followers='400', posts=[]),
            dict(platform='TikTok', account='../', followers='400', posts=[]),
            dict(platform='TikTok', account='tester', followers='400', posts=[['id', 1, {}]]),
            dict(platform='TikTok', account='tester', followers='400', posts=[['/id', 1]]),
        ]:
            with self.assertRaises(ValueError):
                app.submit(self.j, dict(platform='TikTok', profiles=profiles()+[bad]))
        self.assertEqual(self.j['rows'], [])

    def test_validation_and_exclusivity(self):
        valid = dict(url='https://example.com/', platforms=['YouTube'])
        for override in [dict(platforms=[]), dict(platforms='YouTube'), dict(platforms=['Invalid']),
                         dict(multiple='NaN'), dict(cap=5.2), dict(floor=-10), dict(topic=42)]:
            with self.assertRaises(ValueError):
                app.start(dict(valid, **override))
        with self.assertRaisesRegex(ValueError, 'already running'):
            app.start(valid)
        self.j['created'] = '2000-01-01T00:00:00+00:00'
        with patch.object(app.threading, 'Thread'):
            job_id = app.start(dict(valid, platforms=app.PLATFORMS))
        self.assertFalse(app.active(self.j))
        self.assertEqual(app.JOBS[job_id]['sources']['Instagram']['state'], 'Connect')

    def test_stop_while_reading(self):
        def late_page(url, topic):
            app.stop(self.j)
            return dict(name='Late result', queries=['wrong'])
        with patch.object(app, 'describe', late_page), patch.object(app, 'yt') as yt:
            app.run(self.j, 'games')
        yt.assert_not_called()
        self.assertEqual(self.j['name'], 'Puzzle')

    def test_stop_collector(self):
        started, finished = threading.Event(), threading.Event()
        proc = Mock()
        proc.poll.return_value = None
        proc.kill.side_effect = finished.set

        def wait(timeout):
            started.set()
            finished.wait(3)
            return -1

        proc.wait.side_effect = wait
        with patch.object(app.subprocess, 'Popen', return_value=proc):
            task = threading.Thread(target=app.yt, args=(self.j,))
            task.start()
            self.assertTrue(started.wait(2))
            app.stop(self.j)
            task.join(3)
        proc.kill.assert_called_once()
        self.assertFalse(task.is_alive())
        self.assertFalse(app.PROCESSES)
        self.assertEqual(self.j['sources']['YouTube']['state'], 'Stopped')

    def test_saved_data_reload(self):
        app.submit(self.j, dict(platform='TikTok', profiles=profiles()))
        app.JOBS.clear()
        with app.SAMPLE.open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=['platform', 'account', 'creator', 'url', 'views', 'followers', 'title'])
            writer.writeheader()
            row = dict(platform='YouTube', account='channel', creator='Puzzles', views=0, followers=17,
                       url='https://www.youtube.com/shorts/aBc123DEFgh', title='Puzzle')
            writer.writerow(row)
            writer.writerow(dict(row, url='javascript:alert(1)'))
            writer.writerow(dict(row, followers=0, url='https://www.youtube.com/shorts/ZBc123DEFgh'))
        app.init()
        self.assertEqual(len(app.JOBS['scorcery']['rows']), 1)
        self.assertEqual(len(app.JOBS[self.j['id']]['rows']), 8)
        self.assertEqual(app.JOBS[self.j['id']]['sources']['YouTube']['state'], 'Interrupted')

    def test_ephemeral_api(self):
        server = app.ThreadingHTTPServer(('127.0.0.1', 0), app.Handler)
        self.addCleanup(server.server_close)
        worker = threading.Thread(target=server.serve_forever, kwargs=dict(poll_interval=.02), daemon=True)
        worker.start()
        self.addCleanup(server.shutdown)

        def request(path, status, body=None, host='127.0.0.1:8765', origin=app.ORIGIN):
            conn = http.client.HTTPConnection(*server.server_address, timeout=3)
            try:
                conn.request('GET' if body is None else 'POST', path,
                             None if body is None else json.dumps(body),
                             {'Origin': origin, 'Host': host, 'Content-Type': 'application/json'})
                res = conn.getresponse()
                self.assertEqual(res.status, status)
                return res.read()
            finally:
                conn.close()

        request('/api/history', 403, host='other.example')
        request('/api/stop', 403, dict(id=self.j['id']), origin='https://other.example')
        request('/api/social', 400, [])
        request('/api/jobs/unknown', 404)
        request('/api/social', 200, dict(id=self.j['id'], platform='TikTok', profiles=profiles()))
        self.assertEqual(json.loads(request('/api/history', 200))['jobs'][0]['count'], 8)
        request('/api/stop', 200, dict(id=self.j['id']))
        self.assertEqual(len(json.loads(request('/api/jobs/'+self.j['id'], 200))['rows']), 8)
        with patch.object(app, 'run'):
            result = json.loads(request('/api/jobs', 200, dict(url='example.com', platforms=['YouTube'])))
            self.assertIn(result['id'], app.JOBS)


if __name__ == '__main__':
    unittest.main()
