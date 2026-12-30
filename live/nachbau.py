"""Nachbau von Board, Hauptplatine und Bauteil im Sockel: rechnet Spannungen und Ströme der Schaltung aus.

So laufen echt.py und die Oberfläche ohne Hardware, mit denselben Befehlen wie am Gerät. Die Teile sind einfache Modelle, keine Datenblattwerte.
Widerstände, Nullpunkt, Verstärkung, Spannungsgeber und Rauschen sind absichtlich etwas daneben, damit Abgleich und Urteile etwas zu tun haben.
"""
import cmath
import json
import math
import random
import zlib

import geraet
import farbringe
import kopf
import logik

VT = .02585
REAR, BESIDE, LATE = 170e-12, 38e-12, 3e-6      # F von Leitung B zur Masse, F zwischen zwei Kontakten, s so viel kommt der zweite Kanal später
MUX, FORE, BACK = 70., 200.8, {1: 99.4, 2: 3316., 3: 100300.}      # Ohm: Analogschalter, Leitung A, Rückweg
MARK = b'PSPY '


def grow(x):
    """exp, oben als Gerade weiter, damit die Rechnung nicht überläuft"""
    return math.exp(x) if x < 45 else math.exp(45)*(x-44)


def solve(edges, parts, known, guess):
    """Knotenspannungen. edges: (Knoten, Knoten, Ohm); parts: Funktionen Spannungen -> {Knoten: Strom hinein}; known: feste Knoten"""
    names = sorted({n for a, b, _ in edges for n in (a, b)} | {n for p in parts for n in p.pins} - set(known), key=str)
    names = [n for n in names if n not in known]
    at = {n: i for i, n in enumerate(names)}
    v = {**{n: guess.get(n, 0.) for n in names}, **known}

    n = len(names)
    lines = [[0.]*n for _ in names]                  # Leitwerte der Widerstände, sie bleiben in jedem Schritt gleich
    for a, b, r in edges:
        for x, y in ((a, b), (b, a)):
            if x in at:
                lines[at[x]][at[x]] += 1/r
                if y in at: lines[at[x]][at[y]] -= 1/r
    for i in range(n):
        lines[i][i] += 1e-10
    past, first = [], {}                             # ab Schritt 40: Pendelt die Lösung im Kreis?
    for step in range(300):
        f = [1e-10*v[x] for x in names]
        for a, b, r in edges:
            i = (v[a]-v[b])/r
            if a in at: f[at[a]] += i
            if b in at: f[at[b]] -= i
        m = [row[:] for row in lines]
        for p in parts:
            flow = p.flow(v)
            for x, i in flow.items():
                if x in at: f[at[x]] += i
            for pin in getattr(p, 'feed', p.pins):      # Steigung: jedes Bein um 1 µV bewegen
                if pin in at:
                    old = v[pin]
                    v[pin] = old+1e-6
                    for x, i in p.flow(v).items():
                        if x in at: m[at[x]][at[pin]] += (i-flow[x])/1e-6
                    v[pin] = old
            if hasattr(p, 'feed'):
                for x, y, g in p.slope(v):
                    if x in at and y in at: m[at[x]][at[y]] += g
        for i in range(n):
            m[i].append(-f[i])
        for c in range(n):                           # Gauß mit Zeilentausch
            p = max(range(c, n), key=lambda r: abs(m[r][c]))
            m[c], m[p] = m[p], m[c]
            if abs(m[c][c]) < 1e-18:
                m[c][c] = 1e-18
            top = m[c]
            used = [j for j in range(c+1, n+1) if top[j]]      # die meisten Plätze sind leer
            for r in range(c+1, n):
                row = m[r]
                if row[c]:
                    k = row[c]/top[c]
                    for j in used:
                        row[j] -= k*top[j]
        move = [0.]*n
        for i in reversed(range(n)):
            row = m[i]
            move[i] = (row[n]-sum(row[j]*move[j] for j in range(i+1, n) if row[j]))/row[i]
        big = max(map(abs, move), default=0)
        cut = min(1, (.15 if big > .5 else .5)/big) if big else 1
        for name, d in zip(names, move):
            v[name] += cut*d
        if big < 1e-7:
            break
        if step >= 40:
            now = [v[x] for x in names]
            key = tuple(round(x, 9) for x in now)
            if key in first:                         # ja: gleich zu dem Punkt springen, der nach 300 Schritten herauskäme
                start = first[key]
                v.update(zip(names, past[start+(299-40-start) % (step-40-start)]))
                break
            first[key] = step-40
            past.append(now)
    return v


# ---- Bauteile: pins und flow(v) -> Strom in jeden Kontakt hinein, in A ----
class Zwei:
    """Zweipol mit fester Kennlinie: law(U) = Strom in A von a nach b"""
    def __init__(self, a, b, law):
        self.pins, self.law = (a, b), law

    def flow(self, v):
        a, b = self.pins
        i = self.law(v[a]-v[b])
        return {a: i, b: -i}


def widerstand(a, b, ohm, rings=None):
    part = Zwei(a, b, lambda u: u/ohm)
    part.rings = rings                               # Farbnummern aus farbringe.py
    return part


def diode(a, k, sat=2.5e-9, factor=1.75, breakdown=None):
    def law(u):
        i = sat*(grow(u/factor/VT)-1)
        return i-1e-6*grow((-u-breakdown)/.05) if breakdown else i
    return Zwei(a, k, law)


class Speicher:
    """Kondensator (farad) oder Spule (henry), mit Widerstand in Reihe"""
    def __init__(self, a, b, farad=None, henry=None, ohm=.01):
        self.pins, self.farad, self.henry, self.ohm, self.state, self.dt = (a, b), farad, henry, ohm, 0., 1e-3

    def flow(self, v):
        a, b = self.pins
        u = v[a]-v[b]
        i = (u-self.state)/(self.ohm+self.dt/self.farad) if self.farad else (u+self.state*self.henry/self.dt)/(self.ohm+self.henry/self.dt)
        return {a: i, b: -i}

    def step(self, v):
        i = self.flow(v)[self.pins[0]]
        self.state = self.state+i*self.dt/self.farad if self.farad else i


