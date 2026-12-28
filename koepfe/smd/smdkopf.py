"""SMD-Kopf mit Schablonen: Beinchen drücken direkt auf die Kontaktflächen einer flachen Platine.

python smdkopf.py            Lagefehler durchrechnen
python smdkopf.py platine    elektronik/klein.kicad_pcb und gross.kicad_pcb, belegung.json, mechanik/masse.scad schreiben

Es liegt immer nur ein Bauteil im Kopf. Deshalb dürfen sich Plätze dieselben Sockelpins teilen.
Alle Maße in mm, Ursprung in der Mitte des Kopfs, y nach unten wie in KiCad.
"""
import heapq
import json
import math
import sys
import uuid
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
B, H = 54, 44
# Hebel des Sockels 3M 232-1285 (Maße: KiCad, DIP_Socket-32 ... 3M_232-1285-00-0602J) bei Pin 1: Drehpunkt x -25,4,
# Breite y 8,0 bis 12,6, flach liegt er nach links hinaus bis x -41,9. Aussparung mit Reserve: x rechts, y oben, y unten
HEBEL = (-21.5, 7.0, 13.6)
LEISTE_LOCH, LEISTE_AUGE = 1.0, 1.7
BAHN, ABSTAND, RAND = .25, .16, .5
SCHRAUBEN = [(x, y) for x in (-23.5, 23.5) for y in (-18.5, 18.5)]
# Kontaktflächen aus der KiCad-Bibliothek: Name, x, y, Breite, Höhe
FLAECHEN = {
    'SOIC': [('1', -2.475, -4.445, 1.95, 0.6), ('2', -2.475, -3.175, 1.95, 0.6), ('3', -2.475, -1.905, 1.95, 0.6), ('4', -2.475, -0.635, 1.95, 0.6), ('5', -2.475, 0.635, 1.95, 0.6), ('6', -2.475, 1.905, 1.95, 0.6), ('7', -2.475, 3.175, 1.95, 0.6), ('8', -2.475, 4.445, 1.95, 0.6), ('9', 2.475, 4.445, 1.95, 0.6), ('10', 2.475, 3.175, 1.95, 0.6), ('11', 2.475, 1.905, 1.95, 0.6), ('12', 2.475, 0.635, 1.95, 0.6), ('13', 2.475, -0.635, 1.95, 0.6), ('14', 2.475, -1.905, 1.95, 0.6), ('15', 2.475, -3.175, 1.95, 0.6), ('16', 2.475, -4.445, 1.95, 0.6)],   # SOIC-16_3.9x9.9mm_P1.27mm
    'SOT-23': [('1', -1.1375, -0.95, 1.325, 0.6), ('2', -1.1375, 0.0, 1.325, 0.6), ('3', -1.1375, 0.95, 1.325, 0.6), ('4', 1.1375, 0.95, 1.325, 0.6), ('5', 1.1375, 0.0, 1.325, 0.6), ('6', 1.1375, -0.95, 1.325, 0.6)],   # SOT-23-6
    'SOT-223': [('1', -3.15, -2.3, 2.0, 1.5), ('2', -3.15, 0.0, 2.0, 1.5), ('4', 3.15, 0.0, 2.0, 3.8), ('3', -3.15, 2.3, 2.0, 1.5)],   # SOT-223-3_TabPin2
    'SOD-123': [('1', -1.65, 0.0, 0.9, 1.2), ('2', 1.65, 0.0, 0.9, 1.2)],   # D_SOD-123
    '0603': [('1', -0.825, 0.0, 0.8, 0.95), ('2', 0.825, 0.0, 0.8, 0.95)],   # R_0603_1608Metric
    '0805': [('1', -0.9125, 0.0, 1.025, 1.4), ('2', 0.9125, 0.0, 1.025, 1.4)],   # R_0805_2012Metric
    '1206': [('1', -1.4625, 0.0, 1.125, 1.75), ('2', 1.4625, 0.0, 1.125, 1.75)],   # R_1206_3216Metric
    'MiniMELF': [('1', -1.75, 0.0, 1.3, 1.7), ('2', 1.75, 0.0, 1.3, 1.7)],   # D_MiniMELF
    'MELF': [('1', -2.4, 0.0, 1.5, 2.7), ('2', 2.4, 0.0, 1.5, 2.7)],   # D_MELF
    'SOIC-W': [('1', -4.65, -8.255, 2.05, 0.6), ('2', -4.65, -6.985, 2.05, 0.6), ('3', -4.65, -5.715, 2.05, 0.6), ('4', -4.65, -4.445, 2.05, 0.6), ('5', -4.65, -3.175, 2.05, 0.6), ('6', -4.65, -1.905, 2.05, 0.6), ('7', -4.65, -0.635, 2.05, 0.6), ('8', -4.65, 0.635, 2.05, 0.6), ('9', -4.65, 1.905, 2.05, 0.6), ('10', -4.65, 3.175, 2.05, 0.6), ('11', -4.65, 4.445, 2.05, 0.6), ('12', -4.65, 5.715, 2.05, 0.6), ('13', -4.65, 6.985, 2.05, 0.6), ('14', -4.65, 8.255, 2.05, 0.6), ('15', 4.65, 8.255, 2.05, 0.6), ('16', 4.65, 6.985, 2.05, 0.6), ('17', 4.65, 5.715, 2.05, 0.6), ('18', 4.65, 4.445, 2.05, 0.6), ('19', 4.65, 3.175, 2.05, 0.6), ('20', 4.65, 1.905, 2.05, 0.6), ('21', 4.65, 0.635, 2.05, 0.6), ('22', 4.65, -0.635, 2.05, 0.6), ('23', 4.65, -1.905, 2.05, 0.6), ('24', 4.65, -3.175, 2.05, 0.6), ('25', 4.65, -4.445, 2.05, 0.6), ('26', 4.65, -5.715, 2.05, 0.6), ('27', 4.65, -6.985, 2.05, 0.6), ('28', 4.65, -8.255, 2.05, 0.6)],   # SOIC-28W_7.5x17.9mm_P1.27mm
    'DPAK': [('1', -4.19, -2.28, 2.2, 1.2), ('2', 2.11, 0.0, 6.4, 5.8), ('3', -4.19, 2.28, 2.2, 1.2)],   # TO-252-2, auf die Bauteilmitte verschoben
    'SMA': [('1', -2.0, 0.0, 2.5, 1.8), ('2', 2.0, 0.0, 2.5, 1.8)],   # D_SMA
    'SMB': [('1', -2.15, 0.0, 2.5, 2.3), ('2', 2.15, 0.0, 2.5, 2.3)],   # D_SMB
    '5050': [('1', -2.45, -1.65, 1.5, 0.9), ('2', -2.45, 1.65, 1.5, 0.9), ('3', 2.45, 1.65, 1.5, 0.9), ('4', 2.45, -1.65, 1.5, 0.9)],   # LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm
    'SOT89': [('1', -1.65, -1.5, 1.3, 0.9), ('2', -1.5625, 0.0, 1.475, 0.9), ('3', -1.65, 1.5, 1.3, 0.9)],   # SOT-89-3, auf die Bauteilmitte verschoben
    'SOP4': [('1', -2.75, -1.27, 1.45, 0.55), ('2', -2.75, 1.27, 1.45, 0.55), ('3', 2.75, 1.27, 1.45, 0.55), ('4', 2.75, -1.27, 1.45, 0.55)],   # SOP-4_3.8x4.1mm_P2.54mm
    '1210': [('1', -1.4625, 0.0, 1.125, 2.65), ('2', 1.4625, 0.0, 1.125, 2.65)],   # R_1210_3225Metric
    '3528': [('1', -1.54, 0.0, 1.34, 2.39), ('2', 1.54, 0.0, 1.34, 2.39)],   # CP_EIA-3528-21_Kemet-B
    '2512': [('1', -2.9625, 0.0, 1.225, 3.35), ('2', 2.9625, 0.0, 1.225, 3.35)],   # R_2512_6332Metric
    'SMC': [('1', -3.4, 0.0, 3.3, 2.5), ('2', 3.4, 0.0, 3.3, 2.5)],   # D_SMC
}
# Mitte, Drehung um 90°, Körper (b, h) und Umriss samt Beinchen (b, h) nach der Drehung, Höhe des Bauteils.
# hoch2: Höhe von Kondensatoren gleicher Größe (zweiter Deckel). auf: Deckel drückt oben auf die Enden statt auf Beinchen
# versatz: Gehäusemitte gegen Bauteilmitte
PLAETZE = {}
KOEPFE = {'klein': {
    'SOIC': dict(mitte=(9, 0), dreh=True, koerper=(9.9, 3.9), umriss=(9.9, 6.0), hoch=1.75, bein=.42, teilung=1.27),
    'SOT-23': dict(mitte=(-7, 0), dreh=True, koerper=(2.9, 1.6), umriss=(2.9, 2.8), hoch=1.1, bein=.42, teilung=.95),
    'SOT-223': dict(mitte=(-9, -13.4), dreh=True, koerper=(6.5, 3.5), umriss=(6.5, 7.0), hoch=1.7, bein=.72, teilung=2.3),
    'SOD-123': dict(mitte=(1, -13), dreh=False, koerper=(2.7, 1.6), umriss=(3.7, 1.6), hoch=1.1, bein=.55, teilung=9),
    '0603': dict(mitte=(-14, 13), dreh=False, koerper=(1.0, .8), umriss=(1.6, .8), hoch=.45, hoch2=.8, bein=.8, teilung=9, auf=True),
    '0805': dict(mitte=(-5.5, 13), dreh=False, koerper=(1.2, 1.25), umriss=(2.0, 1.25), hoch=.5, hoch2=1.25, bein=1.25, teilung=9, auf=True),
    '1206': dict(mitte=(3, 13), dreh=False, koerper=(2.2, 1.6), umriss=(3.2, 1.6), hoch=.6, hoch2=1.6, bein=1.6, teilung=9, auf=True),
    'MiniMELF': dict(mitte=(11, -13), dreh=False, koerper=(2.5, 1.5), umriss=(3.6, 1.5), hoch=1.5, bein=.5, teilung=9, auf=True),
    'MELF': dict(mitte=(14, 13), dreh=False, koerper=(4.0, 2.4), umriss=(5.2, 2.4), hoch=2.4, bein=.6, teilung=9, auf=True),
}, 'gross': {
    'SOIC-W': dict(mitte=(8, 0), dreh=True, koerper=(17.9, 7.5), umriss=(17.9, 10.3), hoch=2.65, bein=.42, teilung=1.27),
    'DPAK': dict(mitte=(-12, 0), dreh=True, koerper=(6.5, 6.1), umriss=(6.6, 9.9), versatz=.9, hoch=2.3, bein=.8, teilung=4.56),
    'SMA': dict(mitte=(-14.5, -13.4), dreh=False, koerper=(2.8, 2.6), umriss=(5.2, 2.6), hoch=2.3, bein=1.5, teilung=9, auf=True),
    'SMB': dict(mitte=(-6.3, -13.4), dreh=False, koerper=(2.8, 3.6), umriss=(5.4, 3.6), hoch=2.3, bein=2, teilung=9, auf=True),
    '5050': dict(mitte=(2.2, -13.4), dreh=False, koerper=(3.8, 5), umriss=(5.4, 5), hoch=1.6, bein=.9, teilung=3.3, auf=True),
    'SOT89': dict(mitte=(9.5, -13.4), dreh=True, koerper=(4.5, 2.5), umriss=(4.5, 4), versatz=.3, hoch=1.5, bein=.5, teilung=1.5),
    'SOP4': dict(mitte=(16.3, -13.4), dreh=True, koerper=(4.1, 3.8), umriss=(4.1, 7), hoch=2.1, bein=.45, teilung=2.54),
    '1210': dict(mitte=(-13, 12.6), dreh=False, koerper=(2.2, 2.5), umriss=(3.2, 2.5), hoch=.6, hoch2=2.5, bein=2.5, teilung=9, auf=True),
    '3528': dict(mitte=(-5, 12.6), dreh=False, koerper=(1.9, 2.8), umriss=(3.5, 2.8), hoch=1.9, bein=2.2, teilung=9, auf=True),
    '2512': dict(mitte=(4, 12.6), dreh=False, koerper=(5, 3.2), umriss=(6.35, 3.2), hoch=.6, bein=3.2, teilung=9, auf=True),
    'SMC': dict(mitte=(13.7, 12.6), dreh=False, koerper=(5.2, 5.9), umriss=(7.9, 5.9), hoch=2.3, bein=3, teilung=9, auf=True),
}}


