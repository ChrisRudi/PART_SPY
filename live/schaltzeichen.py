"""Schaltzeichen zu jedem erkannten Bauteil, einmal beschrieben für Display und Oberfläche.

Deutsch: DIN EN 60617. Englisch: ANSI/IEEE 315, Gatter nach IEEE 91 mit Umrissform. Vorlagen und Unterschiede stehen in SCHALTZEICHEN.md.
Ein Zeichen ist 120 × 140 groß und besteht aus Linienzügen ['L', [x, y, x, y, …]] und Texten ['T', x, y, Text] mit 12 × 24 je Buchstabe.
"""
import math
import re

WIDE, HIGH = 120, 140
LETTER = {'Basis': 'B', 'Kollektor': 'C', 'Emitter': 'E', 'Gate': 'G', 'Drain': 'D', 'Source': 'S', 'Anode': 'A', 'Kathode': 'K', 'Anode 1': 'A', 'Anode 2': 'A', 'Anode 3': 'A', 'Kathode 1': 'K', 'Kathode 2': 'K', 'Kathode 3': 'K', 'Mitte': 'M', 'Rot': 'R', 'Referenz': 'R', 'MT1': 'T1', 'MT2': 'T2', '+': '+', '−': '−', '~': '~'}
KINDS = [(re.compile(k), v) for k, v in (     # Titel des Ergebnisses -> Zeichen, der erste Treffer zählt
    ('Doppeldiode, gemeinsame K', 'doppel_k'), ('Doppeldiode, gemeinsame A', 'doppel_a'), ('Zweifarbige LED, gemeinsame K', 'doppel_kl'), ('Zweifarbige LED, gemeinsame A', 'doppel_al'), ('^Doppeldiode, in Reihe', 'kette'), ('^Zwei LEDs in Reihe', 'kette_l'),
    ('^Zweifarbige LED$', 'gegen_l'), ('gegenparallel', 'gegen'), ('^RGB-LED, gemeinsame K', 'rgb_k'), ('^RGB-LED, gemeinsame A', 'rgb_a'), (r'LEDs, |^LED-Matrix', 'led'), (r'Dioden, |^Dioden-Matrix', 'diode'), ('^Digitaltransistor NPN', 'digital'), ('^Digitaltransistor PNP', 'digital_p'),
    ('selbstleitend', 'verarmt'), ('JFET P', 'pjfet'), ('^IGBT', 'igbt'), ('^Einstellbare Referenz', 'referenz'), ('^Spannungsreferenz', 'zener'), ('^Fotodiode', 'fotodiode'), ('^Fototransistor', 'fototransistor'), ('^Infrarot-LED', 'led'), ('^Darlington PNP', 'darlington_p'), ('einzelne (Wid|Bau)', 'einzeln'),
    ('Darlington', 'darlington'), (r'\bNPN\b', 'npn'), (r'\bPNP\b', 'pnp'), ('JFET N', 'jfet'), ('N-Kanal', 'nmos'), ('P-Kanal', 'pmos'), ('^Triac|Thyristoren Triac', 'triac'), ('^Thyristor', 'thyristor'), ('Diac', 'diac'),
    ('Varistor', 'varistor'), ('Schottky', 'schottky'), ('Z-Diode', 'zener'), (r'^LED\b', 'led'), ('^(ICs )?Optokoppler', 'koppler'), ('Brückengleichrichter', 'bruecke'), ('^Potentiometer', 'poti'), ('^Fotowiderstand', 'ldr'),
    ('NTC', 'ntc'), ('PTC', 'ptc'), ('^Netzwerk', 'netzwerk'), ('^7-Segment', 'segment'), ('^(Spannungsr|R)egler', 'regler'), ('^Widerstand$', 'widerstand'), ('^Kondensator$', 'kondensator'), ('^Spule$', 'spule'),
    (r'\bNAND\b', 'NAND'), (r'\bNOR\b', 'NOR'), (r'\b(XOR|EXOR)\b', 'EXOR'), (r'\bUND\b', 'UND'), (r'\bODER\b', 'ODER'), (r'\bInverter\b', 'NICHT'), ('diode$|diode,|^Diode$|zwei .*dioden', 'diode'))]


def kind_of(title):
    return next((kind for look, kind in KINDS if look.search(title)), None)


L = lambda *p: ['L', [round(v) for v in p]]


def arc(x, y, r, start, stop, steps=12, flat=1.):
    """Bogen in Grad, 0 = rechts, 90 = unten"""
    turn = [math.radians(start+(stop-start)*k/steps) for k in range(steps+1)]
    return L(*(v for a in turn for v in (x+r*math.cos(a), y+r*flat*math.sin(a))))