class Transistor:
    def __init__(self, base, collector, emitter, gain=250, sign=1, early=80, sat=2e-14):
        self.pins, self.gain, self.sign, self.early, self.sat = (base, collector, emitter), gain, sign, early, sat

    def flow(self, v):
        b, c, e = self.pins
        s = self.sign
        be, bc = grow(s*(v[b]-v[e])/VT)-1, grow(s*(v[b]-v[c])/VT)-1
        sat, back = self.sat, 5
        ic = sat*(be-bc)*(1+max(0, min(s*(v[c]-v[e]), 50))/self.early)-sat/back*bc
        ib = sat/self.gain*be+sat/back*bc
        return {c: s*ic, b: s*ib, e: -s*(ic+ib)}


class Mosfet:
    def __init__(self, gate, drain, source, start=2.1, steep=.3, sign=1, leak=0.):
        self.pins, self.start, self.steep, self.sign, self.leak = (gate, drain, source), start, steep, sign, leak

    def flow(self, v):
        g, d, s = self.pins
        k = self.sign
        ds, gs = k*(v[d]-v[s]), k*(v[g]-v[s])
        turn = ds < 0
        if turn:
            ds, gs = -ds, k*(v[g]-v[d])
        over = .05*math.log1p(math.exp(max(-500, min((gs-self.start)/.05, 500))))
        i = self.steep*(over-ds/2)*ds if ds < over else self.steep/2*over**2*(1+.01*(ds-over))
        i = -i if turn else i
        body = 1e-12*(grow(k*(v[s]-v[d])/VT)-1)
        gate = self.leak*(v[g]-v[s])
        return {d: k*(i-body), g: gate, s: -k*(i-body)-gate}


class Jfet:
    def __init__(self, gate, a, b, top=6e-3, pinch=2.5, sign=1):
        self.pins, self.top, self.pinch, self.sign = (gate, a, b), top, pinch, sign

    def flow(self, v):
        if self.sign < 0:                            # P-Kanal: alles umgekehrt gepolt
            return {k: -i for k, i in self.normal({k: -v[k] for k in self.pins}).items()}
        return self.normal(v)

    def normal(self, v):
        g, a, b = self.pins
        d, s = (a, b) if v[a] >= v[b] else (b, a)
        u, over = v[d]-v[s], max(0., min(v[g]-v[s], .7)+self.pinch)
        i = self.top/self.pinch**2*(over**2 if u > over else (2*over-u)*u)
        ga, gb = 1e-14*(grow((v[g]-v[a])/VT)-1), 1e-14*(grow((v[g]-v[b])/VT)-1)
        out = {g: ga+gb, a: -ga, b: -gb}
        out[d] += i
        out[s] -= i
        return out


class Thyristor:
    def __init__(self, gate, anode, cathode, fire=5e-5, hold=2e-3):
        self.pins, self.fire, self.hold, self.on = (gate, anode, cathode), fire, hold, False

    def flow(self, v):
        g, a, k = self.pins
        gate = 1e-12*(grow((v[g]-v[k])/VT)-1)
        main = 1e-9*(grow((v[a]-v[k])/1.9/VT)-1) if self.on else 0.
        return {g: gate, a: main, k: -gate-main}

    def step(self, v):
        i = self.flow(v)
        self.on = v[self.pins[1]] > v[self.pins[2]] and (self.on and i[self.pins[1]] > self.hold or i[self.pins[0]] > self.fire)


class Viele:
    """Mehrere Teile auf einmal, etwa Gleichrichter oder Potentiometer"""
    def __init__(self, *parts):
        self.parts, self.pins = parts, tuple(sorted({k for p in parts for k in p.pins}))

    def flow(self, v):
        out = dict.fromkeys(self.pins, 0.)
        for p in self.parts:
            for k, i in p.flow(v).items():
                out[k] += i
        return out


INSIDE = 100                                         # ab hier heißen Knoten im Inneren eines Bauteils, der Sockel hat nur 32


def darlington(b, c, e, sign=1, bare=False):
    """bare: ohne die eingebauten Widerstände und ohne Diode"""
    pair = Transistor(b, c, INSIDE, 150, sign), Transistor(INSIDE, c, e, 100, sign)
    return Viele(*pair) if bare else Viele(*pair, widerstand(b, INSIDE, 8000), widerstand(INSIDE, e, 120), diode(*((e, c) if sign > 0 else (c, e)), 1e-12, 1))


def digital(b, c, e, first=10e3, second=10e3, sign=1):
    return Viele(widerstand(b, INSIDE, first), widerstand(INSIDE, e, second), Transistor(INSIDE, c, e, 100, sign))


def igbt(g, c, e):
    """Mit der üblichen Diode vom Emitter zum Kollektor"""
    return Viele(diode(c, INSIDE, 1e-12, 1), widerstand(c, INSIDE, 1e8), Mosfet(g, INSIDE, e, 1.8, .3), diode(e, c, 1e-12, 1))


class Referenz:
    """Wie TL431: leitet, sobald der Eingang die Referenz überschreitet"""
    def __init__(self, ref, anode, cathode, volt=2.495):
        self.pins, self.volt = (ref, anode, cathode), volt

    def flow(self, v):
        r, a, k = self.pins
        over = .001*math.log1p(math.exp(max(-500, min((v[r]-v[a]-self.volt)/.001, 500))))
        room = min(1, max(0, (v[k]-v[a]-1.8)/.2))    # unter rund 2 V arbeitet er nicht mehr
        i = 1.4*over*room+2e-7*(v[k]-v[a])
        back, own = 1e-12*(grow((v[a]-v[k])/VT)-1), 2e-6*min(1, max(0, (v[r]-v[a])/2))
        return {r: own, k: i-back, a: back-i-own}