def leiste():
    """32 Pins wie ein IC im DIP-32-Gehäuse, Reihenabstand 15,24: Nummer -> Ort. Pin 1 links unten."""
    return {**{i+1: (-19.05+2.54*i, 7.62) for i in range(16)}, **{32-i: (-19.05+2.54*i, -7.62) for i in range(16)}}


def kontakte():
    """(Name, x, y, Breite, Höhe) aller Kontaktflächen auf der Platine."""
    aus = []
    for n, p in PLAETZE.items():
        for s, x, y, b, h in FLAECHEN[n]:
            if p['dreh']:
                x, y, b, h = y, -x, h, b
            aus.append((f'{n}-{s}', p['mitte'][0]+x, p['mitte'][1]+y, b, h))
    return aus


def treffer(platz, spiel, n=100000):
    """Anteil, bei dem jedes Beinchen mindestens 0,15 breit auf seiner Fläche liegt und keine Nachbarfläche berührt.
    Annahmen: Bauteil in der Schablone ±spiel, verdreht soweit das Spiel es zulässt (höchstens 3°),
    Schablone gegen Platine ±0,15, alles gleichverteilt."""
    r = np.random.default_rng(1)
    p = {**KOEPFE['klein'], **KOEPFE['gross']}[platz]
    breite = FLAECHEN[platz][0][4]
    winkel = min(math.radians(3), 2*spiel/max(p['umriss']))
    quer = np.abs(r.uniform(-spiel, spiel, n)+r.uniform(-.15, .15, n)+r.uniform(-winkel, winkel, n)*p['umriss'][1 if p['dreh'] else 0]/2)
    return ((quer < (breite+p['bein'])/2-.15) & (quer < p['teilung']-(breite+p['bein'])/2)).mean()


