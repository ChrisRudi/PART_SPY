"""Weitere Bauteilarten: Doppeldioden, Mehrfarben-LEDs, Anzeigen, Netzwerke, Darlington, Digitaltransistor, Optokoppler, Fotobauteile …

Jede Funktion bekommt den Tester aus echt.py und misst mit seinen Grundbefehlen. Zurück kommt ein fertiges Ergebnis oder None, wenn es das nicht ist.
Behauptet wird nur, was gemessen ist. Lässt sich etwas nicht trennen, steht es im Hinweis.
"""
import math
from itertools import permutations

import bauteile
import geraet
from auswertung import number
from bauteile import chart, de, result

TOP = 4095                                           # mV, höchste Spannung an Leitung A und D
BASE = 10000.                                        # Ω, Vorwiderstand an Leitung D
GLOW = 1.4                                           # V, ab dieser Flussspannung ist es eine sichtbare LED
SPOT = 'licht 255 120'                               # Ring an, für Bauteile, die auf Licht reagieren


def steer(target):
    """Regel für Tester.three() in echt.py: Welche Spannung an DAC_B bringt target mA in die Basis? Der Emitter hebt sich mit dem Strom, das zählt mit"""
    def want(at, p):
        va, vb, _, _, own, given = p
        lift = (vb if target > 0 else at/1e3-va)/max(abs(own), 2e-4)*1e3
        return given+(target-own)*(BASE+min(lift, 3e5))
    return want


# ---- Messen ----
def drop(t, plus, minus, area=1, mv=TOP):
    """Spannung in V und Strom in mA von plus nach minus"""
    t.put(a=plus, b=minus, bereich=area, wahl=0)
    (va, vb, w), = t.series([(mv, -1)], ((plus, 'C'), (minus, 'C'), (0, 'MESS_B')), wait=600)
    return va-vb, w/t.ohm[area]*1e3


def ohm(t, a, b):
    """Widerstand in Ω mit dem Bereich, der am besten passt"""
    best = None
    for area in (1, 2, 3):
        u, i = drop(t, a, b, area)
        if i > 1e-3:
            r = max(u, 0)/i*1e3
            fits = abs(math.log(max(r, 1)/t.ohm[area]))
            if best is None or fits < best[0]:
                best = fits, r
    return best[1] if best else math.inf


def groups(ways):
    """Kontakte, die irgendwie zusammenhängen, je Gruppe sortiert"""
    out = []
    for a, b in sorted(ways):
        near = [g for g in out if a in g or b in g]
        new = {a, b}
        for g in near:
            new |= g
        out = [g for g in out if g not in near]+[new]
    return sorted(sorted(g) for g in out)


