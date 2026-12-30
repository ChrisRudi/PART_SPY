"""Bauteile, die mehr brauchen als eine Kurve: MOSFET, JFET, Darlington, Thyristor, Triac, Diac, Z-Diode bis 36 V, Spannungsregler, Optokoppler …

Jede Art hat drei Teile: ein simuliertes Bauteil, eine Messung in den Grenzen der Schaltung und ein Urteil. Das Urteil kennt nur die Messwerte.
Die Werte der Bauteile sind typisch zum Zeigen, keine Datenblattwerte. Ströme in mA, Spannungen in V, beim P-Kanal Beträge.
"""
import math

import geraet
from auswertung import number
from quelle import DRIVE, PATH

GATE = 4.1                                           # höchste Steuerspannung, über 10 kΩ
SUPPLY, LIMIT = 5, 110                               # Versorgung mit Strombegrenzer
HIGH, HIGH_MA, WATT = geraet.HIGH_TEST, 20, .3       # hohe Spannung; darüber hört die Messung auf, damit nichts heiß wird
PUSH, PULL = 12, 22                                  # so viel Strom gibt es für das Gate eines Triacs, je nach Richtung
STATES = {'gut': 'In Ordnung', 'defekt': 'Defekt'}


def solve(current, drive, ohm=PATH):
    """Arbeitspunkt an einem Vorwiderstand: (Spannung am Bauteil, Strom)"""
    low, high = 0., drive
    for _ in range(40):
        mid = (low+high)/2
        low, high = (low, mid) if current(mid) > (drive-mid)/ohm*1e3 else (mid, high)
    return low, (drive-low)/ohm*1e3


def curve(current, steps=30):
    return [(round(u, 4), round(max(0, i), 5)) for u, i in (solve(current, DRIVE*k/steps) for k in range(steps+1))]


def chart(title, x, y, lines):
    """x, y: (Name, Einheit); lines: Name -> Punkte"""
    return dict(title=title, x=x, y=y, lines=[dict(name=n, points=p) for n, p in lines.items()])


de = lambda v, n=2: f'{v:.{n}f}'.replace('.', ',')
NO_MAINS = ('Hinweis', 'normal', 'Dieser Test sagt nichts darüber, ob das Teil 230 V sicher sperrt')
result = lambda signal, title, rows, charts=(): dict(signal=signal, title=title, rows=rows, charts=list(charts))


# ---- MOSFET ----
def mosfet(spec, state):
    """spec: Vorzeichen, Schwelle in V, Steilheit in A/V², Widerstand in Ohm"""
    sign, start, steep, ohm = spec

    def current(gate, u):
        if state == 'defekt':                        # Gate durchgeschlagen, der häufigste Fehler
            return u/20*1e3
        over = .08*math.log1p(math.exp(min((gate-start)/.08, 500)))
        low, high = 0., u
        for _ in range(30):                          # innerer Widerstand liegt in Reihe
            inner = (low+high)/2
            i = steep*(over-inner/2)*inner if inner < over else steep/2*over**2
            low, high = (low, inner) if inner+i*ohm > u else (inner, high)
        return i*1e3

    most = GATE if sign > 0 else SUPPLY              # P-Kanal: Gate liegt beim Einschalten ganz auf Minus
    drop = lambda gate: solve(lambda u: max(current(gate, u), u/1e6), SUPPLY, SUPPLY/LIMIT*1e3)
    m = dict(sign=sign, leak=GATE/1.005e4*1e3 if state == 'defekt' else 0., body=.02 if state == 'defekt' else .62, most=most, weak=drop(3.3), full=drop(most), high=None, start=None, lines={})
    if sign > 0:
        m['high'] = solve(lambda u: current(10, u), DRIVE)        # 10 V am Gate, nur an Kontakt 1 bis 4
    gates = [k/200 for k in range(int(GATE*200)+1)]
    m['start'] = next((g for g in gates if current(g, g or .01) >= .25), None)
    m['transfer'] = [(g, round(solve(lambda u: current(g, u), DRIVE)[1], 5)) for g in gates[::4]]
    for want in (1, 3, 6, 10):
        g = next((g for g in gates if current(g, 2) >= want), None)
        if g is not None:
            m['lines'][f'{de(g)} V'] = curve(lambda u: current(g, u))
    return m


