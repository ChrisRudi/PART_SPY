"""MCP: Ein KI-Assistent auf diesem Rechner darf Messungen lesen. Auslösen kann er nichts, das macht nur die Taste.

Protokoll: JSON-RPC über HTTP (MCP „Streamable HTTP“, ohne Sitzung). Einbinden: siehe Oberfläche, Gerät → KI (MCP).
"""
import json

VERSIONS = ('2025-11-25', '2025-06-18', '2025-03-26')
NONE = {'type': 'object', 'properties': {}, 'additionalProperties': False}
TOOLS = {   # Name: (Beschreibung, Eingaben)
    'status': ('Was zuletzt gemessen wurde: Name, erkannte Art, Kennwerte. Ohne Messpunkte.', NONE),
    'kennlinie': ('Messpunkte der letzten Messung als Liste [Spannung in V, Strom in mA], beim Transistor das Kennlinienfeld.', NONE),
    'verlauf': ('Die letzten Messungen seit dem Start, neueste zuerst.', {'type': 'object', 'properties': {'anzahl': {'type': 'integer', 'minimum': 1, 'maximum': 50, 'default': 10}}, 'additionalProperties': False}),
}
PLANNED = {'messen': 'Messung vorschlagen, gestartet wird sie mit der Taste', 'chip_pruefen': 'Logikchip prüfen, ebenso mit der Taste', 'foto': 'Bild des Sockels', 'erkennen': 'Kopf und Aufdruck lesen',
           'vergleichen': 'zwei Messungen vergleichen', 'anzeigen': 'Text oder Belegung am Display zeigen'}
HINT = 'PART_SPY ist ein Bauteiltester. Alle Werte sind derzeit simuliert (simulated: true), sage das dazu. Du kannst nur lesen; gemessen wird mit der Taste am Gerät.'


def short(state):
    return {k: state[k] for k in ('nr', 'time', 'name', 'range', 'simulated', 'result') if k in state}


def call(name, given, live):
    if name not in TOOLS:
        raise KeyError(name)
    if set(given) - set(TOOLS[name][1]['properties']):
        raise ValueError('Unbekannte Eingabe')
    if name == 'status':
        return short(live.state)
    if name == 'kennlinie':
        return {**short(live.state), **{k: live.state[k] for k in ('points', 'field', 'point') if k in live.state}}
    count = given.get('anzahl', 10)
    if type(count) is not int or not 1 <= count <= 50:
        raise ValueError('anzahl muss zwischen 1 und 50 liegen')
    return {'messungen': [short(s) for s in list(live.history)[:count]]}


def answer(message, live):
    """Antwort auf eine Nachricht; None, wenn keine erwartet wird"""
    if not isinstance(message, dict) or message.get('jsonrpc') != '2.0':
        return dict(jsonrpc='2.0', id=None, error=dict(code=-32600, message='Ungültige Anfrage'))
    if 'id' not in message or 'method' not in message:
        return None
    method, given = message['method'], message.get('params') or {}
    good = lambda result: dict(jsonrpc='2.0', id=message['id'], result=result)
    bad = lambda code, text: dict(jsonrpc='2.0', id=message['id'], error=dict(code=code, message=text))
    if not isinstance(given, dict):
        return bad(-32602, 'params muss ein Objekt sein')
    if method == 'initialize':
        wish = given.get('protocolVersion')
        return good(dict(protocolVersion=wish if wish in VERSIONS else VERSIONS[0], capabilities={'tools': {}}, serverInfo=dict(name='part-spy', version='0.1'), instructions=HINT))
    if method == 'ping':
        return good({})
    if method == 'tools/list':
        return good(dict(tools=[dict(name=n, description=d, inputSchema=s, annotations=dict(readOnlyHint=True, openWorldHint=False)) for n, (d, s) in TOOLS.items()]))
    if method == 'tools/call':
        args = given.get('arguments') or {}
        try:
            if not isinstance(args, dict):
                raise ValueError('arguments muss ein Objekt sein')
            return good(dict(content=[dict(type='text', text=json.dumps(call(given.get('name'), args, live), ensure_ascii=False))], isError=False))
        except (KeyError, TypeError):
            return bad(-32602, 'Dieses Werkzeug gibt es nicht')
        except ValueError as e:
            return good(dict(content=[dict(type='text', text=str(e))], isError=True))
    return bad(-32601, 'Unbekannte Methode')
