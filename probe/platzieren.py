"""Erster Entwurf der Platinen: ordnet die Bauteile maßstäblich an, ohne Leiterbahnen.

Aufruf: python platzieren.py [haupt] [kopf] [licht] [licht_rechts] [ruecken]   (ohne Angabe alle drei)
Die Plätze der Hauptplatine stehen in plaetze.json; mit "ruecken" werden sie neu gerechnet, das dauert einige Minuten. Danach verlegen.py.
Überschreibt eine vorhandene Datei nur, solange darin keine Leiterbahn liegt. Koordinaten wie im Gehäuse: Mitte der Europlatine, y nach hinten."""
import os
import json
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

import cv2
import numpy as np

HIER = Path(__file__).resolve().parent
KI = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/KiCad/11.0'
BIB = KI / 'share/kicad/footprints'
R = .25   # Raster der Belegung in mm


def lies(t):
    keller = [[]]
    for w in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', t):
        if w == '(':
            keller.append([])
        elif w == ')':
            x = keller.pop(); keller[-1].append(x)
        else:
            keller[-1].append(w)
    return keller[0][0]


def schreib(x):
    return '(' + ' '.join(schreib(i) if isinstance(i, list) else i for i in x) + ')'


def kinder(x, name):
    return [i for i in x if isinstance(i, list) and i and i[0] == name]


