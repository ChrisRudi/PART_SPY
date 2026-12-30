"""Läuft im Browser (Pyodide): beantwortet die Anfragen der Oberfläche mit dem Programm aus start.py, ohne Netz und ohne Threads"""
import io
import json
import types

import messplatz
import start

ADDRESS = 'https://chrisrudi.github.io/PART_SPY/demo/'


class Place:
    port, always, second, address = 443, False, None, ADDRESS

    def switch(self, on, handler):
        raise OSError('In der Demo gibt es kein WLAN')


def code():
    number = live.access.new_code()
    return f'{ADDRESS}#/code/{number}', number


live, sent = start.Live(), 0
live.platz = messplatz.connect(live, None, code, True)
live.platz.forget = lambda: None                      # die Taste kommt hier immer vor der Messung, siehe arbeiter.js
Handler = start.handler(live, Place())


def answer(method, path, body=''):
    """(Status, Art, Inhalt), wie sie der echte Server schickt"""
    body = body.encode()
    h = Handler.__new__(Handler)
    h.client_address, h.server, h.connection = ('127.0.0.1', 0), None, types.SimpleNamespace(settimeout=lambda _: None)
    h.rfile = io.BytesIO(f'{method} {path} HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(body)}\r\n\r\n'.encode('latin-1')+body)
    h.wfile = io.BytesIO()
    h.handle_one_request()
    head, _, content = h.wfile.getvalue().partition(b'\r\n\r\n')
    lines = head.decode('latin-1').split('\r\n')
    kind = next((x.split(': ', 1)[1] for x in lines[1:] if x.lower().startswith('content-type:')), '')
    return int(lines[0].split()[1]), kind, content


def needs_button(body):
    """Hohe Spannung: Der echte Server wartet auf die Taste. Hier wartet arbeiter.js, sonst käme der Tastendruck nie an"""
    try:
        return live.platz.job(json.loads(body))[2]
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def announce(body):
    """Das Display sagt, dass es auf die Taste wartet"""
    live.platz.announce(json.loads(body), True)
    live.platz.look(dict(live.platz.view, wartet=True))


def waited():
    live.platz.look(dict(live.platz.view, wartet=False))
    if live.platz.kind == 'warten':
        live.platz.show_ready()


def watch(tell):
    """Jede Änderung am Display sofort an die Seite, auch mitten in einer Messung"""
    live.platz.tell_view = lambda view: tell(json.dumps(view))
    live.platz.show_ready()


def tick():
    """Ein Durchgang der Schleife, die sonst im Hintergrund läuft"""
    live.platz.once()


def news():
    """Neuer Stand für die Seite, oder nichts"""
    global sent
    if live.number == sent:
        return ''
    sent = live.number
    return json.dumps(live.state)


BUSY = json.dumps(dict(fehler='Das Gerät ist gerade beschäftigt'))
LATE = json.dumps(dict(fehler='Die Taste am Gerät wurde nicht gedrückt'))
WAIT = messplatz.WAIT