def arrow(x, y, x2, y2):
    """Linie mit gefüllter Spitze am zweiten Punkt"""
    long = math.hypot(x2-x, y2-y)
    dx, dy = (x2-x)/long, (y2-y)/long
    foot = lambda k: (x2-10*dx-k*dy, y2-10*dy+k*dx)
    return [L(x, y, x2, y2), L(*foot(-4), x2, y2, *foot(4), *foot(-4)), L(*foot(-2), x2, y2, *foot(2))]


def body(us):
    """Widerstand: Rechteck oder Zickzack"""
    if us:
        return [L(6, 70, 30, 70, 35, 58, 45, 82, 55, 58, 65, 82, 75, 58, 85, 82, 90, 70, 114, 70)]
    return [L(30, 58, 90, 58, 90, 82, 30, 82, 30, 58), L(6, 70, 30, 70), L(90, 70, 114, 70)]


def diode(us):
    """Im Zeichen nach EN 60617 geht die Linie durch das Dreieck"""
    return [L(44, 50, 44, 90, 76, 70, 44, 50), L(6, 70, 44, 70), L(76, 70, 114, 70), *([] if us else [L(44, 70, 76, 70)])]


def light(x, y, out):
    ends = [(x+d, y, x+d+14, y-18) for d in (0, 13)]
    return [part for a, b, c, d in ends for part in (arrow(a, b, c, d) if out else arrow(c, d, a, b))]


def transistor(pnp):
    return [L(6, 70, 50, 70), L(50, 46, 50, 94), L(50, 60, 84, 38, 84, 24), L(84, 116, 84, 102, 50, 80), *(arrow(84, 102, 58, 85) if pnp else arrow(50, 80, 80, 99))]


def mosfet(p):
    out = [L(6, 90, 42, 90, 42, 48), *(L(50, a, 50, b) for a, b in ((42, 56), (63, 77), (84, 98))), L(50, 49, 80, 49, 80, 24), L(50, 91, 80, 91, 80, 116), L(80, 70, 80, 91),
           L(80, 34, 102, 34, 102, 106, 80, 106)]                                       # eingebaute Diode
    a, b = (64, 78) if p else (78, 64)
    return out+arrow(*((50, 70, 78, 70) if p else (80, 70, 54, 70)))+[L(94, a, 110, a, 102, b, 94, a), L(94, b, 110, b)]


SLANT = lambda: [L(30, 104, 42, 104, 82, 38)]        # Strich mit Fuß: hängt von etwas ab
two = lambda a, b, y=100: [(a, 'links', y), (b, 'rechts', y)]
LEGS = two('Bein 1', 'Bein 2')
SIDE = lambda a, b, c, y=44: [(a, 'links', y), (b, 84, 0), (c, 84, 116)]


def small(x, y, us, glow=False):
    """Kleine Diode nach rechts, Mitte bei x, y"""
    out = [L(x-10, y-10, x-10, y+10, x+8, y, x-10, y-10), L(x+8, y-10, x+8, y+10), *([] if us else [L(x-10, y, x+8, y)])]
    return out+(arrow(x+2, y-12, x+12, y-24) if glow else [])


def many(common, rows, us, glow):
    """Mehrere Dioden mit gemeinsamer Kathode ('k') oder Anode ('a')"""
    side, other = ('Kathode', 'Anode') if common == 'k' else ('Anode', 'Kathode')
    ys = (50, 104) if rows == 2 else (40, 74, 108)
    parts, bus = [], 86 if common == 'k' else 34
    for y in ys:
        parts += [L(24, y, 50, y), L(68, y, 86, y)] if common == 'k' else [L(34, y, 50, y), L(68, y, 96, y)]
        parts += small(60, y, us, glow)
    parts += [L(bus, ys[0], bus, ys[-1]), L(bus, 74, 114 if common == 'k' else 6, 74)]
    ends = [(f'{other} {n}', 'links' if common == 'k' else 'rechts', y+(-26 if n < rows else 4)) for n, y in enumerate(ys, 1)]
    if rows == 3:                                    # welches Bein rot ist, steht fest, die Nummer der anderen nicht
        ends = [('Rot', ends[0][1], 14), ('*', ends[1][1], 48), ('*', ends[2][1], 112)]
    return parts, ends+[(side, 'rechts' if common == 'k' else 'links', 110)]


