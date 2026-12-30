"""Das Gerät ohne PC: Taste, Messen, Erkennen, Display und die Oberfläche im WLAN. Derselbe Ablauf wie am PC, siehe messplatz.py in live/"""
import json

import board
import display
import echt
import englisch
import geraet
import messplatz
import qr
import schaltzeichen
import stand

SETUP = 600                                          # Sekunden, so lange bleibt das Einrichten offen
place = None


class Access:
    """Der Code am Display. Geprüft wird er in netz.h, siehe auch zugang.py"""

    closed = False

    @property
    def code(self):
        return board.net()['code'] or None

    def close(self):
        self.closed = True
        board.net('zu')


class Live(stand.Stand):
    """Was am PC der Webserver ist. Der Stand liegt fertig bereit, die Handys holen ihn, ohne die Messung zu stören"""

    def __init__(self):
        super().__init__()
        self.access, self.last = Access(), None
        self.publish(dict(part='gemessen', name='Noch nichts gemessen', range='', points=[], simulated=False, result=None))

    def clock(self):
        return ''                                    # das Gerät hat keine Uhr, die Zeit weiß das Handy

    def changed(self):
        board.publish('stand', json.dumps(self.state))

    def measured(self, r):
        self.last = r
        super().measured(r)


class Geraet(messplatz.Platz):
    def __init__(self):
        super().__init__(board.do, Live(), echt.STORE)
        self.tell_view = lambda view: board.publish('geraet', json.dumps(view))
        self.net, self.shown, self.address = board.net(), None, ''
        if self.net['art'] != 'fehlt':
            self.code = lambda: (f"{self.net['adresse']}#/code/{self.net['code']}", self.net['code'])
        board.publish('info', json.dumps(dict(stand.facts(), allein=True, parts={}, ranges=[], kinds={}, more={}, groups={}, mcp={}, mcp_planned={})))

    # ---- WLAN ----
    def look_at_net(self):
        now = self.net = board.net()
        if now['adresse'] != self.address:
            self.address = now['adresse']
            board.publish('qr.svg', qr.svg(self.address) if self.address else '')
        seen = now['art'], now['grund']
        if self.kind != 'netz' or seen == self.shown:
            return
        self.shown = seen
        self.show_net()

    def show_code(self):
        self.look_at_net()
        self.net = board.net('code' if self.net['art'] == 'da' else 'einrichten')
        self.shown = self.net['art'], self.net['grund']
        self.show_net()

    def show_net(self):
        """Was am Display steht, während jemand das WLAN einrichtet. Ist es da, kommt der QR-Code zum Bedienen"""
        n = self.net
        if n['art'] == 'da':
            self.net = board.net('code')
            return super().show_code()
        if n['art'] == 'einrichten':
            name, word = n['eigen'], n['kennwort']
            return self.square('netz', f'WIFI:T:WPA;S:{name};P:{word};;', 'WLAN', [word[:4], word[4:]], name if not n['grund'] else englisch.t(n['grund']), SETUP)
        if n['art'] == 'verbinde':
            return self.show('netz', lambda: [display.text_page('normal', 'WLAN', ['Verbinde mit', n['name']])])
        self.show_ready()

    def news(self):
        if self.live.access.closed:
            self.live.access.closed = False
            if self.kind in ('qr', 'netz'):
                return self.show_ready()
        super().news()

    # ---- Aufträge aus dem Browser ----
    def order(self):
        wish = board.net('auftrag')
        if not wish:
            return
        code, back = 200, dict(ok=True)
        try:
            back = self.serve(wish['was'], wish['an']) or back
        except (echt.Trouble, board.Trouble, geraet.Refused) as e:
            code, back = 409, dict(fehler=str(e))
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            code, back = 400, dict(fehler='Diese Angaben passen nicht zusammen')
        board.publish('fertig', f"{wish['id']} {code} {json.dumps(back)}")

    def serve(self, what, text):
        if what == 'messen':
            return dict(title=self.run(json.loads(text))['title'])
        if what == 'set':
            return self.live.move(json.loads(text).get('point'))
        if what == 'sprache':
            return self.speak(json.loads(text)['englisch'] is True)
        if what == 'zeichen':
            return schaltzeichen.check(text)
        if what == 'foto':
            size, mask, white = text.split('/')
            mask, white = int(mask), int(white)
            if not (0 <= mask < 4096 and 0 <= white < 256):
                raise ValueError('Licht')
            self.photo(size == 'gross', mask, white)      # das Bild holt der Browser unter /bild
            return None
        if what == 'wlan':
            if json.loads(text)['on'] is True:
                self.net = board.net('einrichten')
                self.shown = self.net['art'], self.net['grund']
                return self.show_net()
            board.net('vergessen')
            return self.show_ready()
        raise ValueError(what)


def start(_=True):
    global place
    place = Geraet()
    return place


def schritt(new):
    """Ein Durchgang: WLAN ansehen, Auftrag erledigen, Taste ansehen, messen, umblättern. new: Der PC war dran oder es wurde abgebrochen, also von vorn"""
    try:
        if new:
            englisch.an = board.load('sprache') != 'de'      # stellt der PC mit um
            place.show_ready()
        place.look_at_net()
        place.order()
        place.once()
    except Exception as e:                           # nicht KeyboardInterrupt: So holt sich der PC das Gerät
        why = type(e).__name__+': '+str(e)
        place.quiet('aus')
        place.show('fehler', lambda: [display.text_page('defekt', 'Programmfehler', why)])
