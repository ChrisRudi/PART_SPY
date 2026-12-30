"""Versuche, die Zeit oder mehrere Teile brauchen: Kondensator laden, Taster und Relais prellen, LED erwärmen, Optokoppler, Transistorpaare.

Jede Funktion bekommt den Tester aus echt.py und gibt ein Ergebnis wie dort zurück.
"""
import math

import auswertung
import bauteile
import geraet

number, chart, de = auswertung.number, bauteile.chart, bauteile.de
TOP = 4095                                           # mV, höchste Spannung an Leitung A
COIL = 50., 1000.                                    # Ohm. Darunter flösse mehr als 100 mA, die Schutzdioden vertragen 200 mA
LONG = 2048                                          # so viele Werte fasst eine Aufzeichnung
KT = .0253                                           # V, Temperaturspannung bei 20 °C


def result(signal, title, rows, charts=(), pins=None):
    return dict(signal=signal, title=title, rows=rows, charts=list(charts), pins=pins or {})


def record(t, count, part, plan, limit=0, wait=0):
    """Aufzeichnen und dabei schalten: (ms je Wert, Werte davor, C-D in V, zweiter Kanal in V). None, wenn sich nichts geändert hat"""
    r = t.ask(f"zeit {count} {part} {limit} {wait} {','.join(f'{k}:{what}' for k, what in plan)}".strip())
    return None if r.get('nichts') else (r['us']/1e3, r['vor'], [x/1e6-t.zero for x in r['c']], [x/1e6-t.zero for x in r['w']])