def judge_mosfet(m):
    kind = 'N-Kanal' if m['sign'] > 0 else 'P-Kanal'
    if m['leak'] > 1e-3:
        return result('defekt', 'MOSFET defekt', [('IGSS', 'defekt', number(m['leak']/1e3, 'A')), ('Hinweis', 'defekt', 'Gate nicht isoliert, leitet auch ohne Ansteuerung')])
    ohm = lambda p: number(p[0]/p[1]*1e3, 'Ω') if p[0]/p[1] > 5e-5 else '< 50 mΩ'      # der Übergang im Sockel zählt mit
    easy, minus, full = m['weak'][0] < .2, '' if m['sign'] > 0 else '−', m['full'][0] < .5
    most = f"UGS {minus}{de(m['most'], 1)} V"
    rows = [('UGS(th)', 'ok', f"{minus}{de(m['start'])} V bei ID 250 µA") if m['start'] else ('UGS(th)', 'teil', f"{'über' if m['sign'] > 0 else 'unter'} {minus}{de(max(m['most'], 0), 1)} V bei ID 250 µA"),
            ('RDS(on)', 'ok', f"{ohm(m['full'])} bei {most}, ID {de(m['full'][1], 0)} mA") if full else ('RDS(on)', 'teil', f'nicht offen bei {most}')]
    if m['high']:
        rows.append(('RDS(on)', 'ok', f"{ohm(m['high'])} bei UGS 10 V, ID {de(m['high'][1], 0)} mA"))
    rows += [('UF', 'ok', number(m['body'], 'V')), ('IGSS', 'ok', '< 1 µA'), ('Logikpegel', 'ok' if easy else 'normal', f"{'ja' if easy else 'nein'} bei UGS {minus}3,3 V")]
    return result('ok', f'MOSFET {kind}', rows, [chart('Ausgang: ID über UDS, je UGS eine Kurve', ('UDS', 'V'), ('ID', 'mA'), m['lines']), chart('Steuerung: ID über UGS', ('UGS', 'V'), ('ID', 'mA'), {'': m['transfer']})])


# ---- JFET ----
def jfet(spec, state):
    """spec: Strom bei UGS = 0 in mA, Abschnürspannung in V (Betrag). Negative UGS entsteht, weil der Rückweg die Source anhebt"""
    top, pinch = spec

    def current(gate, u):
        if state == 'defekt':
            return 0.
        over = max(0., min(gate, 0)+pinch)
        return top/pinch**2*(over**2 if u > over else (2*over-u)*u)

    points = []
    for back in (100, 3300, 100000):                 # die drei Messbereiche im Rückweg
        for k in range(21):
            low, high = 0., DRIVE/(PATH+back)*1e3
            for _ in range(40):
                i = (low+high)/2
                low, high = (low, i) if i > current(k/20-i*back/1e3, max(0, DRIVE-i*(PATH+back)/1e3)) else (i, high)
            gate, u = k/20-low*back/1e3, DRIVE-low*(PATH+back)/1e3
            if gate <= 0 and u > 1.5:
                points.append((round(gate, 4), round(low, 6)))
    return dict(top=solve(lambda u: current(0, u), DRIVE)[1] if state == 'gut' else 0., line=curve(lambda u: current(0, u)), transfer=sorted(points))