def gate(rule, inputs, us, schmitt=False):
    top, bottom, inverted = 38, 102, rule in ('NAND', 'NOR', 'NICHT')
    ys = [70] if inputs == 1 else [round(top+12+k*(bottom-top-24)/(inputs-1)) for k in range(inputs)]
    round_back = us and rule in ('ODER', 'NOR', 'EXOR')
    parts = [L(6, y, 40 if round_back else 32, y) for y in ys]
    if not us:
        sign = {'UND': '&', 'NAND': '&', 'ODER': '>1', 'NOR': '>1', 'EXOR': '=1', 'NICHT': '1'}[rule]
        parts += [L(32, top, 82, top, 82, bottom, 32, bottom, 32, top), ['T', 57-6*len(sign), 41, sign]]
        if sign == '>1':
            parts.append(L(47, 62, 55, 58))          # ≥
        end = 82
    elif rule in ('UND', 'NAND'):
        parts += [L(52, top, 32, top, 32, bottom, 52, bottom), arc(52, 70, 32, -90, 90, 16)]
        end = 84
    elif rule == 'NICHT':
        parts.append(L(32, top, 32, bottom, 84, 70, 32, top))
        end = 84
    else:
        back = arc(4, 70, 45, -45, 45, 10)
        parts += [back, L(36, top, 50, top, 66, 46, 78, 58, 85, 70, 78, 82, 66, 94, 50, bottom, 36, bottom)]
        if rule == 'EXOR':
            parts.append(L(*(v-8 if i % 2 == 0 else v for i, v in enumerate(back[1]))))
        end = 85
    if schmitt:
        y = 0 if us else 14
        parts.append(L(40, 77+y, 52, 77+y, 52, 63+y, 60, 63+y, 48, 63+y, 48, 77+y))
    if inverted:
        parts.append(arc(end+6, 70, 5, 0, 360))
        end += 11
    return parts+[L(end, 70, 114, 70)], []