class Relais:
    """Spule, gemeinsamer Kontakt, Öffner, Schließer. Zeiten in ms, dahinter das Prellen als Dauer von zu, auf, zu …"""
    def __init__(self, one, two, com, nc, no, ohm=70., on=(5.2, (.3, .2, .5, .3)), off=(3.1, (.4, .3, .6, .2, .3, .4)), misses=0):
        self.pins, self.ohm, self.times, self.misses, self.live = (one, two, com, nc, no), ohm, (off, on), misses, False

    def flow(self, v):
        one, two, com, nc, no = self.pins
        out, i = dict.fromkeys(self.pins, 0.), (v[one]-v[two])/self.ohm
        out[one], out[two] = i, -i
        to = {None: None, False: nc, True: no}[self.live]
        if to:
            out[com], out[to] = (v[com]-v[to])/.1, (v[to]-v[com])/.1
        return out

    def step(self, v):
        self.live = abs(v[self.pins[0]]-v[self.pins[1]]) > (1. if self.live else 3.5)
    on = property(lambda self: self.live)

    def at(self, target, ms):
        """Stellung ms nach dem Umschalten der Spule: False Öffner zu, True Schließer zu, None beide offen"""
        first, jumps = self.times[target]
        if ms < first*.8:
            return not target
        ms -= first
        if ms < 0:
            return None
        for i, long in enumerate(jumps):
            if ms < long:
                return None if i % 2 else target
            ms -= long
        return target


class Taster:
    """Wird nach dem Einlegen immer wieder gedrückt. jumps: Dauer von zu, auf, zu … in ms, bis er ruhig geschlossen ist"""
    def __init__(self, a, b, jumps=(.4, .6, .3, 1.1, .5, .3)):
        self.pins, self.jumps, self.live = (a, b), jumps, False

    def flow(self, v):
        a, b = self.pins
        i = (v[a]-v[b])/.1 if self.live else 0.
        return {a: i, b: -i}

    def at(self, ms):
        for i, long in enumerate(self.jumps):
            if ms < long:
                return not i % 2
            ms -= long
        return True


class Koppler:
    """Optokoppler: Der Strom der LED öffnet den Transistor"""
    def __init__(self, anode, cathode, collector, emitter, rate=.8):
        self.pins, self.rate = (anode, cathode, collector, emitter), rate

    def flow(self, v):
        a, k, c, e = self.pins
        led = 1e-15*(grow((v[a]-v[k])/1.5/VT)-1)
        u = v[c]-v[e]
        out = self.rate*max(0, led)*math.tanh(u/.1)*(1 if u > 0 else .02)
        return {a: led, k: -led, c: out, e: -out}


class Foto:
    """Bauteil, das auf das Licht des Rings reagiert. make(hell) -> Zweipol"""
    def __init__(self, make):
        self.make, self.shine = make, False
        self.pins = make(False).pins

    def flow(self, v):
        return self.make(self.shine).flow(v)


ldr = lambda a, b, dark=180e3, light=2e3: Foto(lambda on: widerstand(a, b, light if on else dark))


def fotodiode(a, k, amp=2e-5):
    return Foto(lambda on: Zwei(a, k, lambda u: 2.5e-9*(grow(u/1.75/VT)-1)-(amp if on else 1e-10)))


def fototransistor(c, e, amp=1e-3):
    return Foto(lambda on: Zwei(c, e, lambda u: (amp if on else 1e-9)*math.tanh(u/.1)*(1 if u > 0 else .001)))


def led(a, k, volt=1.9):
    """volt: Flussspannung bei etwa 5 mA"""
    steep = 1.9 if volt < 2.4 else 3
    return diode(a, k, 5e-3/math.exp(volt/steep/VT), steep)


class Regler:
    def __init__(self, into, mass, out, volt=12., gap=2., own=4.5e-3, broken=False):
        self.pins, self.volt, self.gap, self.own, self.broken = (into, mass, out), volt, gap, own, broken

    def flow(self, v):
        e, m, a = self.pins
        u = v[e]-v[m]
        want = u-.3 if self.broken else min(self.volt, max(0, u-self.gap))
        own = self.own*min(1, max(0, u-1.2)/2)
        i = min(0., (v[a]-v[m]-want)/10) if want else 0.      # der Ausgang liefert Strom, nimmt aber keinen auf
        out = {e: own-min(0, i), m: -own-max(0, i), a: i}
        for p, k in ((m, e), (m, a), (a, e)):        # Dioden im Chip: von der Masse zu beiden Seiten, vom Ausgang zum Eingang
            d = 1e-12*(grow((v[p]-v[k])/VT)-1)
            out[p] += d
            out[k] -= d
        return out