def thin(points, most=240):
    """Weniger Punkte fürs Diagramm"""
    step = max(1, len(points)//most)
    return [points[k] for k in range(0, len(points), step)]+([points[-1]] if (len(points)-1) % step else [])


def stairs(states, ms, base=0.):
    """0 und 1 je Zeitpunkt als Linie mit senkrechten Flanken"""
    out = [(0., base+states[0])]
    for k in range(1, len(states)):
        if states[k] != states[k-1]:
            out += [(round(k*ms, 3), base+states[k-1]), (round(k*ms, 3), base+states[k])]
    return out+[(round((len(states)-1)*ms, 3), base+states[-1])]


def stacked(title, signals, ms):
    """Signale übereinander. signals: (Name, Zustände), das erste steht oben"""
    return dict(chart(title, ('t', 'ms'), ('Signal', ''), {name: stairs(s, ms, 1.5*(len(signals)-1-i)) for i, (name, s) in enumerate(signals)}), signale=True)


def settled(states, ms, still):
    """Entprellen: Ein neuer Zustand gilt erst, wenn er so viele ms unverändert ist"""
    need, now, since, out = max(1, round(still/ms)), states[0], 0, []
    for k, s in enumerate(states):
        if k and s != states[k-1]:
            since = k
        if s != now and k-since+1 >= need:
            now = s
        out.append(now)
    return out



# ---- Kondensator ----
def charge(t, a, b):
    """Laden und entladen über einen Widerstand, dazu die Zeitkonstante. a bekommt Plus"""
    seen = t.two(a, b)['result']
    if seen['kind'] != 'kondensator':
        return result('teil', 'Kein Kondensator', [('Gefunden', 'teil', seen['title'])], pins={a: 'Bein 1', b: 'Bein 2'})
    farad = seen['value']
    taus = {area: farad*(t.ohm[0]+t.ohm[area]+140) for area in (1, 2, 3)}       # dazu zweimal rund 70 Ω Analogschalter
    area = min(taus, key=lambda k: abs(math.log(taus[k]/.05)))      # etwa 50 ms: gut zu sehen und schnell fertig
    tau = taus[area]
    if not 2.2e-3 < tau < 1.2:
        return result('teil', 'Dafür nicht geeignet', [('C', 'teil', number(farad, 'F')), ('Hinweis', 'normal', 'Geht mit etwa 22 nF bis 3000 µF')], pins={a: 'Bein 1', b: 'Bein 2'})
    count = 1600
    part = max(1, round(tau/100/32e-6))              # 100 Werte je Zeitkonstante
    t.begin()
    try:
        t.put(a=a, b=b, c=a, d=b, bereich=area, wahl=0)
        ms, _, volt, back = record(t, count, part, [(0, 'a0'), (400, f'a{TOP}'), (1000, 'a0')])
    finally:
        t.off()
    volt, flow = volt[400:], [w/t.ohm[area]*1e3 for w in back[400:]]
    end = sum(volt[560:600])/40
    whole = (end-volt[5])/flow[5]*1e3 if flow[5] > 1e-6 else math.inf      # die ersten Werte verschleift der Messwandler
    above = next((k for k in range(600) if volt[k] >= end*(1-math.exp(-1))), None)
    if above is None or not above:
        return result('teil', 'Lädt nicht wie ein Kondensator', [('C', 'teil', number(farad, 'F'))], pins={a: 'Plus', b: 'Minus'})
    low, high, goal = volt[above-1], volt[above], end*(1-math.exp(-1))
    real = (above-1+(goal-low)/(high-low or 1))*ms/1e3
    fall = next((k for k in range(600, 1200) if volt[k] <= end*math.exp(-1)), None)
    good = abs(real/(whole*farad)-1) < .1
    rows = [('C', 'ok', number(farad, 'F')), ('R', 'ok', f"{number(whole, 'Ω')} im Ladeweg"), ('τ', 'ok' if good else 'teil', f"{number(real, 's')}, gemessen bis 63 %"), ('R · C', 'normal', number(whole*farad, 's'))]
    if fall:
        rows.append(('Entladen', 'ok', f"{number((fall-600)*ms/1e3, 's')} bis 37 %"))
    if not good:
        rows.append(('Hinweis', 'normal', 'Zeit und R · C passen nicht zusammen: Leckstrom, oder ein Elko ist nicht formiert'))
    unit, scale = ('ms', 1.) if ms*1200 < 2000 else ('s', 1e-3)
    line = lambda ys: thin([(round(k*ms*scale, 4), round(y, 5)) for k, y in enumerate(ys)])
    return result('ok' if good else 'teil', 'Laden und Entladen', rows, [
        chart('Spannung am Kondensator', ('t', unit), ('U', 'V'), {'': line(volt)}), chart('Strom in den Kondensator', ('t', unit), ('I', 'mA'), {'': line(flow)})], {a: 'Plus', b: 'Minus'})


# ---- Prellen ----
def bounce(t, a, b, still=5, tries=8):
    """Taster: drei Signale übereinander. Wartet auf einen Druck"""
    t.begin()
    try:
        t.put(a=a, b=b, c=a, d=b, bereich=2, wahl=0)
        t.ask(f'dac {TOP} -1')
        got = None
        for _ in range(tries):
            got = record(t, LONG, 1, (), 500000, 2000)
            if got:
                break
    finally:
        t.off()
    pins = {a: 'Bein 1', b: 'Bein 2'}
    if not got:
        return result('teil', 'Kein Druck erkannt', [('Hinweis', 'normal', 'Nach „Messen“ den Taster innerhalb von 15 Sekunden drücken')], pins=pins)
    ms, lead, _, back = got
    raw = [int(w > 1.5) for w in back]
    calm = settled(raw, ms, still)
    change = [k for k in range(1, len(raw)) if raw[k] != raw[k-1]]
    if not change:
        return result('teil', 'Zu kurz', [('Hinweis', 'normal', 'Bitte noch einmal drücken')], pins=pins)
    goal = 1-raw[change[0]-1]                        # Drücken oder Loslassen, je nachdem, was zuerst kam
    hand = [int(goal if k >= change[0] else raw[0]) for k in range(len(raw))]
    edges = sum(raw[k] == goal for k in change)
    long, late = (change[-1]-change[0])*ms, next((k for k in range(len(calm)) if calm[k] == goal), None)
    calm_once = late is not None and sum(a != b for a, b in zip(calm, calm[1:])) == 1
    over = raw[-1] != goal                           # am Ende des Bildes noch nicht ruhig
    rows = [('Prellen', 'ok' if long < still else 'teil', f'länger als {de(long, 0)} ms, oder nur kurz gedrückt' if over else f'{de(long, 1)} ms'), ('Flanken', 'normal', f'{edges} statt 1'),
            ('Entprellt', 'ok' if calm_once else 'teil', f'nach {de((late-change[0])*ms, 1)} ms, Wartezeit {still} ms' if calm_once else f'nicht ruhig, Wartezeit {still} ms ist zu kurz oder das Signal zu unruhig'),
            ('Hinweis', 'normal', 'Die Betätigung ist aus der ersten Berührung geschätzt. Unterbrechungen unter 0,1 ms sieht das Gerät nicht')]
    stop = min(len(raw), max(change[-1]+round(still/ms)+lead, lead*3))
    return result('ok', 'Taster prellt' if edges > 1 or over else 'Taster prellt nicht', rows, [stacked('Betätigung, Kontakt und entprelltes Signal', [('Finger', hand[:stop]), ('Kontakt', raw[:stop]), ('ruhig', calm[:stop])], ms)], pins)


# ---- Relais ----
def relay(t, still=5, cycles=20):
    """Findet Spule und Kontakte selbst, schaltet und zählt Aussetzer"""
    t.begin()
    ways = t.scan()
    t.off()
    pairs = sorted({tuple(sorted(w)) for w in ways if (w[1], w[0]) in ways})
    none = lambda text, pins=None: result('teil', 'Relais nicht erkannt', [('Hinweis', 'normal', text)], pins=pins)
    coil = shut = None
    for p in pairs:
        r = t.two(*p)['result']
        ohm = .1 if r['kind'] == 'kurz' else r.get('value') if r['kind'] == 'widerstand' else None
        if r['kind'] == 'spule':                     # bei der Spule zählt der Draht
            ohm = r.get('ohm')
        if ohm is None:
            continue
        if ohm < 5:
            shut = p
        elif COIL[0]*.98 <= ohm <= COIL[1]*1.02:     # Spielraum für die Messung
            coil = p, ohm
        elif ohm < COIL[0]:
            return none(f"Die Spule hat nur {number(ohm, 'Ω')}. Erlaubt sind ab {COIL[0]:.0f} Ω, sonst fließt zu viel Strom", {k: 'Spule' for k in p})
    if not coil or not shut or len(pairs) != 2:
        return none('Gesucht werden eine Spule und ein geschlossener Kontakt. Nur das Relais einlegen, es braucht einen Öffner')
    (one, two), ohm = coil
    way = next(((p, m) for p, m in ((one, two), (two, one)) if p in geraet.PLUS and m in geraet.MINUS and min(p, m) > 4), None)
    if not way:
        return none('Die Spule muss an einem Kontakt mit Plus und einem mit Minus liegen, beide ab Kontakt 5. Zum Beispiel 7 und 8', {one: 'Spule', two: 'Spule'})
    plus, minus = way
    power = dict(volt=50, plus={plus}, minus={minus})
    com = no = None
    try:                                             # Spule an: Wohin schaltet der Kontakt?
        t.put(**power)
        t.look('DUT', count=200)                     # Zeit zum Anziehen
        for x in shut:
            for k in range(1, 33):
                if k in (one, two, *shut) or com:
                    continue
                t.put(a=x, b=k, bereich=2, wahl=0, **power)
                t.ask(f'dac {TOP} -1')
                if t.look('MESS_B', count=4)[0] > 2:
                    com, no = x, k
        if not com:
            t.put(a=shut[0], b=shut[1], bereich=2, wahl=0, **power)
            t.ask(f'dac {TOP} -1')
            stays = t.look('MESS_B', count=4)[0] > 2
            return result('defekt' if stays else 'teil', 'Relais zieht nicht an' if stays else 'Nur ein Öffner', [('Spule', 'ok', number(ohm, 'Ω')), ('Hinweis', 'normal', 'Der Kontakt bleibt bei 5 V geschlossen. Ist es ein 5-V-Relais?' if stays else 'Kein Schließer gefunden')], pins={plus: 'Spule', minus: 'Spule', shut[0]: 'Kontakt', shut[1]: 'Kontakt'})
        nc = shut[0]+shut[1]-com
        pins = {plus: 'Spule +', minus: 'Spule −', com: 'COM', nc: 'Öffner', no: 'Schließer'}

        def cycle(count, part, on, off):
            """Loslassen, anziehen, loslassen. Über 10 kΩ auf Masse ist der Öffner vom offenen Kontakt zu unterscheiden"""
            t.put(a=com, b=no, c=com, d=nc, bereich=2, wahl=0, **power)
            t.ask(f'dac {TOP} 0')
            ms, _, gap, back = record(t, count, part, [(0, 'm0'), (on, 'm1'), (off, 'm0')])      # danach schaltet das Board alles ab
            return ms, [int(w > 1.5) for w in back], [int(w < 1.5 and g < 1.) for w, g in zip(back, gap)]
        on, off = 760, 1400
        missed = shown = 0
        while shown < 3:                             # klemmt es gerade, noch einmal für das Bild
            ms, closes, opens = cycle(LONG, 1, on, off)
            shown += 1
            if closes[off-1] and not opens[off-1] and opens[-1]:
                break
            missed += 1
        for _ in range(cycles-shown):                      # gröber, dafür schnell
            _, made, broke = cycle(512, 4, 190, 350)
            missed += not (made[340] and not broke[340] and broke[185] and broke[-1] and not made[-1])
    finally:
        t.off()

    def switch(states, start, stop):
        """(ms bis zur ersten Berührung, Prellen in ms) nach dem Schalten bei start"""
        hits = [k for k in range(start, stop) if states[k]]
        if not hits or not states[stop-1]:
            return None
        last = max((k for k in range(hits[0], stop) if not states[k]), default=hits[0]-1)+1
        return (hits[0]-start)*ms, (last-hits[0])*ms
    pull = switch(closes, on, off)
    drop = pull and switch(opens, off, len(opens))
    good = pull and drop and not missed
    time = lambda x: f'{de(x[0], 1)} ms, prellt {de(x[1], 1)} ms' if x else 'schaltet nicht'
    rows = [('Spule', 'ok', number(ohm, 'Ω')), ('Anziehen', 'ok' if pull else 'defekt', time(pull)), ('Abfallen', 'ok' if drop else 'defekt', time(drop)),
            ('Aussetzer', 'defekt' if missed else 'ok', f'{missed} von {cycles}'),
            ('Hinweis', 'normal', 'Mit 5 V am Gerät und Freilauf über die Schutzdioden, dadurch fällt es etwas langsamer ab. Die Kontakte schalten hier nur 1 mA')]
    power_line = [int(on <= k < off) for k in range(LONG)]
    return result('ok' if good else 'defekt', 'Relais in Ordnung' if good else 'Relais mit Aussetzern' if pull and drop else 'Relais defekt', rows,
                  [stacked('Spule, Schließer und Öffner', [('Spule', power_line), ('Schließer', closes), ('Öffner', opens)], ms), stacked('Schließer entprellt', [('Kontakt', closes), ('ruhig', settled(closes, ms, still))], ms)], pins)


# ---- LED ----
def warming(t, a, b, slope=None):
    """Flussspannung bei gleichem Strom über zehn Sekunden. slope: mV je Grad aus dem Datenblatt"""
    m = t.two(a, b)
    if m['result']['kind'] not in ('led', 'diode'):
        return result('teil', 'Keine Diode gefunden', [('Gefunden', 'teil', m['result']['title'])], pins={a: 'Bein 1', b: 'Bein 2'})
    if max(m['points'], key=lambda p: abs(p[1]))[1] < 0:
        a, b = b, a
    t.begin()
    try:
        t.put(a=a, b=b, c=a, d=b, bereich=1, wahl=0)
        ms, _, volt, back = record(t, 400, 1, [(0, 'a0'), (100, f'a{TOP}')])
        start = sum(volt[106:112])/6                 # rund 0,3 ms nach dem Einschalten
        slow, _, later, flow = record(t, 200, 1500, [(0, f'a{TOP}')])
    finally:
        t.off()
    end, amp = sum(later[-5:])/5, sum(flow[-5:])/5/t.ohm[1]
    fell = (start-end)*1e3
    rows = [('UF', 'ok', f"{de(start, 3)} V kalt bei IF {number(amp, 'A')}"), ('UF warm', 'ok', f'{de(end, 3)} V nach 10 s'), ('Änderung', 'ok', f'{de(-fell, 1)} mV'.replace('-', '−'))]
    if slope:
        rows.append(('Erwärmung', 'ok', f'rund {fell/slope:.0f} °C mit {de(slope, 1)} mV je Grad'.replace('-', '−')))
    else:
        rows.append(('Hinweis', 'normal', 'Für Grad den Wert „mV je Grad“ aus dem Datenblatt der LED eintragen'))
    line = [(0., round(start*1e3, 3))]+[(round((k+.5)*slow/1e3, 3), round(v*1e3, 3)) for k, v in enumerate(later)]
    return result('ok', 'LED wird warm' if fell > .5 else 'Keine Erwärmung messbar', rows, [chart('Änderung der Flussspannung', ('t', 's'), ('ΔUF', 'mV'), {'': thin([(s, round(v-line[0][1], 3)) for s, v in line], 100)})], {a: 'Anode', b: 'Kathode'})


# ---- Optokoppler ----
def transfer(t):
    """Stromübertragung über dem Strom der LED"""
    found = t.auto()
    if not found['title'].startswith('Optokoppler'):
        return result('teil', 'Kein Optokoppler gefunden', [('Gefunden', 'teil', found['title'])], pins=found['pins'])
    by = {n: k for k, n in found['pins'].items()}
    a, k, c, e = (by[n] for n in ('Anode', 'Kathode', 'Kollektor', 'Emitter'))
    use = dict(volt=50, plus=set(), minus=set(), dig=set(), pegel=set())
    if c in geraet.PLUS: use['plus'].add(c)
    elif c in geraet.DIGITAL: use['dig'].add(c); use['pegel'].add(c)
    if k in geraet.MINUS: use['minus'].add(k)
    elif k in geraet.DIGITAL: use['dig'].add(k)
    if not (use['plus'] | use['pegel']) or not (use['minus'] | (use['dig']-use['pegel'])):
        return result('teil', 'Hier nicht messbar', [('Hinweis', 'normal', 'Den Optokoppler andersherum oder an einem anderen Platz einlegen')], pins=found['pins'])
    t.begin()
    try:
        t.put(a=a, b=e, bereich=1, wahl=0, **use)
        got = t.series([(0, -1)]+[(v, -1) for v in range(900, TOP, 110)], ((0, 'KRAFT'), (0, 'MESS_A'), (0, 'MESS_B')), wait=2000)
    finally:
        t.off()
    dark = got[0][2]
    points = [((push-at)/t.ohm[0]*1e3, (w-dark)/t.ohm[1]*1e3) for push, at, w in got]
    points = [(led, out) for led, out in points if led > .15]
    if not points:
        return result('defekt', 'Überträgt nicht', [('CTR', 'defekt', '0 %')], pins=found['pins'])
    ratio = [(round(led, 3), round(out/led*100, 1)) for led, out in points]
    near = lambda want: min(ratio, key=lambda p: abs(p[0]-want))
    best = max(ratio, key=lambda p: p[1])
    rows = [('CTR', 'ok', f"{near(x)[1]:.0f} % bei IF {number(near(x)[0]/1e3, 'A')}") for x in (1, 5, 10) if abs(near(x)[0]-x) < .3*x]
    rows += [('Größte CTR', 'ok', f"{best[1]:.0f} % bei IF {number(best[0]/1e3, 'A')}"), ('Hinweis', 'normal', 'Der Ausgang liegt über etwa 170 Ω an 5 V')]
    return result('ok', 'Optokoppler', rows, [chart('Übertragung über dem Strom der LED', ('IF', 'mA'), ('CTR', '%'), {'': ratio}), chart('Ausgangsstrom', ('IF', 'mA'), ('IC', 'mA'), {'': [(round(x, 3), round(y, 4)) for x, y in points]})], found['pins'])


# ---- Transistorpaare ----
def near(points, uce=2.):
    return min(points, key=lambda p: abs(p[0]-uce))


def pair(t, new=False):
    """Transistoren nacheinander messen und die zwei ähnlichsten nennen. Gemerkt wird, bis das Programm endet"""
    if new:
        t.known = []
        return result('ok', 'Liste geleert', [('Hinweis', 'normal', 'Jetzt den ersten Transistor einlegen und messen')])
    r = t.auto()
    if not r.get('field'):
        return result('teil', 'Kein bipolarer Transistor', [('Gefunden', 'teil', r['title'])], pins=r['pins'])
    if len(t.known) >= 50:
        return result('teil', 'Liste voll', [('Hinweis', 'normal', 'Zuerst neu anfangen')], pins=r['pins'])
    curve = r['field'][len(r['field'])//2]
    _, ic, ube = near(curve['points'])
    t.known.append((r['title'], ic/curve['ib']*1e3, ube-KT*math.log(ic)))      # UBE auf 1 mA umgerechnet, damit nur der Transistor zählt
    mine, nr = t.known[-1], len(t.known)
    text = lambda x: f'hFE {x[1]:.0f}, UBE {x[2]*1e3:.1f} mV'.replace('.', ',')
    rows = [(f'Nr. {nr}', 'ok', text(mine)+' bei IC 1 mA')]
    off = lambda x, y: (abs(x[1]/y[1]-1)*100, abs(x[2]-y[2])*1e3)      # % und mV
    score = lambda d: d[0]/5+d[1]/2                  # 5 % und 2 mV wiegen gleich viel
    both = [(off(x, y), i, j) for j, y in enumerate(t.known, 1) for i, x in enumerate(t.known[:j-1], 1) if x[0] == y[0]]
    if both:
        d, i, j = min(both, key=lambda p: score(p[0]))
        fits = d[0] < 5 and d[1] < 2
        rows += [('Bestes Paar', 'ok' if fits else 'teil', f'Nr. {i} und Nr. {j}'), ('Unterschied', 'ok' if fits else 'teil', f'hFE {d[0]:.1f} %, UBE {d[1]:.1f} mV'.replace('.', ',')), ('Hinweis', 'normal', 'Als passend gilt hier: hFE unter 5 %, UBE unter 2 mV. Alle gleich warm messen, nicht mit den Fingern wärmen')]
    else:
        rows.append(('Hinweis', 'normal', 'Den nächsten Transistor der gleichen Art einlegen und wieder messen'))
    return dict(result('ok', r['title'], rows, r['charts'], r['pins']))
