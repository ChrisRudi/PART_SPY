"""python test_programm.py        Misst das Programm im Gerät genau wie das am PC?

Zuerst läuft jede Messung am PC mit der nachgerechneten Platine, alle Befehle und Antworten werden mitgeschrieben. Dann läuft dasselbe Programm,
umgeschrieben von programm.py, in MicroPython. Es muss Befehl für Befehl dasselbe verlangen und dasselbe auf das Display schreiben.
Braucht Node.js und das Paket @micropython/micropython-webassembly-pyscript, sein Ordner steht in der Umgebungsvariable MICROPYTHON_TEST.
"""
import importlib.util
import itertools
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'live')]
import englisch  # noqa: E402
import messplatz  # noqa: E402
import nachbau  # noqa: E402
import programm  # noqa: E402
from nachbau import Chip, Jfet, Regler, Thyristor, Transistor, Viele, diode, widerstand  # noqa: E402

ENGINE = Path(os.environ.get('MICROPYTHON_TEST') or Path(os.environ.get('LOCALAPPDATA', '.'))/'part_spy-esp32/micropython-test/package')/'micropython.mjs'
CHECK = '''
import json, sys, time
import partspy, board, allein, englisch
out = []
for case in json.load(open('/faelle.json')):
    partspy.begin(case['ablauf'])
    entry = dict(name=case['name'])
    try:
        place = allein.start()
        englisch.an = case['englisch']
        try:
            if 'schritte' in case:
                for n in range(case['schritte']):
                    allein.schritt(n == 0)
            else:
                place.run(case['wunsch'])
            r = place.live.last
            entry['ergebnis'] = r and dict(signal=r['signal'], title=r['title'], rows=r['rows'], pins=[[k, v] for k, v in (r.get('pins') or {}).items()])
        except Exception as e:
            entry['fehler'] = str(e)
            if type(e).__name__ != 'Trouble':
                raise
        entry['seiten'] = place.leaves
    except Exception as e:
        entry['absturz'] = type(e).__name__+': '+str(e)
        sys.print_exception(e)
    entry['falsch'], entry['rest'] = partspy.wrong, len(partspy.script)
    out.append(entry)
json.dump(out, open('/antworten.json', 'w'))
'''
REPLAY = '''
script, wrong, clock = [], None, 0
def begin(s):
    global script, wrong
    script, wrong = s, None
def do(text):
    global wrong
    if not script:
        wrong = wrong or 'zu viel: '+text
        return '{"fehler":"Ablauf zu Ende"}'
    want, answer = script.pop(0)
    if sorted(want.split(' ')) != sorted(text.split(' ')) and not wrong:      # bei stelle ist die Reihenfolge der Angaben egal
        wrong = 'soll '+want[:300]+' / ist '+text[:300]
    return answer
def load(name):
    return open('/'+name).read() if name == 'englisch.json' else None
def save(name, text): pass
def ticks():
    global clock
    clock += 1
    return clock
def wait(ms): pass
def net(text):
    return '' if text == 'auftrag' else '{"art":"fehlt","grund":"","name":"","adresse":"","code":"","eigen":"","kennwort":""}'      # hier ohne WLAN, das prüft test_geraet.py
def publish(name, text): pass
'''
PARTS = 6                                            # so viele Teile, jeder läuft für sich unter einer Minute
AUTO = dict(art='auto')


class Live:
    extra, access, game = {}, None, None

    def tell(self, **_): pass

    def measured(self, r): self.last = r