class Chip:
    """Logikchip aus logik.py mit Ausgängen, die über 60 Ohm treiben"""
    def __init__(self, kind, place, sample='gut'):
        self.chip, self.kind, self.place = logik.Chip(kind, place, sample), kind, place
        self.pins = tuple(sorted(self.chip.pins))
        self.plus, self.minus = logik.contact(14, place), logik.contact(7, place)
        self.outs = {logik.contact(out, place): out for _, out in self.chip.gates}
        self.feed, self.ins, self.seen = (self.plus, self.minus), [k for k in self.pins if k not in self.outs], {}

    def guards(self, v):
        """Schutzdioden, die gerade leiten: von Masse zu jedem Bein und von jedem Bein zu Plus. (Anode, Kathode, Strom)"""
        for k in self.pins:
            for a, b in ((self.minus, k), (k, self.plus)):
                if a != b and (k not in self.feed or a == self.minus) and v[a]-v[b] > .6:
                    yield a, b, (v[a]-v[b]-.6)/25

    def levels(self, v):
        """Pegel aller Ausgänge, gemerkt je Muster an den Eingängen"""
        half = v[self.minus]+(v[self.plus]-v[self.minus])/2
        ins = tuple(int(v[k] > half) for k in self.ins)
        if ins not in self.seen:
            self.seen[ins] = {k: self.chip.level(k, {self.plus: 1, self.minus: 0}, dict(zip(self.ins, ins)), 5) for k in self.outs}
        return self.seen[ins]

    def slope(self, v):
        """Steigung an allen Beinen außer der Versorgung, direkt aus flow() abgelesen: (Strom an, Spannung an, Leitwert)"""
        wake = 0 if self.chip.shorted(self.plus, self.minus) else min(1, max(0, v[self.plus]-v[self.minus]-1))
        for k, level in self.levels(v).items():
            yield k, k, wake/60
            if level: yield self.plus, k, -wake/60
            else: yield self.minus, k, -wake/60
        for a, b, _ in self.guards(v):
            yield from ((a, a, .04), (b, b, .04), (a, b, -.04), (b, a, -.04))
        for k in self.pins:
            if k not in self.feed:
                yield k, k, 2e-9
                yield self.minus, k, -2e-9

    def flow(self, v):
        out = {k: 2e-9*(v[k]-v[self.minus]) for k in self.pins}
        volt = v[self.plus]-v[self.minus]
        if self.chip.shorted(self.plus, self.minus):
            out[self.plus] += volt/2
        else:
            wake = min(1, max(0, volt-1))            # allmählich, sonst findet die Rechnung keine Lösung
            out[self.plus] += 2e-3*wake
            for k, level in self.levels(v).items():
                i = (v[k]-v[self.minus]-(volt if level else 0))/60*wake
                out[k] += i
                if level: out[self.plus] -= i
        for a, b, i in self.guards(v):
            out[a] += i
            out[b] -= i
        out[self.minus] = -sum(i for k, i in out.items() if k != self.minus)
        return out


PARTS = {   # zum Ausprobieren in der Oberfläche: Name -> Teil
    'Nichts': lambda: None,
    'Widerstand 4,7 kΩ an 5 und 9': lambda: widerstand(5, 9, 4700, (4, 7, 2, 10)),
    'Widerstand 220 kΩ an 5 und 9': lambda: widerstand(5, 9, 220e3, (2, 2, 4, 10)),
    'Diode an 7 und 11': lambda: diode(7, 11),
    'LED rot an 11 und 7': lambda: diode(11, 7, 1e-18, 1.9),
    'Kondensator 1 µF an 3 und 5': lambda: Speicher(3, 5, farad=1e-6),
    'Spule 10 mH an 3 und 5': lambda: Speicher(3, 5, henry=10e-3, ohm=12),
    'Transistor NPN an 5, 6, 7': lambda: Transistor(6, 5, 7, 280),
    'Transistor PNP an 5, 6, 7': lambda: Transistor(6, 5, 7, 190, -1),
    'MOSFET N-Kanal an 4, 5, 6': lambda: Mosfet(4, 5, 6),
    'MOSFET P-Kanal an 8, 9, 10': lambda: Mosfet(8, 9, 10, 1.9, .4, -1),
    'Thyristor an 9, 10, 11': lambda: Thyristor(11, 10, 9),
    'Z-Diode 12 V an 1 und 2': lambda: diode(1, 2, breakdown=11.6),
    'Spannungsregler 12 V an 1, 2, 3': lambda: Regler(1, 2, 3),
    'Logikchip 74HC00 ab Kontakt 3': lambda: Chip('74HC00', 2),
    'Logikchip 74HC00, ein Ausgang hängt': lambda: Chip('74HC00', 2, 'ausgang'),
}
PLAIN = [k for k in PARTS if not k.startswith(('Nichts', 'Logikchip'))]      # damit spielt die Challenge
PARTS.update({
    'Relais 5 V an 7, 8, 11, 12, 13': lambda: Relais(7, 8, 11, 12, 13),
    'Taster an 5 und 9': lambda: Taster(5, 9),
    'Schottky-Diode an 7 und 11': lambda: diode(7, 11, 1e-7, 1.05),
    'Germaniumdiode an 7 und 11': lambda: Viele(diode(7, INSIDE, 1e-6, 1.3), widerstand(INSIDE, 11, 60)),
    'Doppeldiode an 5, 6, 7': lambda: Viele(diode(5, 6), diode(7, 6)),
    'Zweifarbige LED an 5 und 6': lambda: Viele(led(5, 6, 1.9), led(6, 5, 2.2)),
    'RGB-LED an 5, 6, 7, 8': lambda: Viele(led(5, 6, 1.9), led(7, 6, 2.7), led(8, 6, 2.75)),
    '7-Segment-Anzeige ab Kontakt 1': lambda: Viele(*(led(k, 3) for k in (1, 2, 4, 5, 28, 29, 31, 32)), widerstand(3, 30, .1)),
    'Widerstandsnetzwerk 8 × 4,7 kΩ ab Kontakt 1': lambda: Viele(*(widerstand(1, k, 4700) for k in range(2, 10))),
    'Darlington NPN an 5, 6, 7': lambda: darlington(5, 6, 7),
    'Digitaltransistor NPN an 5, 6, 7': lambda: digital(5, 6, 7),
    'JFET P-Kanal an 5, 6, 7': lambda: Jfet(5, 6, 7, 3e-3, 1.8, -1),
    'Germaniumtransistor PNP an 5, 6, 7': lambda: Transistor(6, 5, 7, 90, -1, 80, 3e-7),
    'IGBT an 8, 9, 10': lambda: igbt(8, 9, 10),
    'Referenz TL431 an 5, 6, 7': lambda: Referenz(5, 6, 7),
    'Optokoppler an 5, 6, 27, 28': lambda: Koppler(5, 6, 28, 27),
    'Fotowiderstand an 5 und 9': lambda: ldr(5, 9),
    'Widerstand überlastet, 4,7 kΩ an 5 und 9': lambda: widerstand(5, 9, 9100, (4, 7, 2, 10)),
    'NTC 10 kΩ, warm, an 5 und 6': lambda: widerstand(5, 6, 7300, (1, 0, 3)),
    'Fototransistor an 5 und 6': lambda: fototransistor(5, 6),
})


