"""python test_geraet.py            Bedient das Gerät ohne PC über seine eigene Weboberfläche, wie ein Handy
python test_geraet.py --zeigen   dasselbe zum Ansehen im Browser

Rechner, Seite und Messprogramme sind die echten, Platine und WLAN sind nachgemacht (siehe test_geraet.mjs). netz.h selbst läuft erst am Board.
Braucht dasselbe wie test_programm.py.
"""
import gzip
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import programm
import seite
from test_programm import ENGINE, HERE

PARTSPY = '''
import json, sys
import js
import nachbau
board = nachbau.Nachbau()
def lege(name):
    board.part = nachbau.PARTS[name]() if name else None
def do(text):
    if text.startswith('foto '):
        return '{"bytes": 1}'
    return json.dumps(board.answer(text)[0])
def load(name):
    return open('/'+name).read() if name == 'englisch.json' else 'de' if name == 'sprache' else None
def save(name, text): pass
def net(text): return js.partspy_js.net(text)
def publish(name, text): js.partspy_js.publish(name, text)
def ticks(): return int(js.partspy_js.ticks())
def wait(ms): pass
'''


DICE = '''
class Random:
    def __init__(self, seed):
        self.x = seed or 1
    def random(self):
        self.x = (self.x*48271) % 2147483647
        return self.x/2147483647
    def gauss(self, middle, wide):
        return middle+wide*(sum(self.random() for _ in range(12))-6)
    def uniform(self, a, b):
        return a+(b-a)*self.random()
'''


def prepare(folder):
    files = programm.files()
    files['nachbau.py'] = programm.convert((programm.LIVE/'nachbau.py').read_text(encoding='utf-8').replace('\r\n', '\n'))
    (folder/'programm.json').write_text(json.dumps(dict(files, **{'partspy.py': PARTSPY, 'random.py': DICE, 'kopf.py': '', 'zlib.py': ''})), encoding='utf-8')
    for name, data in seite.files().items():
        (folder/f'{name}.gz').write_bytes(data)


