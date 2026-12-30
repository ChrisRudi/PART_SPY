"""Challenge: Das Gerät misst ein verdecktes Bauteil, behält das Ergebnis für sich und stellt der Klasse die Frage dazu.
Vor dem Auflösen darf nur die Spielleitung die Lösung abrufen: nicht im Stand für alle, nicht am Display, nicht im Verlauf, nicht für die KI.
Nichts wird gespeichert, es gibt keine Namen und keine Rangliste einzelner Schüler."""
import cmath
import logik
import math
import random
import re

from auswertung import number, two_pins

LEVELS = {'basis': 'Einsteiger · Grundbauteile', 'plus': 'Fortgeschritten · Bauteilarten', 'labor': 'Experte · Messlabor', 'kombi': 'Kombilogik · Zwei Gatter verbinden'}
MODES = {**LEVELS, 'erste': 'Erste Klasse: nur Widerstände', 'speicher': 'Kondensatoren und Spulen', 'gemischt': 'Alle Bauteile gemischt'}
ONLY = {'erste': ('widerstand',), 'speicher': ('kondensator', 'spule')}      # was dabei im Sockel liegen darf, eins oder zwei gleiche
UNITS = {'widerstand': ('R', 'Ω'), 'kondensator': ('C', 'F'), 'spule': ('L', 'H')}
# Je zwei benachbarte Plätze pro Zeile, auf allen Ansichten identisch.
TEAMS = {'blau': 'Blau', 'rot': 'Rot',
         'gruen': 'Grün', 'gelb': 'Gelb',
         'violett': 'Violett', 'orange': 'Orange',
         'tuerkis': 'Türkis', 'rosa': 'Rosa',
         'braun': 'Braun', 'grau': 'Grau'}
DIODES = ('Diode', 'LED', 'Z-Diode')
PASSIVE = ('Widerstand', 'Kondensator', 'Spule')
ACTIVE = ('Transistor NPN', 'Transistor PNP', 'MOSFET N-Kanal', 'MOSFET P-Kanal', 'Thyristor', 'Spannungsregler')
KINDS = PASSIVE + DIODES + ACTIVE
FULL, COST, MOST = 1000, (100, 150, 150, 200, 250), 80      # Punkte, Preis je Hinweis, Mitspieler
E12 = 1, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2
USED = {                                             # wofür man es nimmt, ohne den Namen zu nennen
    'Widerstand': 'Wird eingesetzt, um Strom zu begrenzen oder Spannung aufzuteilen.', 'Kondensator': 'Wird eingesetzt, um Spannung zu glätten oder Störungen abzuleiten.',
    'Spule': 'Wird eingesetzt, um Energie im Magnetfeld zu speichern, etwa in Schaltnetzteilen.', 'Diode': 'Wird eingesetzt, um Wechselspannung gleichzurichten oder vor falscher Polung zu schützen.',
    'LED': 'Wird eingesetzt, um an Geräten etwas anzuzeigen.', 'Z-Diode': 'Wird eingesetzt, um eine Spannung zu begrenzen.',
    'Transistor NPN': 'Wird eingesetzt, um mit kleinem Strom eine Last gegen Masse zu schalten.', 'Transistor PNP': 'Wird eingesetzt, um mit kleinem Strom eine Last an Plus zu schalten.',
    'MOSFET N-Kanal': 'Wird eingesetzt, um Motoren fast ohne Steuerstrom gegen Masse zu schalten.', 'MOSFET P-Kanal': 'Wird eingesetzt, um eine Versorgung fast ohne Steuerstrom an Plus zu schalten.',
    'Thyristor': 'Wird eingesetzt, um große Ströme zu schalten, etwa in steuerbaren Gleichrichtern.', 'Spannungsregler': 'Wird eingesetzt, um aus einer schwankenden Spannung eine feste zu machen.'}
PHOTO = {'foto': True}                               # Platzhalter unter den Hinweisen, das Bild holt sich das Handy selbst


def volt(x):
    return f'{x:.2f} V'.replace('.', ',').replace('-', '−')


def milli(x):
    """Strom in mA mit drei gültigen Stellen"""
    x = abs(x)
    return (f'{x:.{2 if x >= 1 else 3}f} mA' if x >= .001 else 'fast nichts').replace('.', ',')


def base(text):
    """Zahl vorn in „672 mV bei …“, in V oder A"""
    m = re.match(r'([−-]?)([\d,]+) (m|µ|k|)[VA]', text or '')
    return m and float(m[2].replace(',', '.'))*{'': 1, 'k': 1e3, 'm': 1e-3, 'µ': 1e-6}[m[3]]*(-1 if m[1] else 1)