def judge_jfet(m):
    if m['top'] < .01:
        return result('defekt', 'JFET defekt', [('IDSS', 'defekt', '< 10 µA bei UGS 0 V')])
    good = [(g, math.sqrt(i)) for g, i in m['transfer'] if i > 1e-3]
    if len(good) < 2 or good[0][1] == good[-1][1]:    # schließt schon knapp unter 0 V ganz
        good = [(-.1, 0.), (0., math.sqrt(m['top']))]
    (g1, r1), (g2, r2) = good[0], good[-1]            # die Wurzel des Stroms ist fast eine Gerade
    pinch = g1-r1*(g2-g1)/(r2-r1)
    up = m.get('sign', 1) > 0
    full = m['line'][-1][0] < 1.5                    # mehr Strom gibt der Vorwiderstand nicht her
    name = m.get('name') or ('JFET N-Kanal' if up else 'JFET P-Kanal')
    return result('ok', name, [('IDSS', 'ok', ('> ' if full else '')+number(m['top']/1e3, 'A')+' bei UGS 0 V'), ('UGS(off)', 'ok', f"ca. {'−' if up else ''}{de(-pinch, 1)} V"),
                  *([] if m.get('name') else [('Hinweis', 'normal', 'Drain und Source sind elektrisch gleich')])],
                  [chart('Ausgang: ID über UDS bei UGS = 0', ('UDS', 'V'), ('ID', 'mA'), {'': m['line']}), chart('Steuerung: ID über UGS', ('UGS', 'V'), ('ID', 'mA'), {'': m['transfer']})])


# ---- Darlington ----
def darlington(spec, state):
    gain = 60 if state == 'defekt' else spec
    current = lambda ib, u: 0. if u < .6 else gain*ib/1e3*(1-math.exp(-(u-.6)/.05))
    lines = {f'{de(ib, 1)} µA': curve(lambda u: current(ib, u)) for ib in (.5, 1, 1.5, 2)}
    return dict(ib=1., ic=solve(lambda u: current(1, u), DRIVE)[1], ube=1.24, low=solve(lambda u: current(100, u), DRIVE)[0], lines=lines)


def judge_darlington(m):
    gain = m['ic']/m['ib']*1e3
    good = gain > 1000 and m['ube'] > 1
    return result('ok' if good else 'defekt', 'Darlington NPN' if good else 'Verstärkt zu wenig',
                  [('hFE', 'ok' if good else 'defekt', f"{gain:.0f} bei IB {number(m['ib']/1e6, 'A')}"), *([] if not good else [('UBE', 'ok', f"{de(m['ube'])} V"), ('UCE(sat)', 'normal', f"{de(m['low'])} V bei IB 100 µA")])],
                  [chart('Ausgang: IC über UCE, je Basisstrom eine Kurve', ('UCE', 'V'), ('IC', 'mA'), m['lines'])] if good else [])


# ---- Thyristor und Triac ----
def thyristor(spec, state):
    """spec: Zündstrom vorwärts, rückwärts (None = sperrt), Haltestrom"""
    forward, back, hold = spec
    if state == 'defekt':
        return dict(blocks=(LIMIT, LIMIT), gate=0., back=False, stays=True, hold=None, on=.02)
    fires = forward <= PUSH
    return dict(blocks=(0., 0.), gate=forward if fires else None, back=back is not None and back <= PULL, stays=fires and hold < LIMIT, hold=hold if fires and hold < DRIVE/PATH*1e3-3 else None, on=.95 if fires else None)


def judge_thyristor(m):
    if max(m['blocks']) > .1:
        return result('defekt', 'Sperrt nicht', [('I', 'defekt', number(max(m['blocks'])/1e3, 'A')+' bei IG 0 A'), ('Hinweis', 'defekt', 'leitet ohne Zündung, vermutlich durchlegiert')])
    if m['gate'] is None and not m['back']:
        return result('teil', 'Zündet nicht', [('IGT', 'teil', f'> {PUSH} mA'), ('Hinweis', 'normal', 'Defekt oder unempfindlicher Typ, mehr Zündstrom gibt das Gerät nicht her')])
    return result('ok', 'Triac' if m['back'] else 'Thyristor', [('IGT', 'ok', number(m['gate']/1e3, 'A') if m['gate'] else f'> {PUSH} mA'), ('IH', 'ok' if m['hold'] else 'normal', number(m['hold']/1e3, 'A') if m['hold'] else 'nicht messbar'),
                  ('UT', 'ok', number(m['on'], 'V')), *([] if m['stays'] else [('Hinweis', 'teil', 'bleibt nach dem Zünden nicht an')]), NO_MAINS])