# ---- Dioden und LEDs mit gemeinsamem Anschluss ----
def star(t, used, ways):
    """Jeder Kontakt ist nur Anode oder nur Kathode: Doppeldiode, Mehrfarben-LED, 7-Segment-Anzeige, LED-Matrix"""
    both = [(a, b) for a, b in sorted(ways) if a < b and (b, a) in ways]
    twin = {}                                        # zwei verbundene Beine, bei Anzeigen üblich: zweites -> erstes
    for a, b in both:
        if drop(t, a, b)[0] > .05:
            return None
        twin[b] = twin.get(a, a)
    links = sorted({(a, b) for a, b in ways if a not in twin and b not in twin and (a, b) not in both and (b, a) not in both})
    plus, minus = sorted({a for a, _ in links}), sorted({b for _, b in links})
    if len(links) < 2 or set(plus) & set(minus) or set(plus) | set(minus) | set(twin) != set(used):
        return None
    volt = {way: drop(t, *way)[0] for way in links}
    glow = [u for u in volt.values() if u > GLOW]
    if glow and len(glow) < len(volt):
        return None
    if len(plus) > 1 and len(minus) > 1:
        most = len(plus)*len(minus)
        full = len(links) == most
        lost = [f'{a} → {b}' for a in plus for b in minus if (a, b) not in volt]
        rows = [('Anzahl', 'ok' if full else 'teil', f'{len(links)} von {most}'), ('UF', 'ok', f"{de(min(volt.values()))} V bis {de(max(volt.values()))} V")]
        if lost:
            rows.append(('Hinweis', 'teil', 'Es fehlt '+', '.join(lost[:6])+(' …' if len(lost) > 6 else '')))
        return dict(result('ok' if full else 'teil', f"{'LED' if glow else 'Dioden'}-Matrix {len(plus)} × {len(minus)}", rows), pins={**{k: 'Anode' for k in plus}, **{k: 'Kathode' for k in minus}, **{k: 'Anode' if v in plus else 'Kathode' for k, v in twin.items()}})
    common, side, other = (minus[0], 'Kathode', 'Anode') if len(minus) == 1 else (plus[0], 'Anode', 'Kathode')
    legs = {(a if side == 'Kathode' else b): u for (a, b), u in volt.items()}
    pins = {**{k: f'{other} {n}' for n, k in enumerate(sorted(legs), 1)}, common: side, **{k: side for k in twin}}
    rows = [('UF', 'ok', f'{de(u)} V bei Kontakt {k}') for k, u in sorted(legs.items())]
    tail = f', gemeinsame {side}'
    if glow and len(legs) >= 6:
        return digit(used, legs, [common, *twin], side) or dict(result('ok', '7-Segment-Anzeige'+tail if len(legs) in (7, 8) else f'{len(legs)} LEDs'+tail, rows), pins=pins)
    if glow and len(legs) == 3 and max(glow)-min(glow) > .4:
        red = min(legs, key=lambda k: legs[k])
        rows.append(('Hinweis', 'normal', 'Grün und Blau haben fast dieselbe Flussspannung, das Gerät trennt sie nicht'))
        return dict(result('ok', 'RGB-LED'+tail, rows), pins={**pins, red: 'Rot'})
    if len(legs) == 2:
        if glow:
            return dict(result('ok', 'Zweifarbige LED'+tail, rows), pins=pins)
        rows.append(('Hinweis', 'normal', 'Ein Transistor mit defekter Verstärkung sieht genauso aus'))
        return dict(result('ok', 'Doppeldiode'+tail, rows), pins=pins)
    return dict(result('ok', f"{len(legs)} {'LEDs' if glow else 'Dioden'}{tail}", rows), pins=pins)


def digit(used, legs, common, side):
    """7-Segment-Anzeige mit zehn Beinen in üblicher Belegung, die gemeinsamen Beine sind 3 und 8. Ein fehlendes Segment fällt so auf"""
    for start in range(0, 12):
        seat = {p: start+p if p < 6 else 22-start+p for p in range(1, 11)}      # 1 bis 5 auf einer Seite, 6 bis 10 gegenüber
        if {seat[3], seat[8]} == set(common) and set(used) <= set(seat.values()):
            names = {p: s for s, p in bauteile.SEGMENTS.items()}
            r = bauteile.judge_digit(dict(common=side, volt={s: legs.get(seat[p]) for s, p in bauteile.SEGMENTS.items()}))
            return dict(r, rows=r['rows']+[('Hinweis', 'normal', f'Die Buchstaben stimmen, wenn Bein 1 in Kontakt {seat[1]} steckt')], pins={seat[p]: names.get(p, 'gemein') for p in range(1, 11)})
    return None


def chain(t, used, ways):
    """Zwei Dioden hintereinander, die Mitte herausgeführt"""
    for a, m, k in permutations(used):
        if ways in ({(a, m), (m, k)}, {(a, m), (m, k), (a, k)}):
            one, two = drop(t, a, m)[0], drop(t, m, k)[0]
            whole = drop(t, a, k)[0] if (a, k) in ways else one+two
            if whole < .8*(one+two):
                return None
            glow = min(one, two) > GLOW
            return dict(result('ok', 'Zwei LEDs in Reihe' if glow else 'Doppeldiode, in Reihe', [('UF', 'ok', f'{de(one)} V bei Kontakt {a} – {m}'), ('UF', 'ok', f'{de(two)} V bei Kontakt {m} – {k}')]), pins={a: 'Anode', m: 'Mitte', k: 'Kathode'})
    return None