def turn(points):
    """Um wie viel Grad der Strom der Spannung vorauseilt, aus der Grundschwingung eines Umlaufs"""
    wave = [cmath.exp(-2j*cmath.pi*k/(len(points)-1)) for k in range(len(points)-1)]
    u, i = (sum(p[n]*w for p, w in zip(points, wave)) for n in (0, 1))
    return math.degrees(cmath.phase(i/u))


def dots(title, points):
    """Diagramm nur mit einzelnen Messpunkten"""
    return dict(title=title, x=('U', 'V'), y=('I', 'mA'), punkte=True, lines=[dict(name='', points=points)])


def measured(kind, r):
    """Hinweise aus den Messwerten genau dieses Bauteils. Den Schluss daraus zieht die Klasse"""
    rows, points = {n: base(t) for n, _, t in r['rows']}, r.get('points') or []
    if kind == 'Z-Diode' and not points:            # mit hoher Spannung gemessen
        points = [p for x in r['charts'][0]['lines'] for p in x['points']]
    leg = {role: f'Bein {n+1}' for n, (_, role) in enumerate(sorted(r['pins'].items()))}
    get = lambda *roles: [leg[x] for x in roles]
    if kind in ('Kondensator', 'Spule'):
        late = turn(points)
        return [f"Ich habe Wechselspannung mit {r['freq']} Hz angelegt: Bei höchstens {volt(max(p[0] for p in points))} flossen höchstens {milli(max(p[1] for p in points))}.",
                f"Der Strom kam {abs(late):.0f} Grad {'vor' if late > 0 else 'nach'} der Spannung."]
    if points:
        plus, minus = max(points), min(points)       # die höchste Spannung in jeder Richtung
        first = f'Ich habe {volt(plus[0])} angelegt und {milli(plus[1])} gemessen. Umgepolt waren es bei {volt(-minus[0])} {milli(minus[1])}.'
        two = [plus[:2], minus[:2]]
        half = lambda end: min((p for p in points if p[0]*end[0] > 0), key=lambda p: abs(p[0]-end[0]/2) if abs(end[1]) < .001 else abs(p[1]-end[1]/2))[:2]
        return [dots(first, two), dots('Dazu je ein Punkt dazwischen', two+[half(plus), half(minus)])]
    if kind.startswith('Transistor'):
        (b, c, e), lines = get('Basis', 'Kollektor', 'Emitter'), r['charts'][0]['lines']
        small, big = ((x['name'].split(' ')[0], milli(x['points'][-1][1])) for x in (lines[0], lines[-1]))
        c, e = sorted((c, e))
        return [f"Mit Plus an {b} leitet es zu {c} und {e}, umgekehrt nicht." if kind.endswith('NPN') else f"Mit Minus an {b} leitet es von {c} und {e}, umgekehrt nicht.",
                f'Ich habe {small[0]} µA an {b} gegeben, da flossen zwischen {c} und {e} {small[1]}. Bei {big[0]} µA waren es {big[1]}.']
    if kind.startswith('MOSFET'):
        g, d, s = get('Gate', 'Drain', 'Source')
        a, b = (s, d) if kind.endswith('N-Kanal') else (d, s)
        d, s = sorted((d, s))
        return [f'{g} leitet zu keinem anderen. Mit Plus an {a} fließt Strom zu {b}.', rows.get('UGS(th)') and f"Bei 250 µA Drainstrom beträgt die Spannung von Gate zu Source {volt(rows['UGS(th)'])}."]
    if kind == 'Thyristor':
        g, k, a = get('Gate', 'Kathode', 'Anode')
        return [f'Zuerst fließt nur zwischen {g} und {k} Strom.', f'Nach einem kurzen Strom an {g} leitet es von {a} zu {k}, bis man abschaltet.']
    i, m, o = get('Eingang', 'Masse', 'Ausgang')
    return [rows.get('IQ') and f"Von {i} zu {m} fließen {milli(rows['IQ']*1e3)}, auch wenn sonst nichts angeschlossen ist.",
            rows.get('UE(min)') and rows.get('UA') and f"Im Messbereich liegen ab {volt(rows['UE(min)'])} an {i} etwa {volt(rows['UA'])} an {o} an."]


def neutral(chart):
    """Kennlinie ohne Wörter, die das Bauteil verraten"""
    return dict(title='Kennlinie', x=('U', 'V'), y=('U' if chart['y'][1] == 'V' else 'I', chart['y'][1]), lines=[dict(name='', points=x['points']) for x in chart['lines']])