def zuordnung():
    """Jeder Platz geht zur nächsten Stiftreihe. Innen und außen liegende Plätze werden getrennt verteilt."""
    from scipy.optimize import linear_sum_assignment
    l, zu = leiste(), {}
    gruppen = {}
    for n, x, y, *_ in kontakte():
        reihe = 7.62 if y > 0 else -7.62
        gruppen.setdefault((reihe, abs(y) > 7.62), []).append((n, x, y))
    for (reihe, _), k in gruppen.items():
        pins = [i for i in sorted(l) if l[i][1] == reihe]
        kosten = np.array([[abs(x-l[i][0])**1.6 for i in pins] for _, x, _ in k])
        zu.update({k[a][0]: pins[b] for a, b in zip(*linear_sum_assignment(kosten))})
    return zu


def verlegt(zu, k, namen, raster=.1, versuche=25):
    """Bahnen einer Kupferseite: Wegsuche je Kontakt in namen, k sind alle Flächen dieser Seite. Bei Stau andere Reihenfolge."""
    l = leiste()
    nx, ny = round(B/raster)+1, round(H/raster)+1
    gx, gy = np.meshgrid(np.arange(nx)*raster-B/2, np.arange(ny)*raster-H/2, indexing='ij')
    luft = ABSTAND+BAHN/2+.02
    recht = lambda x, y, b, h: np.hypot(np.maximum(abs(gx-x)-b/2, 0), np.maximum(abs(gy-y)-h/2, 0)) < luft
    rand = (abs(gx) > B/2-RAND-BAHN/2) | (abs(gy) > H/2-RAND-BAHN/2)
    rand |= (gx < HEBEL[0]+RAND+BAHN/2) & (gy > HEBEL[1]-RAND-BAHN/2) & (gy < HEBEL[2]+RAND+BAHN/2)
    for x, y in SCHRAUBEN:
        rand |= np.hypot(gx-x, gy-y) < 3.2
    sperre = {}
    for n in namen:
        s = rand.copy()
        for m, (x, y, b, h) in k.items():
            if zu[m] != zu[n]:
                s |= recht(x, y, b, h)
        for i, (x, y) in l.items():
            if i != zu[n]:
                s |= np.hypot(gx-x, gy-y) < LEISTE_AUGE/2+luft
        sperre[n] = s
    folge = sorted(namen, key=lambda n: math.dist(k[n][:2], l[zu[n]]))
    for _ in range(versuche):
        belegt, wege, fehlt = {}, {}, None
        for n in folge:
            s = sperre[n].copy()
            for netz, b in belegt.items():
                if netz != zu[n]:
                    s |= b
            weg = suche(k[n][:2], l[zu[n]], s, raster)
            if not weg:
                fehlt = n
                break
            wege[n] = weg
            b = belegt.setdefault(zu[n], np.zeros((nx, ny), bool))
            for x, y in punkte(weg, raster):
                i, j = round((x+B/2)/raster), round((y+H/2)/raster)
                d = math.ceil((BAHN+ABSTAND+.03)/raster)
                a, c = max(0, i-d), max(0, j-d)
                b[a:i+d+1, c:j+d+1] |= np.hypot(gx[a:i+d+1, c:j+d+1]-x, gy[a:i+d+1, c:j+d+1]-y) < BAHN+ABSTAND+.03
        if not fehlt:
            return wege
        folge.remove(fehlt)
        folge.insert(0, fehlt)
    raise RuntimeError(f'nicht verlegbar: {fehlt}')


