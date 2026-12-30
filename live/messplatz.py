"""Das echte Gerät im laufenden Programm: ein Auftrag nach dem anderen, Taste, Display, Licht und Weitergabe an alle Zuschauer.

Taste kurz: messen. Taste lang: QR-Code zum Bedienen am Handy, noch einmal lang der Selbsttest. Für alles mit hoher Spannung wartet das Programm auf die Taste.
"""
import sys
import threading
import time
from pathlib import Path

import display
import echt
import englisch
import geraet
import logik
import qr
import zugang

sys.path.append(str(Path(__file__).resolve().parent.parent/'versuch'))      # hinten, dort gibt es auch eine start.py
import board  # noqa: E402

COLOUR = {'ok': '003000', 'teil': '302000', 'defekt': '300000'}
WAIT = 30                                            # Sekunden, so lange wartet eine Messung mit hoher Spannung auf die Taste


class Platz:
    def __init__(self, do, live, store=None, code=None, sample=None):
        """do(Befehl) -> (Antwort, Bild). code() -> (Adresse mit Code, Code) für den QR-Code. sample: Nachbau, falls keine Hardware da ist"""
        self.do, self.live, self.code, self.sample = do, live, code, sample
        self.tester = echt.Tester(self.ask, store)
        self.lock, self.pressed, self.stop = threading.Lock(), threading.Event(), threading.Event()
        self.waiting, self.clear, self.checked = False, None, None
        self.kind, self.make, self.leaves, self.leaf, self.turn, self.until = '', None, [], 0, 0, 0      # was am Display steht, siehe show()
        self.told, self.redraw, self.tell_view = (None, None, None), False, None
        self.view = dict(nr=0, zeigt=[], licht=[0, 0, '000000'], wartet=False)      # dasselbe für die Geräteansicht der Oberfläche

    def ask(self, text):
        try:
            r = self.do(text)[0]
        except board.Trouble as e:
            raise echt.Trouble(str(e)) from None
        self.mirror(text)
        return r

    def mirror(self, text):
        """Was das Board angenommen hat, zeigt auch die Oberfläche"""
        word, *rest = text.split(' ')
        old = self.view
        if word in ('anzeige', 'qr'):
            new = dict(old, zeigt=[text])
        elif word == 'bild':
            new = dict(old, zeigt=[*old['zeigt'], text])
        elif word == 'licht':
            new = dict(old, licht=[int(rest[0]), int(rest[1]), rest[2] if len(rest) > 2 else '000000'])
        else:
            return
        self.look(new)

    def look(self, new):
        self.view = dict(new, nr=self.view['nr']+1)
        if self.tell_view:
            self.tell_view(self.view)

    # ---- Display ----
    def show(self, kind, make):
        """make() -> Seiten, siehe display.py. Bleibt aufgehoben, damit eine andere Sprache gleich wirkt"""
        self.kind, self.make = kind, make
        self.leaves, self.leaf, self.turn = make(), 0, time.monotonic()+display.SECONDS
        self.quiet(*self.leaves[0])

    def show_ready(self):
        how = 'zweimal lang drücken' if self.code else 'lang drücken'
        checked = {None: ['Selbsttest fehlt noch:', how], 'ok': ['Selbsttest: in Ordnung']}.get(self.checked, ['Selbsttest: Fehler gefunden'])
        self.show('bereit', lambda: [display.text_page('normal', 'PART_SPY', ['Bauteil einlegen,', 'Taste drücken.', '', *(['Lang drücken: Handy oder PC verbinden', ''] if self.code else []), *checked])])

    def announce(self, wish, button=False):
        """Was gleich passiert, bei hoher Spannung mit den Kontakten in Rot"""
        name, _, high = self.job(wish)
        marks = {wish[x]: f'Bein {i+1}' for i, x in enumerate('abc') if wish.get(x)}
        self.show('warten', lambda: [display.text_page('teil' if button else 'normal', name, ['Taste drücken startet.', '', 'Nichts berühren!'] if button else 'Bitte nichts berühren.', marks, marks if high else ())])

    def news(self):
        """Seite umblättern, Vorschlag oder Nachricht der KI und den gelesenen Aufdruck zeigen, alten QR-Code wegnehmen"""
        now, extra = time.monotonic(), self.live.extra
        wish, note, read = told = extra.get('wish'), extra.get('note'), extra.get('gelesen')
        if told != self.told:
            self.told = told
            if wish:
                name = 'Messen?' if wish['tool'] == 'messen' else f"{wish['typ']} prüfen?"
                return self.show('ki', lambda: [display.text_page('normal', name, ['Die KI schlägt es vor.', '', 'Taste drücken startet.'])])
            if note and self.kind != 'qr':
                return self.show('ki', lambda: [display.text_page('normal', 'Text von der KI', note)])
            if read and self.kind != 'qr':
                return self.show('ki', lambda: [display.marking(read)])
            if self.kind == 'ki':
                return self.show_ready()
        if self.kind == 'qr' and (now > self.until or self.live.access.code is None):
            return self.show_ready()
        if self.redraw and self.make:
            self.redraw = False
            self.tell_language()
            return self.show(self.kind, self.make)
        if len(self.leaves) > 1 and now > self.turn:
            self.leaf, self.turn = (self.leaf+1) % len(self.leaves), now+display.SECONDS
            self.quiet(*self.leaves[self.leaf])

    def speak(self, english):
        if english != englisch.an:
            englisch.an, self.redraw = english, True

    def tell_language(self):                         # das Board merkt sie sich für den Betrieb ohne PC
        self.quiet('sprache '+('en' if englisch.an else 'de'))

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

    def run(self, wish, button=False):
        """button: mit der Taste am Gerät gestartet, dann springt die Seite am PC zum Ergebnis"""
        _, work, high = self.job(wish)
        if not self.lock.acquire(timeout=2):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        try:
            if high:
                self.announce(wish, True)
                self.pressed.clear()
                self.waiting = True
                self.look(dict(self.view, wartet=True))
                end = time.monotonic()+WAIT
                while not self.pressed.is_set():
                    if time.monotonic() > end:
                        self.show_ready()
                        raise echt.Trouble('Die Taste am Gerät wurde nicht gedrückt')
                    self.poll()
                    time.sleep(.1)
            self.announce(wish)
            try:
                r = work()
            except (echt.Trouble, geraet.Refused) as e:
                why = str(e)
                self.show('ergebnis', lambda: display.pages(dict(signal='defekt', title='Nicht gemessen', rows=[('Grund', '', why)])))
                self.quiet('licht 255 0 '+COLOUR['defekt'])
                self.clear = time.monotonic()+8
                raise echt.Trouble(str(e)) from None
            if wish['art'] == 'selbsttest':
                self.checked = r['signal']
            r = dict(r, art=wish['art'], taste=button, simulated=bool(self.sample), aufdruck=self.live.extra.get('gelesen'))
            kept = {k: r.get(k) for k in ('signal', 'title', 'rows', 'kurz', 'pins', 'bad', 'charts', 'name', 'gatter', 'aufdruck')}
            self.show('ergebnis', lambda: display.pages(kept))
            self.quiet('licht 255 0 '+COLOUR.get(r['signal'], '000000'), 'piep 60')
            self.clear = time.monotonic()+4
        finally:
            if self.waiting:
                self.waiting = False
                self.look(dict(self.view, wartet=False))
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

    def square(self, kind, content, left, right, below, seconds):
        """QR-Code, links daneben ein kurzes Wort, rechts Ziffern zum Abtippen, darunter eine Zeile"""
        rows = qr.matrix(content)
        grid = [int(x) for row in rows for x in row]
        grid += [0]*(-len(grid) % 4)
        dots = ''.join(f'{int("".join(map(str, grid[i:i+4])), 2):x}' for i in range(0, len(grid), 4))
        side = [f'T 1 0 0 60 {englisch.t(left)}', *(f'T 1 0 266 {60+24*i} {x}' for i, x in enumerate(right))]
        self.until = time.monotonic()+seconds
        self.show(kind, lambda: [[f'qr {len(rows)} {dots} {below}', *display.bild(side)]])

    def show_code(self):
        address, code = self.code()
        place = address.split('#')[0].split('//')[-1].rstrip('/')
        self.square('qr', address, 'Code', [code[:3], code[3:]], place if len(place) <= 26 else 'Code: '+code, zugang.VALID)

    def once(self):
        """Ein Durchgang der Schleife. True, wenn das Gerät geantwortet hat"""
        if not self.lock.acquire(blocking=False):
            return True
        try:
            what = self.poll()
            if what and self.kind in ('qr', 'netz'):      # zurück, der Code gilt dann nicht mehr. Noch einmal lang: Selbsttest
                self.live.access.close()
                started = what == 'lang'
            elif what == 'lang' and self.code:
                started = False
                self.show_code()
            else:
                started = bool(what)
            if not started:
                self.news()
        except echt.Trouble:
            return False
        finally:
            self.lock.release()
        if started:
            wish = self.live.extra.get('wish') or {}
            job = dict(art='auto' if what == 'kurz' else 'selbsttest')
            if wish.get('tool') == 'chip_pruefen':
                job = dict(art='logik', typ=wish['typ'], platz=next(p for p in logik.PLACES if logik.fits(wish['typ'], p)))
            if wish:
                self.live.tell(wish=None)
            try:
                self.run(job, True)
            except echt.Trouble as e:
                self.live.measured(dict(signal='defekt', title='Nicht gemessen', rows=[('Grund', 'defekt', str(e))], charts=[], pins={}, art=job['art'], taste=True, simulated=bool(self.sample)))
        return True

    def loop(self):
        there = False
        while not self.stop.is_set():
            now = self.once()
            if now and not there:
                self.told = (None, None, None)
                self.tell_language()
                self.show_ready()
            there = now
            self.stop.wait(.25 if now else 2)

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()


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
