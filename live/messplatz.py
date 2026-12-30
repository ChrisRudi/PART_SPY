"""Das echte Gerät im laufenden Programm: ein Auftrag nach dem anderen, Taste, Display, Licht und Weitergabe an alle Zuschauer.

Taste kurz: messen. Taste lang: QR-Code zum Bedienen am Handy. Für alles mit hoher Spannung wartet das Programm auf die Taste.
"""
import sys
import textwrap
import threading
import time
from pathlib import Path

import echt
import englisch
import geraet
import logik
import qr

sys.path.append(str(Path(__file__).resolve().parent.parent/'versuch'))      # hinten, dort gibt es auch eine start.py
import board  # noqa: E402

READY = 'normal|PART_SPY|Bauteil einlegen,|Taste drücken.||Lang drücken: Handy|oder PC verbinden'
COLOUR = {'ok': '003000', 'teil': '302000', 'defekt': '300000'}
WAIT = 30                                            # Sekunden, so lange wartet eine Messung mit hoher Spannung auf die Taste


def ready():
    signal, *lines = READY.split('|')
    return '|'.join([signal, *(englisch.t(x) for x in lines)])


def screen(signal, title, rows=()):
    """Befehl für das Display: 24 Zeichen im Balken, darunter acht Zeilen zu 26"""
    clean = lambda t: ' '.join(str(t).replace('|', '/').replace('\xad', '').split())
    lines = [part for name, _, text in rows for part in textwrap.wrap(englisch.t(clean(f'{name}: {text}')), 26)][:8]
    return '|'.join([signal, englisch.t(clean(title))[:24], *lines])