def closure(ways):
    """Leitet a zu b und b zu c, dann auch a zu c"""
    ways = set(ways)
    while True:
        more = {(a, d) for a, b in ways for c, d in ways if b == c and a != d}-ways
        if not more:
            return ways
        ways |= more


def bridge(used, ways):
    """Brückengleichrichter mit einer defekten Diode, offen oder durchlegiert"""
    for minus, x, y, plus in permutations(used):
        good = [(minus, x), (minus, y), (x, plus), (y, plus)]
        for bad in good:
            rest = [w for w in good if w != bad]
            for why, seen in (('offen', closure(rest)), ('durchlegiert', closure(good+[(bad[1], bad[0])]))):
                if seen == ways:
                    return dict(result('defekt', 'Gleichrichter defekt', [('Dioden', 'defekt', '3 von 4 in Ordnung'), ('Hinweis', 'defekt', f'Diode zwischen Kontakt {bad[0]} und {bad[1]} ist {why}')]),
                                pins={minus: '−', x: '~', y: '~', plus: '+'}, bad=list(bad))
    return None


# ---- Widerstände ----
def network(t, used, ways):
    """Widerstandsnetzwerk mit gemeinsamem Bein: Jeder Kontakt führt zu jedem"""
    if len(ways) != len(used)*(len(used)-1) or t.scan(.4, 1, sum(1 << k-1 for k in used)) != ways:      # bei 0,4 V leitet keine Diode
        return None
    first = {k: ohm(t, used[0], k) for k in used[1:]}
    common = used[0] if max(first.values()) < 1.3*min(first.values()) else min(first, key=lambda k: first[k])
    values = [ohm(t, common, k) for k in used if k != common]
    if max(values) > 1.3*min(values):
        return dict(result('teil', 'Widerstandsnetzwerk, andere Schaltung', [('Hinweis', 'normal', 'Kein Bein führt mit gleichem Widerstand zu allen anderen')]), pins={k: 'leitet' for k in used})
    legs = [k for k in used if k != common]
    return dict(bauteile.judge_network(dict(ohm=values)), pins={common: 'gemein', **{k: f'R{n}' for n, k in enumerate(legs, 1)}})


def several(t, parts, ways):
    """Mehrere Gruppen ohne Verbindung: Optokoppler mit sechs Beinen, einzelne Widerstände oder einfach mehrere Teile"""
    if len(parts) == 2 and sorted(map(len, parts)) == [2, 3]:
        led, three = sorted(parts, key=len)
        for b, c, e in permutations(three):
            if {w for w in ways if w[0] in three} == {(b, c), (b, e)}:
                a, k = next(w for w in sorted(ways) if w[0] in led)
                return coupler(t, a, k, [(c, e)], b) if (k, a) not in ways else None
    if any(len(p) != 2 for p in parts):
        return None
    seen = [(p, t.show_two(*p)) for p in parts]
    legs = {k: name for _, r in seen for k, name in r['pins'].items()}
    if all(r['title'] == 'Widerstand' for _, r in seen):
        values = [r['result']['value'] for _, r in seen]
        rows = [(f'R{n}', 'ok', f"{number(v, 'Ω')} bei Kontakt {p[0]} – {p[1]}") for n, (v, (p, _)) in enumerate(zip(values, seen), 1)]
        same = max(values) < 1.1*min(values)
        return dict(result('ok', f"Netzwerk {len(values)} × {number(sorted(values)[len(values)//2], 'Ω')}, einzeln" if same and len(values) > 2 else f'{len(values)} einzelne Widerstände', rows), pins=legs)
    return dict(result('ok', f'{len(seen)} einzelne Bauteile', [(f'Kontakt {p[0]} – {p[1]}', r['signal'], r['title']+(f", {r['rows'][0][2]}" if r['title'] in ('Widerstand', 'Kondensator', 'Spule') else '')) for p, r in seen]), pins=legs)