def punkte(p, raster):
    for a, b in zip(p, p[1:]):
        n = max(1, round(math.dist(a, b)/raster))
        for i in range(n+1):
            yield a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n


def suche(a, b, s, raster):
    f = lambda p: (round((p[0]+B/2)/raster), round((p[1]+H/2)/raster))
    A, Z = f(a), f(b)
    offen, weit, her = [(0, A)], {A: 0}, {}
    while offen:
        _, p = heapq.heappop(offen)
        if p == Z:
            break
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (p[0]+dx, p[1]+dy)
                if q == p or not (0 <= q[0] < s.shape[0] and 0 <= q[1] < s.shape[1]) or (s[q] and q != Z):
                    continue
                w = weit[p]+math.hypot(dx, dy)+(0 if p not in her or (p[0]-her[p][0], p[1]-her[p][1]) == (dx, dy) else .8)
                if w < weit.get(q, 1e9)-1e-9:
                    weit[q], her[q] = w, p
                    ex, ey = abs(q[0]-Z[0]), abs(q[1]-Z[1])
                    heapq.heappush(offen, (w+max(ex, ey)+.414*min(ex, ey), q))
    if Z not in weit:
        return None
    p, g = Z, [Z]
    while p != A:
        p = her[p]
        g.append(p)
    g = g[::-1]
    ecken = [g[0]]+[g[i] for i in range(1, len(g)-1) if (g[i][0]-g[i-1][0], g[i][1]-g[i-1][1]) != (g[i+1][0]-g[i][0], g[i+1][1]-g[i][1])]+[g[-1]]
    return [a, *[(i*raster-B/2, j*raster-H/2) for i, j in ecken], b]


