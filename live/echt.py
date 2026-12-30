"""Messen mit der echten Platine, Version 0.1. Das Board schaltet und liest, hier entstehen Messreihen und Urteile.

Tester bekommt eine Funktion ask(Befehl) -> dict. Am Gerät ist das der USB-Anschluss (versuch/board.py), in den Tests nachbau.py.
Jede Messung gibt dasselbe Ergebnis zurück wie die Simulation: signal, title, rows, charts, dazu pins und bei einfachen Teilen die Kurve.
Jede Messung schaltet am Ende alles aus, auch nach einem Fehler.
"""
import cmath
import json
import math
from itertools import permutations
from pathlib import Path

import arten
import farbringe
import auswertung
import bauteile
import beine
import geraet
import logik
import quelle
from arten import BASE, steer
from auswertung import number

OHM = {1: 100., 2: 3300., 3: 100000.}                # Widerstand im Rückweg an Leitung B
FORE = 200.                                          # Vorwiderstand an Leitung A, der an Leitung D steht in arten.py
SITE = dict(MESS_B=0, MESS_A=1, C=2, D=3, HV=4, HV_STROM=5, DUT=6, V33=7, NULL=8, KRAFT=9, DAC_B=10, TEMP=15)
TEILER = 1120/120                                    # Spannung an Kontakt 1 bis 4 über den Teiler
TOP = 4095                                           # mV, höchste Spannung an Leitung A und D
FREQS = 20, 50, 100, 200, 500, 1000, 2000            # Hz, die Platine gibt bis 2000 Hz aus
REAR = 2e-10                                         # F, Leitung B zur Masse: zwei 74HC4067 mit je 45 pF laut Datenblatt, dazu Leitung D und Leiterbahnen
STORE = Path(__file__).resolve().parent/'abgleich.json'
de = bauteile.de


class Trouble(Exception):
    """Verständliche Meldung für die Seite und das Display"""


def bits(contacts):
    return f'{sum(1 << k-1 for k in contacts):x}'


def taken(text, r):
    """Was dieser Befehl gemessen hat: (Art, Anzahl). Ein Messpunkt ist eine Einstellung, auch wenn dort mehrere Spannungen gelesen und gemittelt werden"""
    word, *rest = text.split()
    if word == 'folge':
        return 'Messpunkte', rest[4].count(',')+1
    if word == 'paare':                              # Suche: jeder Kontakt gegen jeden
        n = sum(int(rest[2], 16) >> k & 1 for k in range(32))
        return 'Kontaktpaare', n*(n-1)
    if word in ('welle', 'zeit'):                    # Verlauf über der Zeit
        return 'Abtastwerte', len(r.get('w') or ())
    return 'Messpunkte', 1 if word == 'lies' else len(r.get('w') or ()) if word == 'hv' else 0