# ---- Eine Diode genauer ----
def diode(t, r):
    """Schottky, Germanium und Fotodiode. Bei 0,1 mA hat eine BAT85 höchstens 0,24 V, eine Siliziumdiode rund 0,5 V"""
    by = {n: k for k, n in r['pins'].items()}
    a, k = by['Anode'], by['Kathode']
    points = sorted((i, u) for area, mvs in ((3, (1500, TOP)), (2, (500, 800, 1200, 2000, 3000, TOP)), (1, (700, 1000, 1500, 2500, TOP))) for u, i in (drop(t, a, k, area, mv) for mv in mvs) if i > 1e-3)

    def at(want):
        for (i1, u1), (i2, u2) in zip(points, points[1:]):
            if i1 <= want <= i2:
                return u1+(u2-u1)*math.log(want/i1)/math.log(i2/i1) if i2 > i1 else u1
        return points[-1][1]
    low, slope = at(.1), at(5)-at(.5)
    if low < .35:
        # eine Schottky-Diode steigt je Zehnerpotenz um rund 0,08 V, die Spitze einer Germaniumdiode wirkt wie ein zusätzlicher Widerstand
        title = 'Schottky-Diode' if slope < .13 else 'Germaniumdiode' if slope > .2 else 'Schottky- oder Germaniumdiode'
        back = drop(t, k, a, 3)
        rows = [('UF', 'ok', f"{number(low, 'V')} bei IF 0,1 mA"), ('UF', 'ok', f"{number(at(5), 'V')} bei IF 5 mA"), ('IR', 'normal', f"{number(back[1]/1e3, 'A') if back[1] > 5e-4 else '< 0,5 µA'} bei UR {de(back[0], 1)} V")]
        return dict(r, title=title, rows=rows, result=dict(r['result'], title=title))
    dark, bright = light(t, lambda: drop(t, k, a, 3)[1])
    if bright > dark+1e-3 and bright > 3*dark:       # 1 µA mehr
        return dict(r, title='Fotodiode', result=dict(r['result'], title='Fotodiode'), rows=r['rows']+[('I dunkel', 'ok', number(dark/1e3, 'A') if dark > 5e-4 else '< 0,5 µA'), ('I hell', 'ok', number(bright/1e3, 'A'))])
    return r


# ---- Licht ----
def light(t, measure):
    """Dasselbe ohne und mit dem Licht des Rings. Ein Fotowiderstand braucht dafür ein wenig Zeit"""
    t.ask('licht 0 0')
    measure()
    dark = measure()
    t.ask(SPOT)
    try:
        for _ in range(6):
            bright = measure()
    finally:
        t.ask('licht 0 0')
    return dark, bright


def ldr(t, r):
    """Widerstand, der mit Licht kleiner wird"""
    a, b = sorted(r['pins'])
    if r['result']['value'] < 200:
        return r
    dark, bright = light(t, lambda: ohm(t, a, b))
    if bright > .8*dark or math.isinf(dark):
        return r
    m = bauteile.judge_ldr(dict(dark=dark, light=bright))
    return dict(m, pins=r['pins'])


def hidden(t):
    """Im Dunkeln leitet nichts. Mit Licht vielleicht ein Fototransistor"""
    t.ask(SPOT)
    try:
        ways = t.scan()
        if len({k for w in ways for k in w}) != 2:
            return None
        (c, e), i = max(((w, drop(t, *w, 2)[1]) for w in sorted(ways)), key=lambda x: x[1])
    finally:
        t.ask('licht 0 0')
    dark = drop(t, c, e, 2)[1]
    if i < 5*dark:
        return None
    return dict(result('ok', 'Fototransistor', [('I dunkel', 'ok', number(dark/1e3, 'A') if dark > 5e-3 else '< 5 µA'), ('I hell', 'ok', number(i/1e3, 'A')), ('Hinweis', 'normal', 'Der Strom hängt vom Licht des Rings und vom Abstand ab')]), pins={c: 'Kollektor', e: 'Emitter'})