COLOURS = 'Schwarz', 'Braun', 'Rot', 'Orange', 'Gelb', 'Grün', 'Blau', 'Violett', 'Grau', 'Weiß'


def nominal(value):
    """Nächster Normwert. Liegt keiner in der Nähe, der gemessene"""
    ten = 10.**math.floor(math.log10(value))
    near = min((x*ten*f for f in (1, 10) for x in E12), key=lambda x: abs(x/value-1))
    return near if abs(near/value-1) < .06 else value


def choose(right, wrong, show, dice, fill=True):
    """Vier Antworten der Größe nach und der Schlüssel der richtigen. An welcher Stelle sie steht, ist Zufall.
    wrong: typische Rechenfehler; reichen sie auf einer Seite nicht, füllt fill mit Bruchteilen und Vielfachen auf"""
    low, high = [x for x in wrong if 0 < x < right], [x for x in wrong if x > right]
    dice.shuffle(low), dice.shuffle(high)
    if fill:
        low, high = low+[right*x for x in (.7, .5, .35, .25)], high+[right*x for x in (1.4, 2, 2.8, 4)]
    kept = [right]

    def add(side, most):
        for x in side:
            if len(kept) < most and not (show is ohms and x < 1) and all(abs(x/y-1) > .08 and abs(y/x-1) > .08 for y in kept):
                kept.append(x)
    add(low, 1+dice.randrange(4))
    add(high, 4)
    add(low, 4)
    kept.sort()
    return {str(i): show(x) for i, x in enumerate(kept)}, str(kept.index(right))


def tens(right):
    """Falsche Antworten, bei denen das Komma verrutscht ist"""
    return [right*10.**x for x in (-3, -2, -1, 1, 2, 3)]


def rings(ohm):
    """Farben der drei Wertringe, vierter Ring ist die Toleranz"""
    ten = math.floor(math.log10(ohm)+1e-9)
    two = round(ohm/10.**ten*10)
    return f"{COLOURS[two//10]}, {COLOURS[two%10]}, {'Silber' if ten == -1 else 'Gold' if ten == 0 else COLOURS[ten-1]}"


ohms = lambda x: number(x, 'Ω')
LEAST = 10                                           # Ω, darunter zählen schon Leitung und Klemme mit
TEN = 10                                             # V, Spannung in den Rechenaufgaben


def resistor(what, r, dice):
    """Aufgabe zu einem gemessenen Widerstand: (Frage, Angaben, Antworten, richtige, Hinweise, Rechnung)"""
    ohm = r['werte'][0]
    near = nominal(ohm)
    if what == 'farben' and near == float(f'{near:.2g}') and 10 <= near < 1e8:
        choices, answer = choose(near, [x for x in tens(near) if 1 <= x < 1e8], rings, dice, False)
        return 'Welche drei Wertringe hat dieser Nennwert?', [f'R = {ohms(near)}'], choices, answer, ['Die ersten zwei Ringe sind Ziffern, der dritte zählt die Nullen.', 'Schwarz 0, Braun 1, Rot 2, Orange 3, Gelb 4, Grün 5, Blau 6, Violett 7, Grau 8, Weiß 9'], f'{ohms(near)} = {rings(near)}'
    if what == 'strom':
        amp = TEN/ohm
        choices, answer = choose(amp, tens(amp), lambda x: number(x, 'A'), dice, False)
        return 'Rechenbeispiel mit 10 V. Wie viel Strom fließt?', [f'R = {ohms(ohm)}'], choices, answer, ['I = U / R'], f"I = {TEN} V / {ohms(ohm)} = {number(amp, 'A')}"
    if what == 'leistung':
        watt = TEN**2/ohm
        choices, answer = choose(watt, tens(watt), lambda x: number(x, 'W'), dice, False)
        return 'Rechenbeispiel mit 10 V. Wie viel Leistung wird zu Wärme?', [f'R = {ohms(ohm)}'], choices, answer, ['P = U · I', 'P = U² / R'], f"P = (10 V)² / {ohms(ohm)} = {number(watt, 'W')}"
    volt, amp = max(r['points'], key=lambda p: p[0])[:2]
    choices, answer = choose(ohm, tens(ohm), ohms, dice, False)
    volt, amp = number(volt, 'V'), number(amp/1e3, 'A')
    return 'Wie groß ist der Widerstand?', [f'U = {volt}', f'I = {amp}'], choices, answer, ['R = U / I'], f'R = {volt} / {amp} = {ohms(ohm)}'