def riddle(mode, dice=random):
    """Ein Bauteil, das niemand kennt, je nach Auswahl in spiel.py: ein oder zwei Widerstände, Kondensatoren oder Spulen, oder irgendeines"""
    if mode == 'gemischt':
        return PARTS[dice.choice(PLAIN)]()
    some = lambda *x: dice.choice((1, 1.5, 2.2, 3.3, 4.7, 6.8))*dice.choice(x)
    coil = lambda a, b: (lambda h: Speicher(a, b, henry=h, ohm=5+300*h))(some(.01, .1))
    make = (lambda a, b: widerstand(a, b, some(100, 1000, 10000))) if mode == 'erste' else dice.choice((coil, lambda a, b: Speicher(a, b, farad=some(1e-7, 1e-6))))
    if mode == 'erste' and dice.random() < .3:       # am mittleren Kontakt zusammengesteckt
        first = some(100, 1000, 10000)
        return Viele(widerstand(5, 7, first), widerstand(7, 9, first*dice.choice((1, 1.5, 2.2, 4.7))))
    return make(5, 9) if dice.random() < .4 else Viele(make(5, 7), make(8, 10))


def sketch(kind):
    """So sieht das Bauteil etwa aus: Ersatz für das Kamerafoto, das der Nachbau nicht machen kann"""
    wire = lambda *xs: ''.join(f'<path d="M{x} 95V190" stroke="#9aa3ad" stroke-width="5"/>' for x in xs)
    lying = '<path d="M20 100H300" stroke="#9aa3ad" stroke-width="6"/>'
    three = lambda body: wire(130, 160, 190)+body
    small = three('<path d="M112 100V50a48 40 0 0 1 96 0v50z" fill="#23262b"/>')
    power = three('<path d="M100 20h120v45H100z" fill="#aab2bb"/><circle cx="160" cy="40" r="10" fill="#e9edf2"/><path d="M100 55h120v60H100z" fill="#23262b"/>')
    band = lambda x, colour: f'<path d="M{x} 76v48" stroke="{colour}" stroke-width="9"/>'
    looks = {'Widerstand': lying+'<rect x="95" y="76" width="130" height="48" rx="20" fill="#d9bd8b"/>'+band(120, '#777')+band(145, '#777')+band(170, '#777')+band(205, '#b08d2e'),
             'Diode': lying+'<rect x="105" y="78" width="110" height="44" fill="#23262b"/><path d="M196 78v44" stroke="#dfe4ea" stroke-width="10"/>',
             'Z-Diode': lying+'<rect x="115" y="82" width="90" height="36" rx="14" fill="#d9773f"/><path d="M188 82v36" stroke="#23262b" stroke-width="9"/>',
             'LED': wire(145, 175)+'<path d="M120 100V55a40 40 0 0 1 80 0v45z" fill="#e04a3f" opacity=".85"/><path d="M112 98h96v12h-96z" fill="#c23a30"/>',
             'Kondensator': wire(135, 185)+'<circle cx="160" cy="70" r="46" fill="#d98b2b"/>',
             'Spule': lying+'<rect x="90" y="80" width="140" height="40" fill="#555"/>'+''.join(f'<path d="M{x} 74v52" stroke="#b8692d" stroke-width="8"/>' for x in range(98, 230, 10)),
             'Transistor NPN': small, 'Transistor PNP': small}
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200"><rect width="320" height="200" fill="#e6eaf0"/>{looks.get(kind, power)}</svg>'


def drawable(part):
    """Dieselben Regeln wie male_liste() in anzeige.h"""
    try:
        kind, *rest = part.split(' ', 5 if part[0] == 'T' else -1)
        n = [int(x) for x in (rest[:4] if kind == 'T' else rest)]
    except (ValueError, IndexError):
        return False
    inside = lambda x, y: 0 <= x <= 318 and 0 <= y <= 238
    if kind == 'F':
        return len(n) == 5 and 0 <= n[0] < 10 and min(n[1:3]) >= 0 and min(n[3:]) > 0 and n[1]+n[3] <= 320 and n[2]+n[4] <= 240
    if kind == 'L':
        return len(n) >= 5 and len(n) % 2 == 1 and 0 <= n[0] < 10 and all(inside(*q) for q in zip(n[1::2], n[2::2]))
    return kind == 'T' and len(rest) == 5 and 0 <= n[0] < 10 and 0 <= n[1] < 10 and n[2] >= 0 and 0 <= n[3] <= 216 and len(rest[4]) <= 26 and n[2]+12*len(rest[4]) <= 320


