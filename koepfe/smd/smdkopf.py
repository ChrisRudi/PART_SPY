"""SMD-Kopf mit Schablonen: Beinchen drücken direkt auf die Kontaktflächen einer flachen Platine.

python smdkopf.py            Lagefehler durchrechnen
python smdkopf.py platine    elektronik/smd.kicad_pcb, belegung.json und mechanik/masse.scad schreiben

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
B, H = 54, 40
LEISTE_LOCH, LEISTE_AUGE = 1.0, 1.7
BAHN, ABSTAND, RAND = .25, .16, .5
SCHRAUBEN = [(-23.5, -16.5), (-23.5, 16.5), (23.5, -16.5), (23.5, 11.5)]   # eine versetzt: der Deckel passt nur richtig herum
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
}
# Mitte, Drehung um 90°, Körper (b, h) und Umriss samt Beinchen (b, h) nach der Drehung, Höhe des Bauteils, Art
PLAETZE = {
    'SOIC': dict(mitte=(9, 0), dreh=True, koerper=(9.9, 3.9), umriss=(9.9, 6.0), hoch=1.75, bein=.42, teilung=1.27, zeilen=(8, 8)),
    'SOT-23': dict(mitte=(-7, 0), dreh=True, koerper=(2.9, 1.6), umriss=(2.9, 2.8), hoch=1.1, bein=.42, teilung=.95, zeilen=(3, 3)),
    'SOT-223': dict(mitte=(-9, -13.4), dreh=True, koerper=(6.5, 3.5), umriss=(6.5, 7.0), hoch=1.7, bein=.72, teilung=2.3, zeilen=(3, 1)),
    'SOD-123': dict(mitte=(1, -13), dreh=False, koerper=(2.7, 1.6), umriss=(3.7, 1.6), hoch=1.1, bein=.55, teilung=9, zeilen=(1, 1)),
    '0603': dict(mitte=(-14, 13), dreh=False, koerper=(1.0, .8), umriss=(1.6, .8), hoch=.45, bein=.8, teilung=9, zeilen=(1, 1)),
    '0805': dict(mitte=(-5.5, 13), dreh=False, koerper=(1.2, 1.25), umriss=(2.0, 1.25), hoch=.5, bein=1.25, teilung=9, zeilen=(1, 1)),
    '1206': dict(mitte=(3, 13), dreh=False, koerper=(2.2, 1.6), umriss=(3.2, 1.6), hoch=.6, bein=1.6, teilung=9, zeilen=(1, 1)),
    'MiniMELF': dict(mitte=(11, -13), dreh=False, koerper=(2.5, 1.5), umriss=(3.6, 1.5), hoch=1.5, bein=.5, teilung=9, zeilen=(1, 1)),
    'MELF': dict(mitte=(14, 13), dreh=False, koerper=(4.0, 2.4), umriss=(5.2, 2.4), hoch=2.4, bein=.6, teilung=9, zeilen=(1, 1)),
}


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
    Annahmen: Bauteil in der Schablone ±spiel und ±3°, Schablone gegen Platine ±0,15, gleichverteilt."""
    r = np.random.default_rng(1)
    p = PLAETZE[platz]
    breite = max(min(b, h) for _, _, _, b, h in FLAECHEN[platz] if platz not in ('0603', '0805', '1206', 'SOT-223', 'MiniMELF', 'MELF')) if platz not in ('0603', '0805', '1206', 'SOT-223', 'MiniMELF', 'MELF') else FLAECHEN[platz][0][4]
    halb = p['teilung']*(max(p['zeilen'])-1)/2
    quer = r.uniform(-spiel, spiel, n)+r.uniform(-.15, .15, n)+np.sin(np.radians(r.uniform(-3, 3, n)))*(p['umriss'][1] if p['dreh'] else p['umriss'][0])/2
    drauf = abs(quer) < (breite+p['bein'])/2-.15
    kurz = abs(quer) > p['teilung']-(breite+p['bein'])/2
    return (drauf & ~kurz).mean(), halb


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