# ---- Z-Diode, Diac und Sperrspannung mit der hohen Spannung ----
def high(spec, state):
    """spec: Spannung, ab der es vorwärts und rückwärts leitet (None = sperrt), Rückfall des Diacs. Strom und Leistung sind begrenzt"""
    first, second, fall = spec
    out = []
    for limit in (first, second):
        points = []
        for k in range(HIGH*5+1):
            u = k/5
            if state == 'defekt':
                points += [(0., 0.), (.05, HIGH_MA)]
                break
            if limit is None or u < limit:
                points.append((u, 0.))
                continue
            points.append((limit, .01))
            end = limit-fall if fall else limit
            most = min(HIGH_MA, WATT/end*1e3)
            points += [(round(end+(.4 if limit > 5 else .1)*s/5, 3), round(most*s/5, 3)) for s in range(3 if fall else 1, 6)]
            break
        out.append(points)
    return dict(forward=out[0], back=out[1])


def reach(points):
    """So weit hat es wirklich gesperrt. Ohne die hohe Spannung endet die Messung bei 4 V, das ist keine Sperrspannung"""
    u = max((u for u, i in points if i < .2), default=0.)      # mA. Durch die eigenen Spannungsteiler fließen bis 0,13
    return ('ok', f'> {int(u)} V') if u > 4.5 else ('normal', f'nur bis {de(u, 1)} V geprüft')


def judge_high(m):
    ends = [p[-1] for p in (m['forward'], m['back'])]
    top = [max(u for u, _ in p) for p in (m['forward'], m['back'])]
    if any(i > 1 and u < .15 for u, i in ends):
        return result('defekt', 'Kurzschluss', [('Hinweis', 'defekt', 'leitet schon bei kleiner Spannung, 36 V blieben aus')])
    lines = {'': [(-u, -i) for u, i in reversed(m['back'])]+m['forward'][1:]}
    draw = [chart('Strom über Spannung', ('U', 'V'), ('I', 'mA'), lines)]
    leads = [i > 1 for _, i in ends]
    if all(leads) and min(top) > 5 and all(t-e[0] > 2 for t, e in zip(top, ends)):
        return result('ok' if abs(top[0]-top[1]) < 3 else 'teil', 'Diac', [('UBO', 'ok', f'{de(top[0], 1)} V'), ('UBO', 'ok', f'−{de(top[1], 1)} V'), ('UBO−U', 'ok', f'{de(top[0]-ends[0][0], 0)} V')], draw)
    if all(leads) and min(top) > 5:
        return result('ok', 'Varistor / Schutzdiode', [('UBR', 'ok', f'{de(top[0], 1)} V'), ('UBR', 'ok', f'−{de(top[1], 1)} V')], draw)
    if all(leads):
        u, i = next(p for p in (m['forward'] if ends[0] > ends[1] else m['back']) if p[1] >= min(4, max(ends)[1]))
        return result('ok', 'Z-Diode', [('UZ', 'ok', f'{de(u, 1)} V bei IZ {de(i, 0)} mA'), ('UF', 'ok', number(min(ends)[0], 'V'))], draw)
    if any(leads):
        back = reach(m['back'] if leads[0] else m['forward'])
        return result('ok' if back[0] == 'ok' else 'teil', 'Diode', [('UF', 'ok', number(ends[leads.index(True)][0], 'V')), ('UR', *back)], draw)
    far = [reach(m['forward']), reach(m['back'])]
    far = far[:1] if far[0] == far[1] else far
    return result('teil', 'Leitet nicht', [*(('UBR', 'teil', text) for _, text in far), ('Hinweis', 'normal', 'leitet in keiner Richtung')], draw)


