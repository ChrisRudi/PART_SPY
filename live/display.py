"""Was am Display des Geräts steht: 320 × 240 Punkte, Balken mit Titel, darunter Text, Sockelbild oder Diagramm.

Passt nicht alles auf eine Seite, werden es mehrere. Eine Seite ist eine Liste von Befehlen für das Board, siehe firmware/partspy/anzeige.h.
Die Geräteansicht der Oberfläche (geraeteansicht.js) zeichnet dieselben Befehle.
"""
import re
import textwrap

import englisch

WIDE, HIGH, ROWS, COLUMNS, CHAR, LINE, TOP = 320, 240, 8, 26, 12, 24, 42
GROUND, WHITE, GREEN, YELLOW, RED, BLUE, GREY, DARK, ORANGE, CYAN = range(10)
CURVES = CYAN, YELLOW, ORANGE, GREEN, WHITE
SHORT = {'Basis': 'B', 'Kollektor': 'C', 'Emitter': 'E', 'Gate': 'G', 'Drain': 'D', 'Source': 'S', 'Anode': 'A', 'Kathode': 'K', 'Bein 1': '1', 'Bein 2': '2', 'Schleifer': 'S', '+': '+', '−': '−', '~': '~'}
LONGEST = 850                                        # so viele Bytes nimmt das Board je Zeile, mit etwas Luft
SECONDS = 5                                          # so lange steht eine Seite


def clean(text):
    return ' '.join(str(text).replace('|', '/').replace('\xad', '').split())


def title(text):
    text = englisch.t(clean(text))
    return text if len(text) <= 24 else text[:23]+'…'


def wrap(text):
    held = re.sub(r'(?<=\d) (?=[^\W\d]{1,9}\b)', '\xa0', clean(text))      # „15 mA“ und „6 Basis“ nicht trennen
    return [x.replace('\xa0', ' ') for x in textwrap.wrap(held, COLUMNS)]


def header(signal, name, lines=()):
    return '|'.join([f'anzeige {signal}', title(name), *lines])


def bild(parts):
    """Zeichenbefehle auf möglichst wenige Zeilen verteilen"""
    out = []
    for part in parts:
        if out and len(out[-1].encode())+len(part.encode())+1 <= LONGEST:
            out[-1] += '|'+part
        else:
            out.append('bild '+part)
    return out


def dots(page, pages):
    """Unter dem Balken: welche Seite von wie vielen"""
    wide = WIDE//pages
    return [f'F {WHITE if i == page else DARK} {i*wide+2} 38 {wide-4} 2' for i in range(pages)] if pages > 1 else []


def socket(pins, bad=()):
    """32-poliger Sockel von oben wie in der Oberfläche: Kontakt 1 links unten, 32 links oben"""
    parts = []
    for k in range(1, 33):
        x, y = 8+19*(k-1 if k <= 16 else 32-k), 214 if k <= 16 else 189
        colour = RED if k in bad else BLUE if k in pins else DARK
        parts.append(f'F {colour} {x} {y} 18 24')
        name = pins.get(k, '')
        sign = '1' if name == 1 else SHORT.get(name) or (name[7:] if str(name).startswith('Gruppe ') and len(name) == 8 else '')
        if k in pins and sign:
            parts.append(f'T {WHITE} {colour} {x+3} {y} {sign}')
    return parts


def legs(pins):
    """„5 Kollektor, 6 Basis, 7 Emitter“, nur wenn die Beine richtige Namen haben"""
    named = {k: n for k, n in pins.items() if SHORT.get(n, '1') not in '12+−~'}
    return wrap(englisch.t('Kontakt')+' '+', '.join(f'{k} {englisch.t(n)}' for k, n in sorted(named.items()))) if named else []


def number(v):
    text = f'{v:.3g}' if abs(v) < 1000 else f'{v:.0f}'
    return text.replace('-', '−') if englisch.an else text.replace('.', ',').replace('-', '−')