def two(what, r, dice):
    """Aufgabe zu zwei gemessenen gleichen Teilen. Beim Kondensator ist es genau umgekehrt wie bei Widerstand und Spule"""
    a, b = r['werte']
    name, unit = UNITS[r['art_teil']]
    show, cap = ohms if unit == 'Ω' else lambda x: number(x, unit), unit == 'F'
    given, one, second = [f'{name}1 = {show(a)}', f'{name}2 = {show(b)}'], f'{name}1', f'{name}2'
    if what == 'teiler':
        volt = TEN*b/(a+b)
        return 'Gedacht in Reihe an 10 V: Welche Spannung liegt an R2?', given, *choose(volt, [TEN-volt, TEN, TEN/2, volt/2, volt/4, TEN/4], lambda x: number(x, 'V'), dice), ['Am größeren Widerstand liegt mehr Spannung.', 'U2 = 10 V · R2 / (R1 + R2)'], f"U2 = {number(volt, 'V')}"
    if what == 'leistung':
        watt = TEN**2/(a+b)
        choices, answer = choose(watt, [TEN**2*(a+b)/(a*b), TEN**2/a, TEN**2/b, watt/2, watt*10], lambda x: number(x, 'W'), dice)
        return 'Gedacht in Reihe an 10 V: Welche Leistung nehmen sie zusammen auf?', given, choices, answer, ['Zuerst den Gesamtwiderstand, dann P = U² / R.', 'R = R1 + R2'], f"P = (10 V)² / {show(a+b)} = {number(watt, 'W')}"
    adds = (what == 'reihe') != cap
    total, other = (a+b, a*b/(a+b)) if adds else (a*b/(a+b), a+b)
    check = f" · Gemessen: {show(r['reihe'])}" if what == 'reihe' and r.get('reihe') else ''
    choices, answer = choose(total, [other, (a+b)/2, abs(b-a) if abs(b-a) > .08*a else 0, a*b/(a+b)/2, b, a], show, dice)
    why = {'R': ('In Reihe fließt durch beide derselbe Strom.', 'Parallel hat der Strom zwei Wege.'), 'L': ('In Reihe fließt durch beide derselbe Strom.', 'Parallel teilt sich der Strom auf.'), 'C': ('In Reihe teilt sich die Spannung auf.', 'Parallel speichern beide zusammen mehr Ladung.')}[name][what == 'parallel']
    rule = f'{name} = {one} + {second}' if adds else f'{name} = {one} · {second} / ({one} + {second})'
    return 'Beide in Reihe: Wie groß ist das Ganze?' if what == 'reihe' else 'Beide parallel: Wie groß ist das Ganze?', given, choices, answer, [why, 'Es ist mehr als jedes einzelne.' if adds else 'Es ist weniger als das kleinere der beiden.', rule], f'{rule} = {show(total)}{check}'


def reactance(kind, r, dice):
    """Kondensator oder Spule: Wert aus Frequenz und Wechselstromwiderstand"""
    value, speed = r['result']['value'], 2*math.pi*r['freq']
    cap = kind == 'Kondensator'
    choices, answer = choose(value, tens(value), lambda x: number(x, 'F' if cap else 'H'), dice, False)
    seen = ohms(1/(speed*value) if cap else speed*value)
    rule = 'C = 1 / (2 · π · f · X)' if cap else 'L = X / (2 · π · f)'
    return 'Wie groß ist die Kapazität?' if cap else 'Wie groß ist die Induktivität?', [f"f = {r['freq']} Hz", f'X = {seen}'], choices, answer, [rule], f"{rule} = {number(value, 'F' if cap else 'H')}"


GATES = ('74HC00', '74HC02', '74HC04', '74HC86', '74LS08', '74LS32')