def cases():
    parts = {name: (make, AUTO) for name, make in nachbau.PARTS.items()}
    parts.update({
        'Diode ohne Taste': (lambda: diode(1, 2), AUTO),
        'Diode bis 36 V': (lambda: diode(2, 1), AUTO),
        '74LS10 von selbst': (lambda: Chip('74LS10', next(p for p in range(10) if messplatz.logik.fits('74LS10', p))), AUTO),
        'JFET': (lambda: Jfet(3, 4, 5), AUTO),
        'Schottky': (lambda: diode(3, 4, 2e-7, 1.05), AUTO),
        'Z-Diode 2,4 V': (lambda: diode(1, 2, breakdown=2.4), AUTO),
        'Poti': (lambda: Viele(widerstand(5, 6, 3e3), widerstand(6, 7, 7e3)), AUTO),
        'Gleichrichter': (lambda: Viele(diode(4, 5), diode(4, 6), diode(5, 7), diode(6, 7)), AUTO),
        'Darlington': (lambda: Transistor(6, 5, 7, 4000), AUTO),
        'Gleichrichter defekt': (lambda: Viele(diode(4, 5), diode(4, 6), diode(5, 7)), AUTO),
        'MOSFET selbstleitend': (lambda: nachbau.Mosfet(5, 6, 7, -2, .001), AUTO),
        'Fotodiode': (lambda: nachbau.fotodiode(5, 9), AUTO),
        'Einzelne Widerstände': (lambda: Viele(*(widerstand(k, 33-k, 10e3) for k in (5, 6, 7, 8))), AUTO),
        'Zwei Dioden in Reihe': (lambda: Viele(diode(5, 6), diode(6, 7)), AUTO),
        'PNP Darlington': (lambda: nachbau.darlington(5, 6, 7, -1, True), AUTO),
        'Zwei Kontakte': (lambda: widerstand(5, 9, 4700), dict(art='zwei', a=5, b=9, bereich=2)),
        'Z-Diode 36 V': (lambda: diode(1, 2, breakdown=11.6), dict(art='hoch', a=1, b=2)),
        'Offen hoch': (lambda: diode(1, 2), dict(art='hoch', a=1, b=9)),
        'Regler': (lambda: Regler(1, 2, 3), dict(art='regler', a=1, b=2, c=3)),
        'Regler kaputt': (lambda: Regler(1, 2, 3, broken=True), dict(art='regler', a=1, b=2, c=3)),
        'Spule alle Frequenzen': (lambda: nachbau.Speicher(3, 5, henry=.01, ohm=12), dict(art='zwei', a=3, b=5, frequenz='alle')),
        'Große Spule': (lambda: nachbau.Speicher(3, 5, henry=2.2, ohm=300), AUTO),
        'MOSFET 4,5 V': (lambda: nachbau.Mosfet(5, 6, 7, 4.5), AUTO),
        'Verstärkung 1500': (lambda: Transistor(5, 6, 7, 1500), AUTO),
        'Verstärkung 5': (lambda: Transistor(5, 6, 7, 5), AUTO),
        'LED blau': (lambda: nachbau.led(7, 11, 3.5), AUTO),
        'Leitungen': (lambda: widerstand(3, 5, .3), dict(art='nullen', a=3, b=5)),
        'Laden': (lambda: nachbau.Speicher(3, 5, farad=1e-6), dict(art='laden', a=3, b=5)),
        'Taster': (lambda: nachbau.Taster(5, 9), dict(art='taster', a=5, b=9, ruhe=5)),
        'Relais': (lambda: nachbau.Relais(7, 8, 11, 12, 13), dict(art='relais')),
        'LED warm': (lambda: nachbau.led(11, 7), dict(art='warm', a=11, b=7, steigung=2)),
        'Kopplerkurve': (lambda: nachbau.Koppler(5, 6, 28, 27), dict(art='koppler')),
        'Transistorpaar': (lambda: nachbau.Transistor(6, 5, 7, 200), dict(art='paar', neu=False)),
        'Verbindungen': (lambda: Viele(widerstand(1, 9, .1), widerstand(9, 12, .1), widerstand(20, 21, .1)), dict(art='verbunden')),
        'Selbsttest': (lambda: None, dict(art='selbsttest')),
        'Selbsttest belegt': (lambda: widerstand(3, 4, 100), dict(art='selbsttest')),
        '74HC00': (lambda: Chip('74HC00', 2), dict(art='logik', typ='74HC00', platz=2)),
        '74HC00 defekt': (lambda: Chip('74HC00', 2, 'ausgang'), dict(art='logik', typ='74HC00', platz=2)),
        '74HC00 kurz': (lambda: Chip('74HC00', 2, 'kurz'), dict(art='logik', typ='74HC00', platz=2)),
        'Thyristor allein': (lambda: Thyristor(11, 10, 9), AUTO)})
    return parts


def result(r):
    return dict(signal=r['signal'], title=r['title'], rows=r['rows'], pins=[[k, v] for k, v in (r.get('pins') or {}).items()])


