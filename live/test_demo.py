import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE/'demo'))
import antwort  # noqa: E402
import bauen  # noqa: E402
import englisch  # noqa: E402


class Demo(unittest.TestCase):
    def test_build(self):
        """Der Aufruf von GitHub legt alle Dateien an, die die Seite lädt"""
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, '-B', '-X', 'utf8', str(HERE/'demo/bauen.py'), tmp], check=True, capture_output=True)
            there = {p.name for p in Path(tmp).iterdir()}
            page = (Path(tmp)/'index.html').read_text(encoding='utf-8')
        self.assertEqual(there, set(bauen.files()))
        self.assertLessEqual(set(re.findall(r'(?:src|href)="([\w.]+\.(?:js|css|svg))"', page)), there)

    def test_complete(self):
        """Das Programm startet nur mit den Dateien, die auch der Browser bekommt"""
        have = bauen.files()
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in {**json.loads(have['programm.json']), 'live/englisch.json': have['englisch.json'], 'koepfe/smd/belegung.json': have['belegung.json']}.items():
                (Path(tmp)/name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp)/name).write_text(text, encoding='utf-8')
            r = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', "import antwort; print(antwort.answer('POST', '/messen', '{\"art\": \"auto\"}')[0])"], cwd=Path(tmp)/'live', capture_output=True, text=True)
        self.assertEqual((r.stdout.strip(), r.stderr), ('200', ''))

    def test_players_and_scoreboard(self):
        """Handyansicht und Beamer gehören zur Demo und zeigen keinen QR-Code, dem ein fremdes Handy folgen könnte"""
        have = bauen.files()
        self.assertIn('demo.js', have['beamer.html'])
        for name in ('beamer.html', 'pruefungen.js'):
            self.assertNotRegex(have[name], r'klasse\.svg|(?:src|href)="/')
        self.assertIsNotNone(englisch.find(bauen.JOIN))

    def test_answers(self):
        status, kind, body = antwort.answer('GET', '/info')
        self.assertEqual((status, kind.split(';')[0]), (200, 'application/json'))
        info = json.loads(body)
        self.assertTrue(info['teacher'] and info['geraet']['nachbau'])
        self.assertEqual(antwort.answer('GET', '/livebild')[2][:4], b'\x89PNG')
        self.assertEqual(antwort.answer('GET', '/gibtsnicht')[0], 404)
        self.assertEqual(antwort.answer('POST', '/wlan', '{"on": true}')[0], 503)

    def test_measure_and_high_voltage(self):
        self.assertTrue(antwort.news())
        self.assertEqual(antwort.news(), '')
        self.assertEqual(antwort.answer('POST', '/messen', '{"art": "auto"}')[0], 200)
        self.assertIn('messung', json.loads(antwort.news()))
        wish = '{"art": "hoch", "a": 1, "b": 2}'
        self.assertTrue(antwort.needs_button(wish))
        self.assertFalse(antwort.needs_button('{"art": "auto"}') or antwort.needs_button('Unsinn'))
        antwort.answer('POST', '/nachbautaste', '{}')      # so macht es arbeiter.js: erst die Taste, dann die Messung
        self.assertEqual(antwort.answer('POST', '/messen', wish)[0], 200)
        antwort.tick()


if __name__ == '__main__':
    unittest.main()
