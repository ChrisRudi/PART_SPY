"""PART_SPY live: die Oberfläche am Lehrerrechner, Kennlinien am Beamer und auf allen Handys im selben WLAN.

    python start.py          nur dieser Rechner, zum Ausprobieren
    python start.py --wlan   Handys dürfen zusehen (QR-Code auf der Seite)
    python start.py --geraet misst mit der echten Platine am USB (braucht pyserial)

Ohne --geraet misst eine nachgerechnete Platine. „Gerät | PC“ oben rechts zeigt, was am Display des Geräts steht.

Braucht nur Python ab 3.9. Zuschauer können nichts verstellen. Bedient wird am Rechner, auf dem das Programm läuft,
oder an einem Handy oder PC mit dem Code vom Gerät (siehe zugang.py).
"""
import argparse
import json
import random
import socket
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import aufdruck
import auswertung
import bauteile
import beine
import echt
import geraet
import kennwerte
import ki
import kopf
import licht
import logik
import messplatz
import module
import muster
import nachbau
import qr
import quelle
import schaltzeichen
import selbsttest
import usb
import zugang

HERE = Path(__file__).resolve().parent
LOCAL = {'127.0.0.1', '::1'}
TRANSISTORS = getattr(quelle, 'TRANSISTORS', {})      # eine eigene Messquelle darf ohne auskommen
FILES = {'/': ('seite.html', 'text/html'), '/stil.css': ('stil.css', 'text/css'), '/kennlinie.js': ('kennlinie.js', 'text/javascript'),
         '/englisch.js': ('englisch.js', 'text/javascript'), '/englisch.json': ('englisch.json', 'application/json'), '/geraeteansicht.js': ('geraeteansicht.js', 'text/javascript'), '/schrift.json': ('schrift.json', 'application/json'), '/typen.js': ('typen.js', 'text/javascript'), '/decoder.js': ('decoder.js', 'text/javascript'), '/pruefungen.js': ('pruefungen.js', 'text/javascript'), '/messen.js': ('messen.js', 'text/javascript'), '/oberflaeche.js': ('oberflaeche.js', 'text/javascript'), '/belegung.json': ('../koepfe/smd/belegung.json', 'application/json')}
TOOLS = {'teil': bauteile.check, 'usb': usb.check, 'logik': logik.check, 'kopf': kopf.check, 'beine': beine.check, 'modul': module.check, 'licht': licht.check, 'aufdruck': aufdruck.check, 'zeichen': schaltzeichen.check, 'muster': muster.check, 'selbsttest': selbsttest.check}
HEADS = {0: 'Nur der Hebelsockel', 16: 'SMD-Platte ohne Deckel', **kopf.HEADS}
CHOICES = {'widerstand': 'Widerstand', 'kondensator': 'Kondensator', 'spule': 'Spule', 'diode': 'Diode', 'led': 'LED', 'zener': 'Z-Diode', 'kurz': 'Durchgang', 'offen': 'Nichts'}
MOST = 80                                            # gleichzeitige Zuschauer


