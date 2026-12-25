"""Offline product, network boundary and opportunity brief tests."""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ideas import ACTIONS, idea
from product import TOPICS, UnsafeAddress, address, describe, page, public_ip
from scout import RULES


class Profiles(unittest.TestCase):
    def test_game(self):
        j = describe('scorcery.io', html='<title>Scorcery – Free Daily Wizard Game | Invent Your Own Spells</title>')
        self.assertEqual((j['name'], j['category']), ('Scorcery', 'spells'))
        self.assertIn('browser games', j['queries'])
        self.assertIn('spell', idea(j, {'name':'Daily challenge'})['hook'])

    def test_store_pages(self):
        j = describe('apps.apple.com/us/app/example/id1234?token=private', html='''
            <title>‎Lark: Learn Spanish - App Store</title>
            <meta name="description" content="Games for students learning a new language.">
            ''')
        self.assertEqual((j['name'], j['category']), ('Lark', 'language'))
        self.assertNotIn('private', str(j))
        j = describe('play.google.com/store/apps/details?id=com.example', html='''
            <title>Loop - Apps on Google Play</title>
            <script type="application/ld+json">{"@graph":[{"@type":"SoftwareApplication",
            "name":"Loop","description":"Track workouts from your phone."}]}</script>''')
        self.assertEqual((j['name'], j['category']), ('Loop', 'fitness'))
        self.assertIn('workout', idea(j, {'name':'Quick tip'})['hook'])

    def test_fallback(self):
        j = describe('birder.example', html='<title>Birder</title><meta name="description" content="Identify local birds from a photo.">')
        self.assertIn('birds', ' '.join(j['queries']))
        self.assertIn('identify local birds', idea(j, {'name':'Experiment'})['hook'])
        with self.assertRaises(ValueError):
            describe('example.com', html='<title>Just a moment...</title>')
        j = describe('example.com','budget apps, budget apps, digital coupons',html='<title>Checking your browser</title>')
        self.assertEqual(j['queries'], ['budget apps', 'digital coupons'])

    def test_overrides(self):
        with patch('product.page',side_effect=TimeoutError):
            j = describe('example.com','--bad, study apps, ,study apps')
            self.assertEqual(j['queries'], ['bad','study apps'])
            with self.assertRaises(ValueError):
                describe('example.com')

    def test_all_patterns(self):
        self.assertEqual(set(ACTIONS), {k for k,_,_ in TOPICS})
        for category in ACTIONS:
            for pattern in [k for k,_ in RULES]+['Spell reveal','Browser access','A new format']:
                with self.subTest(category=category,pattern=pattern):
                    brief = idea(dict(name='Example',category=category), dict(name=pattern))
                    self.assertEqual(len(brief['steps']), 3)
                    self.assertTrue(all(isinstance(x,str) and x.strip() for x in
                                        [*brief['steps'],brief['hook'],brief['metric']]))

    def test_url_boundary(self):
        for raw in ('http://127.0.0.1','http://[::1]','ftp://example.com','http://localhost',
                    'https://test.local','http://10.0.0.1','https://example.com:9000',
                    'https://name:pw@example.com','https://example.com\\@other.com'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                address(raw)
        self.assertEqual(address('MÜNCHEN.example/#a'),'https://xn--mnchen-3ya.example/')
        with patch('product.socket.getaddrinfo',return_value=[
                (None,None,None,None,('8.8.8.8',443)),(None,None,None,None,('192.168.0.2',443))]):
            with self.assertRaises(UnsafeAddress):
                public_ip('test.example')
            with self.assertRaises(UnsafeAddress):
                describe('test.example','shopping apps')

    def test_redirect(self):
        conn = MagicMock()
        response = conn.getresponse.return_value
        response.status=302
        response.getheader.return_value='http://127.0.0.1/'
        with patch('product.public_ip',return_value='8.8.8.8'), patch('product.http.client.HTTPSConnection',return_value=conn):
            with self.assertRaises(UnsafeAddress):
                page('https://example.com')
            conn.close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