def shape(kind, us):
    """Linien und Anschlüsse: (Name des Beins, Lage)"""
    r = body(us)
    if kind == 'widerstand':
        return r, LEGS
    if kind == 'poti':
        return r+arrow(60, 26, 60, 56), [('Ende', 'links', 90), ('Schleifer', 60, 0), ('Ende', 'rechts', 90)]
    if kind == 'ldr':
        return r+light(54, 52, False), LEGS
    if kind == 'varistor':
        return r+SLANT()+[['T', 32, 106, 'V' if us else 'U']], LEGS
    if kind in ('ntc', 'ptc'):
        if us:
            return r+SLANT()+[['T', 32, 106, ('−' if kind == 'ntc' else '+')+'t°']], LEGS
        theta = [arc(37, 122, 6, 0, 360, 12, 1.6), L(31, 122, 43, 122)]
        return r+SLANT()+theta+arrow(54, 132, 54, 112)+(arrow(66, 112, 66, 132) if kind == 'ntc' else arrow(66, 132, 66, 112)), LEGS
    if kind == 'kondensator':
        return [L(6, 70, 54, 70), L(54, 46, 54, 94), L(66, 46, 66, 94), L(66, 70, 114, 70)], LEGS
    if kind == 'spule':
        return [L(6, 70, 24, 70), *(arc(33+18*k, 70, 9, 180, 360, 10) for k in range(4)), L(96, 70, 114, 70)], LEGS
    if kind in ('diode', 'led', 'schottky', 'zener'):
        bar = {'schottky': L(86, 58, 86, 50, 76, 50, 76, 90, 66, 90, 66, 82), 'zener': L(68, 44, 76, 52, 76, 88, 84, 96) if us else L(76, 50, 76, 90, 66, 90)}.get(kind, L(76, 50, 76, 90))
        return diode(us)+[bar]+(light(58, 46, True) if kind == 'led' else []), two('Anode', 'Kathode')
    if kind and kind[:7] in ('doppel_', 'rgb_k', 'rgb_a'):
        rgb = kind.startswith('rgb')
        return many(kind[4 if rgb else 7], 3 if rgb else 2, us, rgb or kind.endswith('l'))
    if kind in ('kette', 'kette_l'):
        return [L(6, 70, 24, 70), L(42, 70, 78, 70), L(96, 70, 114, 70), L(60, 70, 60, 114), *small(34, 70, us, kind == 'kette_l'), *small(88, 70, us, kind == 'kette_l')], [('Anode', 'links', 84), ('Mitte', 60, 116), ('Kathode', 'rechts', 84)]
    if kind in ('gegen', 'gegen_l'):
        back = [['L', [120-v if i % 2 == 0 else v for i, v in enumerate(p[1])]] for p in small(60, 98, us, False)]
        return small(60, 50, us, kind == 'gegen_l')+back+[L(6, 74, 30, 74), L(90, 74, 114, 74), L(30, 50, 30, 98), L(90, 50, 90, 98), L(30, 50, 50, 50), L(68, 50, 90, 50), L(30, 98, 52, 98), L(70, 98, 90, 98)], LEGS
    if kind == 'fotodiode':
        return diode(us)+[L(76, 50, 76, 90)]+light(58, 46, False), two('Anode', 'Kathode')
    if kind == 'fototransistor':
        return transistor(False)[1:]+arrow(12, 44, 40, 58)+arrow(12, 62, 40, 76), [('Kollektor', 84, 0), ('Emitter', 84, 116)]
    if kind == 'referenz':
        return diode(us)+[L(68, 44, 76, 52, 76, 88, 84, 96) if us else L(76, 50, 76, 90, 66, 90), L(76, 60, 92, 44, 92, 24)], two('Anode', 'Kathode')+[('Referenz', 92, 0)]
    if kind in ('digital', 'digital_p'):
        box = [L(10, 64, 34, 64, 34, 76, 10, 76, 10, 64), L(34, 70, 50, 70), L(40, 70, 40, 84), L(35, 84, 45, 84, 45, 104, 35, 104, 35, 84), L(40, 104, 40, 110, 84, 110), L(2, 70, 10, 70)]
        return transistor(kind == 'digital_p')[1:]+box, SIDE('Basis', 'Kollektor', 'Emitter')
    if kind == 'einzeln':
        return [L(6, 46, 30, 46), L(30, 36, 90, 36, 90, 56, 30, 56, 30, 36), L(90, 46, 114, 46), L(6, 94, 30, 94), L(30, 84, 90, 84, 90, 104, 30, 104, 30, 84), L(90, 94, 114, 94)], []
    if kind == 'thyristor':
        return diode(us)+[L(76, 50, 76, 90), L(76, 80, 90, 94, 90, 114)], two('Anode', 'Kathode', 20)+[('Gate', 90, 116)]
    if kind in ('triac', 'diac'):
        parts = [L(44, 42, 44, 98), L(76, 42, 76, 98), L(44, 42, 76, 56, 44, 70), L(76, 70, 44, 84, 76, 98), L(6, 70, 44, 70), L(76, 70, 114, 70)]
        return (parts+[L(44, 98, 32, 106, 32, 114)], two('MT1', 'MT2', 14)+[('Gate', 32, 116)]) if kind == 'triac' else (parts, LEGS)
    if kind in ('npn', 'pnp'):
        return transistor(kind == 'pnp'), SIDE('Basis', 'Kollektor', 'Emitter')
    if kind == 'darlington_p':
        return [L(6, 58, 34, 58), L(34, 40, 34, 76), L(34, 50, 56, 34, 84, 34), *arrow(56, 80, 37, 68), L(56, 64, 56, 98), L(56, 74, 84, 58, 84, 24), *arrow(84, 105, 60, 91), L(84, 104, 84, 116)], SIDE('Basis', 'Kollektor', 'Emitter', 30)
    if kind == 'verarmt':                            # durchgehender Kanal: leitet ohne Ansteuerung
        return mosfet(False)+[L(50, 42, 50, 98)], [('Gate', 'links', 64), ('Drain', 80, 0), ('Source', 80, 116)]
    if kind == 'igbt':
        return [L(6, 90, 40, 90), L(40, 46, 40, 94), L(50, 46, 50, 94), L(50, 60, 84, 38, 84, 24), L(84, 116, 84, 102, 50, 80), *arrow(50, 80, 80, 99)], [('Gate', 'links', 64), ('Kollektor', 84, 0), ('Emitter', 84, 116)]
    if kind == 'pjfet':
        return [L(50, 46, 50, 94), L(50, 54, 84, 54, 84, 24), L(50, 86, 84, 86, 84, 116), *arrow(48, 86, 20, 86), L(6, 86, 20, 86)], [('Gate', 'links', 58), ('D oder S', 84, 0), ('D oder S', 84, 116)]
    if kind == 'darlington':
        return [L(6, 58, 34, 58), L(34, 40, 34, 76), L(34, 50, 56, 34, 84, 34), *arrow(34, 66, 56, 80), L(56, 64, 56, 98), L(56, 74, 84, 58, 84, 24), *arrow(56, 88, 82, 104), L(84, 104, 84, 116)], SIDE('Basis', 'Kollektor', 'Emitter', 30)
    if kind in ('nmos', 'pmos'):
        return mosfet(kind == 'pmos'), [('Gate', 'links', 64), ('Drain', 80, 0), ('Source', 80, 116)]
    if kind == 'jfet':
        return [L(50, 46, 50, 94), L(50, 54, 84, 54, 84, 24), L(50, 86, 84, 86, 84, 116), *arrow(6, 86, 48, 86)], [('Gate', 'links', 58), ('D oder S', 84, 0), ('D oder S', 84, 116)]
    if kind == 'koppler':
        led = [L(30, 24, 30, 58, 20, 58, 30, 78, 40, 58, 30, 58), L(20, 78, 40, 78), L(30, 78, 30, 116)]
        return [L(10, 32, 110, 32, 110, 108, 10, 108, 10, 32), *led, *arrow(46, 62, 66, 62), *arrow(46, 76, 66, 76), L(74, 54, 74, 86), L(74, 64, 92, 52, 92, 24), *arrow(74, 76, 91, 88), L(92, 88, 92, 116)], \
            [('Anode', 'links', 0), ('Kathode', 'links', 116), ('Kollektor', 'rechts', 0), ('Emitter', 'rechts', 116)]
    if kind == 'bruecke':
        return [L(60, 32, 98, 70, 60, 108, 22, 70, 60, 32), L(6, 70, 22, 70), L(98, 70, 114, 70), L(60, 24, 60, 32), L(60, 108, 60, 116), L(50, 60, 50, 80, 68, 70, 50, 60), L(68, 60, 68, 80), L(40, 70, 80, 70)], \
            [('−', 'links', 42), ('~', 60, 0), ('~', 60, 116), ('+', 'rechts', 42)]
    if kind == 'regler':
        return [L(16, 44, 104, 44, 104, 100, 16, 100, 16, 44), L(2, 58, 16, 58), L(104, 58, 118, 58), L(60, 100, 60, 114), ['T', 20, 47, 'IN'], ['T', 65, 47, 'OUT'], ['T', 42, 74, 'GND']], \
            [('Eingang', 'links', 18), ('Masse', 60, 116), ('Ausgang', 'rechts', 18)]
    if kind == 'netzwerk':
        one = lambda y: [L(26, y, 40, y), L(*sum(((40+5*k, y+(0 if k in (0, 8) else 7 if k % 2 else -7)) for k in range(9)), ())) if us else L(40, y-7, 80, y-7, 80, y+7, 40, y+7, 40, y-7), L(80, y, 114, y)]
        return [L(6, 70, 26, 70), L(26, 40, 26, 100), *one(40), *one(70), *one(100)], []
    if kind == 'segment':
        return [L(36, 24, 84, 24), L(32, 28, 32, 66), L(88, 28, 88, 66), L(36, 70, 84, 70), L(32, 74, 32, 112), L(88, 74, 88, 112), L(36, 116, 84, 116), L(98, 115, 102, 115)], []
    return None, []


