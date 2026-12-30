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
import versuche
import zugang

sys.path.append(str(Path(__file__).resolve().parent.parent/'versuch'))      # hinten, dort gibt es auch eine start.py
import board  # noqa: E402

COLOUR = {'ok': '003000', 'teil': '302000', 'defekt': '300000'}
WAIT = 30                                            # Sekunden, so lange wartet eine Messung mit hoher Spannung auf die Taste
SURE = 10                                           # s, so lange gilt der erste Druck beim Auflösen
OFFER, HURRY = 120, 1                                 # Sekunden: so lange steht ein Vorschlag der KI am Display; wer schneller drückt, hat noch das Bild davor gemeint


class Platz:
    def __init__(self, do, live, store=None, code=None, sample=None):
        """do(Befehl) -> (Antwort, Bild). code() -> (Adresse mit Code, Code) für den QR-Code. sample: Nachbau, falls keine Hardware da ist"""
        self.do, self.live, self.code, self.sample = do, live, code, sample
        self.points = {}                             # Messpunkte der laufenden Messung
        self.tester = echt.Tester(self.ask, store)
        self.lock, self.pressed, self.stop = threading.Lock(), threading.Event(), threading.Event()
        self.boot_id = None
        self.waiting, self.clear, self.checked, self.there = False, None, None, False      # there: Das Gerät antwortet
        self.sure = None                             # (Runde, bis wann): Die Taste wurde einmal gedrückt, obwohl Antworten fehlen
        self.offer = None                            # (Nummer, Zeit) des Vorschlags, der gerade wirklich am Display steht
        self.kind, self.make, self.leaves, self.leaf, self.turn, self.until = '', None, [], 0, 0, 0      # was am Display steht, siehe show()
        self.told, self.redraw, self.tell_view = (None, None, None), False, None
        self.view = dict(nr=0, zeigt=[], licht=[0, 0, '000000'], wartet=False)      # dasselbe für die Geräteansicht der Oberfläche

    def ask(self, text):
        try:
            r = self.do(text)[0]
        except board.Trouble as e:
            raise echt.Trouble(str(e)) from None
        if text == 'taste' and r.get('start') is not None:
            current = r['start']
            if self.boot_id is not None and current != self.boot_id:
                self.live.logout()
                self.sure = None
                self.live.play()  # Browser aktualisieren, Spielstand und Runde bleiben auf dem PC.
                self.show_ready()
            self.boot_id = current
        self.mirror(text)
        kind, n = echt.taken(text, r)
        if n:
            self.points[kind] = self.points.get(kind, 0)+n
        return r

    def mirror(self, text):
        """Was das Board angenommen hat, zeigt auch die Oberfläche"""
        word, *rest = text.split(' ')
        if self.kind == 'lehrercode' and word in ('qr', 'bild'):
            # Das Einmalkennwort darf nie in der gespiegelten Geräteansicht stehen.
            return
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
        """make() -> Seiten, siehe display.py. Bleibt aufgehoben, damit eine andere Sprache gleich wirkt. True, wenn es am Display steht"""
        if self.kind == 'lehrercode' and kind != self.kind:
            self.live.quiz_access.close()
        self.kind, self.make, self.offer = kind, make, None
        self.leaves, self.leaf, self.turn = make(), 0, time.monotonic()+display.SECONDS
        return self.quiet(*self.leaves[0])

    def again(self):
        """Dieselbe Seite noch einmal"""
        offer = self.offer
        if self.show(self.kind, self.make):
            self.offer = offer

    def show_ready(self):
        if self.live.game:
            name, text = self.live.game.page()
            return self.show('spiel', lambda: [display.text_page('normal', name, text)])
        how = 'zweimal lang drücken' if self.code else 'lang drücken'
        checked = {None: ['Selbsttest fehlt noch:', how], 'ok': ['Selbsttest: in Ordnung']}.get(self.checked, ['Selbsttest: Fehler gefunden'])
        self.show('bereit', lambda: [display.text_page('normal', 'PART_SPY', ['Bauteil einlegen,', 'Taste drücken.', '', *(['Lang drücken: Handy oder PC verbinden', ''] if self.code else []), *checked])])

    def announce(self, wish, button=False):
        """Was gleich passiert, bei hoher Spannung mit den Kontakten in Rot"""
        name, _, high = self.job(wish)
        marks = {wish[x]: f'Bein {i+1}' for i, x in enumerate('abc') if wish.get(x)}
        return self.show('warten', lambda: [display.text_page('teil' if button else 'normal', name, ['Taste drücken startet.', '', 'Nichts berühren!'] if button else 'Bitte nichts berühren.', marks, marks if high else ())])

    def news(self):
        """Seite umblättern, Vorschlag oder Nachricht der KI und den gelesenen Aufdruck zeigen, alten QR-Code wegnehmen"""
        now = time.monotonic()
        if self.sure and now > self.sure[1]:         # nicht bestätigt, die Runde läuft weiter
            game, self.sure = self.live.game, None
            if game and game.open:
                self.show_ready()
        if self.offer and now > self.offer[1]+OFFER:
            self.live.take(self.offer[0])
        extra = self.live.extra
        wish, note, read = told = extra.get('wish'), extra.get('note'), extra.get('gelesen')
        if told != self.told:
            self.told = told
            if wish:
                name = 'Messen?' if wish['tool'] == 'messen' else f"{wish['typ']} prüfen?"
                if self.show('ki', lambda: [display.text_page('normal', name, ['Die KI schlägt es vor.', '', 'Taste drücken startet.'])]):
                    self.offer = wish['id'], time.monotonic()
                else:
                    self.told = None, None, None     # gleich noch einmal versuchen
                return
            if note and self.kind != 'qr':
                return self.show('ki', lambda: [display.text_page('normal', 'Text von der KI', note)])
            if read and self.kind != 'qr':
                return self.show('ki', lambda: [display.marking(read)])
            if self.kind == 'ki':
                return self.show_ready()
        if self.kind == 'lehrercode' and (now > self.until or self.live.quiz_access.code is None):
            return self.show_ready()
        if self.kind == 'qr' and (now > self.until or self.live.access.code is None):
            self.told = None, None, None             # was inzwischen kam, steht gleich danach da
            return self.show_ready()
        if self.redraw and self.make:
            self.redraw = False
            self.tell_language()
            return self.again()
        if len(self.leaves) > 1 and now > self.turn:
            self.leaf, self.turn = (self.leaf+1) % len(self.leaves), now+display.SECONDS
            self.quiet(*self.leaves[self.leaf])

    def speak(self, english):
        if english != englisch.an:
            englisch.an, self.redraw = english, True

    def tell_language(self):                         # das Board merkt sie sich für den Betrieb ohne PC
        self.quiet('sprache '+('en' if englisch.an else 'de'))

    def quiet(self, *texts):                         # Display und Licht sind nie ein Grund, eine Messung zu verlieren
        good = True
        for text in texts:
            try:
                self.ask(text)
            except echt.Trouble:
                good = False
        return good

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
            area = w.get('bereich')
            if area not in (None, 1, 2, 3):
                raise ValueError('Bereich')
            return 'Messe …', lambda: t.auto(area), False
        if kind == 'raetsel':
            kinds = self.live.game and self.live.game.only
            return 'Messe …', (lambda: t.pair(kinds)) if kinds else t.auto, False
        if kind == 'zwei':
            a, b, area = contact('a'), contact('b'), w.get('bereich')
            if a == b or area not in (None, 1, 2, 3):
                raise ValueError('Kontakte')
            freq = w.get('frequenz')
            if freq == 'alle':
                return 'Messe …', lambda: t.course(a, b), False
            if freq is not None and (type(freq) is not int or freq not in echt.FREQS):
                raise ValueError('Frequenz')
            return 'Messe …', lambda: t.show_two(a, b, area, freq), False
        if kind in ('laden', 'taster', 'warm'):
            a, b, still, slope = contact('a'), contact('b'), w.get('ruhe', 5), w.get('steigung')
            if a == b or still not in (1, 2, 5, 10, 20) or slope is not None and (type(slope) not in (int, float) or not .1 <= slope <= 10):
                raise ValueError('Angaben')
            if kind == 'taster':
                return 'Jetzt den Taster drücken', lambda: versuche.bounce(t, a, b, still), False
            return 'Messe …', (lambda: versuche.charge(t, a, b)) if kind == 'laden' else (lambda: versuche.warming(t, a, b, slope)), False
        if kind == 'relais':
            return 'Schalte das Relais', lambda: versuche.relay(t), False
        if kind == 'koppler':
            return 'Messe …', lambda: versuche.transfer(t), False
        if kind == 'paar':
            return 'Messe …', lambda: versuche.pair(t, w.get('neu') is True), False
        if kind == 'nullen':
            a, b = contact('a'), contact('b')
            if a == b:
                raise ValueError('Kontakte')
            return 'Messe …', lambda: t.shorted(a, b), False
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

    def run(self, wish, button=False, draw=None):
        """button: mit der Taste am Gerät gestartet, dann springt die Seite am PC zum Ergebnis"""
        _, work, high = self.job(wish)
        if not self.lock.acquire(timeout=2):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        try:
            game = self.live.game
            if bool(game) != (wish['art'] == 'raetsel') or game and game.open:
                raise echt.Trouble('Zuerst die Challenge beenden' if game else 'Es läuft keine Challenge')
            if high:
                if not self.announce(wish, True):
                    raise echt.Trouble('Das Display antwortet nicht, deshalb keine hohe Spannung')
                self.forget()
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
            self.points = {}
            self.quiet('licht 0 0')                  # das farbige Licht vom letzten Ergebnis stört lichtempfindliche Teile
            try:
                if game and self.sample and draw:
                    # Nur im Nachbau weitere Teile probieren. Eine abgelehnte Frage zählt nicht als Runde.
                    for _ in range(12):
                        self.sample.part = draw()
                        self.sample.pressed = True
                        r = work()
                        if game.ask(r, different=True):
                            return self.question_ready()
                    raise echt.Trouble('Keine neue Aufgabe gefunden. Bitte noch einmal versuchen.')
                r = work()
            except (echt.Trouble, geraet.Refused) as e:
                why = str(e)
                self.show('ergebnis', lambda: display.pages(dict(signal='defekt', title='Nicht gemessen', rows=[('Grund', '', why)])))
                self.quiet('licht 255 0 '+COLOUR['defekt'])
                self.clear = time.monotonic()+8
                if game:
                    raise echt.Trouble(why) from None
                rows = [('Grund', 'defekt', why)]
                self.live.measured(dict(signal='defekt', title='Nicht gemessen', rows=rows, charts=[], pins={}, art=wish['art'], taste=button, simulated=bool(self.sample), result=dict(kind='fehler', title='Nicht gemessen', fields=[['Grund', why]])))
                raise echt.Trouble(str(e)) from None
            if game:
                return self.riddle(game, r)
            if wish['art'] == 'selbsttest':
                self.checked = r['signal']
            r = self.present(r, wish['art'], button)
        finally:
            if self.waiting:
                self.waiting = False
                self.look(dict(self.view, wartet=False))
            self.lock.release()
        self.live.measured(r)
        return r

    def present(self, r, art, button):
        """Ergebnis ans Display, dazu Licht und Ton. Zurück kommt, was alle sehen sollen"""
        r = dict(r, art=art, taste=button, punkte=self.points and [(k, self.points[k]) for k in ('Messpunkte', 'Kontaktpaare', 'Abtastwerte') if k in self.points], simulated=bool(self.sample), aufdruck=self.live.extra.get('gelesen'))
        kept = {k: r.get(k) for k in ('signal', 'title', 'rows', 'kurz', 'pins', 'bad', 'charts', 'name', 'gatter', 'aufdruck')}
        self.show('ergebnis', lambda: display.pages(kept))
        self.quiet('licht 255 0 '+COLOUR.get(r['signal'], '000000'), 'piep 60')
        self.clear = time.monotonic()+4
        return r

    # ---- Challenge, siehe spiel.py ----
    def alone(self, work):
        """work() bei gesperrtem Gerät"""
        if not self.lock.acquire(timeout=5):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        try:
            work()
        finally:
            self.lock.release()

    def riddle(self, game, r):
        """Verdeckt gemessen: Das Ergebnis bleibt im Spiel, bis aufgelöst wird"""
        if not game.ask(r):
            self.show('spiel', lambda: [display.text_page('normal', 'Keine Frage', ['Die Messung passt nicht', 'zu dieser Frage.', '', 'Anderes Bauteil einlegen.'])])
            raise echt.Trouble('Die Messung passt nicht zu dieser Frage. Anderes Bauteil einlegen')
        return self.question_ready()

    def question_ready(self):
        self.show_ready()
        self.quiet('piep 60', 'taste')               # wer während der Messung drückt, löst nicht gleich auf
        return dict(title='Challenge')

    def reveal_or_ask(self):
        """Mit der Taste auflösen. Fehlen noch Antworten, erst beim zweiten Druck"""
        game, now = self.live.game, time.monotonic()
        if not game.missing() or self.sure and self.sure[0] == game.round and now < self.sure[1]:
            self.sure = None
            return self.reveal()
        self.sure = game.round, now+SURE
        self.show('spiel', lambda: [display.text_page('teil', *game.not_yet())])

    def reveal(self):
        """Auflösen, nur bei gesperrtem Gerät"""
        self.live.reveal(self.present(self.live.game.solve(), 'raetsel', False))

    def photo(self, big=False, mask=0xFF, white=80, ki=False):
        if not self.lock.acquire(timeout=5):
            raise echt.Trouble('Das Gerät ist gerade beschäftigt')
        before = self.kind, self.make, self.offer
        try:
            if ki and not self.show('ki', lambda: [display.text_page('normal', 'Foto für die KI', ['Die KI bekommt gerade', 'ein Bild vom Sockel.'])]):
                raise echt.Trouble('Das Display antwortet nicht, deshalb kein Foto')
            return self.picture(big, mask, white)
        finally:
            if ki and before[1]:
                self.kind, self.make, self.offer = before
                self.again()
            self.lock.release()

    def picture(self, big=False, mask=0xFF, white=80):
        """Licht an, Foto, Licht aus; nur bei gesperrtem Gerät"""
        self.ask(f'licht {mask} {white}')
        try:
            return self.do('foto '+('gross' if big else 'klein'))[1]
        except board.Trouble as e:
            raise echt.Trouble(str(e)) from None
        finally:
            self.quiet('licht 0 0')

    # ---- Taste ----
    def forget(self):
        """Ein Tastendruck von vorhin galt noch nicht der hohen Spannung"""
        self.ask('taste')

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
            if what == 'lehrer':
                self.live.access.close()
                code = self.live.quiz_access.new_code()
                address = self.live.quiz_address() + '#/lehrer/' + code
                self.square('lehrercode', address, 'Quiz', [code[:3], code[3:]], self.live.quiz_pc + code, zugang.VALID)
                return True
            if what and self.kind == 'lehrercode':
                self.show_ready()
                return True
            if what and self.kind in ('qr', 'netz'):      # zurück, der Code gilt dann nicht mehr. Noch einmal lang: Selbsttest
                self.live.access.close()
                started = what == 'lang'
            elif what == 'lang' and self.code:
                started = False
                self.show_code()
            else:
                started = bool(what)
            job = dict(art='auto' if what == 'kurz' else 'selbsttest')      # langes Drücken ist nie ein Ja zum Vorschlag
            if started and what == 'kurz' and self.live.game:
                job = dict(art='raetsel')
                if self.live.game.open:
                    self.reveal_or_ask()
                    started = False
            elif started and what == 'kurz' and self.offer:      # ausgeführt wird nur genau das, was am Display steht
                wish = self.live.take(self.offer[0]) if time.monotonic() > self.offer[1]+HURRY else None
                if wish:
                    job = self.wished(wish)
                started = bool(wish)
            if not started:
                self.news()
        except echt.Trouble:
            return False
        finally:
            self.lock.release()
        if started:
            try:
                self.run(job, True)
            except echt.Trouble:                     # steht schon am Display und im Stand
                pass
        return True

    def wished(self, wish):
        """Auftrag zum Vorschlag der KI"""
        if wish['tool'] == 'messen':
            return dict(art='auto', bereich=wish['bereich'])
        return dict(art='logik', typ=wish['typ'], platz=next(p for p in logik.PLACES if logik.fits(wish['typ'], p)))

    def loop(self):
        there = False
        while not self.stop.is_set():
            now = self.once()
            if now and not there:
                self.told = (None, None, None)
                self.tell_language()
                self.show_ready()
            if there and not now and self.live.extra.get('wish'):      # Verbindung weg: Danach kann ein anderes Bauteil im Sockel liegen
                self.live.tell(wish=None)
            there = self.there = now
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