def run(folder, port):
    p = subprocess.Popen(['node', str(HERE/'test_geraet.mjs'), str(ENGINE), str(folder), str(port)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
    line = p.stdout.readline()
    if line.strip() != 'bereit':
        p.kill()
        raise AssertionError('\n'.join(x[:300] for x in (line+p.stdout.read()).splitlines()[-25:]))
    return p


@unittest.skipUnless(ENGINE.exists(), 'MicroPython zum Testen fehlt, siehe test_programm.py')
class Device(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp())
        prepare(cls.folder)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder)

    def setUp(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        self.base, self.key = f'http://localhost:{port}', None
        self.process = run(self.folder, port)

    def tearDown(self):
        self.process.kill()
        self.process.communicate()

    def ask(self, path, body=None):
        request = urllib.request.Request(self.base+path, None if body is None else body.encode(), {'X-Zugang': self.key} if self.key else {})
        try:
            with urllib.request.urlopen(request, timeout=20) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def tell(self, what, body=''):
        return json.loads(self.ask('/pruefer/'+what, body)[1])

    def until(self, there, why):
        end = time.monotonic()+25
        while time.monotonic() < end:
            seen = self.tell('stand')
            if there(seen):
                return seen
            time.sleep(.05)
        self.fail(f'{why}: {json.dumps(seen, ensure_ascii=False)[:600]}')

    def order(self, what, body):
        code, text, _ = self.ask('/auftrag/'+what, body if isinstance(body, str) else json.dumps(body))
        if code != 202:
            return code, json.loads(text)
        for _ in range(500):
            code, back, _ = self.ask(f"/auftrag/{json.loads(text)['id']}")
            if code != 202:
                return code, json.loads(back)
            time.sleep(.05)
        self.fail(what+' wird nicht fertig')

    def connect(self):
        """Taste lang, Handy ins WLAN des Geräts, Netz wählen, Code vom Display"""
        self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'startet nicht')
        self.tell('taste', 'lang')
        seen = self.until(lambda s: s['netz']['art'] == 'einrichten' and 'qr ' in str(s['anzeige']['zeigt']), 'Einrichten')
        self.assertIn('PART_SPY 1A2B', seen['anzeige']['zeigt'][0])
        self.assertIn('T 1 0 266 60 1234', seen['anzeige']['zeigt'][1])
        self.assertIn(b'/verbinden', gzip.decompress(self.ask('/')[1]))
        self.ask('/verbinden', 'Werkstatt\ngeheim123')
        self.until(lambda s: 'Werkstatt' in str(s['anzeige']['zeigt']), 'zeigt das WLAN nicht')
        seen = self.until(lambda s: s['netz']['code'] and 'qr ' in str(s['anzeige']['zeigt']), 'Code')
        code, text, _ = self.ask('/anmelden', seen['netz']['code'])
        self.assertEqual(code, 200)
        self.key = json.loads(text)['token']
        self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'QR-Code bleibt stehen')

    def test_from_the_box_to_the_result(self):
        self.connect()
        self.assertIn('<svg', self.ask('/qr.svg')[1].decode())
        info = json.loads(self.ask('/info')[1])
        self.assertTrue(info['teacher'] and info['allein'] and '74HC00' in info['chips'])
        self.tell('teil', 'Transistor NPN an 5, 6, 7')
        self.assertEqual(self.order('messen', dict(art='auto')), (200, dict(title='Transistor NPN')))
        code, text, headers = self.ask('/stand')
        state = json.loads(text)
        self.assertEqual((state['name'], state['simulated'], state['messung']['taste']), ('Transistor NPN', False, False))
        self.assertIn('zeichen', state['messung'])
        self.assertLess(len(text), 100000)
        self.assertEqual(self.ask('/stand?'+headers['X-Stand'])[0], 204)      # nichts Neues, nichts zu schicken
        self.assertEqual(self.order('set', dict(part='gemessen', range='', point=[state['shown'][0], 1.5]))[0], 200)
        self.assertEqual(json.loads(self.ask('/stand')[1])['point'], [state['shown'][0], 1.5])
        self.tell('teil', 'LED rot an 11 und 7')
        self.tell('taste', 'kurz')
        end = time.monotonic()+25
        while json.loads(self.ask('/stand')[1])['name'] != 'LED':
            self.assertLess(time.monotonic(), end)
            time.sleep(.1)
        self.assertTrue(json.loads(self.ask('/stand')[1])['messung']['taste'])

    def test_viewers_cannot_control(self):
        self.connect()
        key, self.key = self.key, None
        for path, body in (('/auftrag/messen', '{"art": "auto"}'), ('/auftrag/wlan', '{"on": false}'), ('/geraet', None), ('/bild', None), ('/auftrag/1', None)):
            self.assertEqual(self.ask(path, body)[0], 403, path)
        self.assertEqual(self.ask('/stand')[0], 200)
        self.assertFalse(json.loads(self.ask('/info')[1])['teacher'])
        self.key = key
        for what, body in (('messen', dict(art='x')), ('messen', 'kein JSON'), ('messen', '[]'), ('set', dict(point=[1, 1])), ('foto', 'gross/9999/80'), ('foto', 'x'), ('kaputt', '')):
            self.assertEqual(self.order(what, body)[0], 400, (what, body))
        self.assertEqual(self.order('foto', 'klein/255/80')[0], 200)
        self.assertIn('de', self.order('zeichen', 'Transistor NPN')[1]['zeichen'])

    def test_wrong_password_and_back(self):
        self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'startet nicht')
        self.tell('taste', 'lang')
        self.until(lambda s: s['netz']['art'] == 'einrichten', 'Einrichten')
        self.tell('schlechtesNetz', 'Werkstatt')
        self.until(lambda s: 'Kennwort falsch?' in str(s['anzeige']['zeigt']), 'Grund fehlt am Display')
        self.tell('taste', 'kurz')
        seen = self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'zurück')
        self.assertEqual(seen['netz']['art'], 'aus')
        self.tell('taste', 'lang')
        self.until(lambda s: s['netz']['art'] == 'einrichten', 'Einrichten')
        self.tell('taste', 'lang')                       # noch einmal lang: Selbsttest
        seen = self.until(lambda s: 'Gerät in Ordnung' in str(s['anzeige']['zeigt']), 'Selbsttest')
        self.assertEqual(seen['netz']['art'], 'aus')

    def test_wlan_with_user_name(self):
        self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'startet nicht')
        self.tell('taste', 'lang')
        self.until(lambda s: s['netz']['art'] == 'einrichten', 'Einrichten')
        self.ask('/verbinden', 'Schule\nfalsch\ngeraet')
        self.until(lambda s: 'Zugangsdaten falsch?' in str(s['anzeige']['zeigt']), 'Grund fehlt am Display')
        self.ask('/verbinden', 'Schule\nkurz\ngeraet')
        self.assertEqual(self.until(lambda s: s['netz']['code'], 'Code')['netz']['name'], 'Schule')

    def test_other_wlan(self):
        self.connect()
        self.assertEqual(self.ask('/auftrag/wlan', '{"on": true}')[0], 202)      # die Antwort kommt nicht mehr an, das Gerät ist dann schon aus dem Netz
        self.until(lambda s: s['netz']['art'] == 'einrichten' and 'qr ' in str(s['anzeige']['zeigt']), 'Einrichten')
        self.tell('taste', 'kurz')                       # doch nicht: Das alte gilt weiter
        self.assertEqual(self.until(lambda s: 'Bauteil einlegen' in str(s['anzeige']), 'zurück')['netz']['name'], 'Werkstatt')
        self.assertEqual(self.ask('/auftrag/wlan', '{"on": false}')[0], 202)
        self.until(lambda s: s['netz']['art'] == 'aus', 'WLAN bleibt an')


class Page(unittest.TestCase):
    def test_everything_inside(self):
        """Eine Datei, nichts wird nachgeladen, und netz.h kennt jede Adresse, die die Seiten brauchen"""
        text = seite.page()
        self.assertEqual(re.findall(r'(?:src|href)="/(?!qr\.svg|beamer"|klasse\.svg)[^"]*"', text), [])      # beamer und klasse.svg gehören zur Challenge, die es nur mit PC gibt
        self.assertLess(len(seite.files()['haupt']), 100000)
        firmware = (HERE/'partspy/netz.h').read_text(encoding='utf-8')
        for path in ('/stand', '/info', '/geraet', '/bild', '/qr.svg', '/netz', '/anmelden', '/auftrag/', '/verbinden', '/suchen'):
            self.assertIn(f'"{path}"', firmware)
        words = (HERE/'seite/einrichten.html').read_text(encoding='utf-8')
        for reason in set(re.findall(r'"((?:WLAN|Kennwort|Zugangsdaten|Keine|Nicht)[^"\\]*)"', ''.join(re.findall(r'netzGrund = w ==.*|const char FALSCH.*', firmware))))|{'Keine Adresse bekommen'}:
            self.assertIn(f"'{reason}'", words)


if __name__ == '__main__':
    if '--zeigen' in sys.argv:
        with tempfile.TemporaryDirectory() as tmp:
            prepare(Path(tmp))
            shown = run(Path(tmp), 8089)
            print('http://localhost:8089/   Taste: POST /pruefer/taste mit kurz oder lang. Beenden mit Strg+C', flush=True)
            try:
                shown.wait()
            except KeyboardInterrupt:
                shown.kill()
    else:
        unittest.main()