def cascade(r, dice):
    """Zwei geprüfte Gatter desselben IC gedanklich verbinden. Kein Schaltbefehl."""
    typ = r.get('name')
    if typ not in logik.TYPES or r.get('bad') or r.get('signal') != 'ok':
        return None
    rule, gates, _ = logik.TYPES[typ]
    width = len(gates[0][0])
    if width not in (1, 2) or tuple(r.get('gatter') or ()) != (rule, width):
        return None
    passed = {k for k, status, _ in r['rows'] if status == 'ok'}
    if not {'Gatter 1', 'Gatter 2'} <= passed:
        return None
    bits = [dice.randrange(2) for _ in range(2*width-1)]
    evaluate = logik.RULES[rule]
    x = int(evaluate(bits[:width]))
    y = int(evaluate([x]+bits[width:]))
    labels = [f'{name} = {v}' for name, v in zip('ABC', bits)]
    choices = {f'{a}{b}': f'X = {a} · Y = {b}' for a in range(2) for b in range(2)}
    explain = {'UND': 'Alle Eingänge müssen 1 sein.', 'ODER': 'Mindestens eine 1 genügt.',
               'NAND': 'Nur bei zwei Einsen wird der Ausgang 0.', 'NOR': 'Nur bei zwei Nullen wird der Ausgang 1.',
               'EXOR': 'Verschiedene Eingänge ergeben 1.', 'NICHT': 'Das Ausgangsbit ist das Gegenteil des Eingangs.'}
    return ('logik', 'Welche Pegel haben X und Y?', [rule, *labels], choices, f'{x}{y}',
            ['Zuerst X bestimmen. X ist der obere Eingang von Gatter 2.', explain[rule]],
            f'{rule}({", ".join(map(str, bits[:width]))}) = {x} · {rule}({", ".join(map(str, [x]+bits[width:]))}) = {y}')


def legs(kind, r, basic, dice):
    """Welches Bein ist die Basis? Gefragt wird nur, wenn die gemessenen Wege genau das zeigen: Sie leitet zu beiden anderen, oder beide zu ihr"""
    number_ = {k: n+1 for n, k in enumerate(sorted(r['pins']))}
    ways = sorted((number_[a], number_[b]) for a, b in r.get('wege') or () if a in number_ and b in number_)
    npn = kind.endswith('NPN')
    starts = {w[0 if npn else 1] for w in ways}
    if len(number_) != 3 or len(ways) != 2 or len(starts) != 1:
        return None
    b, = starts
    if r['pins'].get(sorted(r['pins'])[b-1]) != 'Basis':
        return None
    type_ = kind.split()[1]
    given = [type_ if basic else 'Bipolartransistor', *(f'{x} → {y} leitet' for x, y in ways)]
    why = f'Bein {b} leitet zu beiden anderen Beinen' if npn else f'Beide anderen Beine leiten zu Bein {b}'
    if basic:
        return ('matrix', 'Welches Bein ist die Basis?', given, {str(n): f'Bein {n}' for n in (1, 2, 3)}, str(b),
                ['Beim NPN leitet die Basis zu beiden anderen.' if npn else 'Beim PNP leiten beide anderen zur Basis.'], why+f'. Beim {type_} ist das die Basis.')
    name = lambda t, n: f'{t}, Basis Bein {n}'
    other = 'PNP' if npn else 'NPN'
    options = [(type_, b), (other, b), *((dice.choice((type_, other)), n) for n in (1, 2, 3) if n != b)]
    dice.shuffle(options)
    return ('matrix', 'Was ist es, und welches Bein ist die Basis?', given, {f'{t}{n}': name(t, n) for t, n in options}, f'{type_}{b}',
            ['Die Basis ist das Bein, das an beiden Wegen beteiligt ist.', 'NPN: Die Basis leitet zu den anderen. PNP: Die anderen leiten zur Basis.'], why+f', also {type_}.')


