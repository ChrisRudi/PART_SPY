"""SMD-Kopf: Lage der Federstifte, Toleranzprüfung und Platine.

python smdkopf.py            Treffsicherheit rechnen
python smdkopf.py platine    elektronik/smd.kicad_pcb und belegung.json schreiben

Zwei gleiche Platinen führen die Stifte: in der unteren sind sie verlötet, die obere hält sie gerade.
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
B, H = 54, 36                       # Platine
STIFT, LOCH, AUGE = .68, .80, 1.16  # Rohr des P50, Bohrung, Lötauge (JLCPCB: Restring mindestens 0,18)
LEISTE_LOCH, LEISTE_AUGE = 1.0, 1.7
BAHN, ABSTAND, RAND = .25, .16, .5
SCHRAUBEN = [(x, y) for x in (-24, 24) for y in (-15, 15)]
# Platz: Mitte, Körper (Breite, Höhe) für den Anschlag, Stifte (Name, x, y),
# Kontaktflächen (halbe Länge in x und y um den Nennpunkt, der Nennpunkt selbst)
PLAETZE = {
    '0603': dict(mitte=(-19, 0), koerper=(1.6, .8), stifte=[('1', -.65, -.25), ('2', .65, .25)], flaeche=[(-.65, 0, .15, .4), (.65, 0, .15, .4)]),
    '0805': dict(mitte=(-11, 0), koerper=(2.0, 1.25), stifte=[('1', -.78, 0), ('2', .78, 0)], flaeche=[(-.75, 0, .25, .62), (.75, 0, .25, .62)]),
    '1206': dict(mitte=(-1.5, 0), koerper=(3.2, 1.6), stifte=[('1', -1.35, 0), ('2', 1.35, 0)], flaeche=[(-1.35, 0, .25, .8), (1.35, 0, .25, .8)]),
    'SOT-23': dict(mitte=(9, 0), koerper=(2.4, 2.9), stifte=[('1', -1, -.95), ('2', -1, .95), ('3', 1, 0)],
                   flaeche=[(-1, -.95, .2, .2), (-1, .95, .2, .2), (1, 0, .2, .2)]),
    'SOT-223': dict(mitte=(0, -12.9), koerper=(7.0, 6.5), stifte=[('1', -3.15, -2.3), ('2', -3.15, 0), ('3', -3.15, 2.3), ('4', 3.15, 0)],
                    flaeche=[(-3.15, -2.3, .35, .35), (-3.15, 0, .35, .35), (-3.15, 2.3, .35, .35), (3.15, 0, .35, 1.5)]),
    'SOD-123': dict(mitte=(0, 13), koerper=(3.7, 1.6), stifte=[('1', -1.62, 0), ('2', 1.62, 0)], flaeche=[(-1.62, 0, .22, .27), (1.62, 0, .22, .27)]),
}


def leiste():
    """32 Pins wie ein IC im DIP-32-Gehäuse, Reihenabstand 15,24: Nummer -> Ort. Pin 1 links unten."""
    return {**{i+1: (-19.05+2.54*i, 7.62) for i in range(16)}, **{32-i: (-19.05+2.54*i, -7.62) for i in range(16)}}


def treffer(platz, spiel=.12, n=100000):
    """Anteil der Fälle, in denen jeder Stift seine Fläche trifft. Annahmen: Bauteil im Anschlag ±spiel und ±2°,
    Bohrung ±0,075 (JLCPCB), Stift im größten Loch (0,93) ±0,125, alles gleichverteilt."""
    r = np.random.default_rng(1)
    p = PLAETZE[platz]
    dx, dy, w = r.uniform(-spiel, spiel, n), r.uniform(-spiel, spiel, n), np.radians(r.uniform(-2, 2, n))
    ok = np.ones(n, bool)
    for (_, x, y), (fx, fy, a, b) in zip(p['stifte'], p['flaeche']):
        X = x+r.uniform(-.075, .075, n)+r.uniform(-.125, .125, n)-dx
        Y = y+r.uniform(-.075, .075, n)+r.uniform(-.125, .125, n)-dy
        X, Y = X*np.cos(w)+Y*np.sin(w), -X*np.sin(w)+Y*np.cos(w)
        ok &= (abs(X-fx) < a) & (abs(Y-fy) < b)
    return ok.mean()


def kontakte():
    return [(f'{n}-{s}', p['mitte'][0]+x, p['mitte'][1]+y) for n, p in PLAETZE.items() for s, x, y in p['stifte']]


def zuordnung():
    from scipy.optimize import linear_sum_assignment
    k, l = kontakte(), leiste()
    kosten = np.array([[math.hypot(x-l[i][0], y-l[i][1])**1.5 for i in sorted(l)] for _, x, y in k])
    return {k[a][0]: int(b)+1 for a, b in zip(*linear_sum_assignment(kosten))}


def verlegt(zu, raster=.1, versuche=60):
    """Alle Bahnen auf zwei Lagen: Wegsuche je Netz, bei Stau anderer Reihenfolge."""
    k = {n: (x, y) for n, x, y in kontakte()}
    l = leiste()
    nx, ny = round(B/raster)+1, round(H/raster)+1
    gx, gy = np.meshgrid(np.arange(nx)*raster-B/2, np.arange(ny)*raster-H/2, indexing='ij')
    augen = [(n, *p, AUGE/2) for n, p in k.items()]+[(next((n for n, i in zu.items() if i == j), f'frei{j}'), *p, LEISTE_AUGE/2) for j, p in l.items()]
    augen += [('loch', *p, 2.2) for p in SCHRAUBEN]
    rand = (abs(gx) > B/2-RAND-BAHN/2) | (abs(gy) > H/2-RAND-BAHN/2)
    sperre = {n: rand.copy() for n in k}
    for n in k:
        for m, x, y, r in augen:
            if m != n:
                sperre[n] |= np.hypot(gx-x, gy-y) < r+ABSTAND+BAHN/2+.02
    folge = sorted(k, key=lambda n: math.dist(k[n], l[zu[n]]))
    for _ in range(versuche):
        belegt = [np.zeros((nx, ny), bool), np.zeros((nx, ny), bool)]
        wege, fehlt = {}, None
        for n in folge:
            weg = suche(k[n], l[zu[n]], [sperre[n] | b for b in belegt], raster)
            if not weg:
                fehlt = n
                break
            wege[n] = weg
            for lage, x, y in punkte(weg, raster):
                i, j = round((x+B/2)/raster), round((y+H/2)/raster)
                d = math.ceil((BAHN+ABSTAND+.03)/raster)
                a, c = max(0, i-d), max(0, j-d)
                belegt[lage][a:i+d+1, c:j+d+1] |= np.hypot(gx[a:i+d+1, c:j+d+1]-x, gy[a:i+d+1, c:j+d+1]-y) < BAHN+ABSTAND+.03
        if not fehlt:
            return wege
        folge.remove(fehlt)
        folge.insert(0, fehlt)
    raise RuntimeError(f'nicht verlegbar: {fehlt}')


def punkte(weg, raster):
    lage, p = weg
    for a, b in zip(p, p[1:]):
        n = max(1, round(math.dist(a, b)/raster))
        for i in range(n+1):
            yield lage, a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n


def suche(a, b, sperren, raster):
    """Kürzester Weg auf einer Lage (alle Augen gehen durch beide Lagen)."""
    beste = None
    for lage, s in enumerate(sperren):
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
                    knick = 0 if p not in her or (p[0]-her[p][0], p[1]-her[p][1]) == (dx, dy) else .8
                    w = weit[p]+math.hypot(dx, dy)+knick
                    if w < weit.get(q, 1e9)-1e-9:
                        weit[q], her[q] = w, p
                        ex, ey = abs(q[0]-Z[0]), abs(q[1]-Z[1])
                        heapq.heappush(offen, (w+max(ex, ey)+.414*min(ex, ey), q))
        if Z in weit and (beste is None or weit[Z] < beste[0]):
            p, g = Z, [Z]
            while p != A:
                p = her[p]
                g.append(p)
            g = g[::-1]
            ecken = [g[0]]+[g[i] for i in range(1, len(g)-1) if (g[i][0]-g[i-1][0], g[i][1]-g[i-1][1]) != (g[i+1][0]-g[i][0], g[i+1][1]-g[i][1])]+[g[-1]]
            xy = [(i*raster-B/2, j*raster-H/2) for i, j in ecken]
            beste = weit[Z], (lage, [a, *xy, b])
    return beste and beste[1]


def platine():
    zu = zuordnung()
    wege = verlegt(zu)
    ox, oy = 100, 80
    nr = {n: i+1 for i, n in enumerate(sorted(zu))}
    u = lambda: f'(uuid "{uuid.uuid4()}")'
    netz = lambda n: f'(net {nr[n]} "{n}")' if n in nr else ''
    o = ['(kicad_pcb (version 20241229) (generator "part_spy") (generator_version "9.0") (general (thickness 1.6)) (paper "A4")',
         '(title_block (title "PART_SPY SMD-Kopf") (date "2026-12-28") (rev "1") (comment 1 "Zwei gleiche Platinen je Kopf. Keine Schaltung, nur 1:1-Verbindungen."))',
         '(layers (0 "F.Cu" signal) (2 "B.Cu" signal) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user))',
         '(setup (pad_to_mask_clearance 0.03))', '(net 0 "")', *[f'(net {i} "{n}")' for n, i in nr.items()]]

    def teil(ref, wert, x, y, augen, extra=''):
        o.append(f'(footprint "part_spy:{wert}" (layer "F.Cu") {u()} (at {ox+x:.3f} {oy+y:.3f}) (property "Reference" "{ref}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15))))'
                 f'(property "Value" "{wert}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15)))) (attr through_hole exclude_from_bom)')
        o.extend(augen)
        o.append(extra+')')

    def text(t, x, y, g=1.2):
        o.append(f'(gr_text "{t}" (at {ox+x:.3f} {oy+y:.3f}) (layer "F.SilkS") {u()} (effects (font (size {g} {g}) (thickness {g*.15:.2f}))))')

    auge = lambda n, x, y, d, l, name, form='circle': f'(pad "{n}" thru_hole {form} (at {x:.3f} {y:.3f}) (size {d} {d}) (drill {l}) (layers "*.Cu" "*.Mask") {netz(name)} {u()})'
    for i, (n, p) in enumerate(PLAETZE.items()):
        b, h = p['koerper']
        # Umriss des Bauteils nur auf der Fertigungslage: im Bestückungsdruck läge er auf den Lötaugen
        umriss = f'(fp_rect (start {-b/2} {-h/2}) (end {b/2} {h/2}) (stroke (width .1) (type solid)) (fill no) (layer "F.Fab") {u()})'
        teil(f'P{i+1}', n, *p['mitte'], [auge(s, x, y, AUGE, LOCH, f'{n}-{s}') for s, x, y in p['stifte']], umriss)
    fuer = {i: n for n, i in zu.items()}
    teil('J1', 'DIP-32-Stiftleiste', 0, 0, [auge(i, x, y, LEISTE_AUGE, LEISTE_LOCH, fuer.get(i), 'rect' if i == 1 else 'circle') for i, (x, y) in leiste().items()])
    for i, (x, y) in enumerate(SCHRAUBEN):
        teil(f'H{i+1}', 'M2', x, y, [f'(pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask") {u()})'])
    for n, dx, dy in (('0603', 0, -3.2), ('0805', 0, -3.2), ('1206', 0, -3.2), ('SOT-23', 0, -3.7), ('SOT-223', 9, 0), ('SOD-123', 7.5, 0)):
        text(n, PLAETZE[n]['mitte'][0]+dx, PLAETZE[n]['mitte'][1]+dy)
    text('part_spy', -15, -14.5, 1.6)
    text('1', -21.2, 7.62)
    for n, (lage, p) in wege.items():
        for a, b in zip(p, p[1:]):
            if math.dist(a, b) > 1e-6:
                o.append(f'(segment (start {ox+a[0]:.4f} {oy+a[1]:.4f}) (end {ox+b[0]:.4f} {oy+b[1]:.4f}) (width {BAHN}) (layer "{("F.Cu", "B.Cu")[lage]}") (net {nr[n]}) {u()})')
    o.append(f'(gr_rect (start {ox-B/2} {oy-H/2}) (end {ox+B/2} {oy+H/2}) (stroke (width .1) (type solid)) (fill no) (layer "Edge.Cuts") {u()})')
    o.append(')')
    ziel = HIER/'elektronik'
    ziel.mkdir(exist_ok=True)
    (ziel/'smd.kicad_pcb').write_text('\n'.join(o), encoding='utf-8')
    regeln = dict(min_clearance=.15, min_track_width=.2, min_through_hole_diameter=.3, min_hole_to_hole=.45, min_copper_edge_clearance=.3, min_via_annular_width=.18, min_hole_clearance=.2)
    (ziel/'smd.kicad_pro').write_text(json.dumps(dict(board=dict(design_settings=dict(rules=regeln)), meta=dict(filename='smd.kicad_pro', version=3),
                                      net_settings=dict(classes=[dict(name='Default', clearance=.15, track_width=BAHN, via_diameter=.6, via_drill=.3)], meta=dict(version=4))), indent=1), encoding='utf-8')
    (HIER/'belegung.json').write_text(json.dumps(dict(kopf='smd', sockelpin=dict(sorted(zu.items()))), indent=1, ensure_ascii=False), encoding='utf-8')
    mech = HIER/'mechanik'
    mech.mkdir(exist_ok=True)
    (mech/'masse.scad').write_text('// von smdkopf.py geschrieben, nicht von Hand ändern\n'
        f'platte = [{B}, {H}]; schrauben = {[list(s) for s in SCHRAUBEN]};\n'.replace("'", '"')
        + 'plaetze = ['+', '.join(f'["{n}", [{p["mitte"][0]}, {-p["mitte"][1]}], [{p["koerper"][0]}, {p["koerper"][1]}]]' for n, p in PLAETZE.items())+'];\n'
        + 'stifte = ['+', '.join(f'[{x:.3f}, {-y:.3f}]' for _, x, y in kontakte())+'];\n'
        + 'leiste = ['+', '.join(f'[{x:.3f}, {-y:.3f}]' for x, y in leiste().values())+'];\n', encoding='utf-8')
    print(len(zu), 'Kontakte verlegt, Lagen', sorted({w[0] for w in wege.values()}))


if __name__ == '__main__':
    if 'platine' in sys.argv:
        platine()
    else:
        for n in PLAETZE:
            print(f'{n:8} Anschlag ±0,05: {100*treffer(n, .05):5.1f} %   ±0,12: {100*treffer(n):5.1f} %   ±0,20: {100*treffer(n, .2):5.1f} %')