# ---- Spannungsregler ----
def regulator(spec, state):
    """spec: Ausgang in V, nötiger Abstand in V, Eigenverbrauch in mA. Die Spannung steigt nur, bis der Ausgang 3 V lang gleich bleibt"""
    volt, gap, own = spec
    points, flat = [], 0
    for k in range((HIGH-SUPPLY)*4+1):
        u = SUPPLY+k/4
        out = u-.3 if state == 'defekt' else min(volt, max(0, u-gap))
        points.append((u, round(out, 3)))
        flat = flat+1 if len(points) > 1 and abs(out-points[-2][1]) < .02 else 0
        if flat >= 12:
            break
    return dict(points=points, own=own)


COURSE = {                                           # wie der Ausgang verläuft, wenn er nicht fest steht
    'kurz': ('teil', 'Messung unvollständig', 'zu früh zu Ende, Kontakt prüfen und noch einmal messen'),
    'grenze': ('teil', 'Messung unvollständig', 'Strom oder Leistung war zu groß, darum früher aufgehört'),
    'aus': ('defekt', 'Kein Ausgang', 'Ausgang bleibt bei 0 V. Defekt, falsch gesteckt oder schlechter Kontakt'),
    'faellt': ('defekt', 'Regelt nicht', 'Ausgang bricht ein, während der Eingang steigt'),
    'schwankt': ('teil', 'Regelt nicht stabil', 'Ausgang schwankt. Schlechter Kontakt, fehlende Kondensatoren oder defekt'),
    'folgt': ('defekt', 'Regelt nicht', 'Ausgang steigt mit dem Eingang mit'),
    'steigt': ('teil', 'Regelt nicht stabil', 'Ausgang wird bis zum Schluss nicht gleichmäßig')}


def course(points, far=12, most=None):
    """Verlauf des Ausgangs. 'fest': über die letzten far Punkte überall gleich, nicht nur am Anfang und am Ende"""
    if len(points) < far:
        return 'kurz'
    volts = [v for _, v in points]
    last = volts[-far:]
    if min(last) > .5 and max(last)-min(last) < .1:
        return 'fest'
    if max(volts) < .5:
        return 'aus'
    peak = volts.index(max(volts))
    up, down = volts[:peak+1], volts[peak:]
    if any(a-b > .1 for a, b in zip(up, up[1:])) or any(b-a > .1 for a, b in zip(down, down[1:])):
        return 'schwankt'
    if max(volts)-volts[-1] > .1:
        return 'faellt'
    if most and points[-1][0] < .9*most:
        return 'grenze'
    return 'folgt' if last[-1]-last[0] > .5*(points[-1][0]-points[-far][0]) else 'steigt'


def judge_regulator(m):
    draw = [chart('Ausgang über Eingang', ('Eingang', 'V'), ('Ausgang', 'V'), {'': m['points']})]
    seen = course(m['points'], m.get('far', 12), m.get('most'))
    if seen != 'fest':
        signal, title, why = COURSE[seen]
        return dict(result(signal, title, [('Hinweis', signal, why)], draw), verlauf=seen)
    out = m['points'][-1][1]
    norm = min((1.8, 2.5, 3.3, 5, 6, 8, 9, 10, 12, 15, 18, 24), key=lambda n: abs(n-out))
    start = next(u for u, v in m['points'] if v > .98*out)
    good = abs(out/norm-1) < .05
    return result('ok' if good else 'teil', f'Spannungsregler {de(norm, 1).replace(",0", "")} V' if good else 'Spannungsregler, ungewöhnlicher Wert',
                  [('UA', 'ok' if good else 'teil', f'{de(out)} V'), ('UE(min)', 'ok', f'{de(start, 1)} V' if start > SUPPLY else f'< {SUPPLY} V'), ('IQ', 'normal', number(m['own']/1e3, 'A')),
                   ('Hinweis', 'normal', 'Ohne Kondensatoren kann ein echter Regler schwingen')], draw)