class Live:
    """Aktuelle Kurve; wartende Zuschauer werden nur bei einer Änderung geweckt"""

    def __init__(self):
        self.news, self.number, self.viewers, self.runs = threading.Condition(), 0, 0, 0
        self.history = deque(maxlen=50)              # neueste zuerst, für die KI
        self.extra = {}                              # head, gelesen (Aufdruck), note (Text der KI), wish (Vorschlag der KI), quiz (Blackbox)
        self.access = zugang.Access()
        self.mounted, self.secret, self.votes = (1, 'gut'), None, {}      # simulierter Kopf; Blackbox: Teil und Stimmen
        self.point = [15, 2.]                        # Arbeitspunkt: Basisstrom in µA, UCE in V
        self.platz = None                            # das echte Gerät, siehe messplatz.py
        self.set('diode', '1k')

    def publish(self, base=None, keep=False):
        with self.news:
            self.number += 1
            old = {k: v for k, v in self.state.items() if k not in ('head', 'note', 'wish', 'quiz', 'messung', 'gelesen')} if base is None else dict(dict(simulated=True), **base, time=time.strftime('%H:%M:%S'))
            self.state = dict(old, nr=self.number, **self.extra)
            if keep:
                self.history.appendleft(self.state)
            self.news.notify_all()

    def tell(self, **news):
        """Etwas neben der Messung ändern; None löscht"""
        with self.news:
            self.extra = {k: v for k, v in {**self.extra, **news}.items() if v is not None}
        self.publish()

    def read(self, text):
        """Aufdruck, den eine KI oder ein Mensch vom Bild abgelesen hat. Gilt für das Bauteil im Sockel, also bis zur nächsten Messung"""
        text = ' '.join(text.split())[:40]
        kind, what, sure = next(iter(aufdruck.suggest(text)), (None, None, False))
        self.tell(gelesen=dict(text=text, typ=kind, art=what, sicher=sure) if text else None)

    def measured(self, r):
        """Ergebnis vom echten Gerät an alle: als Kurve, wenn es eine gibt, sonst nur mit Tabelle und Diagrammen"""
        points, field = r.pop('points', None), r.pop('field', None)
        seen = r.pop('result', None) or dict(kind='bauteil', title=r['title'], fields=[[a, c] for a, _, c in r['rows']])
        self.secret = None
        with self.news:
            self.extra = {k: v for k, v in self.extra.items() if k not in ('quiz', 'note', 'gelesen')}
            self.runs += 1
            self.extra['messung'] = dict(schaltzeichen.give(r), kurve=bool(points or field), lauf=self.runs)
        base = dict(part='gemessen', name=r['title'], simulated=r['simulated'], result=seen)
        if field:
            shown = r['shown']
            self.point = [self.point[0] if self.point[0] in shown else shown[len(shown)//2], self.point[1]]
            return self.publish(dict(base, range='', points=[], field=field, shown=shown, point=self.point), keep=True)
        if points:
            return self.publish(dict(base, range=auswertung.number(echt.OHM[r['area']], 'Ω'), points=points), keep=True)
        with self.news:
            self.history.appendleft(dict(base, nr=self.number+1, time=time.strftime('%H:%M:%S')))
        self.publish()

    def head_name(self):
        head = self.extra.get('head')
        return None if head is None else HEADS[head]

    def set(self, part, area, point=None):
        extra = {}
        if self.state_measured() and part in ('', 'gemessen'):      # nur der Arbeitspunkt in einem gemessenen Feld
            if not self.state.get('field') or point is None or point[0] not in self.state['shown'] or not 0 <= point[1] <= quelle.DRIVE:
                raise ValueError('Arbeitspunkt')
            self.point = [point[0], float(point[1])]
            with self.news:
                self.state = dict(self.state, point=self.point)
            return self.publish()
        if part in TRANSISTORS:
            if point is not None:
                base, uce = point
                if base not in quelle.SHOWN or not 0 <= uce <= quelle.DRIVE:
                    raise ValueError('Arbeitspunkt')
                self.point = [base, float(uce)]
            points, name = [], TRANSISTORS[part][0]
            quelle.RANGES[area]
            field = quelle.transistor(part)
            extra = dict(field=field, shown=quelle.SHOWN, point=self.point, result=auswertung.three_pins(field))
        else:
            points, name = quelle.measure(part, area), quelle.PARTS[part][0]     # wirft KeyError bei unbekannten Namen
            extra = dict(result=auswertung.two_pins(points, getattr(quelle, 'FREQ', 100)))
        self.secret = None
        for gone in ('quiz', 'note', 'messung', 'gelesen'):     # eine neue Messung beendet das Raten
            self.extra.pop(gone, None)
        extra['result'] = schaltzeichen.give(extra['result'])
        self.publish(dict(part=part, name=name, range=area, points=points, **extra), keep=True)

    def state_measured(self):
        return getattr(self, 'state', {}).get('part') == 'gemessen'

    # ---- Vorschlag der KI, ausgelöst mit der Taste ----
    def press(self, part):
        """Taste gedrückt: Vorschlag ausführen. part liegt (simuliert) im Sockel"""
        wish = self.extra.get('wish')
        if not wish or self.platz:                   # am echten Gerät zählt nur die echte Taste
            raise ValueError('kein Vorschlag')
        if wish['tool'] == 'messen':
            self.extra.pop('wish')
            return self.set(part, wish['vorwiderstand'])
        kind = wish['typ']
        r = logik.check(kind, 'gut', next(p for p in logik.PLACES if logik.fits(kind, p)))
        self.extra.pop('wish')
        with self.news:
            self.history.appendleft(dict(nr=self.number+1, time=time.strftime('%H:%M:%S'), name=kind, simulated=True, result=dict(kind='logikchip', title=r['title'], fields=[[a, c] for a, _, c in r['rows']])))
        self.tell(note=f"{kind}: {r['title']}")

    # ---- Blackbox: Die Klasse sieht nur die Kurve und rät ----
    def ask_class(self, part):
        points = quelle.measure(part, '1k')
        self.secret, self.votes = part, {}
        self.extra = {**{k: v for k, v in self.extra.items() if k != 'note'}, 'quiz': dict(open=True, count=0, choices=CHOICES)}
        self.publish(dict(part='blackbox', name='Blackbox: Was ist das?', range='1k', points=points, result=None))

    def vote(self, who, choice):
        with self.news:
            if not self.extra.get('quiz', {}).get('open') or choice not in CHOICES or not (isinstance(who, str) and 8 <= len(who) <= 40) or who not in self.votes and len(self.votes) >= MOST:
                raise ValueError('nicht möglich')
            self.votes[who] = choice
        self.tell(quiz=dict(self.extra['quiz'], count=len(self.votes)))

    def solve(self):
        if self.secret is None:
            raise ValueError('kein Rätsel')
        part, points = self.secret, self.state['points']
        self.secret = None
        result, given = auswertung.two_pins(points, quelle.FREQ), list(self.votes.values())
        self.votes = {}
        self.extra['quiz'] = dict(open=False, count=len(given), choices=CHOICES, answer=result['kind'], tally={k: given.count(k) for k in CHOICES if k in given})
        self.publish(dict(part=part, name=quelle.PARTS[part][0], range='1k', points=points, result=result), keep=True)

    def after(self, number, patience=15):
        with self.news:
            self.news.wait_for(lambda: self.number != number, patience)
            return self.state


def own_address():
    """Adresse im WLAN; es wird dabei nichts gesendet"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('192.0.2.1', 9))
            return s.getsockname()[0]
        except OSError:
            return '127.0.0.1'


class Place:
    """Unter welcher Adresse Handys zusehen können. Das WLAN lässt sich in der Oberfläche ein- und ausschalten"""

    def __init__(self, port, always):
        self.port, self.always, self.second, self.lock = port, always, None, threading.Lock()
        self.address = f'http://{own_address() if always else "127.0.0.1"}:{port}/'

    def switch(self, on, handler):
        with self.lock:
            if self.always or on == bool(self.second):
                return
            if on:
                here = own_address()
                if here == '127.0.0.1':
                    raise OSError('kein Netz')
                self.second = ThreadingHTTPServer((here, self.port), handler)
                self.second.daemon_threads = True
                threading.Thread(target=self.second.serve_forever, daemon=True).start()
                self.address = f'http://{here}:{self.port}/'
            else:
                self.second.shutdown()
                self.second.server_close()
                self.second, self.address = None, f'http://127.0.0.1:{self.port}/'


def handler(live, place):
    access = live.access

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def teacher(self):                           # nur dieser Rechner, und nur über seine eigene Seite
            host = self.headers.get('Host', '').rsplit(':', 1)[0]
            origin = self.headers.get('Origin')
            return self.client_address[0] in LOCAL and host in ('localhost', '127.0.0.1') and origin in (None, 'http://'+self.headers.get('Host', ''))

        def may(self):                               # bedienen: dieser Rechner oder wer den Code vom Gerät hat
            return self.teacher() or access.allows(self.headers.get('X-Zugang', ''))

        def reply(self, body, kind='application/json', code=200):
            body = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header('Content-Type', kind+'; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in FILES:
                name, kind = FILES[self.path]
                return self.reply((HERE/name).read_bytes(), kind)
            if self.path.split('?')[0] == '/qr.svg':
                return self.reply(qr.svg(place.address), 'image/svg+xml')
            if self.path == '/info':
                return self.reply(json.dumps(dict(kennwerte=kennwerte.NAMES, geraet=live.platz and dict(nachbau=list(nachbau.PARTS) if live.platz.sample else None, hoch=sorted(geraet.HIGH), minus=sorted(geraet.MINUS)), teacher=self.may(), here=self.teacher(), address=place.address, wlan='immer' if place.always else 'an' if place.second else 'aus', parts={k: v[0] for k, v in [*quelle.PARTS.items(), *TRANSISTORS.items()]}, ranges=list(quelle.RANGES),
                                                  kinds=getattr(quelle, 'KIND', {}), more=bauteile.info(), groups=bauteile.GROUPS, cables={k: v[0] for k, v in usb.CABLES.items()}, supplies={k: v[0] for k, v in usb.SUPPLIES.items()},
                                                  chips={k: f'{k}, {len(g)} × {r}' for k, (r, g, _) in logik.TYPES.items()}, samples=logik.SAMPLES,
                                                  places={k: [p for p in logik.PLACES if logik.fits(k, p)] for k in logik.TYPES},
                                                  heads=kopf.HEADS, all_heads=HEADS, modules=module.INFO, surfaces=licht.SURFACES, tries=licht.TRIES, spread={k: v[0] for k, v in muster.SPREAD.items()}, selftests=selbsttest.SAMPLES, choices=CHOICES, legs={k: [v, beine.ORDERS[k]] for k, v in beine.KINDS.items()}, pictures=kopf.SAMPLES,
                                                  mcp={k: v[0] for k, v in ki.TOOLS.items()}, mcp_planned=ki.PLANNED)))
            parts = [unquote(p) for p in self.path.split('/')[1:]]
            tool = TOOLS.get(parts[0])
            if tool and not self.may():              # am echten Gerät schaltet das etwas ein
                return self.reply('{}', code=403)
            if tool:
                try:
                    if parts[0] == 'kopf' and len(parts) == 3 and parts[1].isdigit() and int(parts[1]) in kopf.HEADS and parts[2] in kopf.SAMPLES:
                        live.mounted = int(parts[1]), parts[2]      # das liegt jetzt (simuliert) unter der Kamera
                    r = tool(*parts[1:])
                    return self.reply(json.dumps(schaltzeichen.give(r) if 'title' in r else r))
                except (KeyError, TypeError, ValueError):
                    return self.reply('{}', code=404)
            if self.path == '/geraet' and live.platz and self.may():      # Display, Licht und Taste, wie sie gerade am Gerät sind
                return self.reply(json.dumps(live.platz.view))
            if self.path == '/mcp':                  # hier kommt nichts von selbst, nur Antworten auf POST
                return self.reply('{}', code=405)
            if self.path == '/livebild' and self.may():
                return self.reply(kopf.png(kopf.picture(*live.mounted, seed=random.random()), *kopf.SIZE), 'image/png')
            if parts[0] == 'echtbild' and len(parts) == 4 and self.may() and live.platz:
                try:
                    mask, white = int(parts[2]), int(parts[3])
                    if not (0 <= mask < 4096 and 0 <= white < 256):
                        raise ValueError
                    image = live.platz.photo(parts[1] == 'gross', mask, white)
                    return self.reply(image, 'image/png' if image[:4] == b'\x89PNG' else 'image/jpeg')
                except echt.Trouble as e:
                    return self.reply(json.dumps(dict(fehler=str(e))), code=409)
                except ValueError:
                    return self.reply('{}', code=404)
            if self.path == '/live':
                return self.stream()
            self.reply('{}', code=404)

        def stream(self):
            with live.news:
                full = live.viewers >= MOST
                live.viewers += not full
            if full:
                return self.reply('{"error": "zu viele Zuschauer"}', code=503)
            try:
                self.connection.settimeout(20)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                seen = 0
                while True:
                    state = live.after(seen)
                    self.wfile.write((': da\n\n' if state['nr'] == seen else f'data: {json.dumps(state)}\n\n').encode())
                    self.wfile.flush()
                    seen = state['nr']
            except OSError:                          # Handy ist weg
                pass
            finally:
                with live.news:
                    live.viewers -= 1

        def do_POST(self):
            most = 20000 if self.path == '/mcp' else 500
            try:
                self.connection.settimeout(5)
                body = self.rfile.read(max(0, min(int(self.headers.get('Content-Length', 0)), most)))
            except (ValueError, OSError):
                body = b''
            if self.path == '/mcp' and self.teacher():
                try:
                    back = ki.answer(json.loads(body), live)
                except ValueError:
                    return self.reply('{"jsonrpc": "2.0", "id": null, "error": {"code": -32700, "message": "kein JSON"}}', code=400)
                return self.reply(json.dumps(back)) if back else self.reply('', code=202)
            if self.path == '/code' and self.teacher():
                if body == b'zu':
                    access.close()
                    return self.reply('{}')
                code = access.new_code()
                return self.reply(json.dumps(dict(code=code, seconds=zugang.VALID, svg=qr.svg(f'{place.address}#/code/{code}'))))
            if self.path == '/anmelden' and self.headers.get('Origin') in (None, 'http://'+self.headers.get('Host', '')):
                token = access.enter(body.decode('utf-8', 'replace'))
                return self.reply(json.dumps(dict(token=token))) if token else self.reply('{}', code=403)
            if self.path == '/vote' and self.headers.get('Origin') in (None, 'http://'+self.headers.get('Host', '')):
                try:
                    wish = json.loads(body)
                    live.vote(wish['id'], wish['choice'])
                    return self.reply('{"ok": true}')
                except (ValueError, KeyError, TypeError):
                    return self.reply('{}', code=400)
            jobs = {'/quiz': lambda w: live.solve() if w.get('solve') else live.ask_class(w['part']), '/head': lambda w: HEADS[w['head']] and live.tell(head=w['head']) if w['head'] is not None else live.tell(head=None),
                    '/wunsch': lambda w: live.tell(wish=None, note=None), '/gelesen': lambda w: live.read(w['text'])}
            if self.path == '/messen' and self.may() and live.platz:
                try:
                    r = live.platz.run(json.loads(body))
                    return self.reply(json.dumps(dict(title=r['title'])))
                except echt.Trouble as e:
                    return self.reply(json.dumps(dict(fehler=str(e))), code=409)
                except (ValueError, KeyError, TypeError, AttributeError):
                    return self.reply('{"fehler": "Diese Angaben passen nicht zusammen"}', code=400)
            if live.platz:                           # das Display spricht die Sprache der Oberfläche
                jobs['/sprache'] = lambda w: live.platz.speak(w['englisch'] is True)
            if live.platz and live.platz.sample:     # Nachbau: Bauteil einlegen und Taste drücken
                jobs.update({'/einlegen': lambda w: setattr(live.platz.sample, 'part', nachbau.PARTS[w['teil']]()), '/nachbautaste': lambda w: live.platz.sample.press('lang' if w.get('lang') else 'kurz')})
            if self.teacher():                       # Taste und WLAN gibt es nur am Gerät selbst
                jobs.update({'/taste': lambda w: live.press(w['part']), '/wlan': lambda w: place.switch(w['on'] is True, type(self))})
            if self.path in jobs and self.may():
                try:
                    jobs[self.path](json.loads(body))
                    return self.reply('{"ok": true}')
                except OSError:
                    return self.reply('{"error": "kein Netz"}', code=503)
                except (ValueError, KeyError, TypeError, AttributeError):
                    return self.reply('{"error": "unbekannt"}', code=400)
            if self.path != '/set' or not self.may():
                return self.reply('{"error": "darf nicht bedienen"}', code=403)
            try:
                wish = json.loads(body)
                live.set(wish['part'], wish['range'], wish.get('point'))
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.reply('{"error": "unbekannt"}', code=400)
            self.reply('{"ok": true}')
    return Handler


def serve(wlan=False, port=8088, device=None):
    """device: None = nur Simulation, 'nachbau', 'usb' oder der Name eines Anschlusses"""
    server = ThreadingHTTPServer(('0.0.0.0' if wlan else '127.0.0.1', port), BaseHTTPRequestHandler)
    place = Place(server.server_address[1], wlan)
    live = Live()
    if device:
        def code():
            number = live.access.new_code()
            return f'{place.address}#/code/{number}', number
        live.platz = messplatz.connect(live, None if device in ('usb', 'nachbau') else device, code, device == 'nachbau')
        live.platz.start()
    server.RequestHandlerClass = handler(live, place)
    server.daemon_threads = True
    return server, place.address


if __name__ == '__main__':
    ask = argparse.ArgumentParser(description='PART_SPY live')
    ask.add_argument('--wlan', action='store_true', help='Handys im selben WLAN dürfen zusehen')
    ask.add_argument('--port', type=int, default=8088)
    ask.add_argument('--geraet', nargs='?', const='usb', metavar='ANSCHLUSS', help='mit der echten Platine am USB messen')
    ask.add_argument('--nachbau', action='store_true', help='mit einer nachgerechneten Platine, das ist ohne --geraet immer so')
    ask.add_argument('--englisch', action='store_true', help='Display am Gerät auf Englisch, bis man in der Oberfläche umschaltet')
    ask.add_argument('--still', action='store_true', help='keinen Browser öffnen')
    wish = ask.parse_args()
    if wish.englisch:
        messplatz.englisch.an = True
    server, address = serve(wish.wlan, wish.port, wish.geraet or 'nachbau')
    print(f'PART_SPY läuft. Bedienen: http://localhost:{wish.port}/   Zusehen: {address}\nBeenden mit Strg+C')
    if not wish.still:
        webbrowser.open(f'http://localhost:{wish.port}/')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