# ---- Optokoppler ----
def coupler(t, a, k, outs, base=None):
    """LED zwischen a und k. outs: mögliche Paare für den Ausgang. Die Kathode liegt fest auf Masse, damit der Rückweg für den Ausgang frei ist"""
    down = dict(dig={k}) if k in geraet.DIGITAL else dict(minus={k}) if k in geraet.MINUS else None
    if not down:
        return None
    best = None
    for c, e in outs:
        t.put(a=c, b=e, d=a, bereich=2, wahl=0, **down)
        off, on = t.series([(TOP, 0), (TOP, TOP)], ((0, 'MESS_B'), (a, 'C'), (0, 'DAC_B')), wait=2000)
        flow, led = (on[0]-off[0])/t.ohm[2]*1e3, (on[2]-t.gap-on[1])/10
        if flow > .01 and (best is None or flow > best[0]):
            best = flow, led, on[1], c, e
    t.off()
    if not best:
        return None
    flow, led, volt, c, e = best
    given = f"IF {number(led/1e3, 'A')}"
    full = flow > .9*TOP/(t.ohm[2]+300)              # der Ausgang ist ganz offen, mehr Strom geht nicht durch den Rückweg
    return dict(result('ok', 'Optokoppler', [('UF', 'ok', f'{de(volt)} V bei {given}'), ('CTR', 'ok', f"{'> ' if full else ''}{flow/led*100:.0f} % bei {given}"), ('Hinweis', 'normal', 'Dieser Test sagt nichts darüber, wie viel Spannung er sicher trennt')]),
                pins={a: 'Anode', k: 'Kathode', c: 'Kollektor', e: 'Emitter', **({base: 'Basis'} if base else {})})


def opposite(a, k):
    """Beim vierbeinigen Optokoppler liegt der Ausgang gegenüber, im Sockel ist das Kontakt 33 minus k"""
    c, e = 33-a, 33-k
    return [(c, e), (e, c)]


# ---- Drei Beine ----
def reference(t, used, ways):
    """TL431 und Verwandte: Sobald der Eingang die Referenz erreicht, steigt der Strom steil. Ein MOSFET braucht dafür viel mehr Unterschied"""
    for a, k in sorted(ways):
        if (k, a) in ways:
            continue
        for ref in [x for x in used if x not in (a, k)]:
            got = t.three(k, a, ref, [(TOP, mv) for mv in range(1100, 3700, 100)])
            most = max(p[3] for p in got)
            on = [(vd-vb, i) for _, vb, vd, i, _, _ in got if .5 < i < .85*most]      # darüber geht nicht mehr Strom durch, dann steigt nur noch die Spannung
            if len(on) < 3 or got[0][3] > .5:
                continue
            volts = [u for u, _ in on]
            mid = sum(volts)/len(volts)
            for name, low, high in (('TL431', 2.44, 2.55), ('TLV431', 1.21, 1.27)):
                if max(volts)-min(volts) < .03 and low < mid < high and on[-1][1] > 1.5*on[0][1]:
                    return dict(result('ok', f'Einstellbare Referenz, wie {name}', [('UREF', 'ok', f'{de(mid, 3)} V')]), pins={ref: 'Referenz', a: 'Anode', k: 'Kathode'})
    return None