def platine(kopf):
    PLAETZE.clear()
    PLAETZE.update(KOEPFE[kopf])
    zu = zuordnung()
    # Breite ICs: Durchkontaktierung unter dem Gehäuse, Bahn auf der Unterseite. Alles andere bleibt oben.
    k = {n: (x, y, b, h) for n, x, y, b, h in kontakte()}
    durch = {n: (x, math.copysign(2.9, y), .7, .7) for n, (x, y, *_) in k.items() if n.startswith('SOIC-W')}
    vorn = {**k, **{n+'*': v for n, v in durch.items()}}
    seiten = [('F.Cu', verlegt({**zu, **{n+'*': zu[n] for n in durch}}, vorn, [n for n in k if n not in durch]))]
    if durch:
        seiten.append(('B.Cu', verlegt(zu, durch, list(durch))))
    ox, oy = 100, 80
    u = lambda: f'(uuid "{uuid.uuid4()}")'
    netz = lambda i: f'(net {i} "K{i}")'
    o = ['(kicad_pcb (version 20241229) (generator "part_spy") (generator_version "9.0") (general (thickness 1.6)) (paper "A4")',
         '(title_block (title "PART_SPY SMD-Kopf '+kopf+'") (date "2026-12-28") (rev "2") (comment 1 "Keine Schaltung, nur 1:1-Verbindungen. Kontaktflächen vergoldet (ENIG), ohne Lotpaste."))',
         '(layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user))',
         '(setup (pad_to_mask_clearance 0.03))', '(net 0 "")', *[netz(i) for i in range(1, 33)]]

    def teil(ref, wert, x, y, augen, art, extra=''):
        o.append(f'(footprint "part_spy:{wert}" (layer "F.Cu") {u()} (at {ox+x:.3f} {oy+y:.3f}) (property "Reference" "{ref}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15))))'
                 f'(property "Value" "{wert}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15)))) (attr {art} exclude_from_bom)')
        o.extend(augen)
        o.append(extra+')')

    def text(t, x, y, g=1.2):
        o.append(f'(gr_text "{t}" (at {ox+x:.3f} {oy+y:.3f}) (layer "F.SilkS") {u()} (effects (font (size {g} {g}) (thickness {g*.15:.2f}))))')

    alle = kontakte()
    for i, (n, p) in enumerate(PLAETZE.items()):
        mx, my = p['mitte']
        b, h = p['umriss']
        augen = [f'(pad "{k.split("-")[-1]}" smd rect (at {x-mx:.4f} {y-my:.4f}) (size {pb} {ph}) (layers "F.Cu" "F.Mask") {netz(zu[k])} {u()})' for k, x, y, pb, ph in alle if k.rsplit('-', 1)[0] == n]
        teil(f'P{i+1}', n, mx, my, augen, 'smd', f'(fp_rect (start {-b/2} {-h/2}) (end {b/2} {h/2}) (stroke (width .1) (type solid)) (fill no) (layer "F.Fab") {u()})')
    teil('J1', 'DIP-32-Stiftleiste', 0, 0, [f'(pad "{i}" thru_hole {"rect" if i == 1 else "circle"} (at {x:.3f} {y:.3f}) (size {LEISTE_AUGE} {LEISTE_AUGE}) (drill {LEISTE_LOCH}) (layers "*.Cu" "*.Mask") {netz(i)} {u()})' for i, (x, y) in leiste().items()], 'through_hole')
    for i, (x, y) in enumerate(SCHRAUBEN):
        teil(f'H{i+1}', 'M3', x, y, [f'(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") {u()})'], 'through_hole')
    text('part_spy '+kopf, 0, 20.2, 1.2)
    text('1', -21, 5.2)
    def bahn(a, b, lage, n):
        o.append(f'(segment (start {ox+a[0]:.4f} {oy+a[1]:.4f}) (end {ox+b[0]:.4f} {oy+b[1]:.4f}) (width {BAHN}) (layer "{lage}") (net {zu[n]}) {u()})')
    for lage, wege in seiten:
        for n, p in wege.items():
            for a, b in zip(p, p[1:]):
                if math.dist(a, b) > 1e-6:
                    bahn(a, b, lage, n)
    for n, (x, y, *_) in durch.items():
        bahn(k[n][:2], (x, y), 'F.Cu', n)
        o.append(f'(via (at {ox+x:.4f} {oy+y:.4f}) (size .7) (drill .3) (layers "F.Cu" "B.Cu") (net {zu[n]}) {u()})')
    hx, h0, h1 = HEBEL
    rahmen = [(-B/2, -H/2), (B/2, -H/2), (B/2, H/2), (-B/2, H/2), (-B/2, h1), (hx, h1), (hx, h0), (-B/2, h0)]
    for a, b in zip(rahmen, rahmen[1:]+rahmen[:1]):
        o.append(f'(gr_line (start {ox+a[0]} {oy+a[1]}) (end {ox+b[0]} {oy+b[1]}) (stroke (width .1) (type solid)) (layer "Edge.Cuts") {u()})')
    o.append(')')
    ziel = HIER/'elektronik'
    ziel.mkdir(exist_ok=True)
    (ziel/f'{kopf}.kicad_pcb').write_text('\n'.join(o), encoding='utf-8')
    regeln = dict(min_clearance=.15, min_track_width=.2, min_through_hole_diameter=.3, min_hole_to_hole=.45, min_copper_edge_clearance=.3, min_via_annular_width=.18, min_hole_clearance=.2)
    (ziel/f'{kopf}.kicad_pro').write_text(json.dumps(dict(board=dict(design_settings=dict(rules=regeln)), meta=dict(filename=f'{kopf}.kicad_pro', version=3),
                                      net_settings=dict(classes=[dict(name='Default', clearance=.15, track_width=BAHN, via_diameter=.6, via_drill=.3)], meta=dict(version=4))), indent=1), encoding='utf-8')
    print(kopf, {lage: len(w) for lage, w in seiten}, 'Kontakte verlegt')
    return zu, alle


