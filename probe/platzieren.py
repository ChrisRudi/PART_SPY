"""Erster Entwurf der Platinen: ordnet die Bauteile maßstäblich an, noch ohne Leiterbahnen.

Aufruf: python platzieren.py   schreibt elektronik/probe.kicad_pcb und ../kamerakopf/elektronik/kamerakopf.kicad_pcb
Überschreibt eine vorhandene Datei nur, solange darin keine Leiterbahn liegt. Koordinaten wie im Gehäuse: Mitte der Europlatine, y nach hinten."""
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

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
    x, y = zip(*xy)
    return f, (min(x), min(y), max(x), max(y))


def dreh(x, y, w):
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[w]


def kasten(k, w):
    p = [dreh(k[i], k[j], w) for i in (0, 2) for j in (1, 3)]
    return min(a for a, _ in p), min(b for _, b in p), max(a for a, _ in p), max(b for _, b in p)


class Platine:
    def __init__(self, plan, breite, tiefe, sperren, eigene_kaesten=None):
        self.teile, self.netze = netzliste(plan)
        self.b, self.t, self.ziel = breite, tiefe, plan.with_suffix('.kicad_pcb')
        self.frei = np.ones((round(tiefe/R), round(breite/R)), bool)
        self.frei[:2] = self.frei[-2:] = False; self.frei[:, :2] = self.frei[:, -2:] = False
        for s in sperren:
            self.sperr(*s)
        self.fp = {f: grund(f) for f in {t['fp'] for t in self.teile.values()}}
        for f, k in (eigene_kaesten or {}).items():
            self.fp[f] = (self.fp[f][0], k)
        self.lage, self.offen = {}, []

    def ij(self, x, y):   # Gehäuse-Koordinaten -> Raster (Zeile 0 = hinten)
        return (self.t/2-y)/R, (x+self.b/2)/R

    def sperr(self, x0, y0, x1, y1):
        i1, j0 = self.ij(x0, y0); i0, j1 = self.ij(x1, y1)
        self.frei[max(0, int(np.floor(i0+1e-6))):max(0, int(np.ceil(i1-1e-6))), max(0, int(np.floor(j0+1e-6))):max(0, int(np.ceil(j1-1e-6)))] = False

    def fest(self, ref, x, y, w=0, belegt=None):
        k = kasten(self.fp[self.teile[ref]['fp']][1], w)
        self.lage[ref] = (x, y, w)
        self.sperr(*(belegt or (x+k[0], y-k[3], x+k[2], y-k[1])))

    def pin(self, ref, nr):
        f = self.fp[self.teile[ref]['fp']][0]; x, y, w = self.lage[ref]
        p = next(p for p in kinder(f, 'pad') if p[1].strip('"') == nr); a = kinder(p, 'at')[0]
        dx, dy = dreh(float(a[1]), float(a[2]), w)
        return x+dx, y-dy

    def setze(self, ref, zx, zy):
        """An den freien Platz, der dem Wunschort am nächsten liegt."""
        summe = np.pad(np.cumsum(np.cumsum(~self.frei, 0), 1), ((1, 0), (1, 0)))
        best = None
        for w in (0, 90):
            k = kasten(self.fp[self.teile[ref]['fp']][1], w)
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
        self.lage[ref] = (x, y, w); self.frei[i0:i1, j0:j1] = False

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

    def datei(self, kanten, texte=(), loecher=()):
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
            f[1] = f'"{t["fp"]}"'
            for g in f:
                if isinstance(g, list) and g[0] in ('property', 'fp_text', 'pad'):
                    a = kinder(g, 'at')[0]
                    if w:
                        a[3:4] = [str((float(a[3]) if len(a) > 3 else 0)+w)]
                    if g[0] == 'property' and g[1] in ('"Reference"', '"Value"'):
                        g[2] = f'"{ref}"' if g[1] == '"Reference"' else t['wert']
                        kinder(g, 'layer')[0][1] = '"F.Fab"'
                    if g[0] == 'pad' and (ref, g[1].strip('"')) in self.netze:
                        n = self.netze[ref, g[1].strip('"')]; g.append(['net', str(nr[n]), n])
            f[3:3] = [['uuid', neu(ref)], ['at', f'{ox+x:.3f}', f'{oy-y:.3f}', str(w)], ['path', f'"{t["pfad"]}"']]
            aus.append(schreib(f))
        for i, (x0, y0, x1, y1) in enumerate(kanten):
            aus.append(f'(gr_rect (start {ox+x0:.2f} {oy-y1:.2f}) (end {ox+x1:.2f} {oy-y0:.2f}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid {neu("kante", i)}))')
        for i, (x, y, d) in enumerate(loecher):
            aus.append(f'(gr_circle (center {ox+x:.2f} {oy-y:.2f}) (end {ox+x+d/2:.2f} {oy-y:.2f}) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid {neu("loch", i)}))')
        for i, (s, x, y, g) in enumerate(texte):
            aus.append(f'(gr_text "{s}" (at {ox+x:.2f} {oy-y:.2f} 0) (layer "F.SilkS") (uuid {neu("text", i)}) (effects (font (size {g} {g}) (thickness {g*.15:.2f}))))')
        self.ziel.write_text('\n'.join(aus)+'\n)\n', encoding='utf-8', newline='\n')
        print(f'{self.ziel.name}: {len(self.lage)} von {len(self.teile)} Teilen untergebracht, {100*self.frei.mean():.0f} % der Fläche noch frei', self.offen or '')