def biased(t, used, ways):
    """Transistor mit eingebauten Widerständen: Basis und Emitter leiten dadurch in beide Richtungen, zum Kollektor führt die Diode"""
    for sign in (1, -1):
        turn = lambda pairs: {(b, a) for a, b in pairs} if sign < 0 else set(pairs)
        for b, c, e in permutations(used):
            if ways != turn([(b, c), (b, e), (e, b), (e, c)]):
                continue
            high, low = (c, e) if sign > 0 else (e, c)
            (va, vb, vd, i, own, _), = t.three(high, low, b, [(TOP, TOP if sign > 0 else 0)])
            flow = i-own if sign > 0 else i
            if flow < 1:
                continue
            uce, ube, kind = va-vb, vd-vb if sign > 0 else va-vd, 'NPN' if sign > 0 else 'PNP'
            pins = {b: 'Basis', c: 'Kollektor', e: 'Emitter'}
            pts = t.three(high, low, b, [(TOP, x if sign > 0 else TOP-x) for x in (3400, TOP)])
            (v1, i1), (v2, i2) = (((p[2]-p[1] if sign > 0 else p[0]-p[2]), abs(p[4])) for p in pts)
            first = (v2-v1)/(i2-i1)*1e3 if i2 > i1 else 0      # mehr Strom in die Basis: Eine Diode bleibt fast gleich, ein Widerstand nicht
            t.off()
            both = ohm(t, *((e, b) if sign > 0 else (b, e)))      # die Strecke Basis–Emitter sperrt dabei, es bleiben die Widerstände
            through = drop(t, *((e, c) if sign > 0 else (c, e)))      # eingebaute Diode?
            body = [('UF', 'ok', f"{number(through[0], 'V')} bei Diode Emitter – Kollektor")] if through[1] > 3 else []
            if uce > .5 and ube > 1 and (body or first < 800):
                return dict(result('ok', 'Darlington '+kind, [('UBE', 'ok', f'{de(ube)} V'), ('UCE(sat)', 'ok', f"{de(uce)} V bei IC {number(flow/1e3, 'A')}"), ('RBE', 'ok', number(both, 'Ω')), *body, ('Hinweis', 'normal', 'Durch die eingebauten Widerstände lässt sich die Verstärkung bei so kleinem Strom nicht messen')]), pins=pins)
            sat = ('UCE(sat)', 'ok', f"{number(uce, 'V')} bei IC {number(flow/1e3, 'A')}")
            if first > 800 and not body:
                return dict(result('ok', 'Digitaltransistor '+kind, [('R1', 'ok', f"ca. {number(first, 'Ω')} bei Basis"), ('R2', 'ok', f"ca. {number(max(both-first, 0), 'Ω')} bei Basis – Emitter"), *([sat] if uce < .5 else [])]), pins=pins)
            return dict(result('ok', f'Transistor {kind} mit Widerstand', [('UBE', 'ok', f'{de(ube)} V'), sat, ('RBE', 'ok', number(both, 'Ω')), *body]), pins=pins)
    return None


def darlington(t, by, sign):
    """Darlington ohne eingebaute Widerstände: Zwei Strecken Basis–Emitter hintereinander, und ganz schaltet er nie durch"""
    b, c, e = (by[n] for n in ('Basis', 'Kollektor', 'Emitter'))
    high, low = (c, e) if sign > 0 else (e, c)
    (va, vb, vd, _, _, _), = t.three(high, low, b, [(TOP, TOP if sign > 0 else 0)])
    if va-vb < .5 or (vd-vb if sign > 0 else va-vd) < 1:
        return None
    sat, best, lines = va-vb, None, {}
    for ib in (.5, 1, 2):
        run = t.three(high, low, b, [(v, v) for v in range(0, TOP+1, 455)], passes=6, want=steer(sign*ib/1e3))
        line = [(round(p[0]-p[1], 4), round(max(0, p[3]-(p[4] if sign > 0 else 0)), 5)) for p in run if abs(abs(p[4])*1e3-ib) < .15*ib+.05]
        if len(line) > 3:
            lines[f'{de(ib, 1)} µA'] = sorted(line)
        va, vb, vd, i, own, _ = run[-1]
        if best is None and abs(abs(own)*1e3-ib) < .3*ib:
            best = (i-max(own, 0))/abs(own), va-vb, vd-vb if sign > 0 else va-vd, abs(own)
    if best:
        gain, uce, ube, own = best
        rows = [('hFE', 'ok', f"{'> ' if uce < 1.2 else ''}{gain:.0f} bei IB {number(own/1e3, 'A')}"), ('UBE', 'ok', f'{de(ube)} V')]
    else:
        rows = [('hFE', 'normal', 'zu groß')]        # so kleine Ströme in die Basis lassen sich nicht einstellen
    return dict(result('ok', 'Darlington '+('NPN' if sign > 0 else 'PNP'), rows+[ ('UCE(sat)', 'normal', f"{de(sat)} V")],
                       [chart('Ausgang: IC über UCE, je Basisstrom eine Kurve', ('UCE', 'V'), ('IC', 'mA'), lines)] if lines else []), pins={b: 'Basis', c: 'Kollektor', e: 'Emitter'})