def schreiben():
    """Beide Platinen gleichzeitig, dann die gemeinsamen Dateien."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:
        erg = dict(zip(KOEPFE, pool.map(platine, KOEPFE)))
    (HIER/'belegung.json').write_text(json.dumps(dict(sockelpin={k: e[0] for k, e in erg.items()}), indent=1, ensure_ascii=False), encoding='utf-8')
    mech = HIER/'mechanik'
    mech.mkdir(exist_ok=True)
    wahl = lambda f: ' : '.join(f'kopf=="{k}" ? {json.dumps(f(k))}' for k in KOEPFE)+' : []'
    (mech/'masse.scad').write_text('// von smdkopf.py geschrieben, nicht von Hand ändern\n'
        f'platte = [{B}, {H}]; hebel = [{HEBEL[0]}, {-HEBEL[2]}, {-HEBEL[1]}]; schrauben = {json.dumps([[x, -y] for x, y in SCHRAUBEN])};\n'
        '// Name, Mitte, Körper, Umriss, Höhe, Höhe von Kondensatoren, drückt auf die Enden, Versatz des Gehäuses\n'
        f'plaetze = {wahl(lambda k: [[n, [p["mitte"][0], -p["mitte"][1]], p["koerper"], p["umriss"], p["hoch"], p.get("hoch2", p["hoch"]), p.get("auf", False), p.get("versatz", 0)] for n, p in KOEPFE[k].items()])};\n'
        f'flaechen = {wahl(lambda k: [[round(x, 3), round(-y, 3), b, h] for _, x, y, b, h in erg[k][1]])};\n'
        f'leiste = {json.dumps([[round(x, 3), round(-y, 3)] for x, y in leiste().values()])};\n', encoding='utf-8')


if __name__ == '__main__':
    if 'platine' in sys.argv:
        schreiben()
    else:
        for n in [n for k in KOEPFE.values() for n in k]:
            print(f'{n:8}', '   '.join(f'Spiel ±{s:.2f}: {100*treffer(n, s):5.1f} %' for s in (.1, .2, .3)))
