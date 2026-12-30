import http.client
import json
import re
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import start                    # setzt den Pfad zu live/
import board
import ergebnis
import kontakt
import kopf
import licht

INO, BUS = ((Path(__file__).parent/'kameraboard'/n).read_text(encoding='utf8') for n in ('kameraboard.ino', 'kontakte.h'))


class Broken(board.Nachbau):
    """Leitung mit Fehlern"""
    how = ''

    def write(self, data):
        super().write(data)
        if data.startswith(b'foto'):
            if self.how == 'kippt':
                self.out = self.out[:-40]+bytes([self.out[-40] ^ 1])+self.out[-39:]
            if self.how == 'riesig':
                self.out = re.sub(rb'"bytes": \d+', b'"bytes": 99999999', self.out)
            if self.how == 'weg':
                raise OSError('abgezogen')


class Link(unittest.TestCase):
    def test_photo(self):
        cam = board.Board(board.Nachbau)
        head, image = cam.do('licht 255 80', 'foto gross')
        self.assertEqual((head['bytes'], image[:4]), (len(image), b'\x89PNG'))
        self.assertEqual(cam.info['kamera'], 'Nachbau')
        with self.assertRaisesRegex(board.Trouble, 'Autofokus'):
            cam.do('fokus')
        cam.do('foto klein')                         # danach geht es weiter

    def test_bad_line(self):
        for how, text in (('kippt', 'beschädigt'), ('riesig', 'beschädigt'), ('weg', 'verloren')):
            port = Broken()
            cam = board.Board(lambda: port)
            port.how = how
            with self.assertRaisesRegex(board.Trouble, text):
                cam.do('foto klein')
            port.how = ''
            self.assertTrue(cam.do('foto klein')[1])     # und erholt sich

    def test_silent_board(self):
        port = board.Nachbau()
        port.write = lambda data: None
        cam = board.Board(lambda: port)
        cam.info, cam.port = dict(kamera='x'), port
        with self.assertRaisesRegex(board.Trouble, 'antwortet nicht'):
            cam.do('info', wait=.1)

    def test_same_words_as_sketch(self):
        self.assertIn('PSPY {', INO)
        self.assertIn(f'Serial.begin({board.BAUD})', INO)
        self.assertEqual(max(licht.TRIES.values()) >> int(re.search(r'LEDS = (\d+)', INO)[1]), 0)
        for word in ('"info"', '"licht %u %u"', '"foto %7s"', '"fokus"', '"klein"', '"gross"'):
            self.assertIn(word, INO)
        # Belegung wie in der Pinliste: Kamera auf 4 bis 18, das Licht auf keinem davon und nicht auf USB, Speicher oder Start
        pins = [int(n) for n in re.findall(r'c\.pin_\w+ = (\d+)', INO)]
        self.assertEqual(sorted(pins), [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18])
        own = [int(re.search(name+r' = (\d+)', INO)[1]) for name in ('LIGHT_PIN', 'SDA_PIN', 'SCL_PIN')]
        self.assertEqual(len({*own, *pins, 0, 3, 19, 20, 35, 36, 37, 43, 44, 45, 46, 48}), len(own)+len(pins)+12)
        self.assertEqual(int(re.search(r'CHANNELS = (\d+)', BUS)[1]), len(kontakt.CONTACTS))