def leaky(t, used, ways):
    """P-Kanal-JFET, und Germaniumtransistoren, die auch ohne Basisstrom ein wenig leiten. Beide zeigen dieselben Wege"""
    for sign in (1, -1):
        for g, a, b in permutations(used):
            base = {(g, a), (g, b)} if sign > 0 else {(a, g), (b, g)}
            if a > b or not base < ways or not ways-base <= {(a, b), (b, a)}:
                continue
            m = (t.jfet(g, a, b) if sign > 0 else pjfet(t, g, a, b)) if len(ways) == 4 else dict(top=0)
            if m['top'] > .1:                        # bei UGS 0 V fließt richtig Strom: JFET
                return dict(bauteile.judge_jfet(m), pins={g: 'Gate', a: 'D oder S', b: 'D oder S'})
            gain = {}
            for c, e in ((a, b), (b, a)):
                high, low = (c, e) if sign > 0 else (e, c)
                if drop(t, high, low, 2)[1] > .6:    # leitet ohne Basisstrom schon voll: falsche Belegung
                    continue
                one, two = (t.three(high, low, g, [(TOP, 1000 if sign > 0 else 3000)], passes=4, want=steer(sign*ib))[0] for ib in (.005, .015))
                if one[3] > 3:                       # schon ganz offen: sehr große Verstärkung
                    return darlington(t, {'Basis': g, 'Kollektor': c, 'Emitter': e}, sign)
                rise = abs(two[4])-abs(one[4])
                gain[c, e] = (two[3]-one[3])/rise-(1 if sign > 0 else 0) if rise > .003 else 0
            (c, e), most = max(gain.items(), key=lambda x: x[1]) if gain else ((a, b), 0)
            if most > 10:
                return germanium(t, g, c, e, sign, most)
    return None


def germanium(t, b, c, e, sign, gain):
    high, low = (c, e) if sign > 0 else (e, c)
    (va, vb, vd, _, _, _), = t.three(high, low, b, [(TOP, 1000 if sign > 0 else 3000)], passes=4, want=steer(sign*.015))
    leak, ube = drop(t, high, low, 2)[1], vd-vb if sign > 0 else va-vd
    return dict(result('ok', f"Transistor {'NPN' if sign > 0 else 'PNP'}{', Germanium' if ube < .45 else ''}", [('hFE', 'ok', f'{gain:.0f} bei IB 15 µA'), ('UBE', 'ok', number(ube, 'V')), ('ICEO', 'normal', number(leak/1e3, 'A') if leak > 5e-3 else '< 5 µA')]), pins={b: 'Basis', c: 'Kollektor', e: 'Emitter'})


def pjfet(t, g, a, b):
    """Wie Tester.jfet(), aber umgepolt: a ist die Source an Plus, das Gate liegt darüber"""
    line = t.three(a, b, g, [(v, v) for v in range(0, TOP+1, 273)], passes=4, want=lambda _, p: p[0]*1e3)
    points = []
    for push in (TOP, 3300, 2600):
        for va, vb, vg, i, _, _ in t.three(a, b, g, [(push, v) for v in range(push-600, TOP+1, 100)]):
            if vg >= va and va-vb > 1.5:
                points.append((round(va-vg, 4), round(max(0, i), 6)))
    t.off()
    line = [(round(max(0, p[0]-p[1]), 4), round(max(0, p[3]), 5)) for p in line]
    return dict(top=line[-1][1], line=line, transfer=sorted(points), sign=-1)