def recorder(b, script):
    def do(text):
        r = b.answer(text)
        script.append([text, json.dumps(r[0], ensure_ascii=False)])
        if 'fehler' in r[0]:
            raise messplatz.board.Trouble(r[0]['fehler'])
        return r
    return do


def record(name, make, wish, english):
    """Eine Messung am PC, mit allen Befehlen und Antworten"""
    part = make()
    b, script, live = nachbau.Nachbau(part), [], Live()
    englisch.an = english
    place = messplatz.Platz(recorder(b, script), live)
    if name != 'Diode ohne Taste':
        b.press()
    forget = place.forget
    place.forget = lambda: (forget(), b.press())      # hohe Spannung: gedrückt wird erst, wenn es am Display steht
    try:
        place.run(wish)
        want = dict(ergebnis=result(live.last))
    except messplatz.echt.Trouble as e:
        want = dict(fehler=str(e))
    finally:
        englisch.an = False
    return dict(name=name, wunsch=wish, englisch=english, ablauf=script), json.loads(json.dumps(dict(want, seiten=place.leaves)))


@unittest.skipUnless(ENGINE.exists(), 'MicroPython zum Testen fehlt, siehe oben')
class Same(unittest.TestCase):
    def play(self, both, files):
        """In MicroPython nachspielen, was am PC aufgezeichnet wurde"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'programm.json').write_text(json.dumps(dict(files, **{'pruefen.py': CHECK, 'partspy.py': REPLAY})), encoding='utf-8')
            (Path(tmp)/'faelle.json').write_text(json.dumps([a for a, _ in both]), encoding='utf-8')
            r = subprocess.run(['node', str(HERE/'test_programm.mjs'), str(ENGINE), tmp], capture_output=True, text=True, encoding='utf-8', timeout=100)
            if not (Path(tmp)/'antworten.json').exists():
                raise AssertionError(r.stdout[-3000:]+r.stderr[-3000:])
            return json.loads((Path(tmp)/'antworten.json').read_text(encoding='utf-8'))

    def compare(self, en, third):
        both = [record(name, make, wish, en) for name, (make, wish) in list(cases().items())[third::PARTS]]
        with ThreadPoolExecutor(2) as pool:
            got = list(pool.map(lambda k: self.play(both[k::2], programm.files()), range(2)))
        for k in range(2):
            self.assertEqual(len(got[k]), len(both[k::2]))
            for (case, want), have in zip(both[k::2], got[k]):
                with self.subTest(case['name']):
                    self.assertIsNone(have.get('absturz'))
                    self.assertIsNone(have['falsch'])
                    self.assertEqual(have['rest'], 0)
                    self.assertEqual({k: have.get(k) for k in want}, want)

    def test_button(self):
        """Taste kurz misst, lang startet den Selbsttest, dazwischen bleibt das Ergebnis stehen"""
        both = []
        for name, make in (('Diode', nachbau.PARTS['Diode an 7 und 11']), ('Leer', lambda: None)):
            b, script, live = nachbau.Nachbau(make()), [], Live()
            place = messplatz.Platz(recorder(b, script), live)
            englisch.an = True                       # so startet das Gerät, wenn der PC nichts anderes gesagt hat
            try:
                place.show_ready()
                for press in (None, 'kurz', None, 'lang', None):
                    if press:
                        b.press(press)
                    place.once()
            finally:
                englisch.an = False
            both.append((dict(name=name, schritte=5, englisch=True, ablauf=script), json.loads(json.dumps(dict(ergebnis=result(live.last), seiten=place.leaves)))))
        for (case, want), have in zip(both, self.play(both, programm.files())):
            with self.subTest(case['name']):
                self.assertIsNone(have.get('absturz'))
                self.assertIsNone(have['falsch'])
                self.assertEqual(have['rest'], 0)
                self.assertEqual({k: have.get(k) for k in want}, want)
        self.assertIn('Device OK', both[1][1]['seiten'][0][0])

    def test_crash_is_shown(self):
        """Ein Fehler im Programm steht am Display und hält das Gerät nicht an"""
        files = programm.files()
        files['messplatz.py'] = files['messplatz.py'].replace('def poll(self):', 'def poll(self):\n        1/0', 1)
        ready = [['aus', '{}']]+[['egal', '{}']]*20
        have, = self.play([(dict(name='Absturz', schritte=3, englisch=True, ablauf=ready), None)], files)
        self.assertIsNone(have.get('absturz'))
        self.assertIn('Program error', have['seiten'][0][0])
        self.assertIn('ZeroDivisionError', have['seiten'][0][0])

    def test_the_test_notices(self):
        """Ein anderer Grenzwert im Programm muss auffallen"""
        files = programm.files()
        self.assertIn('TOP = 4095', files['echt.py'])
        files['echt.py'] = files['echt.py'].replace('TOP = 4095', 'TOP = 4000')
        have, = self.play([record('NPN', nachbau.PARTS['Transistor NPN an 5, 6, 7'], AUTO, False)], files)
        self.assertIsNotNone(have['falsch'])


def own(name):
    """Eine Ersatzbibliothek unter eigenem Namen laden, neben der echten"""
    spec = importlib.util.spec_from_file_location('eigen_'+name, HERE/f'python/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hilfe = own('hilfe')


for third in range(PARTS):                               # in Teilen, damit man sie gleichzeitig laufen lassen kann
    setattr(Same, f'test_german_{third}', lambda self, third=third: self.compare(False, third))
    setattr(Same, f'test_english_{third}', lambda self, third=third: self.compare(True, third))


class Helpers(unittest.TestCase):
    """Die kleinen Ersatzbibliotheken gegen die echten"""

    def test_search(self):
        mine, texts = own('re'), [*list(englisch.WORDS)[::9], *list(englisch.WORDS.values())[4::9], '1.234,5 mV', 'GP15 an 3,3 V', 'ESP32-S3', '−2,5 V bis 1', 'IC 4,25 mA, UCE 2 V', '']
        import schaltzeichen
        patterns = [englisch.NUMBER.pattern, englisch.CODE.pattern, r'\d{1,3}(\.\d{3}){1,2}(,\d+)?|\d+,\d+', '[#§]', '[a-zäöüß]', r'[^\W_]+', r'(?<=\d) (?=[^\W\d]{1,9}\b)', *(k.pattern for k, _ in schaltzeichen.KINDS)]
        for p in patterns:
            for t in texts:
                a, b = [m.span() for m in re.finditer(p, t)], [(m.start(), m.end()) for m in mine.compile(p).finditer(t)]
                self.assertEqual(a, b, (p, t))
                self.assertEqual(re.sub(p, '<>', t), mine.sub(p, '<>', t), (p, t))
                self.assertEqual(bool(re.fullmatch(p, t)), bool(mine.fullmatch(p, t)), (p, t))
                self.assertEqual(bool(re.match(p, t)), bool(mine.match(p, t)), (p, t))

    def test_letters(self):
        """Jedes Zeichen aus den Texten und vom Display ist am Gerät genau dann ein Buchstabe, wenn es das am PC auch ist"""
        mine = own('re')
        for c in sorted({c for a, b in englisch.WORDS.items() for c in a+b} | set(json.loads((HERE.parent/'live/schrift.json').read_text(encoding='utf-8'))['zeichen'])):
            self.assertEqual(bool(re.match(r'\w', c)), bool(mine.match(r'\w', c)), (c, hex(ord(c))))

    def test_wrap(self):
        mine = own('textwrap')
        for t in englisch.WORDS:
            for wide in (16, 26):
                self.assertEqual(mine.wrap(' '.join(t.split()), wide), textwrap.wrap(' '.join(t.split()), wide), t)

    def test_sort_and_product(self):
        mine, some = own('itertools'), random.Random(1)
        for n in range(40):
            x = [(some.randrange(5), i) for i in range(n)]
            for turn in (False, True):
                self.assertEqual(hilfe._sortiert(x, lambda y: y[0], turn), sorted(x, key=lambda y: y[0], reverse=turn))
        self.assertEqual(list(mine.permutations(range(4), 2)), list(itertools.permutations(range(4), 2)))
        self.assertEqual(list(mine.product((0, 1), repeat=3)), list(itertools.product((0, 1), repeat=3)))


if __name__ == '__main__':
    unittest.main()