def lab_question(kind, r, mode, dice):
    """Vier Alternativen. Nur die beobachtete Eigenschaft abfragen, keine Typnummer erraten."""
    if mode == 'kombi':
        return cascade(r, dice)
    if mode == 'labor':
        # Gleicher Versuch für verschiedene Technologien. Keine Materialbestimmung.
        drops = [(base(text), text) for key, state, text in r['rows'] if key == 'UF' and state == 'ok']
        if len(drops) == 2 and all(u is not None for u, _ in drops):
            delta = abs(drops[1][0]-drops[0][0])
            if delta < .001:
                return None
            choices, answer = choose(delta, tens(delta), lambda v: number(v, 'V'), dice, False)
            return ('differenz', 'Um wie viel unterscheiden sich die Flussspannungen?',
                    [text for _, text in drops], choices, answer,
                    ['In dieselbe Einheit umrechnen.', 'Größeren Wert minus kleineren Wert rechnen.'],
                    f'|UF2 − UF1| = {choices[answer]}')
        if kind == 'Optokoppler':
            ctr = next((v for k, status, v in r['rows'] if k == 'CTR' and status == 'ok'), '')
            match = re.fullmatch(r'([0-9,]+) % bei IF (.+)', ctr)
            current = match and base(match[2])
            if not current or '<' in ctr or '>' in ctr:
                return None
            out = current*float(match[1].replace(',', '.'))/100
            if out <= 0:
                return None
            choices, answer = choose(out, tens(out), lambda a: number(a, 'A'), dice, False)
            return ('ctr', 'Wie groß ist der Ausgangsstrom ungefähr?', [f'CTR = {ctr}'],
                    choices, answer, ['100 % bedeutet gleich große Ströme.', 'IC = IF · CTR / 100 %'],
                    f'IC ≈ {choices[answer]}')
        if kind == 'Widerstand':
            return ('wert', *resistor('wert', dict(r, werte=[r['result']['value']]), dice))
        if kind in ('Spule', 'Kondensator'):
            return ('wert', *reactance(kind, r, dice))
        if kind.startswith('Transistor') and r.get('field'):
            # Wie in auswertung.three_pins, aber nur ein tatsächlich erreichter Arbeitspunkt.
            valid = [(c['ib'], p) for c in r['field'] if c['ib'] > 0 for p in c['points']
                     if 1.5 <= p[0] <= 2.5 and p[1] >= .01]
            if valid:
                ib, (uce, ic, _) = dice.choice(valid)
                gain = base(milli(ic))*1e6/ib
                choices, answer = choose(gain, tens(gain), lambda x: f'{x:.3g}'.replace('.', ','), dice, False)
                return ('gain', 'Wie groß ist die Stromverstärkung?', [f'IB = {ib:g} µA'.replace('.', ','), f'IC = {milli(ic)}'],
                        choices, answer, ['Beide Ströme in dieselbe Einheit umrechnen.', 'hFE = IC / IB'],
                        f'Bei UCE = {volt(uce)} ist hFE ≈ {choices[answer]}.')
        if kind == 'Brückengleichrichter':
            pins = r['pins']
            plus = [n for n, role in pins.items() if role == '+']
            if len(pins) != 4 or len(plus) != 1 or list(pins.values()).count('~') != 2:
                return None
            ac = sorted(n for n, role in pins.items() if role == '~')
            return ('pol', 'Welcher Kontakt ist der Pluspol der Brücke?',
                    [f'Von {ac[0]} und {ac[1]} leitet je eine Diode zu {plus[0]}.'],
                    {str(n): f'Kontakt {n}' for n in sorted(pins)}, str(plus[0]),
                    ['Am Pluspol treffen zwei Kathoden zusammen.'], 'Beide Strompfade enden am Pluspol.')
    if kind not in KINDS:
        return None
    basic = mode == 'basis'
    if kind in ('Transistor NPN', 'Transistor PNP') and mode in ('basis', 'plus'):
        found = legs(kind, r, basic, dice)
        if found:
            return found
    return identification(kind, r, mode, dice)


def identification(kind, r, mode, dice):
    """Messdaten sind gratis. Pro Runde steht höchstens eine Diodenart zur Wahl."""
    mixed = mode == 'gemischt'
    basic = mode == 'basis'
    answer = kind
    if basic and kind in ('Thyristor', 'Spannungsregler'):
        return None
    if basic and kind.startswith(('Transistor', 'MOSFET')):
        answer = 'Transistor'
    if kind.startswith('MOSFET') and not basic:
        # Ohne Vorzeichen der Gate-Source-Spannung bleibt der Kanaltyp offen.
        threshold = next((base(v) for k, status, v in r['rows'] if k == 'UGS(th)' and status == 'ok'), None)
        if not threshold or (threshold > 0) != kind.endswith('N-Kanal'):
            return None
    if kind in PASSIVE:
        points = r.get('points')
        if not points or len(points) < 3 or not r.get('freq') or two_pins(points, r['freq'])['title'] != kind:
            return None
        if kind in ('Kondensator', 'Spule'):
            phase = round(turn(points))
            if not phase or (phase > 0) != (kind == 'Kondensator'):
                return None
    evidence = measured(kind, r)
    if kind == 'Spannungsregler' and not evidence[-1]:
        return None
    facts = [h for h in evidence if isinstance(h, str)]
    plots = [h for h in evidence if isinstance(h, dict)]
    if plots:
        facts.insert(0, plots[0]['title'])
    if kind == 'Widerstand':
        facts.append('Über die gesamte Wechselspannungsmessung ist der Strom annähernd proportional zur Spannung.')
    if not facts:
        return None

    if mixed or kind in PASSIVE + DIODES:
        diode = kind if kind in DIODES else dice.choice(DIODES)
        pool = (*PASSIVE, diode, *ACTIVE) if mixed else (*PASSIVE, diode)
    elif basic:
        pool = ('Transistor', 'Spannungsregler', 'Thyristor', 'Widerstand')
    else:
        pool = ACTIVE
    options = list(pool) if mixed else dice.sample([x for x in pool if x != answer], 3) + [answer]
    dice.shuffle(options)
    hints = [USED.get(answer, 'Das Bauteil verstärkt oder schaltet.')]
    if mixed:
        facts.insert(0, f"{len(r['pins'])} Anschlüsse")
        hints = [*plots, *hints, *(neutral(c) for c in (r.get('charts') or [])[:1])]
    return ('art', 'Welche Bauteilgruppe passt?', facts, {x: x for x in options}, answer, hints, None)


