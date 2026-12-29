"""Vorversuch mit dem Kameraboard: python start.py   (ohne Hardware: python start.py --probe)"""
import argparse
import json
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent/'live'
sys.path.insert(0, str(LIVE))

import board
import ergebnis
import kontakt
import kopf
import licht

FILES = {'/': (HERE/'seite.html', 'text/html'), '/versuch.js': (HERE/'versuch.js', 'text/javascript'), '/stil.css': (LIVE/'stil.css', 'text/css')}


def handler(cam, results, test, trial=False):
    turn = threading.Lock()

    def everything():
        rows = test.verdict()
        return results.verdict()+([dict(title='Kontakt der Deckel', rows=rows)] if rows else [])

    def contact(q):
        """Ein Schritt im Kontakttest"""
        with turn:
            if q['do'] == 'streichen':
                return dict(test.undo(q['place']), results=everything())
            now = kontakt.links(cam.do('kontakt')[0]['zeilen'])
            if q['do'] == 'stand':
                return test.look(now)
            step = dict(leer=lambda: test.empty(now), lernen=lambda: test.learn(q['place'], q['legs'], now), pruefen=lambda: test.check(q['place'], now))[q['do']]
            return dict(step(), results=everything())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, body, kind='application/json', code=200):
            body = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
            self.send_response(code)
            for k, v in (('Content-Type', kind+('' if kind.startswith('image') else '; charset=utf-8')), ('Content-Length', len(body)), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff')):
                self.send_header(k, str(v))
            self.end_headers()
            self.wfile.write(body)

        def mine(self):
            """Nur die eigene Seite darf die Kamera bedienen, keine fremde im selben Browser"""
            host = self.headers.get('Host', '')
            return host.rsplit(':', 1)[0] in ('localhost', '127.0.0.1') and self.headers.get('Origin') in (None, 'http://'+host)

        def camera(self):
            cam.do('info')
            return cam.info['kamera'] or 'unbekannt'

        def do_GET(self):
            if not self.mine():
                return self.reply(dict(error='nur von diesem Rechner'), code=403)
            if self.path in FILES:
                path, kind = FILES[self.path]
                return self.reply(path.read_bytes(), kind)
            if self.path == '/info':
                try:
                    name, problem = self.camera(), cam.info['problem']
                except board.Trouble as e:
                    name, problem = None, str(e)
                return self.reply(dict(camera=name, problem=problem, trial=trial, tries=licht.TRIES, heads={n: kopf.HEADS[n] for n in ergebnis.HEADS}, size=kopf.SIZE, scale=kopf.SCALE, places={n: kontakt.LEGS.get(n, len(p)) for n, p in kontakt.PLACES.items()}, width=kopf.SIZE[0]/kopf.SCALE if trial else 95))
            if self.path == '/ergebnis':
                return self.reply(everything())
            self.reply(dict(error='gibt es nicht'), code=404)

        def do_POST(self):
            try:
                size = int(self.headers.get('Content-Length', 0))
                if not 0 < size <= 200_000:
                    raise ValueError
                body = self.rfile.read(size)             # auch vor einer Absage lesen, sonst bricht Windows die Verbindung ab
                if not self.mine():
                    return self.reply(dict(error='nur von diesem Rechner'), code=403)
                if self.path == '/kopf':
                    if size != kopf.SIZE[0]*kopf.SIZE[1]:
                        raise ValueError
                    return self.reply(kopf.read(body, *kopf.SIZE))
                q = json.loads(body)
                if self.path == '/foto':
                    light, white, name = q['light'], q['white'], q.get('name')
                    mask = licht.TRIES[light] if light else 0
                    if type(white) is not int or not 0 <= white < 256 or q['size'] not in ('klein', 'gross') or name is not None and not isinstance(name, str):
                        raise ValueError
                    image = cam.do(f'licht {mask} {white}', f"foto {q['size']}")[1]
                    if name:
                        results.save(self.camera(), name, light or 'ohne Licht', image)
                    return self.reply(image, 'image/jpeg' if image[:2] == b'\xff\xd8' else 'image/png')
                if self.path == '/fokus':
                    return self.reply(cam.do('fokus', wait=20)[0])
                if self.path == '/aufdruck':
                    results.print_(self.camera(), q['name'], q['top'], q['side'])
                    return self.reply(everything())
                if self.path == '/deckel':
                    results.head(self.camera(), q['number'], q['seen'])
                    return self.reply(everything())
                if self.path == '/kontakt':
                    return self.reply(contact(q))
                if self.path == '/nachbau' and trial:
                    if q['place'] is not None and q['place'] not in kontakt.PLACES:
                        raise ValueError
                    cam.do('info')
                    cam.port.insert(q['place'])
                    return self.reply({})
            except (board.Trouble, kontakt.Wrong) as e:
                return self.reply(dict(error=str(e)), code=503 if isinstance(e, board.Trouble) else 409)
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.reply(dict(error='Eingabe passt nicht'), code=400)
            self.reply(dict(error='gibt es nicht'), code=404)
    return Handler


def main():
    p = argparse.ArgumentParser(description='Vorversuch mit dem Kameraboard')
    p.add_argument('--probe', action='store_true', help='ohne Hardware, mit gezeichneten Bildern; Ergebnisse werden nicht behalten')
    p.add_argument('--anschluss', help='zum Beispiel COM5, wenn das Board nicht von selbst gefunden wird')
    p.add_argument('--port', type=int, default=8089)
    p.add_argument('--still', action='store_true', help='Browser nicht öffnen')
    a = p.parse_args()
    cam = board.Board(board.Nachbau if a.probe else lambda: board.usb(a.anschluss))
    with tempfile.TemporaryDirectory() as spare:
        folder = spare if a.probe else HERE/'ergebnisse'
        server = ThreadingHTTPServer(('127.0.0.1', a.port), handler(cam, ergebnis.Results(folder), kontakt.Test(folder), a.probe))
        server.daemon_threads = True
        print(f'Vorversuch: http://localhost:{a.port}/   Beenden mit Strg+C')
        if not a.still:
            webbrowser.open(f'http://localhost:{a.port}/')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            cam.close()


if __name__ == '__main__':
    main()