class Tester:
    def __init__(self, ask, store=None):
        self.ask, self.store, self.zero = ask, store, 0.
        self.stray = None                            # F zwischen zwei Kontakten ohne Bauteil, misst der Selbsttest
        self.known = []                              # gemessene Transistoren, siehe versuche.pair()
        self.turned, self.lead = {}, {}              # Phasenfehler je (Bereich, Hz); Ohm der Leitungen je Kontaktpaar
        self.gap = 0.                                # V, um so viel liest DAC_B höher als Leitung D ohne Strom
        self.ohm = {0: FORE, **OHM}                  # 0 = Vorwiderstand an Leitung A. Nach dem Selbsttest die gemessenen Werte
        if store and store.exists():
            try:
                known = json.loads(store.read_text(encoding='utf-8'))
                gap, stray = float(known.pop('abstand', 0)), known.pop('streu', None)
                self.stray = float(stray) if stray is not None and 0 <= float(stray) < REAR else None
                self.gap = gap if abs(gap) < .02 else 0.
                self.ohm.update({int(k): float(v) for k, v in known.items() if int(k) in self.ohm and abs(float(v)/self.ohm[int(k)]-1) < .05})
            except (ValueError, TypeError, OSError, AttributeError):
                pass

    # ---- Grundbefehle ----
    def off(self):
        self.ask('aus')

    def put(self, **s):
        """Ganze Schalterstellung. plus, minus, dig, pegel sind Mengen von Kontakten"""
        self.ask('stelle '+' '.join(f'{k}={bits(v) if k in ("plus", "minus", "dig", "pegel") else v}' for k, v in s.items()))

    def look(self, *sites, count=16):
        """Spannungen an festen Messstellen in V"""
        return [x/1e6-self.zero for x in self.ask(f"lies {count} {' '.join(str(SITE.get(s, s)) for s in sites)}")['w']]

    def series(self, points, sites, wait=300, count=8, speed=1):
        """points: (Leitung A, Leitung D) in mV, D = -1 offen. sites: (Kontakt, Messstelle). Je Punkt eine Liste in V"""
        out, name = [], ','.join(f'{k}:{SITE[s]}' for k, s in sites)
        for at in range(0, len(points), 48):
            w = self.ask(f"folge {wait} {count} {speed} {name} {','.join(f'{round(a)}:{round(b)}' for a, b in points[at:at+48])}")['w']
            out += [[x/1e6-self.zero for x in w[i:i+len(sites)]] for i in range(0, len(w), len(sites))]
        return out

    def begin(self):
        """Nullpunkt holen, damit kleine Ströme stimmen"""
        self.off()
        self.zero = 0.
        self.zero = self.look('NULL', count=64)[0]
        if abs(self.zero) > .05:
            raise Trouble('Der Nullpunkt liegt weit daneben, bitte den Selbsttest starten')

    def scan(self, volt=3.0, micro=3., only=0xFFFFFFFF):
        """Zwischen welchen Kontakten fließt Strom? Menge aus (von, nach). Höchstens 30 µA"""
        rows = self.ask(f'paare {round(volt*1e3)} {round(micro*10)} {only:x}')['zeilen']
        return {(a, b) for a, row in enumerate(rows, 1) for b in range(1, 33) if int(row, 16) >> b-1 & 1}

    # ---- Zwei Beine ----
    def wave(self, a, b, area, freq, count=1250):
        """Wechselstromwiderstand und eine Periode als (V, mA) ohne den Gleichanteil. a = b: Leitung D liegt auf Masse statt am Bauteil"""
        self.put(a=a, b=b, c=a, d=b if a != b else 0, bereich=area, wahl=SITE['MESS_B'])
        r = self.ask(f'welle 600 500 {round(freq*10)} {count}')
        turn = r['rate']/freq                        # Werte je Periode
        whole = int(count/turn)
        last = round(whole*turn)
        volt, flow = [x/1e6 for x in r['c'][:last]], [x/1e3/self.ohm[area] for x in r['w'][:last]]      # V und mA

        def clean(ys):                               # Gleichanteil und langsames Wegdriften abziehen
            k = round(turn)
            first, end = sum(ys[:k])/k, sum(ys[-k:])/k
            step = (end-first)/(len(ys)-k) if len(ys) > k else 0
            return [y-first-step*(i-(k-1)/2) for i, y in enumerate(ys)]
        volt, flow = clean(volt), clean(flow)
        tone = lambda ys: sum(y*cmath.exp(-2j*math.pi*i/turn) for i, y in enumerate(ys))*2/len(ys)
        u, i = tone(volt), tone(flow)
        one = [(round(volt[round(k*turn/64)], 5), round(flow[round(k*turn/64)], 6)) for k in range(64)] if turn >= 64 else [
            (round((u*cmath.exp(2j*math.pi*k/64)).real, 5), round((i*cmath.exp(2j*math.pi*k/64)).real, 6)) for k in range(64)]      # zu wenige Werte je Periode: Grundwelle zeichnen
        return u, i, one+one[:1]

    def late(self, a, b, area, freq):
        """Um welchen Winkel sind die zwei Messkanäle gegeneinander verdreht? An einem freien Kontakt ohne Bauteil müsste er null sein"""
        if (area, freq) not in self.turned:
            k = next(k for k in range(5, 33) if k not in (a, b))
            self.ask('dac 0 0')
            u, i, _ = self.wave(k, k, area, freq, 2000)
            self.ask('dac 0 -1')
            self.turned[area, freq] = cmath.phase(u/i) if abs(i) > 2e-5 and abs(u) > 4e-4 else 0.
        return self.turned[area, freq]

    @staticmethod
    def doubt(area, freq):
        """Kleinster Verlust, den dieser Bereich noch unterscheidet, als Winkel. Die Kapazität von Leitung B lässt einen Teil des Stroms am Widerstand vorbei"""
        return .003+2*math.pi*freq*OHM[area]*REAR

    def impedance(self, a, b, area, freq, count=1250):
        """Wechselstromwiderstand in Ohm nach Abzug von Phasenfehler, leerem Sockel und Leitungen, dazu eine Periode. None: zu wenig Signal"""
        u, i, points = self.wave(a, b, area, freq, count)
        if abs(i) < max(2e-5, .05/self.ohm[area]) or abs(u) < 4e-4:      # unter 50 µV am Messwiderstand ist der Winkel nur Rauschen
            return None, points
        z = u/i*1e3*cmath.exp(-1j*self.late(a, b, area, freq))
        rest = 1/z-2j*math.pi*freq*(self.stray or 0.)
        return (1/rest if abs(rest) > 1e-12 else 1e12)-self.lead.get(frozenset((a, b)), 0.), points

    def reactive(self, a, b, wish=None):
        """Kondensator oder Spule? dict wie two_pins mit Kurve, sonst None. wish: gewünschte Frequenz in Hz"""
        found = None
        for area, freq in [(k, wish) for k in OHM] if wish else ((2, 100), (1, 1000), (3, 100), (1, 20), (3, 1000)):
            z, _ = self.impedance(a, b, area, freq)
            if z is None:                            # zu wenig zum Rechnen
                continue
            if abs(z.imag)/abs(z)**2 < 2*math.pi*freq*(.9e-10 if self.stray is not None else REAR):      # so viel macht schon der leere Sockel aus
                continue
            if abs(z.imag) > max(.04 if wish else .12, 2*self.doubt(area, freq))*abs(z):      # am besten misst es, wo Teil und Widerstand ähnlich groß sind
                fits = abs(math.log(abs(z)/self.ohm[area]))
                if found is None or fits < found[0]:
                    found = fits, z, freq, area
        if not found:
            return None
        _, z, freq, area = found
        z, points = self.impedance(a, b, area, freq, 2000)
        if z is None:
            return None
        w, real, doubt = 2*math.pi*freq, max(z.real, 0.), self.doubt(area, freq)
        loss = real/abs(z.imag)                      # Verlustfaktor; bei der Spule nennt man den Kehrwert Güte
        few = lambda x: f'{x:.2g}'.replace('.', ',') if x < 10 else f'{x:.0f}'
        if z.imag > 0:
            r = dict(kind='spule', title='Spule', value=z.imag/w, ohm=real, fields=[['L', number(z.imag/w, 'H')+f' bei {freq} Hz'], ['RDC', number(real, 'Ω') if loss > 2*doubt else '< '+number(2*doubt*abs(z.imag), 'Ω')], ['Q', few(1/loss) if loss > 2*doubt else '> '+few(.5/doubt)]])
        else:
            c = -1/(w*z.imag)
            r = dict(kind='kondensator', title='Kondensator', value=c, fields=[['C', number(c, 'F')+f' bei {freq} Hz'], *([['ESR', number(real, 'Ω')]] if loss > max(.05, 2*doubt) else []), ['D', few(loss) if loss > 2*doubt else '< '+few(2*doubt)]])
        r['fields'] += [['Z', number(abs(z), 'Ω')], ['φ', f'{math.degrees(cmath.phase(z)):.0f}°'.replace('-', '−') if loss > 2*doubt else '≈ 90°' if z.imag > 0 else '≈ −90°']]
        return dict(result=r, points=points, area=area, freq=freq, z=z)

    def course(self, a, b):
        """Dasselbe Bauteil bei allen Frequenzen"""
        self.begin()
        try:
            seen = [(f, self.reactive(a, b, f)) for f in FREQS]
        finally:
            self.off()
        seen = [(f, m) for f, m in seen if m]
        if not seen:
            return dict(self.show_two(a, b), art='zwei')
        kinds = {m['result']['title'] for _, m in seen}
        rows = [(f'{f} Hz', 'ok', f"{m['result']['fields'][0][0]} {m['result']['fields'][0][1].split(' bei ')[0]}, Z {number(abs(m['z']), 'Ω')}, φ {m['result']['fields'][-1][1]}") for f, m in seen]
        if len(seen) < len(FREQS):
            rows.append(('Hinweis', 'normal', 'Bei den fehlenden Frequenzen ist die Wirkung zu klein zum Messen'))
        if len(kinds) > 1:
            rows.append(('Hinweis', 'normal', 'Je nach Frequenz wirkt es als Spule oder als Kondensator'))
        return dict(signal='ok', title=seen[0][1]['result']['title'] if len(kinds) == 1 else 'Schwingkreis', rows=rows, pins={a: 'Bein 1', b: 'Bein 2'},
                    charts=[bauteile.chart('Wechselstromwiderstand über Frequenz', ('f', 'kHz'), ('Z', 'Ω'), {'': [(f/1e3, round(abs(m['z']), 3)) for f, m in seen]})])

    def shorted(self, a, b):
        """Eine Drahtbrücke zwischen a und b: Ihren Widerstand samt Leitungen merken und künftig abziehen, bis das Programm endet"""
        self.lead.pop(frozenset((a, b)), None)
        self.begin()
        try:
            u, i, _ = self.wave(a, b, 1, 100, 2000)
        finally:
            self.off()
        ohm = (u/i).real*1e3 if abs(i) > .1 else math.inf      # mA. Offen fließt fast nichts
        if ohm > 5:
            return dict(signal='teil', title='Keine Brücke gefunden', rows=[('Hinweis', 'teil', f'Kontakt {a} und {b} mit einem Draht verbinden')], charts=[], pins={a: 'Bein 1', b: 'Bein 2'})
        self.lead[frozenset((a, b))] = max(0., ohm)
        return dict(signal='ok', title='Leitungen gemerkt', rows=[('Abgezogen', 'ok', number(max(0., ohm), 'Ω')), ('Hinweis', 'normal', f'Gilt für Kontakt {a} und {b}, bis das Programm endet')], charts=[], pins={a: 'Bein 1', b: 'Bein 2'})

    def sweep(self, a, b, area, steps=16):
        """Gleichstrom langsam von 0 bis 4,1 V und zurück, danach umgepolt. (V, mA) in der Reihenfolge einer Periode"""
        up = [round(TOP*math.sin(math.pi/2*k/steps)) for k in range(steps+1)]
        out = []
        for sign, plus, minus in ((1, a, b), (-1, b, a)):
            self.put(a=plus, b=minus, d=minus, bereich=area, wahl=SITE['MESS_B'])
            got = self.series([(v, -1) for v in up], ((plus, 'C'), (minus, 'C'), (0, 'MESS_B')), wait=1500 if area == 3 else 400)
            lead = self.lead.get(frozenset((a, b)), 0.)
            half = [(round(sign*(p-m-w/self.ohm[area]*lead), 5), round(sign*w/self.ohm[area]*1e3, 7)) for p, m, w in got]
            out += half+half[-2:0:-1]
        self.off()
        return out+out[:1]

    def two(self, a, b, area=None, freq=None):
        """Zweipol zwischen a und b. area: 1 bis 3 oder None = selbst wählen, ebenso freq in Hz"""
        self.begin()
        try:
            found = self.reactive(a, b, freq) if area is None or freq else None
            if found:
                return found
            points = self.sweep(a, b, area or 1)
            if area is None:
                big = max(points, key=lambda p: abs(p[1]))
                ohm = abs(big[0]/big[1])*1e3 if big[1] else math.inf
                area = 1 if ohm < 3e3 else 2 if ohm < 4e4 else 3
                if area > 1:
                    points = self.sweep(a, b, area)
            floor = max(abs(p[1]) for p in points)
            if floor < 5e-4:
                points = [(u, 0.) for u, _ in points]
            return dict(result=auswertung.two_pins(points, 1), points=points, area=area, freq=1)
        finally:
            self.off()

    # ---- Drei Beine ----
    def three(self, a, b, d, points, area=1, passes=0, want=None, solid=False, near=.5):
        """Leitung A an a, Rückweg an b, Steuerung über 10 kΩ an d. Je Punkt (Va, Vb, Vd, I durch b in mA, I in d in mA, eingestellte Spannung in mV).
        want(Leitung A in mV, Punkt) -> Spannung in mV an DAC_B; damit wird höchstens passes-mal nachgestellt,
        bis sich ein Punkt um weniger als near mV ändert.
        solid: b liegt fest auf Masse, wenn der Kontakt das kann. Dann hebt sich dort nichts, und der Strom kommt vom Vorwiderstand an A"""
        solid = solid and b in geraet.MINUS
        self.put(a=a, d=d, minus={b}) if solid else self.put(a=a, b=b, d=d, bereich=area, wahl=SITE['MESS_B'])
        points, places = list(points), ((a, 'C'), (b, 'C'), (d, 'C'), (0, 'DAC_B'), *([(0, 'KRAFT'), (0, 'MESS_A')] if solid else [(0, 'MESS_B')]))
        out, todo, was = [None]*len(points), list(range(len(points))), {}
        for turn in range(passes+1):
            for k, (va, vb, vd, given, *w) in zip(todo, self.series([points[k] for k in todo], places, wait=600)):
                w = (w[0]-w[1])/self.ohm[0]*self.ohm[area] if solid else w[0]
                g = points[k][1]
                # Steuerstrom aus zwei Messungen am selben Kanal: 1 µA sind nur 10 mV, dafür ist der eingestellte Wert zu ungenau
                out[k] = va, vb, vd, w/self.ohm[area]*1e3, (given-self.gap-vd)/BASE*1e3 if g >= 0 else 0., g
            if turn < passes:
                new = {}
                for k in todo:
                    v, g = points[k]
                    step = want(v, out[k])-g
                    at, before = was.get(k, (g, 0))
                    was[k] = g, step
                    if step*before < 0:              # übers Ziel geschossen: Das Ziel liegt zwischen den letzten zwei Einstellungen
                        step *= (at-g)/(step-before)
                    new[k] = min(TOP, max(0, g+step))
                todo = [k for k in todo if abs(new[k]-points[k][1]) >= near]      # die anderen stimmen schon
                if not todo:
                    break
                for k in todo:
                    points[k] = points[k][0], new[k]
        return out

    def part(self, contacts, ways):
        """Bindeglied zu beine.find(): dieselben Fragen, aber gemessen"""
        me = self

        class Real:
            def conducts(self, plus, minus):
                return (contacts[plus], contacts[minus]) in ways

            def gain(self, control, a, b, polarity):
                g, a, b = contacts[control], contacts[a], contacts[b]
                if polarity > 0:                     # a an Plus, Steuerstrom rund 10 µA
                    a, b, start, sign = a, b, 700, 1
                else:
                    a, b, start, sign = b, a, 3300, -1
                most = 0
                for ib in (.01, .0015):              # bei sehr großer Verstärkung kommen 10 µA gar nicht an, dann gilt der kleine Strom
                    (va, vb, _, i, own, _), = me.three(a, b, g, [(TOP, start)], passes=4, want=steer(sign*ib))
                    own *= sign
                    if own > .3*ib:
                        most = max(most, round((i-(own if sign > 0 else 0))/own))
                        if va-vb > 1:
                            break
                return most

            def switches(self, gate, drain, source, polarity):
                g, dr, so = contacts[gate], contacts[drain], contacts[source]
                high, low = (dr, so) if polarity > 0 else (so, dr)
                off, on, again = (p[3] for p in me.three(high, low, g, [(TOP, v if polarity > 0 else TOP-v) for v in (0, TOP, 0)]))
                return on > 1 and on > 20*max(off, 0) and on > 2*again      # in einer Spule steigt der Strom von selbst und fällt nicht wieder
        return Real()

    def bipolar(self, base, collector, emitter, sign):
        """Kennlinienfeld in der Form von quelle.transistor()"""
        a, b = (collector, emitter) if sign > 0 else (emitter, collector)
        steps = [0, 100, 200, 300, 400, 550, 700, 900, 1200, 1600, 2000, 2500, 3000, 3500, TOP]
        field, solid, last, before = [], sign > 0 and emitter in geraet.MINUS, {}, 0
        for ib in quelle.BASE:
            push = ib*BASE/1e6*1e3                   # mV am Vorwiderstand der Basis
            near, passes = min(1.5, max(.5, push/20)), 9 if ib <= 1 else 4      # unter 0,5 mV stellt der Spannungsgeber nichts. Kleine Ströme brauchen länger, bis sie stimmen
            start = [(v, 700+push if sign > 0 else max(0, v-700-push)) for v in steps]
            guess = lambda area: [(v, min(TOP, max(0, last[area, v]+sign*(push-before)))) if (area, v) in last else (v, w) for v, w in start]      # weiter von der vorigen Kurve, das spart Zeit
            got = self.three(a, b, base, guess(1), passes=passes, want=steer(sign*ib/1e3), solid=solid, near=near)
            last = {(1, v): p[5] for v, p in zip(steps, got)}
            if not solid:                            # mit größerem Rückweg entstehen die Punkte bei kleiner Spannung
                more = self.three(a, b, base, guess(2)[4:], 2, passes=passes, want=steer(sign*ib/1e3), near=near)
                last.update({(2, v): p[5] for v, p in zip(steps[4:], more)})
                got += more
            before = push
            curve = []
            for va, vb, vd, i, own, _ in sorted(got, key=lambda p: p[0]-p[1]):
                if abs(abs(own)*1e3-ib) > .1*ib+.1:  # Steuerstrom nicht erreicht, etwa bei zu kleiner Spannung
                    continue
                uce = va-vb
                ic = i-abs(own) if sign > 0 and not solid else i
                ube = vd-vb if sign > 0 else va-vd
                if uce > (curve[-1][0]+.004 if curve else -.001):
                    curve.append((round(max(0, uce), 4), round(max(0, ic), 5), round(ube, 5)))
            if len(curve) > 5:
                field.append(dict(ib=ib, sign=sign, points=curve))
        self.off()
        return field

    def mosfet(self, gate, drain, source, sign):
        """Messwerte in der Form von bauteile.mosfet(). Der Strom ist mit rund 8 mA kleiner als dort"""
        a, b = (drain, source) if sign > 0 else (source, drain)
        gates = [round(TOP*k/32) for k in range(33)]
        got = []
        if sign < 0 and source in geraet.PLUS:       # Source fest an 3,3 V, sonst zieht der Strom sie nach unten
            self.put(volt=33, plus={source}, b=drain, d=gate, bereich=1, wahl=SITE['MESS_B'])
            got = [(va, vb, vd, w/self.ohm[1]*1e3, 0., 0) for va, vb, vd, w in self.series([(0, round(3300*k/32)) for k in range(32, -1, -1)], ((source, 'C'), (drain, 'C'), (gate, 'C'), (0, 'MESS_B')), wait=600)]
            self.off()
        if not got or got[-1][3] < 1:                # 3,3 V reichen nicht: mit 4,1 V, dafür weniger genau
            got = self.three(a, b, gate, [(TOP, g if sign > 0 else TOP-g) for g in gates], solid=True)
        ugs = lambda p: p[2]-p[1] if sign > 0 else p[0]-p[2]
        transfer = [(round(max(0, ugs(p))+1e-9, 4), round(max(0, p[3])+1e-9, 5)) for p in got]      # genau die Hälfte rundet MicroPython sonst anders als der PC
        start = None
        for (g1, i1), (g2, i2) in zip(transfer, transfer[1:]):
            if i1 < .25 <= i2:                       # zwischen den Punkten ist der Strom eher quadratisch
                start = g1+(g2-g1)*(.5-math.sqrt(max(0, i1)))/(math.sqrt(i2)-math.sqrt(max(0, i1)))
                break
        top = got[-1]
        weak = min(got, key=lambda p: abs(ugs(p)-3.3))
        leak = max(abs(p[4]) for p in self.three(a, b, gate, [(0, TOP if sign > 0 else 0), (TOP, TOP if sign > 0 else 0)], solid=sign > 0))
        lines = {}
        for want in (1, 3, 6):
            pair = next(((p, q) for p, q in zip(transfer, transfer[1:]) if p[1] < want <= q[1]), None)
            if pair is None:
                continue
            (g1, i1), (g2, i2) = pair
            u = g1+(g2-g1)*(math.sqrt(want)-math.sqrt(i1))/(math.sqrt(i2)-math.sqrt(i1))
            run = self.three(a, b, gate, [(v, u*1e3 if sign > 0 else max(0, v-u*1e3)) for v in range(0, TOP+1, 273)], passes=2, want=lambda _, q: ((q[1]+u) if sign > 0 else (q[0]-u))*1e3, solid=sign > 0)
            line = [(round(max(0, q[0]-q[1]), 4), round(max(0, q[3]), 5)) for q in run if abs(ugs(q)-u) < .05]
            if len(line) > 5:
                lines[f'{de(u)} V'] = line
        (va, vb, _, i, _, _), = self.three(source if sign > 0 else drain, drain if sign > 0 else source, gate, [(2500, 0 if sign > 0 else TOP)])
        self.off()
        return dict(sign=sign, leak=leak if leak > 5e-3 else 0., body=va-vb, most=round(ugs(top), 1), weak=(weak[0]-weak[1], max(weak[3], 1e-6)), full=(top[0]-top[1], max(top[3], 1e-6)), high=None, start=start, lines=lines, transfer=transfer)

    def jfet(self, gate, a, b):
        line = self.three(a, b, gate, [(v, 0) for v in range(0, TOP+1, 273)], passes=4, want=lambda _, p: p[1]*1e3)
        points = []
        for area in (1, 2, 3):
            for va, vb, vg, i, _, _ in self.three(a, b, gate, [(TOP, g) for g in range(0, 1001, 100)], area):
                if vg <= vb and va-vb > 1.5:
                    points.append((round(vg-vb, 4), round(max(0, i), 6)))
        self.off()
        line = [(round(max(0, p[0]-p[1]), 4), round(max(0, p[3]), 5)) for p in line]
        return dict(top=line[-1][1], line=line, transfer=sorted(points))

    def latch(self, anode, cathode, gate):
        """Thyristor: sperrt, zündet mit kleinem Strom ins Gate, bleibt an?"""
        off, on, after = (p[3] for p in self.three(anode, cathode, gate, [(TOP, 0), (TOP, TOP), (TOP, 0)]))
        return off < .05 and on > 1 and after > 1

    def neighbours(self, used):
        """Freie Kontakte neben den gefundenen, die nächsten zuerst. Ein isoliertes Bein sieht die Suche sonst nicht"""
        side = lambda k: k <= 16
        near = [k for k in range(1, 33) if k not in used and any(side(k) == side(u) and abs(k-u) <= 3 for u in used)]
        return sorted(near, key=lambda k: min(abs(k-u) for u in used))

    # ---- Automatisch ----
    def auto(self, area=None):
        """area: Messbereich, falls es ein Zweipol ist. None = selbst wählen"""
        self.begin()
        try:
            return self._auto(area)
        finally:
            self.off()

    def _auto(self, area):
        ways = self.scan() or self.scan(4.)          # blaue und weiße LEDs leiten manchmal erst über 3 V
        used = sorted({k for w in ways for k in w})
        plain = lambda signal, title, rows, pins=None: dict(signal=signal, title=title, rows=rows, charts=[], pins=pins or {k: 'leitet' for k in used})
        if not used:
            return arten.hidden(self) or plain('teil', 'Kein Bauteil gefunden', [('Hinweis', 'normal', 'Sehr kleine Kondensatoren und Widerstände über 1 MΩ findet die Suche nicht. Kontakte dann von Hand wählen')])
        chip = len(used) >= 8 and len(ways) > .7*len(used)*(len(used)-1)      # über die Schutzdioden leitet bei einem Chip fast jedes Bein zu jedem
        parts = [] if chip else arten.groups(ways)
        if len(parts) > 1:
            found = arten.several(self, parts, ways)
            if found:
                return found
        if len(used) == 2:
            a, b = used
            # Eine Diode, oder steckt ein MOSFET oder Thyristor dahinter? Ein offenes Gate lädt sich irgendwie auf, dann leitet der MOSFET auch in beide Richtungen
            for g in self.neighbours(used):
                normal = len(ways) == 2 and arten.depletion(self, g, a, b)
                if normal:
                    return normal
                for p, m in sorted(ways):                    # die eingebaute Diode zeigt beim N-Kanal von Source nach Drain, beim P-Kanal umgekehrt
                    real = self.part((g, p, m), ways)
                    if real.switches(0, 2, 1, 1):
                        return self.show_mosfet(g, m, p, 1)
                    if real.switches(0, 1, 2, -1):
                        return self.show_mosfet(g, p, m, -1)
                    if len(ways) == 1 and self.latch(g, m, p):
                        return plain('ok', 'Thyristor', [('IGT', 'ok', '< 0,4 mA'), bauteile.NO_MAINS], {p: 'Gate', m: 'Kathode', g: 'Anode'})
            if len(ways) == 1:
                (p, m), = ways
                hard = next(filter(None, (arten.stiff(self, g, p, m) for g in self.neighbours(used))), None)
                if hard:
                    return hard
            return self.closer(self.show_two(a, b, area))
        if len(used) == 3:
            return self.show_regulator(used, ways) or arten.reference(self, used, ways) or arten.chain(self, used, ways) or arten.biased(self, used, ways) or arten.leaky(self, used, ways) or self.show_three(used, ways)
        if len(used) == 4 and len(ways) == 5:
            volt = {}
            for p, m in sorted(ways):
                self.put(a=p, b=m, bereich=1)
                (va, vb, w), = self.series([(2500, -1)], ((p, 'C'), (m, 'C'), (0, 'MESS_B')))
                volt[p, m] = va-vb
            into, out = {a for a, _ in ways}, {b for _, b in ways}
            r = bauteile.judge_bridge(dict(ways=volt))
            return dict(r, pins={**{k: '~' for k in used}, **{k: '+' for k in out-into}, **{k: '−' for k in into-out}})
        found = arten.network(self, used, ways) or not chip and (arten.star(self, used, ways) or len(used) == 4 and arten.bridge(used, ways))
        if found:
            return found
        if chip:
            return dict(self.chip(used, ways), charts=[])
        pairs = sorted({tuple(sorted(w)) for w in ways})
        return plain('teil', f'{len(used)} Beine leiten, Art nicht erkannt', [('Leitet', 'normal', ', '.join(f'{a} – {b}' for a, b in pairs[:12])+(' …' if len(pairs) > 12 else '')), ('Logikchip?', 'normal', 'dafür den Reiter „Logikchip“ nehmen')])

    def closer(self, r):
        """Zweipol gefunden: genauer hinsehen, je nachdem, was es ist"""
        if r['title'] == 'Widerstand':
            r = arten.ldr(self, r)
        if r['title'] in ('Widerstand', 'Spule'):
            return farbringe.compare(self, r)
        if r['title'] in ('Diode', 'Schottky-Diode'):
            return self.blocking(arten.diode(self, r))
        if r['title'] == 'Infrarot-LED':
            by = {n: k for k, n in r['pins'].items()}
            return arten.coupler(self, by['Anode'], by['Kathode'], arten.opposite(by['Anode'], by['Kathode'])) or r
        return r

    def show_two(self, a, b, area=None, freq=None):
        m = self.two(a, b, area, freq)
        r = m['result']
        signal = 'teil' if r['kind'] in ('offen', 'unklar') else 'ok'
        names = {a: 'Bein 1', b: 'Bein 2'}
        if r['kind'] in ('diode', 'led'):
            plus = a if max(m['points'], key=lambda p: abs(p[1]))[1] > 0 else b
            names = {plus: 'Anode', a+b-plus: 'Kathode'}
            r = dict(r, fields=[f for f in r['fields'] if f[0] != 'Richtung'])
        if r['kind'] == 'zener':                     # in Durchlassrichtung bleibt die Spannung kleiner
            plus = a if max(m['points'])[0] < -min(m['points'])[0] else b
            names = {plus: 'Anode', a+b-plus: 'Kathode'}
        lead = self.lead.get(frozenset((a, b)))
        return dict(signal=signal, title=r['title'], rows=[(n, signal, t) for n, t in r['fields']]+([('Abgezogen', 'normal', number(lead, 'Ω'))] if lead else []), charts=[bauteile.chart('Strom über Spannung', ('U', 'V'), ('I', 'mA'), {'': m['points']})], pins=names, result=r, points=m['points'], area=m['area'], freq=m['freq'])

    def pair(self, kinds):
        """Ein oder zwei gleichartige Teile aus kinds: an vier eigenen Kontakten, oder in Reihe an dreien. werte: einzeln, reihe: beide zusammen, falls gemessen"""
        pairs = sorted({tuple(sorted(w)) for w in self.scan()})
        used = sorted({k for p in pairs for k in p})
        no = dict(signal='teil', title='Passt nicht zur Aufgabe', rows=[('Hinweis', 'normal', 'Ein oder zwei gleiche Bauteile einlegen, jedes in zwei eigene Kontakte')], charts=[], pins={k: 'leitet' for k in used})
        if (len(pairs), len(used)) not in ((1, 2), (2, 4), (3, 3)):
            return no
        seen = [(self.show_two(*p), p) for p in pairs]
        kind = seen[0][0]['result']['kind']
        if kind not in kinds or any(r['result']['kind'] != kind for r, _ in seen):
            return no
        name, unit, many = {'widerstand': ('R', 'Ω', 'Widerstände'), 'kondensator': ('C', 'F', 'Kondensatoren'), 'spule': ('L', 'H', 'Spulen')}[kind]
        if len(seen) == 1:
            return dict(seen[0][0], werte=[seen[0][0]['result']['value']])
        own = lambda x: x[0]['result']['value']
        seen.sort(key=own, reverse=kind == 'kondensator')
        both = own(seen.pop()) if len(seen) == 3 else None      # in Reihe: bei Widerstand und Spule der größte Wert, beim Kondensator der kleinste
        a, b = map(own, seen)
        if both and abs((a*b/(a+b) if kind == 'kondensator' else a+b)/both-1) > .06:
            return no
        rows = [(f'{name}{i+1}', 'ok', f"{auswertung.number(own(x), unit)} an Kontakt {x[1][0]} und {x[1][1]}") for i, x in enumerate(seen)]
        return dict(signal='ok', title=f'Zwei {many}', rows=rows+([('In Reihe', 'ok', auswertung.number(both, unit))] if both else []), charts=[], pins={k: 'Bein' for k in used}, werte=[a, b], reihe=both, art_teil=kind)

    def show_mosfet(self, g, d, s, sign):
        found = sign > 0 and arten.reference(self, [g, d, s], {(s, d)})
        if found:
            return found
        m = self.mosfet(g, d, s, sign)
        found = arten.igbt(m)
        if found:
            return dict(found, pins={g: 'Gate', d: 'Kollektor', s: 'Emitter'})
        r = bauteile.judge_mosfet(m)
        if m['most'] < 3.2 and m['weak'][0] >= .2:   # so viel Spannung kam gar nicht ans Gate
            r['rows'] = [(n, 'normal', 'nicht messbar bei UGS 3,3 V') if n == 'Logikpegel' else (n, a, t) for n, a, t in r['rows']]
        return dict(r, pins={g: 'Gate', d: 'Drain', s: 'Source'})

    def show_three(self, used, ways):
        r = beine.find(self.part(used, ways), used)
        self.off()
        pins = {used[p-1]: n for p, n in r['pins'].items()}
        by = {n: k for k, n in pins.items()}
        if 'Kollektor' in by:
            sign = 1 if 'NPN' in r['title'] else -1
            found = arten.darlington(self, by, sign)
            if found:
                return found
            field = self.bipolar(by['Basis'], by['Kollektor'], by['Emitter'], sign)
            if [c for c in field if c['ib'] in quelle.SHOWN]:
                shown = [ib for ib in quelle.SHOWN if any(c['ib'] == ib for c in field)]
                seen = auswertung.three_pins(field)
                curve = field[len(field)//2]['points']
                if min(curve, key=lambda p: abs(p[0]-2))[2] < .45:      # Silizium braucht über 0,55 V
                    seen = dict(seen, title=seen['title']+', Germanium')
                weak = [('Hinweis', 'normal', 'Verstärkt sehr wenig: ein Leistungstransistor oder beschädigt')] if max((p[1]*1e3/curve_['ib'] for curve_ in field for p in curve_['points']), default=0) < 10 else []
                return dict(signal='ok', title=seen['title'], rows=[(n, 'ok', t) for n, t in seen['fields']]+weak, pins=pins, result=seen, field=field, shown=shown, wege=sorted(ways),
                            charts=[bauteile.chart('Ausgang: IC über UCE, je Basisstrom eine Kurve', ('UCE', 'V'), ('IC', 'mA'), {f'{ib} µA': [p[:2] for p in next(c for c in field if c['ib'] == ib)['points']] for ib in shown})])
        elif 'Drain' in by:
            return self.show_mosfet(by['Gate'], by['Drain'], by['Source'], 1 if 'N-Kanal' in r['title'] else -1)
        elif 'JFET' in r['title']:
            a, b = [k for k, n in pins.items() if n != 'Gate']
            return dict(bauteile.judge_jfet(self.jfet(by['Gate'], a, b)), pins=pins)
        if r['title'] == 'Verstärkt nicht':
            return arten.star(self, used, ways) or dict(r, charts=[], pins={k: 'leitet' for k in used})
        if len(ways) == 6:                           # alle Wege in beide Richtungen: Potentiometer?
            ohm = {}
            for a, b in ((0, 1), (1, 2), (0, 2)):
                seen = self.two(used[a], used[b])['result']
                ohm[a, b] = seen.get('value') if seen['kind'] == 'widerstand' else None
            if all(ohm.values()):
                (a, b), both = max(ohm.items(), key=lambda x: x[1])
                mid = 3-a-b
                m = bauteile.judge_pot(dict(ohm=(ohm[tuple(sorted((a, mid)))], ohm[tuple(sorted((mid, b)))], both)))
                return dict(m, pins={used[a]: 'Ende', used[mid]: 'Schleifer', used[b]: 'Ende'})
        return dict(r, charts=[], pins=pins or {k: 'leitet' for k in used})

    # ---- Logikchip ----
    def logic(self, kind, place):
        """Dasselbe Urteil wie in logik.check(), aber mit dem echten Gerät"""
        return logik.check(kind, 'gut', place, Rig(self))

    def outputs(self, place, volt):
        """Welche Beine sind Ausgänge? Sie halten dagegen, wenn 100 kΩ nach unten oder 10 kΩ nach oben ziehen. Eingänge folgen. So treibt nie jemand gegen einen Ausgang"""
        plus, minus, outs = logik.contact(14, place), logik.contact(7, place), set()
        power = dict(plus={plus}, minus={minus}, volt=33 if volt == 3.3 else 50, wahl=SITE['C'])
        try:
            for _ in range(2):                       # offene Eingänge können schwanken, darum zweimal
                for pin in range(1, 14):
                    if pin == 7 or pin in outs:
                        continue
                    k = logik.contact(pin, place)
                    self.put(**dict(power, b=k, c=k, bereich=3))
                    self.ask('dac 0 -1')
                    if self.look('C', count=4)[0] > 2:
                        outs.add(pin)
                        continue
                    self.put(**dict(power, d=k, c=k))
                    self.ask('dac 0 3300')
                    if self.look('C', count=4)[0] < .8:
                        outs.add(pin)
            return outs
        finally:
            self.off()

    def chip(self, used, ways):
        """Logikchip mit 14 Beinen: Lage, Ausgänge und Verknüpfung finden, dann prüfen"""
        plain = lambda title, rows, signal='teil': dict(signal=signal, title=title, rows=rows, pins={k: 'leitet' for k in used})
        place, turned = logik.seat(used, ways) or (None, False)
        if place is None:
            return plain('Chip nicht erkannt', [('Beine', 'normal', str(len(used)))])
        if turned:
            return plain('Bitte Chip umdrehen', [('Versorgung', 'teil', 'Der Chip steckt verkehrt herum, es wurde nichts eingeschaltet')])
        if not logik.powered(place):
            return dict(plain('', []), **logik.move(place, [p for p in logik.PLACES if logik.powered(p)]))
        best, outs = None, set()
        try:
            for volt in (3.3, 5):                    # 74LS und 40xx brauchen 5 V
                outs = self.outputs(place, volt)
                gates = logik.layout(outs) if outs else None
                if not gates:
                    continue
                kind = next(k for k, t in logik.TYPES.items() if t[1] is gates)
                if not logik.fits(kind, place):
                    return dict(plain('', []), **logik.move(place, [p for p in logik.PLACES if logik.fits(kind, p)]))
                tables = logik.measure(Rig(self), kind, place, volt)
                wrong, kinds = logik.closest(gates, tables)
                if best is None or wrong < best[0]:
                    best = wrong, kinds, tables
                if not wrong:
                    break
        except (Trouble, geraet.Refused) as e:
            if 'Kurzschluss' not in str(e):
                raise
            return dict(plain('Chip defekt', [('Vorprüfung', 'defekt', str(e))], 'defekt'), pins={logik.contact(p, place): p for p in range(1, 15)}, bad=[logik.contact(14, place), logik.contact(7, place)])
        if best is None or best[0]*2 > len(best[2]):
            return plain('Chip nicht erkannt', [('Beine', 'normal', str(len(used))), ('Ausgänge', 'normal', ', '.join(f'Pin {p}' for p in sorted(outs)) or 'keine gefunden')])
        _, kinds, tables = best
        r = logik.verdict(logik.blank(kinds[0], place, False), kinds[0], place, tables)
        like = [('Verhält sich wie', 'ok', ' oder '.join(kinds))]
        return dict(r, rows=like+r['rows'], kurz=like+[x for x in r['kurz'] if x[0] != 'Typ'])

    # ---- Bis 36 V, nur mit der Taste am Gerät ----
    def blocking(self, r):
        """Diode: Sperrspannung oder Zenerspannung dazu messen, wenn die Kathode in Kontakt 1 bis 4 steckt. Nicht bei LED und Schottky, sie halten oft weniger aus"""
        if r['title'] != 'Diode':
            return r
        by = {n: k for k, n in r['pins'].items()}
        if by['Kathode'] not in geraet.HIGH:
            return dict(r, rows=r['rows']+[('Hinweis', 'normal', 'Mit der Kathode in Kontakt 1 bis 4 misst es auch die Sperrspannung')])
        try:
            self.put(hv=by['Kathode'], b=by['Anode'], c=by['Anode'], bereich=1, wahl=SITE['C'])      # direkt am Bein messen, sonst zählen die Schalter im Rückweg mit
        except Trouble as e:
            return self.without(r, e)
        got = self.ask(f'hv 5000 {bauteile.HIGH*1000} 250 5 150 0')
        half = len(r['points'])//2                   # je Hälfte eine Richtung, zuerst hinauf, dann hinunter
        through = max((r['points'][:half//2+1], r['points'][half:half+half//2+1]), key=lambda ps: max(abs(i) for _, i in ps))
        forward = [(abs(u), abs(i)) for u, i in through]
        back = [(0., 0.)]+[(round(u/1e3-w/1e6, 3), i/1e3 if i > 20 else 0.) for u, i, w in zip(got['u'], got['i'], got['w'])]
        seen = bauteile.judge_high(dict(forward=forward, back=back))
        if seen['title'] == 'Z-Diode':
            return dict(seen, pins=r['pins'])
        return dict(r, rows=r['rows']+[('UR', *bauteile.reach(back))])

    def without(self, r, e):
        """Am PC gestartet, ohne Taste am Gerät: Das Ergebnis gilt, nur ohne den Teil mit hoher Spannung"""
        if 'Taste' not in str(e):
            raise e
        return dict(r, rows=r['rows']+[('Hinweis', 'normal', 'Für die Messung bis 36 V mit der Taste am Gerät starten')])

    def show_regulator(self, used, ways):
        """Sieht es aus wie ein Spannungsregler? Dioden von der Masse zu Eingang und Ausgang und vom Ausgang zum Eingang. Dann in Stufen hinauf, None = keiner"""
        if not set(used) <= geraet.HIGH:
            return None
        drop = {}
        for p, m in sorted(ways):
            self.put(a=p, b=m, bereich=2)
            (va, vb), = self.series([(3000, -1)], ((p, 'C'), (m, 'C')))
            drop[p, m] = va-vb
        self.off()
        leads = lambda p, m, most: drop.get((p, m), 9) < min(most, drop.get((m, p), 9)-.3)
        way = next((w for w in permutations(used) if w[1] in geraet.MINUS and drop.get((w[1], w[0]), 9) < .8*(drop.get((w[1], w[2]), 9)+drop.get((w[2], w[0]), 9)) and leads(w[1], w[0], 1) and leads(w[1], w[2], 1) and leads(w[2], w[0], 2)), None)
        if not way:
            return None
        guess = dict(signal='teil', title='Vermutlich ein Spannungsregler', rows=[], charts=[], pins=dict(zip(way, ('Eingang', 'Masse', 'Ausgang'))))
        for most in (6, 7.5, bauteile.HIGH):         # kleine Regler vertragen am Eingang nicht viel: nur weiter hinauf, solange der Ausgang noch steigt
            try:
                r = self.regulator(*way, most)
            except Trouble as e:
                return self.without(guess, e)
            if r.get('verlauf') == 'aus':
                return None
            if r.get('verlauf') not in ('folgt', 'steigt'):
                break
        return r

    def high(self, one, two):
        """Beide Richtungen. Leitet es schon bei 4 V, bleibt die hohe Spannung in dieser Richtung aus"""
        if one not in geraet.HIGH or not 1 <= two <= 32 or one == two:
            raise Trouble('Bein 1 muss in Kontakt 1 bis 4 stecken')
        self.begin()
        try:
            low = self.sweep(one, two, 1)
            half = len(low)//2
            parts = {}
            for name, plus, minus, points in (('forward', one, two, low[:half//2+1]), ('back', two, one, [(-u, -i) for u, i in low[half:half+half//2+1]])):
                points = [(max(0., u), max(0., i)) for u, i in points]
                if points[-1][1] < .05 and plus in geraet.HIGH:
                    self.put(hv=plus, b=minus, c=minus, bereich=1, wahl=SITE['C'])
                    r = self.ask(f'hv 5000 {bauteile.HIGH*1000} 250 20 300 0')
                    points += [(round(u/1e3-w/1e6, 3), i/1e3 if i > 20 else 0.) for u, i, w in zip(r['u'], r['i'], r['w'])]
                parts[name] = points
        finally:
            self.off()
        r = bauteile.judge_high(parts)
        if two not in geraet.HIGH:
            r = dict(r, rows=r['rows']+[('Hinweis', 'normal', 'Andere Richtung '+ f'nur bis 4 V geprüft, weil Kontakt {two} keine hohe Spannung kann')])
        return dict(r, pins={one: 'Bein 1', two: 'Bein 2'})

    def regulator(self, into, mass, out, most=bauteile.HIGH):
        if into not in geraet.HIGH or out not in geraet.HIGH or mass not in geraet.MINUS or len({into, mass, out}) < 3:
            raise Trouble('Eingang und Ausgang in Kontakt 1 bis 4, Masse in Kontakt 2 oder 3')
        self.begin()
        try:
            self.put(hv=into, minus={mass}, wahl=10+out)
            r = self.ask(f'hv 5000 {round(most*1e3)} 250 20 500 1')
        finally:
            self.off()
        points = [(round(u/1e3, 3), round(max(0, w/1e6*TEILER), 3)) for u, w in zip(r['u'], r['w'])]
        far = 12 if most > 10 else 5                 # Schritte zu 0,25 V, so lange muss der Ausgang gleich bleiben
        return dict(bauteile.judge_regulator(dict(points=points, far=far, most=most, own=max(0, r['i'][-1]/1e3) if r['i'] else 0)), pins={into: 'Eingang', mass: 'Masse', out: 'Ausgang'})

    # ---- Kontakte ----
    def joined(self):
        """Welche Kontakte sind direkt verbunden? Für den Kontakttest der Deckel und für Kabel"""
        self.begin()
        ways = self.scan(2, 18.5)
        groups = []
        for a, b in sorted(ways):
            if a < b and (b, a) in ways:
                near = [g for g in groups if a in g or b in g]
                groups = [g for g in groups if g not in near]+[{a, b} | {k for g in near for k in g}]
        groups = sorted(map(sorted, groups))
        rows = [('Verbunden', 'ok', ' – '.join(map(str, g))) for g in groups]
        return dict(signal='ok' if groups else 'teil', title=f"{len(groups)} Verbindung{'' if len(groups) == 1 else 'en'}" if groups else 'Keine Verbindung', rows=rows, charts=[], pins={k: f'Gruppe {n}' for n, g in enumerate(groups, 1) for k in g})

    # ---- Selbsttest mit leerem Sockel ----
    def selftest(self):
        rows, good = [], lambda name, ok, text: rows.append((name, 'ok' if ok else 'defekt', text))
        self.off()
        self.zero = 0.
        self.turned, self.lead = {}, {}
        try:
            zero, main, high = self.look('NULL', 'V33', 'HV', count=64)
            good('Nullpunkt', abs(zero) < .01, number(zero, 'V'))
            self.zero = zero if abs(zero) < .05 else 0.
            good('Spannung 3,3 V am Board', abs(main/3.3-1) < .05, de(main)+' V')
            good('Hohe Spannung', high*11 < 6, 'aus')
            heat = (self.look('TEMP')[0]-.5)*100
            good('Temperatur', 5 < heat < 55, f'{heat:.0f} °C')
            ways = self.scan()
            if ways:
                a, b = min(ways)
                return dict(signal='teil', title='Sockel leer machen', rows=rows+[('Sockel', 'teil', f'zwischen Kontakt {a} und {b} fließt Strom, der Test hört hier auf')], charts=[], pins={a: 'leitet', b: 'leitet'})
            rows.append(('Sockel', 'ok', 'leer'))
            # eingebauter Widerstand 1 kΩ an Leitung A
            self.put(ref=1)
            self.ask('dac 3000 -1')
            push, at = self.look('KRAFT', 'MESS_A', count=200)
            seen = at/((push-at)/FORE) if push-at > .01 else math.inf
            good('Referenz 1 kΩ', abs(seen/1e3-1) < .025, f'{de(seen, 1)} Ω' if math.isfinite(seen) else 'kein Strom')
            fore = FORE*1000/seen if abs(seen/1e3-1) < .025 else FORE      # der Referenz glauben, damit den Vorwiderstand bestimmen
            fresh = {0: fore}
            for area, usual in OHM.items():
                self.put(a=5, b=5, bereich=area)
                self.ask('dac 4000 -1')
                push, at, w = self.look('KRAFT', 'MESS_A', 'MESS_B', count=600)
                real = w/((push-at)/fore) if push-at > 1e-4 else math.inf
                exact = area < 3                     # bei 100 kΩ fallen am Vorwiderstand nur 8 mV ab, zum Abgleichen zu wenig
                good(f"Messbereich {number(usual, 'Ω')}", abs(real/usual-1) < (.03 if exact else .1), number(real, 'Ω') if math.isfinite(real) else 'kein Strom')
                if exact and abs(real/usual-1) < .03:
                    fresh[area] = real
            angle = max((self.late(5, 5, area, 1000) for area in OHM), key=abs)
            good('Phase', abs(angle) < .2, f'{de(math.degrees(angle), 1)}°'.replace('-', '−'))
            u, i, _ = self.wave(5, 6, 3, 2000, 2000)
            stray = max(0., (i/u*1e-3*cmath.exp(1j*self.late(5, 6, 3, 2000))).imag/(2*math.pi*2000)) if abs(u) > .1 else math.inf
            good('Leere Kontakte', stray < REAR, number(stray, 'F') if stray < 1 else 'kein Signal')
            self.off()
            self.put(d=5, c=5)                       # Leitung D ohne Strom: Wie weit liegt sie neben ihrer Quelle?
            gaps = []
            for mv in (500, 2000, 3500):
                self.ask(f'dac 0 {mv}')
                given, at = self.look('DAC_B', 'C', count=200)
                gaps.append(given-at)
            gap = sum(gaps)/3
            good('Steuerleitung', max(map(abs, gaps)) < .02, f"{number(gap, 'V')} Abstand")
            lost = []
            for k in range(1, 33):                   # Strom über Leitung A hinein und B heraus, C und D lesen mit
                self.put(a=k, b=k, c=k, d=k, bereich=1)
                self.ask('dac 1000 -1')
                w, c, d = self.look('MESS_B', 'C', 'D', count=4)
                if w < .1 or not w-.02 < c < 1 or abs(c-d) > .02:
                    lost.append(k)
            good('Messleitungen', not lost, 'an allen 32 Kontakten' if not lost else 'fehlt an Kontakt '+', '.join(map(str, lost)))
            for volt, name in ((33, 3.3), (50, 5.)):
                self.put(volt=volt)
                at = self.look('DUT')[0]
                good(f'Versorgung {de(name, 1)} V', abs(at/name-1) < .05, de(at)+' V')
                self.off()
            dead = {'Plus': [], 'Minus': [], 'Digital': []}
            for k in sorted(geraet.PLUS):
                self.put(volt=33, plus={k}, c=k, wahl=SITE['C'])
                if abs(self.look('C', count=4)[0]-3.3) > .2:
                    dead['Plus'].append(k)
            self.off()
            for k in sorted(geraet.MINUS):
                self.put(minus={k}, a=k, c=k)
                self.ask('dac 1000 -1')
                if self.look('C', count=4)[0] > .1:
                    dead['Minus'].append(k)
            self.off()
            for k in sorted(geraet.DIGITAL):
                seen = []
                for level in (set(), {k}):
                    self.put(volt=33, dig={k}, pegel=level, c=k)
                    seen.append(self.look('C', count=4)[0])
                if seen[0] > .3 or seen[1] < 2.9:
                    dead['Digital'].append(k)
            for name, gone in dead.items():
                good('Schalter '+name, not gone, 'alle in Ordnung' if not gone else 'fehlt an Kontakt '+', '.join(map(str, gone)))
        finally:
            self.off()
        bad = [r for r in rows if r[1] == 'defekt']
        if not bad:
            self.ohm.update(fresh)
            self.gap, self.stray = gap, stray
            if self.store:
                self.store.write_text(json.dumps(dict(fresh, abstand=gap, streu=stray)), encoding='utf-8')
            rows.append(('Abgleich', 'ok', 'gespeichert'))
        return dict(signal='defekt' if bad else 'ok', title='Gerät nicht verwenden' if bad else 'Gerät in Ordnung', rows=rows, charts=[], pins={})


class Rig(geraet.Device):
    """Das echte Gerät mit denselben Befehlen und Sperren wie geraet.Device"""

    def __init__(self, tester):
        self.tester = tester
        super().__init__(part=True)

    def off(self):
        self.volt, self.checked, self.power, self.levels, self.high = 0, False, {}, {}, None
        self.tester.off()

    def precheck(self, plus, minus):                 # die Prüfung mit kleinem Strom macht das Board selbst, direkt vor dem Einschalten
        self.checked = (plus, minus)

    def supply(self, plus, minus, volt):
        super().supply(plus, minus, volt)
        self.set({})

    def drive(self, levels):
        super().drive(levels)
        self.set(levels)

    def set(self, levels, read=0):
        s = dict(plus={k for k, v in self.power.items() if v}, minus={k for k, v in self.power.items() if not v}, dig=set(), pegel=set(), volt=33 if self.volt == 3.3 else 50, wahl=SITE['C'])
        line = {'A': 0, 'D': -1}
        for k, way in (geraet.routes(levels) or {}).items():
            one = levels[k]
            if way == 'S' and k in geraet.DIGITAL:
                s['dig'].add(k)
                s['pegel'] |= {k} if one else set()
            elif way == 'S' or way == 'B' and one:
                s['plus' if one else 'minus'].add(k)
            else:
                s[way.lower()] = k
                if way == 'B':
                    s['bereich'] = 1
                else:
                    line[way] = min(TOP, round(self.volt*1e3)) if one else 0
        if read:
            s['c'] = read
        try:
            self.tester.put(**s)
        except Exception as e:
            self.volt, self.power = 0, {}
            raise geraet.Refused(str(e)) from None
        self.tester.ask(f"dac {line['A']} {line['D']}")

    def read(self, contact):
        if contact in self.levels or contact in self.power:
            raise geraet.Refused('Dieser Kontakt wird gerade gesteuert')
        self.set(self.levels, contact)
        volt = self.tester.look('C', count=4)[0]
        return 1 if volt > 2 else 0 if volt < .8 else None