# ---- Optokoppler ----
def coupler(spec, state):
    led = 5.
    return dict(volt=1.15, led=led, dark=0., bright=0. if state == 'defekt' else spec*led)


def judge_coupler(m):
    rate = m['bright']/m['led']*100
    return result('ok' if rate > 20 else 'defekt', 'Optokoppler' if rate > 20 else 'Optokoppler überträgt nicht', [('UF', 'ok', f"{de(m['volt'])} V bei IF {de(m['led'], 0)} mA"),
                  ('CTR', 'ok' if rate > 20 else 'defekt', f"{rate:.0f} % bei IF {de(m['led'], 0)} mA"), ('Hinweis', 'normal', 'Dieser Test sagt nichts darüber, wie viel Spannung er sicher trennt')])


# ---- Brückengleichrichter: Beine finden, nur aus den leitenden Richtungen ----
def bridge(spec, state):
    ways = {('−', '~'), ('−', '≈'), ('~', '+'), ('≈', '+'), ('−', '+')}
    if state == 'defekt':
        ways -= {('~', '+')}
    return dict(ways={(spec.index(a)+1, spec.index(b)+1): 1.3 if (a, b) == ('−', '+') else .65 for a, b in ways})


def judge_bridge(m):
    into, out = {a for a, _ in m['ways']}, {b for _, b in m['ways']}
    plus, minus = out-into, into-out
    one = [u for u in m['ways'].values() if u < 1]
    rows = [('UF', 'ok', f'{de(max(one))} V')] if one else []
    if len(m['ways']) != 5 or len(plus) != 1 or len(minus) != 1:
        return result('defekt', 'Gleichrichter defekt', rows+[('Dioden', 'defekt', f'{len(one)} von 4 in Ordnung')])
    return result('ok', 'Brückengleichrichter', rows)


# ---- Potentiometer ----
def pot(spec, state):
    ohm, turn = spec
    parts = (ohm*turn, ohm*(1-turn), ohm)
    return dict(ohm=(math.inf, math.inf, ohm) if state == 'defekt' else parts)


def judge_pot(m):
    a, b, both = m['ohm']                            # Kontakt 1-2, 2-3, 1-3
    if math.isinf(a+b):
        return result('defekt', 'Schleifer ohne Verbindung', [('R', 'ok', number(both, 'Ω'))])
    good = abs(a+b-both) < .03*both
    return result('ok' if good else 'teil', 'Potentiometer' if good else 'Nicht erkannt', [('R', 'ok', number(both, 'Ω')), ('Stellung', 'normal', f'{a/both*100:.0f} %'), *([] if good else [('Hinweis', 'teil', 'Die beiden Teile ergeben nicht den ganzen Widerstand')])])


# ---- Heißleiter und Kaltleiter: messen, mit den Fingern wärmen, noch einmal messen ----
def thermistor(spec, state):
    return dict(cold=spec[0], warm=spec[0] if state == 'defekt' else spec[1])


def judge_thermistor(m):
    change = m['warm']/m['cold']-1
    name = 'Heißleiter (NTC)' if change < -.1 else 'Kaltleiter (PTC)' if change > .1 else 'Ändert sich nicht'
    return result('ok' if abs(change) > .1 else 'defekt', name, [('R kalt', 'ok', number(m['cold'], 'Ω')), ('R warm', 'ok' if abs(change) > .1 else 'defekt', number(m['warm'], 'Ω')), ('Änderung', 'normal', f'{change*100:+.0f} %'.replace('-', '−'))])


# ---- Widerstandsnetzwerk mit gemeinsamem Bein 1 ----
def network(spec, state):
    return dict(ohm=[math.inf if state == 'defekt' and k == 3 else spec for k in range(8)])