class Nachbau:
    """Tut wie der USB-Anschluss mit Board und Platine daran"""
    NONE = dict(plus=0, minus=0, dig=0, pegel=0, volt=0, gross=0, a=0, b=0, c=0, d=0, bereich=0, hv=0, senke=0, teiler=0, ref=0, wahl=8)

    def __init__(self, part=None, broken=(), seed=1):
        """broken: Kontakte ohne Verbindung zu den Messleitungen"""
        self.part, self.broken, self.dice, self.out = part, set(broken), random.Random(seed), b''
        self.pressed, self.event, self.screen, self.light, self.log, self.drawn = False, '', '', 0, [], []
        self.reset()

    def reset(self):
        self.s, self.dac, self.guess, self.hv, self.warm = dict(self.NONE), [0, -1], {}, 0., 0.

    quiet = property(lambda self: self.s == self.NONE and self.dac == [0, -1] and not self.hv)      # alles aus?

    def press(self, what='kurz'):
        self.event, self.pressed = what, self.pressed or what == 'kurz'

    # ---- Anschluss ----
    def reset_input_buffer(self): self.out = b''
    def close(self): pass
    in_waiting = property(lambda self: min(len(self.out), 4096))

    def read(self, n):
        got, self.out = self.out[:n], self.out[n:]
        return got

    def write(self, data):
        text = data.decode().strip()
        assert len(text) < 900, 'Zeile zu lang für das Board'
        self.log.append(text)
        head, image = self.answer(text)
        self.out += b'\n'+MARK+json.dumps(head).encode()+b'\n'+image

    # ---- Schaltung ----
    def volts(self, s=None, dt=None):
        s = s or self.s
        on = lambda name: [k for k in range(1, 33) if s[name] >> k-1 & 1]
        edges, known = [], {'0': 0.}
        a, d = self.dac[0]*1.004/1e3, max(0, self.dac[1]*1.009+6)/1e3      # Spannungsgeber: Verstärkung und Nullpunkt daneben
        known['KRAFT'] = a
        edges.append(('KRAFT', 'A', FORE))
        edges.append(('A', '0', 1e8))
        for name, line in (('a', 'A'), ('b', 'B'), ('d', 'D')):
            if s[name] and s[name] not in self.broken:
                edges.append((line, s[name], MUX))
        if s['bereich']: edges.append(('B', '0', BACK[s['bereich']]))
        else: edges.append(('B', '0', 1e8))
        if self.dac[1] >= 0:
            known['DAC'] = d
            edges.append(('DAC', 'D', 1e4))
        else:
            edges.append(('D', '0', 1e8))
        if s['ref']: edges.append(('A', '0', 1000.4))
        volt = s['volt']/10
        for k in on('plus'):
            known['V'] = volt
            edges.append(('V', k, .2))
        edges += [(k, '0', .1) for k in on('minus')]
        for k in on('dig'):
            known['H'] = volt or 5.
            edges.append(('H' if s['pegel'] >> k-1 & 1 else '0', k, 60.))
        if s['hv']:
            known['HV'] = max(4.7, self.hv)
            edges.append(('HV', s['hv'], 12.))
        if s['teiler'] or s['hv']:
            edges += [(k, '0', 1.12e6) for k in range(1, 5)]
        parts = [self.part] if self.part and any(k in self.part.pins for e in edges for k in e[:2]) else []
        for p in parts:
            for x in getattr(p, 'parts', (p,)):
                if hasattr(x, 'shine'): x.shine = bool(self.light)
        if dt:
            for p in parts:
                if hasattr(p, 'dt'): p.dt = dt
        v = solve(edges, parts, known, self.guess)
        self.guess = v
        for p in parts:
            if hasattr(p, 'step'):
                was = getattr(p, 'on', None)
                p.step(v)
                if getattr(p, 'on', None) != was:    # gerade gezündet oder erloschen
                    v = self.guess = solve(edges, parts, known, {})
                    p.step(v)
        self.known = known
        return v

    def site(self, v, s=None):
        """Spannung an der gewählten Messstelle, dazu C minus D"""
        s = s or self.s
        open_ = lambda k: v.get(k, 0.) if k and k not in self.broken else 0.
        contact = lambda k: v.get(k, 0.)
        w = s['wahl']
        value = (v['B'], v['A'], open_(s['c']), v['D'], known_hv(self, s)/11, self.flow_hv(v, s)*112, s['volt']/10*.995, 3.31, 0., v['KRAFT'], v.get('DAC', 0.)+.0015,
                 *[contact(k)*120/1120 if s['teiler'] or s['hv'] else 0. for k in range(1, 5)], .5+.01*24)[w]
        noise = lambda: self.dice.gauss(0, 4e-6)+.0007
        return min(5.16, value)*.997+noise(), (min(5.16, open_(s['c']))-min(5.16, v['D']))*.997+noise()

    def flow_hv(self, v, s):
        return (v['HV']-v.get(s['hv'], 0))/12 if s['hv'] else 0.      # A, 0,112 V je mA

    # ---- Regeln wie in grenzen.h ----
    def refuse(self, s):
        on = lambda name: {k for k in range(1, 33) if s[name] >> k-1 & 1}
        plus, minus, dig = on('plus'), on('minus'), on('dig')
        near = {k for k in plus | minus | dig | {s[x] for x in 'abcd'} if 1 <= k <= 4}
        rules = [(plus-geraet.PLUS, 'Dieser Kontakt kann kein Plus'), (minus-geraet.MINUS, 'Dieser Kontakt kann kein Minus'), (dig-geraet.DIGITAL, 'Dieser Kontakt ist nicht digital'), (on('pegel')-dig, 'Pegel ohne Ausgang'),
                 (plus & minus, 'Plus und Minus am selben Kontakt'), ((plus | minus) & dig, 'Kontakt ist schon versorgt'), (s['volt'] not in (0, 33, 50), 'Es gibt nur 3,3 V oder 5 V'), (plus and not s['volt'], 'Plus ohne Spannung'),
                 (s['hv'] and not self.pressed, 'Für die hohe Spannung bitte die Taste am Gerät drücken'), (s['hv'] and s['volt'], 'Zuerst die normale Versorgung ausschalten'), (s['hv'] in near, 'Kontakt mit hoher Spannung muss vom Messteil getrennt sein')]
        return next((text for bad, text in rules if bad), None)

    # ---- Befehle ----
    def answer(self, text):
        word, *rest = text.split()
        try:
            r = getattr(self, 'do_'+word)(*rest) if word not in ('anzeige', 'qr', 'bild') else self.show(word, text)
        except AttributeError:
            return dict(fehler='Befehl unbekannt'), b''
        return r if isinstance(r, tuple) else (r or dict(ok=1), b'')

    def show(self, word, text):
        if word == 'bild':
            if not all(map(drawable, text[5:].split('|'))):
                return dict(fehler='bild: Angaben falsch'), b''
            self.drawn.append(text)
        else:
            self.screen, self.drawn = text, []

    def do_info(self):
        return dict(board='partspy', version='0.1', kamera='Nachbau', problem='', mangel='', allein=0)

    def do_aus(self):
        self.reset()

    def do_taste(self):
        what, self.event = self.event, ''
        return dict(taste=what)

    def do_licht(self, mask, white, colour='0'):
        self.light = int(mask)
        return dict(licht=self.light)

    def do_piep(self, ms): pass

    def do_sprache(self, name):
        self.language = name

    def do_foto(self, size):
        self.reset()
        image = kopf.png(kopf.picture(1, 'gut'), *kopf.SIZE)
        return dict(bytes=len(image), crc=zlib.crc32(image), breite=kopf.SIZE[0], hoehe=kopf.SIZE[1]), image

    def do_farben(self, *numbers):
        x, y, x2, y2, count, lines, _ = map(int, numbers)
        self.reset()
        rings = getattr(self.part, 'rings', None)
        seen = rings and (x, y, x2, y2) == farbringe.line(*sorted(self.part.pins))      # sonst liegt dort nur der leere Sockel
        long, out = math.hypot(x2-x, y2-y)/farbringe.SCALE, ''
        half, step = 3.4 if len(rings or ()) > 3 else 2.4, 1.35
        body = (225, 200, 160) if len(rings or ()) < 5 else (120, 175, 205)
        for _ in range(lines):
            for i in range(count):
                at, colour = (i/(count-1)-.5)*long, (60, 62, 66)
                if seen:
                    colour = body if abs(at) < half else (170, 172, 176)
                    for j, k in enumerate(rings):
                        if abs(at-(j-(len(rings)-1)/2)*step) < .38:
                            colour = farbringe.LOOKS[k]
                out += ''.join(f'{max(0, min(255, round(c*.9+self.dice.gauss(0, 4)))):02x}' for c in colour)
        return dict(farben=out)

    def do_stelle(self, *words):
        s = dict(self.NONE)
        for w in words:
            k, v = w.split('=')
            s[k] = int(v, 16 if k in ('plus', 'minus', 'dig', 'pegel') else 10)
        why = self.refuse(s)
        if not why and s['volt'] and s['plus'] and s['minus'] and not (self.s['volt'] == s['volt'] and self.s['plus']):      # Vorprüfung
            low = next(k for k in range(1, 33) if s['minus'] >> k-1 & 1)
            for k in range(1, 33):
                if s['plus'] >> k-1 & 1:
                    self.dac = [500, -1]
                    v = self.volts(dict(self.NONE, a=k, b=low, bereich=1), 1.)
                    if v['B'] > .02 and v[k]-v[low] < v['B']/10:
                        why = 'Kurzschluss zwischen Plus und Minus, Versorgung bleibt aus'
            self.dac = [0, -1]
        if why:
            self.reset()
            return dict(fehler=why)
        self.s = s

    def do_dac(self, a, b):
        self.dac = [int(a), int(b)]

    def do_lies(self, n, *sites):
        v = self.volts(dt=1e-3)
        return dict(w=[round(self.site(v, dict(self.s, wahl=int(w)))[0]*1e6) for w in sites])

    def do_folge(self, wait, n, speed, sites, points):
        assert len(points.split(',')) <= 64
        out = []
        for p in points.split(','):
            self.dac = [int(x) for x in p.split(':')]
            v = self.volts(dt=int(wait)/1e6+1e-3)
            for x in sites.split(','):
                k, w = map(int, x.split(':'))
                out.append(round(self.site(v, dict(self.s, c=k or self.s['c'], wahl=w))[0]*1e6))
        return dict(w=out)

    def do_welle(self, middle, swing, tenth, n):
        middle, swing, n, dt = int(middle)/1e3, int(swing)/1e3, int(n), 1/15625
        turn, p = 2*math.pi*int(tenth)/10*dt, self.part
        before = max(256, int(3/dt*10/int(tenth)))
        if isinstance(p, Viele):                     # von mehreren Teilen das an diesen zwei Kontakten, die anderen hängen frei
            p = next((x for x in p.parts if {self.s['a'], self.s['b']} == set(x.pins)), p)
        fits = p and {self.s['a'], self.s['b']} == set(p.pins)
        wide = turn/dt
        empty = self.s['a'] != self.s['b'] and not (p and {self.s['a'], self.s['b']} <= set(p.pins))
        if isinstance(p, Speicher) and fits or empty:      # eingeschwungener Zustand mit komplexen Zahlen
            back = BACK[self.s['bereich']]
            rear = 1/(1/back+1j*wide*REAR)
            own = 1/(1j*wide*max(BESIDE, 1e-18)+(0 if empty else 1/(p.ohm+(1/(1j*wide*p.farad) if p.farad else 1j*wide*p.henry))))
            whole = FORE+2*MUX+back
            still = (middle, 0.) if empty or p.farad else (middle*p.ohm/(whole+p.ohm), middle/(whole+p.ohm))
            i = swing/(FORE+2*MUX+rear+own)
            c = [still[0]+(i*own*cmath.exp(1j*turn*k)).imag for k in range(n)]
            w = [still[1]*back+(i*rear*cmath.exp(1j*(turn*k-wide*LATE))).imag for k in range(n)]
        else:
            table = []
            for k in range(41):
                self.dac[0] = round((middle-swing+2*swing*k/40)*1e3)
                v = self.volts(dt=1.)
                table.append((v.get(self.s['c'], 0)-v['D'], v['B']))
            c, w = [], []
            for k in range(n):
                for y, ys in enumerate((c, w)):
                    x = 20+20*math.sin(turn*(k+before)-y*wide*LATE)
                    j = min(39, int(x))
                    ys.append(table[j][y]+(x-j)*(table[j+1][y]-table[j][y]))
            if self.s['a'] != self.s['b']:           # neben dem Bauteil fließt etwas über die Kontakte
                w = [y+BACK[self.s['bereich']]*BESIDE*(c[min(k+1, n-1)]-c[max(k-1, 0)])/2/dt for k, y in enumerate(w)]
        self.dac[0] = 0
        noise = lambda ys: [round((y+self.dice.gauss(0, 15e-6)+.0007)*1e6) for y in ys]
        return dict(rate=15625, c=noise(c), w=noise(w))

    def do_zeit(self, n, part, limit, wait, *plan):
        n, dt, limit, p = int(n), int(part)*32e-6, int(limit), self.part
        plan = [(int(x.split(':')[0]), x.split(':')[1][0], int(x.split(':')[1][1:])) for x in (plan[0].split(',') if plan else ())]
        if any(what == 'm' for _, what, _ in plan) and (not self.s['volt'] or not self.s['plus'] or not self.s['minus'] or (self.s['plus'] | self.s['minus']) & 15):
            return dict(fehler='zeit: Minus hier nicht schaltbar')
        lead = n//8 if limit else 0
        if limit and not isinstance(p, Taster):
            return dict(nichts=1)
        full, c, w, known, held, changed, stuck = self.s, [], [], {}, None, None, False
        switched = any(what == 'm' for _, what, _ in plan)
        fits = p and {self.s['a'], self.s['b']} == set(p.pins)
        for k in range(n):
            while plan and plan[0][0] <= k:
                _, what, x = plan.pop(0)
                if what == 'a':
                    self.dac[0] = x
                else:
                    self.s = dict(full, minus=full['minus'] if x else 0)
            if isinstance(p, Relais):
                want = bool(self.s['volt'] and self.s['plus'] and self.s['minus'])
                stuck = stuck and want
                if want != held and not stuck:
                    if want and p.misses:            # klemmt und bleibt in Ruhe
                        p.misses, stuck = p.misses-1, True
                    else:
                        held, changed = want, k
                p.live = p.at(held, (k-changed)*dt*1e3)
            if isinstance(p, Taster):
                p.live = k >= lead and p.at((k-lead)*dt*1e3)
            if isinstance(p, Speicher) and fits and p.farad:      # genau gerechnet, auch bei großen Schritten
                back = BACK[self.s['bereich']]
                whole = FORE+2*MUX+back+p.ohm
                push = self.dac[0]*1.004/1e3
                now = push+(p.state-push)*math.exp(-dt/whole/p.farad)
                i = (push-(p.state+now)/2)/whole
                p.state, x = now, (now+i*p.ohm, i*back)
            else:
                key = tuple(self.dac), self.s['minus'], getattr(p, 'live', None)
                if key not in known:
                    step = getattr(p, 'step', None)
                    if step: p.step = lambda v: None   # die Stellung kommt hier von der Uhr
                    v = self.volts(dt=1.)
                    if step: del p.step
                    known[key] = v.get(self.s['c'], 0)-v['D'], v['B']
                x = known[key]
                if isinstance(p, Zwei) and fits and x[1] > .1:      # beim Erwärmen sinkt die Spannung
                    self.warm = min(1., self.warm+(1-self.warm)*(1-math.exp(-dt/2.)))
                    x = x[0]-.024*self.warm, x[1]
            c.append(x[0]), w.append(x[1])
        self.s = full
        if isinstance(p, (Relais, Taster)):
            p.live = False
        if switched:
            self.reset()
        noise = lambda ys: [round((y+self.dice.gauss(0, 60e-6/math.sqrt(int(part)))+.0007)*1e6) for y in ys]
        return dict(us=int(part)*32, vor=lead, c=noise(c), w=noise(w))

    def do_paare(self, mv, tenth, mask):
        self.reset()
        self.dac, rows, mask = [int(mv), -1], [], int(mask, 16)
        joined = set(self.part.pins) if self.part else set()
        for a in range(1, 33):
            row = 0
            for b in range(1, 33):
                if a != b and mask >> a-1 & 1 and mask >> b-1 & 1 and {a, b} <= joined-self.broken:
                    self.guess = {}
                    if self.volts(dict(self.NONE, a=a, b=b, bereich=3), 4e-4)['B'] >= int(tenth)*.01:
                        row |= 1 << b-1
            rows.append(f'{row:x}')
        self.reset()
        return dict(zeilen=rows)

    def do_hv(self, low, high, step, ma, mw, flat):
        if not self.s['hv']:
            return dict(fehler='Zuerst einen Kontakt für die hohe Spannung wählen')
        out, same = [], 0
        for mv in range(int(low), int(high)+1, int(step)):
            self.hv = mv/1e3
            v = self.volts(dt=8e-3)
            u, i, w = v.get(self.s['hv'], 0), self.flow_hv(v, self.s), self.site(v)[0]
            if u < 2:
                self.reset()
                return dict(fehler='Am Kontakt kommt keine hohe Spannung an: Kurzschluss im Bauteil, oder die Lötbrücke JP1 ist offen')
            out.append((round(u*1e3), round(i*1e6), round(w*1e6)))
            if i*1e3 >= int(ma) or u*i*1e3 >= int(mw):
                break
            same = same+int(step) if len(out) > 1 and abs(out[-1][2]-out[-2][2]) < 2500 else 0
            if int(flat) and same >= 3000:
                break
        self.reset()
        return dict(u=[x[0] for x in out], i=[x[1] for x in out], w=[x[2] for x in out])

    def do_dig(self):
        v = self.volts(dt=1e-3)
        return dict(pegel=f"{sum(1 << k-1 for k in geraet.DIGITAL if v.get(k, 0) > 1.6):x}")

    def do_strom(self):
        return dict(ma=0., ueberlast=0, hv_ueberlast=0)


def known_hv(self, s):
    return max(4.7, self.hv) if s['hv'] else .05