def chart(c):
    """Diagramm unter dem Balken. Links oben der größte Wert, unten der Bereich nach rechts"""
    points = [p for line in c['lines'] for p in line['points']]
    if len(points) < 2:
        return None
    lo_x, hi_x = min(0, *(p[0] for p in points)), max(0, *(p[0] for p in points))
    lo_y, hi_y = min(0, *(p[1] for p in points)), max(0, *(p[1] for p in points))
    if hi_x == lo_x or hi_y == lo_y:
        return None
    names = [englisch.t(clean(line['name']))[:6] for line in c['lines']]
    left, right, top, bottom = 4, WIDE-6-(CHAR*max(map(len, names))+4 if any(names) else 0), 70, 210
    X = lambda v: round(left+(v-lo_x)/(hi_x-lo_x)*(right-left))
    Y = lambda v: round(bottom-(v-lo_y)/(hi_y-lo_y)*(bottom-top))
    parts = [f'L {DARK} {left+(right-left)*i//4} {top} {left+(right-left)*i//4} {bottom}' for i in range(5)]
    parts += [f'L {DARK} {left} {top+(bottom-top)*i//4} {right} {top+(bottom-top)*i//4}' for i in range(5)]
    parts += [f'L {GREY} {X(0)} {top} {X(0)} {bottom}', f'L {GREY} {left} {Y(0)} {right} {Y(0)}']
    ends = []
    for i, line in enumerate(c['lines']):
        p = line['points']
        some = p if len(p) <= 60 else [p[j*(len(p)-1)//59] for j in range(60)]
        way = [(X(a), Y(b)) for a, b in some]
        way = [q for j, q in enumerate(way) if not j or q != way[j-1]]
        if len(way) > 1:
            parts.append(f"L {CURVES[i % len(CURVES)]} {' '.join(f'{a} {b}' for a, b in way)}")
        if names[i]:
            ends.append((way[-1][1], names[i], CURVES[i % len(CURVES)]))
    y = bottom+LINE//2
    for at, name, colour in sorted(ends, reverse=True):      # Namen am Ende der Kurven, von unten nach oben, ohne sich zu überdecken
        y = min(at-LINE//2, y-LINE)
        if y >= TOP:
            parts.append(f'T {colour} {GROUND} {right+4} {y} {name}')
    (name_x, unit_x), (name_y, unit_y) = c['x'], c['y']
    span = lambda name, lo, hi, unit: clean(f"{englisch.t(name)} {number(lo)} {englisch.t('bis')} {number(hi)} {unit}")[:COLUMNS]
    parts += [f'T {GREY} {GROUND} 4 44 {span(name_y, lo_y, hi_y, unit_y)}', f'T {GREY} {GROUND} 4 215 {span(name_x, lo_x, hi_x, unit_x)}']
    return parts


def text_page(signal, name, text, pins=None, bad=()):
    """Eine Seite mit Text, wahlweise mit Sockelbild"""
    lines = [x for t in ([text] if isinstance(text, str) else text) for x in (wrap(englisch.t(clean(t))) or [''])]
    return [header(signal, name, lines[:6 if pins else ROWS]), *(bild(socket(pins, bad)) if pins else [])]


def pages(r):
    """Alle Seiten zu einem Ergebnis: zuerst Beine und Werte, dann je Diagramm eine"""
    pins, bad = r.get('pins') or {}, r.get('bad') or ()
    named = {n for n in pins.values() if isinstance(n, str)}
    room, sheets = 6 if pins else ROWS, [[]]
    for lines in [legs(pins), *(wrap(englisch.t(clean(f'{a}: {b}'))) for a, _, b in r['rows'] if a not in named)]:
        if sheets[-1] and len(sheets[-1])+len(lines) > room:      # eine Angabe möglichst nicht auf zwei Seiten verteilen
            sheets.append([])
        while len(lines) > room:
            sheets[-1], lines = lines[:room], lines[room:]
            sheets.append([])
        sheets[-1] += lines
    done = [([header(r['signal'], r['title'], lines)], socket(pins, bad) if pins else []) for lines in sheets]
    done += [([header(r['signal'], r['title'])], parts) for parts in map(chart, r.get('charts') or ()) if parts]
    return [head+bild(parts+dots(i, len(done))) if parts or len(done) > 1 else head for i, (head, parts) in enumerate(done)]