def judge_network(m):
    whole = sorted(r for r in m['ohm'] if math.isfinite(r))
    middle = whole[len(whole)//2]
    rows = [(f'R{k+1}', 'ok' if abs(r/middle-1) < .05 else 'defekt', number(r, 'Ω') if math.isfinite(r) else 'keine Verbindung') for k, r in enumerate(m['ohm'])]
    bad = sum(r[1] == 'defekt' for r in rows)
    return result('teil' if bad else 'ok', f'{bad} von {len(rows)} Widerständen fehlerhaft' if bad else f"Netzwerk {len(rows)} × {number(middle, 'Ω')}", rows)


# ---- Fotowiderstand: das Licht des Geräts wird ein- und ausgeschaltet ----
def ldr(spec, state):
    return dict(dark=spec[0], light=spec[0] if state == 'defekt' else spec[1])


def judge_ldr(m):
    good = m['light'] < .8*m['dark']
    return result('ok' if good else 'defekt', 'Fotowiderstand' if good else 'Reagiert nicht auf Licht', [('R dunkel', 'ok', number(m['dark'], 'Ω')), ('R hell', 'ok' if good else 'defekt', number(m['light'], 'Ω'))])


# ---- 7-Segment-Anzeige, übliche Belegung mit zehn Beinen ----
SEGMENTS = {'a': 7, 'b': 6, 'c': 4, 'd': 2, 'e': 1, 'f': 9, 'g': 10, 'Punkt': 5}


def digit(spec, state):
    return dict(common=spec, volt={s: None if state == 'defekt' and s == 'b' else 1.85 for s in SEGMENTS})


def judge_digit(m):
    dark = [s for s, u in m['volt'].items() if u is None]
    return result('teil' if dark else 'ok', 'Segment '+', '.join(dark)+' bleibt dunkel' if dark else '7-Segment-Anzeige', [('Gemeinsam', 'normal', m['common'])]+[('UF '+s, 'defekt' if u is None else 'ok', 'leuchtet nicht' if u is None else number(u, 'V')) for s, u in m['volt'].items()])


GROUPS = {'mosfet': 'MOSFET', 'verwandt': 'Weitere Transistoren', 'thyristor': 'Thyristor / Triac', 'hoch': 'Bis 36 V', 'regler': 'Spannungsregler', 'optokoppler': 'Optokoppler', 'weitere': 'Weitere'}
KINDS = {   # Name: (Gruppe, Anzeige, Messung, Urteil, Angaben, Kontakt -> Bein)
    'n_logik': ('mosfet', 'N-Kanal, Logikpegel', mosfet, judge_mosfet, (1, 1.8, 30, .02), {4: 'Gate', 5: 'Drain', 6: 'Source'}),
    'n_normal': ('mosfet', 'N-Kanal, normal', mosfet, judge_mosfet, (1, 3.4, 20, .04), {4: 'Gate', 5: 'Drain', 6: 'Source'}),
    'n_klein': ('mosfet', 'N-Kanal, klein', mosfet, judge_mosfet, (1, 2.1, .3, 1.5), {2: 'Source', 3: 'Gate', 4: 'Drain'}),
    'p_kanal': ('mosfet', 'P-Kanal', mosfet, judge_mosfet, (-1, 3.1, 10, .1), {8: 'Gate', 9: 'Drain', 10: 'Source'}),
    'jfet': ('verwandt', 'JFET N-Kanal', jfet, judge_jfet, (6, 2.5), {1: 'Gate', 2: 'D oder S', 3: 'D oder S'}),
    'darlington': ('verwandt', 'Darlington NPN', darlington, judge_darlington, 4000, {1: 'Basis', 2: 'Kollektor', 3: 'Emitter'}),
    'thyristor': ('thyristor', 'Thyristor', thyristor, judge_thyristor, (.05, None, 2), {9: 'Kathode', 10: 'Anode', 11: 'Gate'}),
    'triac': ('thyristor', 'Triac, empfindlich', thyristor, judge_thyristor, (3, 5, 4), {9: 'MT1', 10: 'MT2', 11: 'Gate'}),
    'triac_gross': ('thyristor', 'Triac, unempfindlich', thyristor, judge_thyristor, (28, 32, 30), {9: 'MT1', 10: 'MT2', 11: 'Gate'}),
    'zener_12': ('hoch', 'Z-Diode 12 V', high, judge_high, (.72, 12, 0), {1: 'Anode', 2: 'Kathode'}),
    'zener_24': ('hoch', 'Z-Diode 24 V', high, judge_high, (.72, 24, 0), {1: 'Anode', 2: 'Kathode'}),
    'diac': ('hoch', 'Diac', high, judge_high, (32, 31.4, 7), {1: 'Bein 1', 2: 'Bein 2'}),
    'sperr': ('hoch', 'Diode in Sperrrichtung', high, judge_high, (.7, None, 0), {1: 'Anode', 2: 'Kathode'}),
    'varistor': ('hoch', 'Varistor 24 V', high, judge_high, (24, 24.3, 0), {1: 'Bein 1', 2: 'Bein 2'}),
    'regler_5': ('regler', 'Festspannung 5 V', regulator, judge_regulator, (5, 2, 4.5), {1: 'Eingang', 2: 'Masse', 3: 'Ausgang'}),
    'regler_12': ('regler', 'Festspannung 12 V', regulator, judge_regulator, (12, 2, 4.5), {1: 'Eingang', 2: 'Masse', 3: 'Ausgang'}),
    'regler_33': ('regler', 'Festspannung 3,3 V', regulator, judge_regulator, (3.3, 1.1, 5), {2: 'Masse', 3: 'Ausgang', 4: 'Eingang'}),
    'koppler': ('optokoppler', 'Mit Transistorausgang', coupler, judge_coupler, 1.2, {5: 'Anode', 6: 'Kathode', 27: 'Emitter', 28: 'Kollektor'}),
    'bruecke': ('weitere', 'Brückengleichrichter', bridge, judge_bridge, '+~≈−', {1: '+', 2: '~', 3: '~', 4: '−'}),
    'poti': ('weitere', 'Potentiometer', pot, judge_pot, (10e3, .3), {1: 'Ende', 2: 'Schleifer', 3: 'Ende'}),
    'ldr': ('weitere', 'Fotowiderstand (LDR)', ldr, judge_ldr, (180e3, 900), {1: 'Bein 1', 2: 'Bein 2'}),
    'ntc': ('weitere', 'Heißleiter (NTC)', thermistor, judge_thermistor, (10e3, 7.4e3), {1: 'Bein 1', 2: 'Bein 2'}),
    'netzwerk': ('weitere', 'Widerstandsnetzwerk', network, judge_network, 4700, {1: 'gemein', **{k: f'R{k-1}' for k in range(2, 10)}}),
    'anzeige_k': ('weitere', '7-Segment, gemeinsame Kathode', digit, judge_digit, 'Kathode', None),
    'anzeige_a': ('weitere', '7-Segment, gemeinsame Anode', digit, judge_digit, 'Anode', None),
}


def info():
    """Gruppe -> Art -> Anzeige, für die Oberfläche"""
    return {g: {k: v[1] for k, v in KINDS.items() if v[0] == g} for g in GROUPS}


def check(kind, state):
    group, _, measure, judge, spec, pins = KINDS[kind]
    STATES[state]
    if pins is None:                                 # zehn Beine: 1 bis 5 unten links, 6 bis 10 gegenüber
        names = {p: s for s, p in SEGMENTS.items()}
        pins = {p if p < 6 else p+22: names.get(p, 'gemein') for p in range(1, 11)}
    return dict(judge(measure(spec, state)), group=group, pins=pins, simulated=True)