def netzliste(plan):
    with tempfile.TemporaryDirectory() as d:
        z = Path(d) / 'n.net'
        subprocess.run([KI / 'bin/kicad-cli.exe', 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', z, plan], check=True, capture_output=True, timeout=60)
        n = lies(z.read_text(encoding='utf-8'))
    s = lambda v: v.strip('"')
    teile = {}
    for c in kinder(kinder(n, 'components')[0], 'comp'):
        pfad = s(kinder(kinder(c, 'sheetpath')[0], 'tstamps')[0][1]) + s(kinder(c, 'tstamps')[0][1])
        teile[s(kinder(c, 'ref')[0][1])] = dict(fp=s(kinder(c, 'footprint')[0][1]), wert=kinder(c, 'value')[0][1], pfad=pfad, blatt=s(kinder(kinder(c, 'sheetpath')[0], 'names')[0][1]).strip('/'))
    netze = {}
    for x in kinder(kinder(n, 'nets')[0], 'net'):
        for k in kinder(x, 'node'):
            netze[s(kinder(k, 'ref')[0][1]), s(kinder(k, 'pin')[0][1])] = kinder(x, 'name')[0][1]
    return teile, netze


def grund(fp):
    b, n = fp.split(':')
    f = lies((BIB / f'{b}.pretty/{n}.kicad_mod').read_text(encoding='utf-8'))
    xy = [(float(p[1]), float(p[2])) for g in f if isinstance(g, list) and g[0].startswith('fp_') and any('CrtYd' in str(k) for k in g)
          for p in (kinder(g, 'start') + kinder(g, 'end') + kinder(g, 'mid') + [q for pt in kinder(g, 'pts') for q in kinder(pt, 'xy')])]
    for g in f:                       # runde Umrisse, zum Beispiel Messpunkte
        if isinstance(g, list) and g[0] == 'fp_circle' and any('CrtYd' in str(k) for k in g):
            (cx, cy), (ex, ey) = ((float(v) for v in kinder(g, n)[0][1:3]) for n in ('center', 'end'))
            r = float(np.hypot(ex-cx, ey-cy)); xy += [(cx-r, cy-r), (cx+r, cy+r)]
    x, y = zip(*xy)
    return f, (min(x), min(y), max(x), max(y))


def dreh(x, y, w):
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[w]


def wende(x):
    """Footprint auf die Unterseite: y gespiegelt, Winkel umgekehrt, Lagen getauscht, wie KiCad es speichert."""
    if not isinstance(x, list):
        return re.sub(r'^"([FB])\.', lambda m: '"B.' if m[1] == 'F' else '"F.', x)
    y = [wende(i) for i in x]
    if y[0] in ('at', 'start', 'end', 'mid', 'center', 'xy', 'offset') and len(y) > 2 and not isinstance(y[1], list):
        y[2] = f'{-float(y[2]):g}'
        if len(y) > 3 and y[0] == 'at':
            y[3] = f'{-float(y[3]):g}'
    if y[0] == 'effects':
        j = kinder(y, 'justify')
        j[0].append('mirror') if j else y.append(['justify', 'mirror'])
    if y[0] == 'model':
        return x
    return y


def kasten(k, w):
    p = [dreh(k[i], k[j], w) for i in (0, 2) for j in (1, 3)]
    return min(a for a, _ in p), min(b for _, b in p), max(a for a, _ in p), max(b for _, b in p)


class Platine:
    def __init__(self, plan, breite, tiefe, sperren, eigene_kaesten=None):
        self.teile, self.netze = netzliste(plan)
        self.b, self.t, self.ziel = breite, tiefe, plan.with_suffix('.kicad_pcb')
        self.frei = np.ones((round(tiefe/R), round(breite/R)), bool)
        self.frei[:2] = self.frei[-2:] = False; self.frei[:, :2] = self.frei[:, -2:] = False
        self.frei_unten, self.unten = self.frei.copy(), set()      # Belegung der Unterseite, Teile dort
        for s in sperren:
            self.sperr(*s)
        self.fp = {f: grund(f) for f in {t['fp'] for t in self.teile.values()}}
        for f, k in (eigene_kaesten or {}).items():
            self.fp[f] = (self.fp[f][0], k)
        self.lage, self.offen, self.leisten = {}, [], set()

    def ij(self, x, y):   # Gehäuse-Koordinaten -> Raster (Zeile 0 = hinten)
        return (self.t/2-y)/R, (x+self.b/2)/R

    def sperr(self, x0, y0, x1, y1, seiten=2):
        i1, j0 = self.ij(x0, y0); i0, j1 = self.ij(x1, y1)
        for f in (self.frei, self.frei_unten)[:seiten]:
            f[max(0, int(np.floor(i0+1e-6))):max(0, int(np.ceil(i1-1e-6))), max(0, int(np.floor(j0+1e-6))):max(0, int(np.ceil(j1-1e-6)))] = False

    def kontur(self, ref):
        k = self.fp[self.teile[ref]['fp']][1]
        return (k[0], -k[3], k[2], -k[1]) if ref in self.unten else k

    def fest(self, ref, x, y, w=0, belegt=None):
        k = kasten(self.fp[self.teile[ref]['fp']][1], w)
        self.lage[ref] = (x, y, w)
        durch = any(p[2] == 'thru_hole' for p in kinder(self.fp[self.teile[ref]['fp']][0], 'pad'))
        self.sperr(*(belegt or (x+k[0], y-k[3], x+k[2], y-k[1])), seiten=2 if durch else 1)

    def pin(self, ref, nr):
        f = self.fp[self.teile[ref]['fp']][0]; x, y, w = self.lage[ref]
        p = next(p for p in kinder(f, 'pad') if p[1].strip('"') == nr); a = kinder(p, 'at')[0]
        dx, dy = dreh(float(a[1]), float(a[2])*(-1 if ref in self.unten else 1), w)
        return x+dx, y-dy

    def setze(self, ref, zx, zy):
        """An den freien Platz, der dem Wunschort am nächsten liegt."""
        frei = self.frei_unten if ref in self.unten else self.frei
        summe = np.pad(np.cumsum(np.cumsum(~frei, 0), 1), ((1, 0), (1, 0)))
        best = None
        for w in (0, 90):
            k = kasten(self.kontur(ref), w)
            h, b = int(np.ceil((k[3]-k[1])/R)), int(np.ceil((k[2]-k[0])/R))
            voll = summe[h:, b:]-summe[:-h, b:]-summe[h:, :-b]+summe[:-h, :-b]
            i, j = np.nonzero(voll == 0)
            if not len(i):
                continue
            x, y = (j+b/2)*R-self.b/2, self.t/2-(i+h/2)*R
            d = np.hypot(x-zx, y-zy); m = d.argmin()
            if best is None or d[m] < best[0]:
                best = d[m], x[m]-(k[0]+k[2])/2, y[m]+(k[1]+k[3])/2, w, (i[m], i[m]+h, j[m], j[m]+b)
        if best is None:
            self.offen.append(ref); return
        _, x, y, w, (i0, i1, j0, j1) = best
        self.lage[ref] = (x, y, w); frei[i0:i1, j0:j1] = False

    def rest(self, anker):
        """Große Teile zum Ort ihres Blattes, kleine zu den Teilen, mit denen sie verbunden sind."""
        gross = lambda r: -np.prod([self.fp[self.teile[r]['fp']][1][2]-self.fp[self.teile[r]['fp']][1][0], self.fp[self.teile[r]['fp']][1][3]-self.fp[self.teile[r]['fp']][1][1]])
        strom = {'"GND"', '"+5V"', '"+3V3"', '"DUT_V"'}
        an = {}
        for (r, p), n in self.netze.items():
            if n not in strom:
                an.setdefault(n, []).append((r, p))
        for ref in sorted((r for r in self.teile if r not in self.lage), key=gross):
            orte = [self.pin(r, p) for (q, qp), n in self.netze.items() if q == ref and n not in strom for r, p in an[n] if r in self.lage and r != ref]
            z = anker(ref, self.teile[ref])
            if orte and not (ref[0] == 'U' and z):
                z = np.mean(orte, 0)
            self.setze(ref, *(z if z is not None else (0, 0)))

    def stuetzen(self):
        """Jeder Stützkondensator gehört zu einem Baustein desselben Blattes mit derselben Versorgung: Paare von Anschlüssen."""
        strom, paare, voll = {'"+5V"', '"+3V3"', '"HV_5V"', '"DUT_ROH"'}, [], {}
        zahl = lambda r: int(re.sub(r'\D', '', r))
        for c in sorted((r for r in self.teile if r[0] == 'C'), key=zahl):
            n = next((self.netze.get((c, p)) for p in '12' if self.netze.get((c, p)) in strom), None)
            if n is None or '"GND"' not in (self.netze.get((c, '1')), self.netze.get((c, '2'))):
                continue
            nah = sorted((voll.get((u, n), 0), zahl(u), u, p) for (u, p), m in self.netze.items() if m == n and u[0] == 'U' and self.teile[u]['blatt'] == self.teile[c]['blatt'])
            if nah:
                _, _, u, p = nah[0]; voll[u, n] = voll.get((u, n), 0)+1
                paare.append(((c, '1' if self.netze[c, '1'] == n else '2'), (u, p), 7.))
        return paare

    def datei(self, kanten, texte=(), loecher=(), ringe=()):
        if self.ziel.exists() and '(segment' in self.ziel.read_text(encoding='utf-8'):
            raise SystemExit(f'{self.ziel.name} enthält schon Leiterbahnen und wird nicht überschrieben.')
        NS = uuid.UUID('0d2d8a0e-6a52-4c0f-8a57-6b3f1c9e7a11'); neu = lambda *a: f'"{uuid.uuid5(NS, "/".join(map(str, a)))}"'
        nr = {n: i+1 for i, n in enumerate(sorted(set(self.netze.values())))}
        ox, oy = 60+self.b/2, 60+self.t/2
        aus = ['(kicad_pcb (version 20241229) (generator "part_spy") (generator_version "9.0") (general (thickness 1.6)) (paper "A3")',
               '(layers (0 "F.Cu" signal) (4 "In1.Cu" signal) (6 "In2.Cu" signal) (2 "B.Cu" signal) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user))',
               '(setup (pad_to_mask_clearance 0))', '(net 0 "")'] + [f'(net {i} {n})' for n, i in nr.items()]
        for ref, (x, y, w) in sorted(self.lage.items()):
            t = self.teile[ref]; f = lies(schreib(self.fp[t['fp']][0]))
            f = [g for g in f if not (isinstance(g, list) and g[0] in ('version', 'generator', 'generator_version', 'uuid'))]
            if ref in self.unten:
                f = wende(f)
            f[1] = f'"{t["fp"]}"'
            if ref in self.leisten:   # Umriss als zwei einzelne Leisten 1 x 16
                f = [g for g in f if not (isinstance(g, list) and (g[0] in ('fp_line', 'fp_rect', 'fp_arc', 'fp_poly', 'model')))]
                modell = '"${KICAD11_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x16_P2.54mm_Vertical.step"'
                for x0 in (0, 15.24):
                    f += [lies(f'(fp_rect (start {x0-1.8} -1.8) (end {x0+1.8} 39.9) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") (uuid {neu(ref, "hof", x0)}))'),
                          lies(f'(fp_rect (start {x0-1.33} -1.33) (end {x0+1.33} 39.43) (stroke (width 0.12) (type solid)) (fill no) (layer "F.SilkS") (uuid {neu(ref, "druck", x0)}))'),
                          lies(f'(model {modell} (offset (xyz {x0} 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')]
            for g in f:
                if isinstance(g, list) and g[0] in ('property', 'fp_text', 'pad'):
                    a = kinder(g, 'at')[0]
                    if w:
                        a[3:4] = [str((float(a[3]) if len(a) > 3 else 0)+w)]
                    if g[0] == 'property' and g[1] in ('"Reference"', '"Value"'):
                        g[2] = f'"{ref}"' if g[1] == '"Reference"' else t['wert']
                        kinder(g, 'layer')[0][1] = '"B.Fab"' if ref in self.unten else '"F.Fab"'
                    if g[0] == 'pad' and kinder(g, 'drill') and kinder(g, 'drill')[0][1] == '0.2':
                        kinder(g, 'drill')[0][1] = '0.3'       # Wärmebohrungen unter dem ESP32: 0,3 mm fertigt jeder Hersteller ohne Aufpreis
                    if g[0] == 'pad' and (ref, g[1].strip('"')) in self.netze:
                        n = self.netze[ref, g[1].strip('"')]; g.append(['net', str(nr[n]), n])
            for g in kinder(f, 'zone'):       # Sperrflächen stehen in diesem Dateiformat in Koordinaten der Platine, nicht des Bauteils
                for q in kinder(kinder(kinder(g, 'polygon')[0], 'pts')[0], 'xy'):
                    a, b = dreh(float(q[1]), float(q[2]), w); q[1:3] = [f'{ox+x+a:.4f}', f'{oy-y+b:.4f}']
            f[3:3] = [['uuid', neu(ref)], ['at', f'{ox+x:.3f}', f'{oy-y:.3f}', str(w)], ['path', f'"{t["pfad"]}"']]
            aus.append(schreib(f))
        for i, (x0, y0, x1, y1) in enumerate(kanten):
            aus.append(f'(gr_rect (start {ox+x0:.2f} {oy-y1:.2f}) (end {ox+x1:.2f} {oy-y0:.2f}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid {neu("kante", i)}))')
        for i, ring in enumerate(ringe):
            aus.append('(gr_poly (pts '+' '.join(f'(xy {ox+x:.3f} {oy-y:.3f})' for x, y in ring)+f') (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid {neu("ring", i)}))')
        for i, (x, y, d) in enumerate(loecher):
            aus.append(f'(gr_circle (center {ox+x:.2f} {oy-y:.2f}) (end {ox+x+d/2:.2f} {oy-y:.2f}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid {neu("loch", i)}))')
        for i, (s, x, y, g) in enumerate(texte):
            aus.append(f'(gr_text "{s}" (at {ox+x:.2f} {oy-y:.2f} 0) (layer "F.SilkS") (uuid {neu("text", i)}) (effects (font (size {g} {g}) (thickness {g*.15:.2f}))))')
        self.ziel.write_text('\n'.join(aus)+'\n)\n', encoding='utf-8', newline='\n')
        print(f'{self.ziel.name}: {len(self.lage)} von {len(self.teile)} Teilen untergebracht, {100*self.frei.mean():.0f} % der Fläche oben noch frei'
              + (f', unten {100*self.frei_unten.mean():.0f} %, {len(self.unten)} Teile unten' if self.unten else ''), self.offen or '')


# Alles aus einer Europlatine: Hauptplatine, SMD-Adapter 54 x 44, runde Kopfplatine Ø 66, zwei Seitenlichter 8 x 35,2
ADAPTER, KOPF, LICHT = (-80, -50, -26, -6), (47, 17, 33), [(66, -32.4), (76, -32.4)]   # Kasten; Mitte und Radius; Mitten
KABEL_Y = 6.2             # Mitte des Steckers auf dem Seitenlicht, 8,8 mm neben der LED an der Säule
LICHT_MASS, RECHTS, REST = (8, 35.2), 44.5, (46.5, -50, 60, -18)      # Maße des Seitenlichts; rechter Rand der Hauptplatine; Reststück, das die Seitenlichter hält
FUGE, STEG = 2, 4
LOECHER = [(-76, 46), (-2, 46), (-76, 0), (28, -20)]   # im Gehäuse gleich; (-2, 46) stützt die USB-Buchse
BUCHSEN = {'J9': (-18, -25.5), 'J13': (-18, -44.5)}   # Kupferringe für Drähte mit Ringöse zu den Buchsen in den Seitenwänden
BEIDSEITIG = False      # einseitig ist bei JLCPCB deutlich billiger, siehe KOSTEN.md
UNTEN = ('Plus schalten', 'Minus schalten', 'Hebelsockel und Schutz') if BEIDSEITIG else ()       # Blätter auf der Unterseite, unter dem Wechselkopf


FEIN = .05   # Raster der Umrisse in mm


NEU, START = False, None
RUECKEN = dict(luft=.25, laeufe=6, schritte=7_000_000)
# Wo kurze Wege nicht nur Platz sparen, sondern die Schaltung davon abhängt
NAH = [(('C6', '1'), ('D1', '1'), 8.), (('C6', '2'), ('U3', '3'), 8.),                # Ausgangskreis des 30-V-Wandlers
       (('R41', '1'), ('U27', '8'), 5.), (('R41', '2'), ('U27', '7'), 5.)]             # Messwiderstand am Strommesser


def gewicht(netz):
    name = netz.rsplit('/', 1)[-1]
    if name == 'SW':
        return 8.                    # Schaltknoten des Wandlers
    if name.startswith(('HV_FB', 'HV_COMP', 'LIM', 'ADC_0', 'ADC_1', 'ADC_CAP', 'FREI', 'HV_GATE')):
        return 4.                    # empfindliche Regel- und Messleitungen
    return 2. if name.startswith(('HV_5V', 'PUF_', 'BER', 'USB_', 'CC', 'DUT_ROH', 'ADC_CLK')) else 1.


def flaechen():
    """Hauptplatine allein und die ganze Tafel samt Stegen, als Bild im Raster FEIN."""
    X, Y = np.meshgrid((np.arange(160/FEIN)+.5)*FEIN-80, 50-(np.arange(100/FEIN)+.5)*FEIN)
    kx, ky, r = KOPF
    kasten = lambda a, b, c, d, w=0: (X > a-w) & (X < c+w) & (Y > b-w) & (Y < d+w)
    abstand = np.hypot(X-kx, Y-ky)
    haupt = ~(kasten(*ADAPTER, FUGE) | (abstand < r+FUGE) | kasten(kx-.7*r, ky, 99, 99) | kasten(kx, ky-.7*r, 99, 99)   # schmale Zipfel neben dem Kreis fallen weg
              | kasten(38, -38, 99, -18, FUGE) | (X > RECHTS))
    n, marke, werte, _ = cv2.connectedComponentsWithStats(haupt.astype('uint8'), connectivity=4)
    haupt = marke == 1+werte[1:, 4].argmax()
    tafel = haupt | kasten(*ADAPTER) | (abstand < r)
    s = STEG/2
    for a, b, c, d in ((-26.1, -17-s, -26+FUGE+.1, -17+s), (-44-s, -6.1, -44+s, -6+FUGE+.1), (-70-s, -6.1, -70+s, -6+FUGE+.1)):
        tafel |= kasten(a, b, c, d)
    for w in np.radians((165, 205, 240)):          # Kreis an der Hauptplatine
        laengs, quer = (X-kx)*np.cos(w)+(Y-ky)*np.sin(w), (Y-ky)*np.cos(w)-(X-kx)*np.sin(w)
        tafel |= (laengs > r-.2) & (laengs < r+FUGE+.3) & (abs(quer) < s)
    tafel |= kasten(*REST) | kasten(RECHTS-.1, -50, REST[0]+.1, -47.5) | kasten(RECHTS-.1, -43, REST[0]+.1, -40.2)
    for x, y in LICHT:                             # Seitenlichter nebeneinander, das erste hängt am Reststück
        b, h = LICHT_MASS[0]/2, LICHT_MASS[1]/2
        tafel |= kasten(x-b, y-h, x+b, y+h)
        for m in (y-7, y+7):
            tafel |= kasten(x-b-FUGE-.1, m-1.5, x-b+.1, m+1.5)
    return haupt, tafel


def umrisse(bild):
    gross = cv2.copyMakeBorder(bild.astype('uint8'), 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0)
    ringe, _ = cv2.findContours(gross, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return [[((x-1.5)*FEIN-80, 50-(y-1.5)*FEIN) for x, y in cv2.approxPolyDP(k, .6, True)[:, 0]] for k in ringe if cv2.contourArea(k) > 400]


def hauptplatine():
    haupt, tafel = flaechen()
    p = Platine(HIER/'elektronik/probe.kicad_sch', 160, 100, [(x-4, y-4, x+4, y+4) for x, y in LOECHER])
    i, j = np.indices(p.frei.shape)
    innen = cv2.erode(haupt.astype('uint8'), np.ones((25, 25), 'uint8'), borderValue=0)
    p.frei &= innen[(i*R/FEIN+R/FEIN/2).astype(int), (j*R/FEIN+R/FEIN/2).astype(int)] > 0
    p.frei_unten &= p.frei
    p.unten = {r for r, t in p.teile.items() if t['blatt'] in UNTEN and r != 'J8'}
    sx, sy = -30, 10                                   # Mitte des Wechselkopfs
    p.fest('J8', sx-19.05, sy-7.62, 90, (sx-21, sy-9.5, sx+21, sy-5.7)); p.sperr(sx-21, sy+5.7, sx+21, sy+9.5)   # dazwischen und daneben ist unter dem Kopf Platz
    p.fest('SW1', 42, -45.1)                           # zwei Drähte zur Taste im Deckel
    p.leisten = {'J8'}                                 # zwei Buchsenleisten, dazwischen dürfen Teile sitzen
    p.fest('J1', -14, 46.2, 180); p.fest('J3', 3.7, 45.5, 90); p.fest('J2', -30.5, 45, 180)      # genau unter dem Kabelschacht der Säule
    for r, x, y, w in (('J4', -71.1, 18.2, 270), ('J5', 9.1, 18.2, 90), ('J15', 3.7, 41.7, 90), ('J16', 10, -46.5, 90), ('J17', 30, -46.5, 90)):
        p.fest(r, x, y, w)
    p.sperr(-80, 15.2, -75.2, 21.2, 1); p.sperr(15.2, 15.2, 23.5, 21.2, 1)      # hier gehen die Flachkabel zu den Seitenlichtern flach heraus und dann nach oben
    for r, (x, y) in BUCHSEN.items():
        p.fest(r, x, y, 0, (x-6.5, max(y-6.5, -50), x+6.5, y+6.5))   # der Körper M12 endet 1,2 mm über der Platine
    orte = {'Strom aus USB-C': (-10, 34), 'Spannung bis 36 V': (28, -28), 'Kamerakopf, Display, Licht': (-28, 36), 'Versorgung des Prüflings': (4, 12), 'Messteil': (6, -4), 'Strombegrenzung bis 36 V': (12, -30),
            'Kontakte 1 bis 4': (-20, 18), 'Digitale Kontakte, Wächter': (0, 26), 'Rückkopplung, schnelle Leitungen, Selbsttest': (0, -8),
            'Plus schalten': (-60, 34), 'Minus schalten': (-30, 10), 'Hebelsockel und Schutz': (-30, 9), 'Messleitungen': (-40, 28)}
    leer, fest = p.frei.copy(), set(p.lage)
    p.rest(lambda ref, t: orte.get(t['blatt']))
    plaetze = HIER/'plaetze.json'      # das Rücken dauert Minuten, deshalb liegt das beste Ergebnis hier; mit "ruecken" wird neu gerechnet
    if plaetze.exists() and not NEU:
        gemerkt = json.loads(plaetze.read_text(encoding='utf-8'))
        if set(gemerkt) != set(p.lage):
            raise SystemExit('plaetze.json passt nicht mehr zum Schaltplan: python platzieren.py ruecken')
        p.lage = {k: tuple(v) for k, v in gemerkt.items()}
    elif not BEIDSEITIG:
        import ruecken
        if START:
            p.lage.update({k: tuple(v) for k, v in START.items()})
        ruecken.ruecken(__import__(__name__) if __name__ != '__main__' else __import__('sys').modules['__main__'], p, leer, fest, p.stuetzen()+NAH, gewicht=gewicht, **RUECKEN)
    p.datei([], [('PART_SPY', 53.2, -34, 1.6)], [(x, y, 3.2) for x, y in LOECHER], umrisse(tafel))
    return p


def kopfplatine():
    """Rund, 66 mm. Alle Teile auf der Unterseite: Die LEDs leuchten nach unten, bestückt wird nur eine Seite. Gezeichnet mit Blick auf die Teile."""
    esp, r = 'RF_Module:ESP32-S3-WROOM-1', 33
    loecher = [(-21.2, 21.2), (-21.2, -21.2), (0, -30)]
    p = Platine(HIER.parent/'kamerakopf/elektronik/kamerakopf.kicad_sch', 2*r, 2*r, [(-6, -6, 6, 6)]+[(x-2.8, y-2.8, x+2.8, y+2.8) for x, y in loecher], {esp: (-9.75, -12.75, 9.75, 13.45)})   # Mitte: Kamera
    i, j = np.indices(p.frei.shape)
    p.frei &= np.hypot((j+.5)*R-r, (i+.5)*R-r) < r-.6
    p.fest('U1', 18.9, 0, 270)              # Antenne rechts am Rand
    for k, grad in enumerate((37, 62, 118, 157.5, 202.5, 247.5, 292.5, 323)):   # je eine LED hinter jedem der acht Felder
        x, y = 27*np.cos(np.radians(grad)), 27*np.sin(np.radians(grad))
        p.fest(f'D{k+1}', round(x, 2), round(y, 2))
    p.fest('J2', 0, 15, 180); p.fest('J1', -14, 0, 90)
    p.fest('JP1', -19.35, 2.8); p.fest('JP2', -19.35, 6.28); p.fest('C28', -19.875, .7)      # Lötbrücken für Autofokus neben Kontakt 23 und 24
    p.rest(lambda ref, t: (0, -14))
    p.datei([(-5, -5, 5, 5)], loecher=[(0, 0, 2*r)]+[(x, y, 2.7) for x, y in loecher])
    return p


def seitenlicht(seite=1):
    """Links (1) und rechts (-1) spiegelbildlich: Das Ende an der Säule liegt hier oben, das Flachkabel kommt aus der Säule gerade in den Stecker."""
    p = Platine(HIER.parent/'seitenlicht/elektronik/seitenlicht.kicad_sch', *LICHT_MASS, [])
    p.ziel = p.ziel.with_name('seitenlicht.kicad_pcb' if seite > 0 else 'seitenlicht_rechts.kicad_pcb')
    p.fest('D1', 0, 15, 0); p.fest('D2', 0, -15, 180); p.fest('J1', -.4*seite, KABEL_Y, 90 if seite > 0 else 270)      # zwei LEDs im Abstand 30 mm
    p.rest(lambda ref, t: (0, -9) if ref == 'C2' else (0, -2))
    p.datei([(-LICHT_MASS[0]/2, -LICHT_MASS[1]/2, LICHT_MASS[0]/2, LICHT_MASS[1]/2)])
    return p


if __name__ == '__main__':
    import sys
    NEU = 'ruecken' in sys.argv
    wahl = [a for a in sys.argv[1:] if a != 'ruecken'] or ['haupt', 'kopf', 'licht', 'licht_rechts']
    for a in wahl:
        dict(haupt=hauptplatine, kopf=kopfplatine, licht=seitenlicht, licht_rechts=lambda: seitenlicht(-1))[a]()