def verlegt(zu, raster=.1, versuche=80):
    """Alle Bahnen auf der Oberseite: Wegsuche je Kontakt, bei Stau andere Reihenfolge."""
    k, l = {n: (x, y, b, h) for n, x, y, b, h in kontakte()}, leiste()
    nx, ny = round(B/raster)+1, round(H/raster)+1
    gx, gy = np.meshgrid(np.arange(nx)*raster-B/2, np.arange(ny)*raster-H/2, indexing='ij')
    luft = ABSTAND+BAHN/2+.02
    recht = lambda x, y, b, h: np.hypot(np.maximum(abs(gx-x)-b/2, 0), np.maximum(abs(gy-y)-h/2, 0)) < luft
    rand = (abs(gx) > B/2-RAND-BAHN/2) | (abs(gy) > H/2-RAND-BAHN/2)
    for x, y in SCHRAUBEN:
        rand |= np.hypot(gx-x, gy-y) < 3.2
    sperre = {}
    for n in k:
        s = rand.copy()
        for m, (x, y, b, h) in k.items():
            if zu[m] != zu[n]:
                s |= recht(x, y, b, h)
        for i, (x, y) in l.items():
            if i != zu[n]:
                s |= np.hypot(gx-x, gy-y) < LEISTE_AUGE/2+luft
        sperre[n] = s
    folge = sorted(k, key=lambda n: math.dist(k[n][:2], l[zu[n]]))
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


def platine():
    zu = zuordnung()
    wege = verlegt(zu)
    ox, oy = 100, 80
    u = lambda: f'(uuid "{uuid.uuid4()}")'
    netz = lambda i: f'(net {i} "K{i}")'
    o = ['(kicad_pcb (version 20241229) (generator "part_spy") (generator_version "9.0") (general (thickness 1.6)) (paper "A4")',
         '(title_block (title "PART_SPY SMD-Kopf") (date "2026-12-28") (rev "2") (comment 1 "Keine Schaltung, nur 1:1-Verbindungen. Kontaktflächen vergoldet (ENIG), ohne Lotpaste."))',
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
    text('part_spy', 0, 17.8, 1.6)
    text('1', -21.2, 7.62)
    for n, p in wege.items():
        for a, b in zip(p, p[1:]):
            if math.dist(a, b) > 1e-6:
                o.append(f'(segment (start {ox+a[0]:.4f} {oy+a[1]:.4f}) (end {ox+b[0]:.4f} {oy+b[1]:.4f}) (width {BAHN}) (layer "F.Cu") (net {zu[n]}) {u()})')
    o.append(f'(gr_rect (start {ox-B/2} {oy-H/2}) (end {ox+B/2} {oy+H/2}) (stroke (width .1) (type solid)) (fill no) (layer "Edge.Cuts") {u()})')
    o.append(')')
    ziel = HIER/'elektronik'
    ziel.mkdir(exist_ok=True)
    (ziel/'smd.kicad_pcb').write_text('\n'.join(o), encoding='utf-8')
    regeln = dict(min_clearance=.15, min_track_width=.2, min_through_hole_diameter=.3, min_hole_to_hole=.45, min_copper_edge_clearance=.3, min_via_annular_width=.18, min_hole_clearance=.2)
    (ziel/'smd.kicad_pro').write_text(json.dumps(dict(board=dict(design_settings=dict(rules=regeln)), meta=dict(filename='smd.kicad_pro', version=3),
                                      net_settings=dict(classes=[dict(name='Default', clearance=.15, track_width=BAHN, via_diameter=.6, via_drill=.3)], meta=dict(version=4))), indent=1), encoding='utf-8')
    (HIER/'belegung.json').write_text(json.dumps(dict(kopf='smd', sockelpin=zu), indent=1, ensure_ascii=False), encoding='utf-8')
    mech = HIER/'mechanik'
    mech.mkdir(exist_ok=True)
    sc = lambda l: json.dumps(l)
    (mech/'masse.scad').write_text('// von smdkopf.py geschrieben, nicht von Hand ändern\n'
        f'platte = [{B}, {H}]; schrauben = {sc([[x, -y] for x, y in SCHRAUBEN])};\n'
        f'// Name, Mitte, Körper, Umriss, Höhe\nplaetze = {sc([[n, [p["mitte"][0], -p["mitte"][1]], p["koerper"], p["umriss"], p["hoch"]] for n, p in PLAETZE.items()])};\n'
        f'flaechen = {sc([[round(x, 3), round(-y, 3), b, h] for _, x, y, b, h in alle])};\n'
        f'leiste = {sc([[round(x, 3), round(-y, 3)] for x, y in leiste().values()])};\n', encoding='utf-8')
    print(len(wege), 'Kontakte verlegt, alle auf der Oberseite')


if __name__ == '__main__':
    if 'platine' in sys.argv:
        platine()
    else:
        for n in PLAETZE:
            print(f'{n:8}', '   '.join(f'Spiel ±{s:.2f}: {100*treffer(n, s)[0]:5.1f} %' for s in (.1, .2, .3)))