class Verdict(unittest.TestCase):
    def setUp(self):
        spare = tempfile.TemporaryDirectory()
        self.addCleanup(spare.cleanup)
        self.r = ergebnis.Results(spare.name)

    def signals(self):
        return [row[0] for row in self.r.verdict()[0]['rows']]

    def test_prints(self):
        for i in range(9):
            self.r.print_('OV2640', f'IC {i}', i > 4, i <= 4)
        self.assertEqual(self.signals()[0], 'normal')
        self.r.print_('OV2640', 'IC 9', False, False)
        self.assertEqual(self.signals()[0], 'ok')
        self.r.print_('OV2640', 'IC 8', False, False)      # ersetzt
        self.assertEqual(self.signals()[0], 'defekt')
        self.assertEqual(ergebnis.Results(self.r.folder).verdict(), self.r.verdict())

    def test_heads(self):
        seen = lambda n: {t: n for t in licht.TRIES}
        for n in ergebnis.HEADS:
            self.assertNotEqual(self.signals()[1] if self.r.data else 'normal', 'ok')
            self.r.head('A', n, {**seen(n), 'Ring ganz': 0})
        self.assertEqual(self.signals()[1], 'ok')
        self.r.head('A', 3, seen(0))
        self.assertEqual(self.signals()[1], 'defekt')      # nie lesbar
        self.r.head('A', 3, {**seen(3), 'Ring ganz': 2})
        self.assertEqual(self.signals()[1], 'defekt')      # verwechselt
        for bad in ((5, seen(5)), (1, {}), (1, seen('1')), (True, seen(1))):
            with self.assertRaises(ValueError):
                self.r.head('A', *bad)

    def test_file_names(self):
        self.r.save('../x', '..\\..\\böse', 'Ring ganz', b'\xff\xd8')
        self.assertRegex(' '.join(p.relative_to(self.r.folder).as_posix() for p in self.r.folder.rglob('*.jpg')), r'^x/b-se-[0-9a-f]{8}/Ring-ganz\.jpg$')

    def test_no_picture_is_lost(self):
        names = ['NE555/P', 'NE555-P', 'ne555-p', 'x'*50, 'x'*51, 'NE555/P']      # der letzte ist eine Wiederholung
        for i, name in enumerate(names):
            self.r.save('OV2640', name, 'Ring ganz', b'\xff\xd8'+bytes([i]))
        self.assertEqual(sorted(p.read_bytes()[2] for p in self.r.folder.rglob('*.jpg')), list(range(len(names))))


class Contact(unittest.TestCase):
    def setUp(self):
        spare = tempfile.TemporaryDirectory()
        self.addCleanup(spare.cleanup)
        self.t, self.port = kontakt.Test(spare.name), board.Nachbau()
        self.cam = board.Board(lambda: self.port)

    def now(self, *contacts):
        self.port.joined = list(contacts)
        return kontakt.links(self.cam.do('kontakt')[0]['zeilen'])

    def wrong(self, text, what, *a):
        with self.assertRaisesRegex(kontakt.Wrong, text):
            what(*a)

    def test_wiring(self):
        self.assertEqual((len(kontakt.CONTACTS), len(set(kontakt.CONTACTS)), len(kontakt.PINS)), (28, 28, 28))
        self.assertFalse([p for p in kontakt.PINS if p.endswith('7')])       # GPA7 und GPB7 sind nur Ausgänge
        self.assertLessEqual(set(kontakt.NEEDED), set(kontakt.PLACES))
        self.assertNotIn('SOIC-W', kontakt.PLACES)
        text = (Path(__file__).parent/'README.md').read_text(encoding='utf8')
        for half in (0, 14):                         # die Tabelle in der Anleitung sagt dasselbe
            for side in (0, 7):
                cells = ' | '.join(map(str, kontakt.CONTACTS[half+side:half+side+7]))
                self.assertIn(f"| {kontakt.PINS[half][:4]}, GP{'AB'[side > 0]}0 bis GP{'AB'[side > 0]}6 | {cells} |", text)

    def test_steps(self):
        t = self.t
        self.wrong('leere Platine', t.learn, '0805', 2, self.now(6, 7))
        t.empty(self.now())
        self.wrong('lernen', t.check, '0805', self.now(6, 7))
        self.wrong('Keine Verbindung', t.learn, '0805', 2, self.now())
        self.wrong('fremden', t.learn, '0805', 2, self.now(3, 4))
        self.wrong('2 von 3', t.learn, 'SOT-23', 3, self.now(20, 22))
        t.learn('SOT-23', 3, self.now(20, 21, 22))
        self.wrong('herausnehmen', t.check, 'SOT-23', self.now(20, 21, 22))
        for contacts, text in (((20, 21, 22), 'Alle'), ((20, 22), 'Kein Kontakt: 21'), ((), 'Kein Kontakt: 20, 21, 22'), ((20, 21, 22, 5), 'fremden')):
            self.assertTrue(t.look(self.now())['ready'])
            self.assertIn(text, t.check('SOT-23', self.now(*contacts))['text'])
        t.undo('SOT-23')
        self.assertIn('1 von 3', t.verdict()[0][2])
        self.assertEqual(kontakt.Test(t.file.parent).verdict(), t.verdict())

    def test_own_links_of_the_board(self):
        t = self.t
        t.empty(self.now(8, 30))
        self.assertTrue(t.look(self.now(8, 30))['empty'])
        t.learn('0805', 2, self.now(8, 30) | self.now(6, 7))

    def test_limits(self):
        t = self.t
        t.empty(self.now())
        t.learn('0603', 2, self.now(3, 4))
        for bad, signal in ((2, 'ok'), (3, 'defekt')):
            t.data['0603']['log'] = []
            for i in range(100):
                t.look(self.now())
                t.check('0603', self.now(3, 4) if i >= bad else self.now())
            self.assertEqual(t.verdict()[0][0], signal)
        t.look(self.now())
        self.wrong('fertig', t.check, '0603', self.now(3, 4))


