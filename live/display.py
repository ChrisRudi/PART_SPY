"""Was am Display des Geräts steht: 320 × 240 Punkte, Balken mit Titel, darunter Schaltzeichen, Tabelle und Sockel oder ein Diagramm.

Passt nicht alles auf eine Seite, werden es mehrere. Eine Seite ist eine Liste von Befehlen für das Board, siehe firmware/partspy/anzeige.h.
Die Geräteansicht der Oberfläche (geraeteansicht.js) zeichnet dieselben Befehle.
"""
import re
import textwrap

import englisch
import kennwerte
import schaltzeichen

WIDE, HIGH, ROWS, COLUMNS, CHAR, LINE, TOP = 320, 240, 8, 26, 12, 24, 42
GROUND, WHITE, GREEN, YELLOW, RED, BLUE, GREY, DARK, ORANGE, CYAN = range(10)
CURVES = CYAN, YELLOW, ORANGE, GREEN, WHITE
SHORT = {'Basis': 'B', 'Kollektor': 'C', 'Emitter': 'E', 'Gate': 'G', 'Drain': 'D', 'Source': 'S', 'Anode': 'A', 'Kathode': 'K', 'Bein 1': '1', 'Bein 2': '2', 'Schleifer': 'S', 'MT1': '1', 'MT2': '2', 'Eingang': 'I', 'Masse': '−', 'Ausgang': 'O', '+': '+', '−': '−', '~': '~'}
LONGEST = 850                                        # so viele Bytes nimmt das Board je Zeile, mit etwas Luft
SECONDS = 5                                          # so lange steht eine Seite


def clean(text):
    return ' '.join(str(text).replace('|', '/').replace('\xad', '').split())


def title(text):
    text = englisch.t(clean(text))
    return text if len(text) <= 24 else text[:23]+'…'


def wrap(text, columns=COLUMNS):
    held = re.sub(r'(?<=\d) (?=[^\W\d]{1,9}\b)', '\xa0', clean(text))      # „15 mA“ und „6 Basis“ nicht trennen
    return [x.replace('\xa0', ' ') for x in textwrap.wrap(held, columns)]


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
    if c.get('signale'):
        return parts+[f"T {GREY} {GROUND} 4 215 {clean(f'{englisch.t(name_x)} {number(lo_x)} '+englisch.t('bis')+f' {number(hi_x)} {unit_x}')[:COLUMNS]}"]
    span = lambda name, lo, hi, unit: clean(f"{englisch.t(name)} {number(lo)} {englisch.t('bis')} {number(hi)} {unit}")[:COLUMNS]
    parts += [f'T {GREY} {GROUND} 4 44 {span(name_y, lo_y, hi_y, unit_y)}', f'T {GREY} {GROUND} 4 215 {span(name_x, lo_x, hi_x, unit_x)}']
    return parts


def text_page(signal, name, text, pins=None, bad=()):
    """Eine Seite mit Text, wahlweise mit Sockelbild"""
    lines = [x for t in ([text] if isinstance(text, str) else text) for x in (wrap(englisch.t(clean(t))) or [''])]
    return [header(signal, name, lines[:6 if pins else ROWS]), *(bild(socket(pins, bad)) if pins else [])]


def symbol(r):
    """Schaltzeichen links unter dem Balken, siehe schaltzeichen.py"""
    parts = []
    for art, *rest in schaltzeichen.draw(r, englisch.an) or ():
        if art == 'L':
            parts.append(f"L {CYAN} {' '.join(str(v+(TOP if i % 2 else 0)) for i, v in enumerate(rest[0]))}")
        else:
            parts.append(f'T {WHITE} {GROUND} {rest[0]} {rest[1]+TOP} {rest[2]}')
    return parts


def entry(row, columns):
    """Eine Angabe wie im Datenblatt: Kurzzeichen links, Wert rechts. -> (Zeilen, Zeile mit der Bedingung), je [(Farbe, Spalte, Text)]"""
    name, mark, text = row
    value, condition = map(englisch.t, kennwerte.split(name, clean(text)))
    name, colour = englisch.t(clean(name)), {'teil': YELLOW, 'defekt': ORANGE}.get(mark, WHITE)
    if len(condition) > columns:                     # die wichtigste steht vorne, alle stehen am PC
        condition = condition.split(', ')[0]
    if len(name)+1+len(value) <= columns:
        lines = [[(GREY, 0, name), (colour, columns-len(value), value)]]
    else:
        lines = [[(GREY, 0, x)] for x in textwrap.wrap(name, columns)]+[[(colour, 0, x)] for x in wrap(value, columns)]
    return lines, [[(GREY, columns-len(condition), condition)]] if condition else []


def table(rows, columns, room):
    """Zeilen auf Seiten verteilen. Bedingungen stehen dabei, solange alles auf eine Seite passt, zuerst dort, wo ein Kurzzeichen zweimal vorkommt"""
    done, names = [entry(row, columns) for row in rows], [row[0] for row in rows]
    left = room-sum(len(a) for a, _ in done)
    for i in sorted(range(len(rows)), key=lambda i: names.count(names[i]) < 2):
        lines, more = done[i]
        if more and left > 0:
            left -= 1
            done[i] = lines+more, []
    sheets = [[]]
    for lines, _ in done:
        if sheets[-1] and len(sheets[-1])+len(lines) > room:      # eine Angabe möglichst nicht auf zwei Seiten verteilen
            sheets.append([])
        while len(lines) > room:
            sheets[-1], lines = lines[:room], lines[room:]
            sheets.append([])
        sheets[-1] += lines
    return sheets


def pages(r):
    """Alle Seiten zu einem Ergebnis: Schaltzeichen, Tabelle und Sockel, dann je Diagramm eine Seite. Lange Hinweise stehen nur am PC"""
    pins, bad, drawn = r.get('pins') or {}, r.get('bad') or (), symbol(r)
    rows = [x for x in r.get('kurz') or r['rows'] if not (r['signal'] == 'ok' and x[0] in kennwerte.ONLY_PC)]
    if r.get('aufdruck'):
        rows = [('Aufdruck', 'normal', r['aufdruck']['text']), *rows]
    x, columns = (WIDE-2-16*CHAR, 16) if drawn else (4, COLUMNS)
    head = header(r['signal'], r['title'])
    done = [(drawn+[f'T {colour} {GROUND} {x+at*CHAR} {TOP+i*LINE} {text}' for i, line in enumerate(sheet) for colour, at, text in line]+(socket(pins, bad) if pins else []))
            for sheet in table(rows, columns, 6 if pins or drawn else ROWS)]
    done += [parts for parts in map(chart, r.get('charts') or ()) if parts]
    return [[head]+bild(parts+dots(i, len(done))) for i, parts in enumerate(done)]


def marking(read):
    """Was die Kamera am Bauteil gelesen hat"""
    kind = read.get('typ')
    rows = [('Gelesen', 'normal', read['text']), ('Typ', 'normal' if read['sicher'] else 'teil', (kind if read['sicher'] else 'vielleicht '+kind) if kind else 'nicht bekannt'), *([('Art', 'normal', read['art'])] if kind else [])]
    lines = table(rows, COLUMNS, ROWS-2)[0]
    parts = [f'T {colour} {GROUND} {4+at*CHAR} {TOP+i*LINE} {text}' for i, line in enumerate(lines) for colour, at, text in line]
    return [header('normal', 'Aufdruck gelesen'), *bild(parts+[f"T {GREY} {GROUND} 4 {TOP+7*LINE} {englisch.t('Datenblatt: am Handy, PC')[:COLUMNS]}"])]