class Platz:
    def __init__(self, do, live, store=None, code=None, sample=None):
        """do(Befehl) -> (Antwort, Bild). code() -> (Adresse mit Code, Code) für den QR-Code. sample: Nachbau, falls keine Hardware da ist"""
        self.do, self.live, self.code, self.sample = do, live, code, sample
        self.tester = echt.Tester(self.ask, store)
        self.lock, self.pressed, self.stop = threading.Lock(), threading.Event(), threading.Event()
        self.waiting, self.clear, self.checked = False, None, None

    def ask(self, text):
        try:
            return self.do(text)[0]
        except board.Trouble as e:
            raise echt.Trouble(str(e)) from None

    def quiet(self, *texts):                         # Display und Licht sind nie ein Grund, eine Messung zu verlieren
        for text in texts:
            try:
                self.ask(text)
            except echt.Trouble:
                pass

    # ---- Aufträge ----
    def job(self, w):
        """Auftrag prüfen: (Name fürs Display, Funktion, braucht die Taste?). Wirft ValueError bei unsinnigen Angaben"""
        t, kind = self.tester, w.get('art')

        def contact(name):
            k = w.get(name)
            if type(k) is not int or not 1 <= k <= 32:
                raise ValueError(name)
            return k
        if kind == 'auto':
            return 'Messe …', t.auto, False
        if kind == 'zwei':
            a, b, area = contact('a'), contact('b'), w.get('bereich')
            if a == b or area not in (None, 1, 2, 3):
                raise ValueError('Kontakte')
            return 'Messe …', lambda: t.show_two(a, b, area), False
        if kind == 'logik':
            typ, place = w.get('typ'), w.get('platz')
            if typ not in logik.TYPES or place not in logik.PLACES:
                raise ValueError('Typ')
            return f'Prüfe {typ}', lambda: dict(t.logic(typ, place), charts=[]), False
        if kind == 'hoch':
            a, b = contact('a'), contact('b')
            return f'36 V an Kontakt {a}', lambda: t.high(a, b), True
        if kind == 'regler':
            a, b, c = contact('a'), contact('b'), contact('c')
            return f'36 V an Kontakt {a}', lambda: t.regulator(a, b, c), True
        if kind == 'verbunden':
            return 'Suche Verbindungen', t.joined, False
        if kind == 'selbsttest':
            return 'Selbsttest', t.selftest, False
        raise ValueError('art')

    def run(self, wish):
        name, work, button = self.job(wish)
        if not self.lock.acquire(timeout=2):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        try:
            if button:
                self.quiet(screen_text('teil', name, 'Taste drücken startet.'))
                self.pressed.clear()
                self.waiting = True
                end = time.monotonic()+WAIT
                while not self.pressed.is_set():
                    if time.monotonic() > end:
                        self.quiet('anzeige '+ready())
                        raise echt.Trouble('Die Taste am Gerät wurde nicht gedrückt')
                    self.poll()
                    time.sleep(.1)
            self.quiet(screen_text('normal', name, 'Bitte nichts berühren.'))
            try:
                r = work()
            except (echt.Trouble, geraet.Refused) as e:
                self.quiet('anzeige '+screen('defekt', 'Nicht gemessen', [('Grund', '', e)]), 'licht 255 0 '+COLOUR['defekt'])
                self.clear = time.monotonic()+8
                raise echt.Trouble(str(e)) from None
            if wish['art'] == 'selbsttest':
                self.checked = r['signal']
            r = dict(r, art=wish['art'], simulated=bool(self.sample))
            self.quiet('anzeige '+screen(r['signal'], r['title'], r['rows']), 'licht 255 0 '+COLOUR.get(r['signal'], '000000'), 'piep 60')
            self.clear = time.monotonic()+4
        finally:
            self.waiting = False
            self.lock.release()
        self.live.measured(r)
        return r

    def photo(self, big=False, mask=0xFF, white=80):
        if not self.lock.acquire(timeout=5):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        try:
            self.ask(f'licht {mask} {white}')
            try:
                return self.do('foto '+('gross' if big else 'klein'))[1]
            except board.Trouble as e:
                raise echt.Trouble(str(e)) from None
            finally:
                self.quiet('licht 0 0')
        finally:
            self.lock.release()

    # ---- Taste ----
    def poll(self):
        """Fragt die Taste ab; nur mit gesperrtem Gerät aufrufen"""
        what = self.ask('taste').get('taste')
        if what == 'kurz' and self.waiting:
            self.pressed.set()
            return None
        if self.clear and time.monotonic() > self.clear:      # das Farbsignal erlischt, das Ergebnis bleibt am Display
            self.clear = None
            self.quiet('licht 0 0')
        return what

    def show_code(self):
        if not self.code:
            return
        address, code = self.code()
        grid = [int(x) for row in qr.matrix(address) for x in row]
        grid += [0]*(-len(grid) % 4)
        self.quiet(f"qr {len(qr.matrix(address))} {''.join(f'{int(chr(48+a)+chr(48+b)+chr(48+c)+chr(48+d), 2):x}' for a, b, c, d in zip(*[iter(grid)]*4))} Code: {code}")

    def once(self):
        """Ein Durchgang der Schleife. True, wenn das Gerät geantwortet hat"""
        if not self.lock.acquire(blocking=False):
            return True
        try:
            what = self.poll()
            if what == 'lang':
                self.show_code()
        except echt.Trouble:
            return False
        finally:
            self.lock.release()
        if what == 'kurz':
            wish = self.live.extra.get('wish') or {}
            job = dict(art='auto')
            if wish.get('tool') == 'chip_pruefen':
                job = dict(art='logik', typ=wish['typ'], platz=next(p for p in logik.PLACES if logik.fits(wish['typ'], p)))
            if wish:
                self.live.tell(wish=None)
            try:
                self.run(job)
            except echt.Trouble as e:
                self.live.measured(dict(signal='defekt', title='Nicht gemessen', rows=[('Grund', 'defekt', str(e))], charts=[], pins={}, art=job['art'], simulated=bool(self.sample)))
        return True

    def loop(self):
        there = False
        while not self.stop.is_set():
            now = self.once()
            if now and not there:
                self.quiet('anzeige '+ready())
            there = now
            self.stop.wait(.25 if now else 2)

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()


def screen_text(signal, title, text):
    return f'anzeige {signal}|{englisch.t(title)[:24]}|{englisch.t(text)}'


def connect(live, port=None, code=None, sample=False):
    """Mit dem Board am USB verbinden, oder mit dem Nachbau"""
    import nachbau
    fake = nachbau.Nachbau() if sample else None
    line = board.Board((lambda: fake) if sample else (lambda: board.usb(port)))

    def do(text):
        r = line.do(text, wait=25)
        if line.info and line.info.get('board') != 'partspy':
            raise board.Trouble('Auf dem Board läuft noch das Programm vom Vorversuch. Bitte firmware/partspy aufspielen')
        return r
    return Platz(do, live, None if sample else echt.STORE, code, fake)