# Aussparungen in der Europlatine (ohne Trennfuge): SMD-Adapter 54 x 44, Kopfplatine 50 x 32
ADAPTER, KOPF = (26, 6, 80, 50), (-80, -50, -30, -18)   # beide im Eck, damit der Rest eine zusammenhängende Fläche bleibt
FUGE = 2
LOECHER = [(-76, 46), (19, 46), (76, -1), (76, -46), (-76, -11.5)]   # neben den Ecken, die herausbrechen; (19, 46) stützt die USB-Buchse
BUCHSEN = {'J9': (-21, -45), 'J13': (-2, -45), 'J11': (-21, -26), 'J12': (-2, -26), 'J10': (13, -45), 'J14': (32, -45)}   # Buchsen im Deckel, ihr Bolzen M4 geht durch die Platine


def hauptplatine():
    a, k = ADAPTER, KOPF
    loch = [(x-4, y-4, x+4, y+4) for x, y in LOECHER]
    p = Platine(HIER/'elektronik/probe.kicad_sch', 160, 100, loch+[(a[0]-FUGE-.5, a[1]-FUGE-.5, 80, 50), (k[0], -50, k[2]+FUGE+.5, k[3]+FUGE+.5)])
    p.fest('J8', -49.05, -3.62, 90, (-66, -9, 5, 17))   # Hebelsockel, Mitte -30/4, Platz nach dem üblichen Maß 68,8 x 25,1
    p.fest('SW1', 52, -42)
    p.fest('J1', 6, 46.2, 180); p.fest('J3', 43.1, 0, 90); p.fest('J2', -30, 45, 180)
    for r, x, y, w in (('J4', -76, 24, 270), ('J5', 19, 31, 90), ('J6', -76, 0, 270), ('J7', 17, -24, 0)):
        p.fest(r, x, y, w)
    for r, (x, y) in BUCHSEN.items():
        p.fest(r, x, y, 0, (x-6.5, max(y-6.5, -50), x+6.5, y+6.5))   # der Körper M12 endet 1,2 mm über der Platine
    orte = {'Strom aus USB-C': (8, 34), 'Spannung bis 30 V': (42, -22), 'Kamerakopf, Display, Licht': (-12, 42), 'Versorgung des Prüflings': (16, 18), 'Messteil': (28, -8), 'Kennlinien bis 30 V': (26, -30),
            'Plus schalten': (-60, 40), 'Minus schalten': (0, -28), 'Messleitungen': (-32, 25)}
    p.rest(lambda ref, t: orte.get(t['blatt']))
    f = FUGE
    p.datei([(-80, -50, 80, 50), (a[0]-f, a[1]-f, a[0], 27), (a[0]-f, 31, a[0], 46), (a[0]+4, a[1]-f, 74, a[1]),
             (k[2], -46, k[2]+f, k[3]+f), (k[0]+4, k[3], -57, k[3]+f), (-53, k[3], k[2]-4, k[3]+f)],
            [('PART_SPY', 66, -25, 2)], [(x, y, 3.2) for x, y in LOECHER])
    return p


def kopfplatine():
    esp = 'RF_Module:ESP32-S3-WROOM-1'
    p = Platine(HIER.parent/'kamerakopf/elektronik/kamerakopf.kicad_sch', 50, 32, [(-25, -16, -18.5, -4)], {esp: (-9.75, -12.75, 9.75, 13.45)})
    p.fest('U1', -12.1, 5.7, 90)              # Antenne links am Rand
    p.fest('J2', 19.6, 0, 90); p.fest('J1', -5, -10.9, 0)
    p.rest(lambda ref, t: (8, 0))
    p.datei([(-25, -16, 25, 16)])
    return p


if __name__ == '__main__':
    hauptplatine(); kopfplatine()