class Late(Exception):
    """Eingabe zu einer Runde oder Challenge, die schon vorbei ist"""


class Challenge:
    def __init__(self, live, mode):
        MODES[mode]                                  # KeyError bei Unbekanntem
        self.live, self.mode, self.phase, self.round, self.dice = live, mode, 'bereit', 0, random.Random()
        self.only = ONLY.get(mode)
        self.players, self.totals, self.last, self.result = {}, {}, {}, None
        self.session = self.dice.getrandbits(48)
        self.fresh()

    def fresh(self, what='art', task='Was ist das?', given=(), choices=None, answer=None, hints=(), how=None, legs=0):
        """Eine Aufgabe. what: Sorte, how: Rechnung für die Auflösung"""
        self.what, self.task, self.given, self.choices, self.answer, self.hints = what, task, list(given), choices or {}, answer, [h for h in hints if h]
        self.how, self.legs, self.photo = how, legs, None

    @property
    def open(self):
        return self.phase == 'offen'

    def counted(self):
        """Wer in dieser Runde zählt. Wer erst nach der Frage kommt, zählt nur, wenn er antwortet"""
        return [p for p in self.players.values() if p['since'] < self.round or p['choice'] is not None or not self.round]

    def missing(self):
        return sum(p['choice'] is None for p in self.counted())

    def page(self):
        """Überschrift und Text fürs Display"""
        return ('Challenge', ['Bauteil verdeckt einlegen.', '', 'Taste drücken misst.']) if self.phase == 'bereit' else ('Was ist das?' if self.what == 'art' else 'Frage läuft', ['Die Klasse rät am Handy.', '', 'Taste drücken löst auf.'])

    def not_yet(self):
        """Seite fürs Display, wenn die Taste auflösen soll und noch Antworten fehlen"""
        n = self.missing()
        return 'Noch nicht alle', ['1 Antwort fehlt noch.' if n == 1 else f'{n} Antworten fehlen noch.', '', 'Noch einmal drücken', 'löst trotzdem auf.']

    def shown(self):
        """Was alle sehen dürfen"""
        d = dict(session=self.session, phase=self.phase, modus=self.mode, runde=self.round, sorte=self.what, frage=self.task, angaben=self.given, choices=self.choices, kosten=COST[:len(self.hints)], beine=self.legs, teams=TEAMS, voll=FULL,
                 dabei=len(self.counted()), count=sum(p['choice'] is not None for p in self.players.values()), stand=self.totals)
        # Nur Summen und bekannte Gastnamen, niemals Spieler-IDs oder Antworten.
        d['gruppen'] = {t: dict(dabei=0, fertig=0, gaeste=[]) for t in TEAMS}
        for who, player in self.players.items():
            group = d['gruppen'][player['team']]
            group['dabei'] += int(any(player is p for p in self.counted()))
            group['fertig'] += int(player['choice'] is not None)
            alias = {'chatgpt': 'ChatGPT', 'claude': 'Claude'}.get(who.lower().split('-')[0])
            if alias and alias not in group['gaeste']:
                group['gaeste'].append(alias)
        if self.phase == 'geloest':
            given = [p['choice'] for p in self.players.values() if p['choice'] is not None]
            d.update(answer=self.answer, tally={k: given.count(k) for k in self.choices if k in given}, zuletzt=self.last, merkmale=[h for h in self.hints if isinstance(h, str)], punkte=next((h for h in self.hints if 'punkte' in h), None), rechnung=self.how, foto=bool(self.photo))
        return d

    def ask(self, r, different=False):
        """Aus der Messung wird die Frage. Nein, wenn sie nichts Eindeutiges hergibt"""
        kind = next((k for k in KINDS if r['title'] == k or k == 'Spannungsregler' and r['title'].startswith(k+' ')), None)
        if r['signal'] != 'ok' or not (kind or r.get('werte') or self.mode in ('labor', 'kombi')):
            return False
        if min(r.get('werte') or [r['result']['value'] if kind == 'Widerstand' else LEAST]) < LEAST and (kind == 'Widerstand' or r.get('art_teil') == 'widerstand'):
            return False
        if self.mode in LEVELS:
            if r['title'] == 'Infrarot-LED':
                return False
            kind = kind or r['title']
            new = lab_question(kind, r, self.mode, self.dice)
            if not new:
                return False
        elif len(r.get('werte') or ()) == 2:
            what = self.other(('reihe', 'parallel', 'teiler', 'leistung') if r['art_teil'] == 'widerstand' else ('reihe', 'parallel'))
            new = (what, *two(what, r, self.dice))
        elif kind == 'Widerstand' and (self.only or self.dice.random() < .5):
            what = self.other(('wert', 'farben', 'strom', 'leistung'))
            new = (what, *resistor(what, dict(r, werte=[r['result']['value']]), self.dice))
        elif kind in ('Kondensator', 'Spule') and (self.only or self.dice.random() < .5):
            new = ('wert', *reactance(kind, r, self.dice))
        else:
            new = identification(kind, r, self.mode, self.dice)
            if not new:
                return False
        # Auch eine andere Reihenfolge der Antworten wäre noch dieselbe Aufgabe.
        if different and self.round and new[1] == self.task and list(new[2]) == self.given:
            return False
        with self.live.news:
            self.fresh(*new, legs=len(r['pins']))
            self.result, self.phase, self.round = r, 'offen', self.round+1
            for p in self.players.values():
                p.update(choice=None, hints=0, points=None)
        skip_photo = self.mode == 'kombi' or (self.mode in LEVELS and self.live.platz and self.live.platz.sample)
        photo = None if skip_photo else self.live.portrait(kind)
        if photo and not (self.what != 'art' and photo[1] == 'image/svg+xml'):      # das Foto ist der letzte Hinweis, eine Zeichnung zeigt keinen Wert
            self.photo = photo
            self.hints.append(PHOTO)
        self.live.play()
        return True

    def picture(self, who):
        """Foto für einen, der den Hinweis geholt hat, nach dem Auflösen für alle"""
        with self.live.news:
            p = self.players.get(who)
            return self.photo if self.phase == 'geloest' or self.open and p and PHOTO in self.hints[:p['hints']] else None

    def other(self, whats):
        """Zufällig, aber nie zweimal hintereinander dasselbe: So reicht ein eingelegtes Set für viele Runden"""
        return self.dice.choice([x for x in whats if x != self.what])

    def join(self, who, team=None, choice=None, hint=0, turn=None):
        """Alles, was ein Handy schicken kann; zurück kommt nur der eigene Stand.
        hint: der wievielte Hinweis. So kostet er nur einmal, auch wenn die Bestätigung verloren geht und er noch einmal kommt.
        turn: (Sitzung, Runde), zu der die Eingabe gehört"""
        with self.live.news:
            if not (isinstance(who, str) and 8 <= len(who) <= 40):
                raise ValueError('id')
            if turn and (team or hint or choice is not None) and (turn[0] != self.session or (hint or choice is not None) and (turn[1] != self.round or not self.open)):
                raise Late
            p, news = self.players.get(who), False
            if p is None:
                if team is None:
                    return dict(team=None)
                if len(self.players) >= MOST:
                    raise ValueError('voll')
                TEAMS[team]
                p = self.players[who] = dict(team=team, choice=None, hints=0, points=None, since=self.round)
                news = True
            if hint or choice is not None:
                if not self.open or choice is not None and choice not in self.choices:
                    raise ValueError('nicht möglich')
                if hint == p['hints']+1 <= len(self.hints):
                    p['hints'] = int(hint)
                if choice is not None:
                    news, p['choice'] = True, choice
            back = dict(p, hints=self.hints[:p['hints']], runde=self.round)
        if news:
            self.live.play()
        return back

    def solve(self):
        """Punkte verteilen und das Ergebnis der Messung herausgeben. Ein Team bekommt den Durchschnitt seiner Mitglieder"""
        with self.live.news:
            if not self.open:
                raise ValueError('keine offene Frage')
            self.phase, r, self.result = 'geloest', self.result, None
            teams = {}
            for p in self.counted():
                p['points'] = FULL-sum(COST[:p['hints']]) if p['choice'] == self.answer else 0
                teams.setdefault(p['team'], []).append(p['points'])
            self.last = {t: round(sum(x)/len(x)) for t, x in teams.items()}
            self.totals = {t: self.totals.get(t, 0)+self.last.get(t, 0) for t in TEAMS if t in self.last or t in self.totals}
        return r