class Page(unittest.TestCase):
    def setUp(self):
        spare = tempfile.TemporaryDirectory()
        self.addCleanup(spare.cleanup)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), start.handler(board.Board(board.Nachbau), ergebnis.Results(spare.name), kontakt.Test(spare.name), True))
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path, body=None, **headers):
        c = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        c.request('POST' if body is not None else 'GET', path, body if isinstance(body, (bytes, type(None))) else json.dumps(body), headers)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, r.getheader('Content-Type'), data

    def test_page(self):
        for path in start.FILES:
            self.assertEqual(self.ask(path)[0], 200)
        info = json.loads(self.ask('/info')[2])
        self.assertEqual((info['camera'], list(info['heads'])), ('Nachbau', ['1', '2', '3', '4']))
        photo = dict(light='Ring ganz', white=80, size='gross')
        self.assertEqual(self.ask('/foto', photo)[1], 'image/png')
        self.assertEqual(json.loads(self.ask('/kopf', kopf.picture(3))[2])['number'], 3)
        self.assertEqual(self.ask('/fokus', {})[0], 503)
        self.assertEqual(self.ask('/aufdruck', dict(name='74HC00', top=True, side=False))[0], 200)
        for path, bad in (('/foto', dict(photo, light='x')), ('/foto', dict(photo, white='9\nfokus')), ('/foto', dict(photo, size='gross\n')), ('/foto', []), ('/kopf', b'zu kurz'), ('/aufdruck', dict(name='', top=True, side=True)), ('/deckel', dict(number=1, seen={}))):
            self.assertEqual(self.ask(path, bad)[0], 400, (path, bad))
        self.assertEqual(self.ask('/../board.py')[0], 404)
        step = lambda **q: self.ask('/kontakt', dict(place='0805', legs=2, **q))
        self.assertEqual([step(do=d)[0] for d in ('pruefen', 'leer', 'x')], [409, 200, 400])
        self.ask('/nachbau', dict(place='0805'))
        self.assertEqual([step(do=d)[0] for d in ('lernen', 'pruefen')], [200, 409])
        self.ask('/nachbau', dict(place=None))
        self.assertTrue(json.loads(step(do='stand')[2])['ready'])
        self.assertIn(b'Kontakt der Deckel', self.ask('/ergebnis')[2])
        for headers in (dict(Origin='http://fremd.example'), dict(Host='fremd.example')):
            self.assertEqual(self.ask('/foto', photo, **headers)[0], 403)


if __name__ == '__main__':
    unittest.main()