def depletion(t, g, a, b):
    """Selbstleitender MOSFET: leitet ohne Gatespannung, mit weniger als der Source am Gate schwächer. Das Gate ist isoliert"""
    look = lambda d, s: t.three(d, s, g, [(TOP, 0), (TOP, TOP), (TOP, 0)], area=2)
    seen = [(look(d, s), d, s) for d, s in ((a, b), (b, a))]
    (low, full, again), a, b = min(seen, key=lambda x: x[0][0][3])      # andersherum hilft die eingebaute Diode mit, dann fließt mehr
    if low[3] < .02 or full[3] < 1.15*max(low[3], again[3]) or max(abs(low[4]), abs(full[4])) > 1e-3:
        return None
    # In einer großen Spule steigt der Strom auch, aber von selbst: Er fällt nicht wieder, wenn das Gate zurückgeht
    r = bauteile.judge_jfet(dict(t.jfet(g, a, b), name='MOSFET N-Kanal, selbstleitend'))
    return dict(r, pins={g: 'Gate', a: 'Drain', b: 'Source'})


def stiff(t, g, p, m):
    """MOSFET mit so hoher Schwelle, dass 4,1 V am Gate nicht reichen. p nach m leitet die eingebaute Diode. Das Gate kommt dafür fest an 5 V oder an Masse"""
    t.put(a=m, b=p, d=g, bereich=1, wahl=0)          # N-Kanal: Drain an Plus, Source am Rückweg
    if g in geraet.PLUS:
        t.ask(f'dac {TOP} 0')
        off = t.look('MESS_B')[0]
        t.put(a=m, b=p, plus={g}, volt=50, bereich=1, wahl=0)
        t.ask(f'dac {TOP} -1')
        on = t.look('MESS_B')[0]
        t.off()
        if on > .02 and on > 20*max(off, 0):         # über 0,2 mA
            return dict(result('ok', 'MOSFET N-Kanal', [('UGS(th)', 'ok', 'etwa 4 bis 5 V, schaltet erst mit 5 V am Gate')]), pins={g: 'Gate', m: 'Drain', p: 'Source'})
    if m in geraet.PLUS and g in geraet.MINUS:      # P-Kanal: Source fest an 5 V, Gate auf Masse
        t.put(plus={m}, volt=50, b=p, d=g, bereich=1, wahl=0)
        t.ask(f'dac 0 {TOP}')
        off = t.look('MESS_B')[0]
        t.put(plus={m}, volt=50, b=p, minus={g}, bereich=1, wahl=0)
        on = t.look('MESS_B')[0]
        t.off()
        if on > .02 and on > 20*max(off, 0):
            return dict(result('ok', 'MOSFET P-Kanal', [('UGS(th)', 'ok', 'etwa −4 bis −5 V, schaltet erst mit 5 V')]), pins={g: 'Gate', m: 'Source', p: 'Drain'})
    t.off()
    return None


def igbt(m):
    """Ein MOSFET ist eingeschaltet ein Widerstand. Beim IGBT fließt unter rund 0,5 V fast nichts, auch bei voller Steuerung"""
    if m['sign'] < 0 or m['start'] is None or m['full'][0] < .5 or not m['lines']:
        return None
    line = max(m['lines'].values(), key=lambda ps: ps[-1][1])
    most = max(i for _, i in line)
    low = [i for u, i in line if .1 < u < .4]
    if not low or max(low) > .05*most or m['full'][1] < 3:
        return None
    return result('ok', 'IGBT', [('UGE(th)', 'ok', f"{de(m['start'])} V bei IC 250 µA"), ('UCE(sat)', 'ok', f"{de(m['full'][0])} V bei UGE {de(m['most'], 1)} V, IC {de(m['full'][1], 0)} mA"), *([('UF', 'ok', number(m['body'], 'V'))] if m['body'] < 1.2 else [])],
                  [chart('Ausgang: IC über UCE, je UGE eine Kurve', ('UCE', 'V'), ('IC', 'mA'), m['lines'])])
