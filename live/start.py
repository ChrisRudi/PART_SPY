"""PART_SPY live: die Oberfläche am Lehrerrechner, Kennlinien am Beamer und auf allen Handys im selben WLAN.

    python start.py          nur dieser Rechner, zum Ausprobieren
    python start.py --wlan   Handys dürfen zusehen (QR-Code auf der Seite)

Braucht nur Python ab 3.9. Zuschauer können nichts verstellen. Bedient wird am Rechner, auf dem das Programm läuft,
oder an einem Handy oder PC mit dem Code vom Gerät (siehe zugang.py).
"""
import argparse
import json
import socket
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import auswertung
import beine
import ki
import kopf
import logik
import qr
import quelle
import usb
import zugang

HERE = Path(__file__).resolve().parent
LOCAL = {'127.0.0.1', '::1'}
TRANSISTORS = getattr(quelle, 'TRANSISTORS', {})      # eine eigene Messquelle darf ohne auskommen
FILES = {'/': ('seite.html', 'text/html'), '/stil.css': ('stil.css', 'text/css'), '/kennlinie.js': ('kennlinie.js', 'text/javascript'),
         '/decoder.js': ('decoder.js', 'text/javascript'), '/oberflaeche.js': ('oberflaeche.js', 'text/javascript'), '/belegung.json': ('../koepfe/smd/belegung.json', 'application/json')}
MOST = 80                                            # gleichzeitige Zuschauer


class Live:
    """Aktuelle Kurve; wartende Zuschauer werden nur bei einer Änderung geweckt"""

    def __init__(self):
        self.news, self.number, self.viewers = threading.Condition(), 0, 0
        self.history = deque(maxlen=50)              # neueste zuerst, für die KI
        self.point = [15, 2.]                        # Arbeitspunkt: Basisstrom in µA, UCE in V
        self.set('diode', '1k')

    def set(self, part, area, point=None):
        extra = {}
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
        with self.news:
            self.number += 1
            self.state = dict(nr=self.number, time=time.strftime('%H:%M:%S'), part=part, name=name, range=area, simulated=True, points=points, **extra)
            self.history.appendleft(self.state)
            self.news.notify_all()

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


def handler(live, address):
    access = zugang.Access()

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
            if self.path == '/qr.svg':
                return self.reply(qr.svg(address), 'image/svg+xml')
            if self.path == '/info':
                return self.reply(json.dumps(dict(teacher=self.may(), here=self.teacher(), address=address, parts={k: v[0] for k, v in [*quelle.PARTS.items(), *TRANSISTORS.items()]}, ranges=list(quelle.RANGES),
                                                  kinds=getattr(quelle, 'KIND', {}), cables={k: v[0] for k, v in usb.CABLES.items()}, supplies={k: v[0] for k, v in usb.SUPPLIES.items()},
                                                  chips={k: f'{k}, {len(g)} × {r}' for k, (r, g, _) in logik.TYPES.items()}, samples=logik.SAMPLES,
                                                  places={k: [p for p in logik.PLACES if logik.fits(k, p)] for k in logik.TYPES},
                                                  heads=kopf.HEADS, legs={k: [v, beine.ORDERS[k]] for k, v in beine.KINDS.items()}, pictures=kopf.SAMPLES,
                                                  mcp={k: v[0] for k, v in ki.TOOLS.items()}, mcp_planned=ki.PLANNED)))
            tool = {'usb': usb.check, 'logik': logik.check, 'kopf': kopf.check, 'beine': beine.check}.get(self.path.split('/')[1])
            if tool and not self.may():              # am echten Gerät schaltet das etwas ein
                return self.reply('{}', code=403)
            if tool:
                try:
                    return self.reply(json.dumps(tool(*self.path.split('/')[2:])))
                except (KeyError, TypeError, ValueError):
                    return self.reply('{}', code=404)
            if self.path == '/mcp':                  # hier kommt nichts von selbst, nur Antworten auf POST
                return self.reply('{}', code=405)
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
                return self.reply(json.dumps(dict(code=code, seconds=zugang.VALID, svg=qr.svg(f'{address}#/code/{code}'))))
            if self.path == '/anmelden' and self.headers.get('Origin') in (None, 'http://'+self.headers.get('Host', '')):
                token = access.enter(body.decode('utf-8', 'replace'))
                return self.reply(json.dumps(dict(token=token))) if token else self.reply('{}', code=403)
            if self.path != '/set' or not self.may():
                return self.reply('{"error": "darf nicht bedienen"}', code=403)
            try:
                wish = json.loads(body)
                live.set(wish['part'], wish['range'], wish.get('point'))
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.reply('{"error": "unbekannt"}', code=400)
            self.reply('{"ok": true}')
    return Handler


def serve(wlan=False, port=8088):
    address = f'http://{own_address() if wlan else "127.0.0.1"}:{port}/'
    server = ThreadingHTTPServer(('0.0.0.0' if wlan else '127.0.0.1', port), handler(Live(), address))
    server.daemon_threads = True
    return server, address


if __name__ == '__main__':
    ask = argparse.ArgumentParser(description='PART_SPY live')
    ask.add_argument('--wlan', action='store_true', help='Handys im selben WLAN dürfen zusehen')
    ask.add_argument('--port', type=int, default=8088)
    ask.add_argument('--still', action='store_true', help='keinen Browser öffnen')
    wish = ask.parse_args()
    server, address = serve(wish.wlan, wish.port)
    print(f'PART_SPY läuft. Bedienen: http://localhost:{wish.port}/   Zusehen: {address}\nBeenden mit Strg+C')
    if not wish.still:
        webbrowser.open(f'http://localhost:{wish.port}/')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