def label(name, contact):
    sign = LETTER.get(name, name[0] if name == 'D oder S' and contact is None else '')
    return ' '.join(x for x in (sign, str(contact or '')) if x)


def draw(r, us):
    """Zeichen zu einem Ergebnis, mit Bein und Kontakt an jedem Anschluss. None, wenn nichts erkannt ist"""
    if r.get('gatter'):
        parts, ends = gate(*r['gatter'], us, r.get('name') == '74HC14')
    else:
        kind = kind_of(r['title'])
        parts, ends = gate(kind, 1 if kind == 'NICHT' else 2, us) if kind and kind.isupper() else shape(kind, us)
    if not parts:
        return None
    left = sorted((int(k), n) for k, n in (r.get('pins') or {}).items())
    parts = list(parts)
    for name, side, y in ends:
        hit = next((x for x in left if x[1] == name or name == '*' and re.match('(Anode|Kathode) ', x[1])), None) or (next((x for x in left if x[1] in ('Bein 1', 'Bein 2')), None) if name in ('Bein 1', 'Bein 2') else None)
        if hit:
            left.remove(hit)
        text = label(name, hit and hit[0])
        if text:
            wide = 12*len(text)
            parts.append(['T', 0 if side == 'links' else WIDE-wide if side == 'rechts' else max(0, min(WIDE-wide, side-wide//2)), y, text])
    return parts


def give(r):
    """Dem Ergebnis die Zeichen für die Oberfläche mitgeben, in beiden Sprachen"""
    both = {name: draw(r, us) for name, us in (('de', False), ('en', True))}
    return dict(r, zeichen=both) if both['de'] else r


def check(title):
    """Für den Decoder: Zeichen zu einer Bauteilart"""
    return give(dict(title=title))
