"""Zieht die Leiterbahnen der drei Platinen und schreibt sie in die .kicad_pcb.

Aufruf: python verlegen.py haupt|kopf|licht [Sekunden] [Sekunden Nacharbeit] [neu]   (vorher platzieren.py)
Der Verleger selbst stammt aus dem KiCad-11-Server MINT KiCad11 (kicad11_mcp/pcb/route.py). Sein Ordner wird neben PART_SPY
erwartet oder in der Umgebungsvariablen KICAD11_MCP angegeben. Vier Lagen: oben Teile, darunter Masse, innen und unten Bahnen."""
import json
import os
import sys
import uuid
from pathlib import Path

import cv2
import numpy as np

import platzieren as pl

SERVER = Path(os.environ.get('KICAD11_MCP', pl.HIER.parents[1]/'kicad-mcp'))/'kicad11_mcp/pcb/route.py'
LAGEN = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']
# Durchkontaktierung 0,45/0,2 mm: bei JLCPCB die kleinste ohne Aufpreis (jlcpcb.com/capabilities/pcb-capabilities, gelesen am 29.12.2026)
REGELN = dict(clearance=.15, thin=.15, wide=.3, via=.45, drill=.3, edge=.4, holes=.25)
SAAT = 3
BREIT = {'+5V', '+3V3', 'DUT_V', 'DUT_ROH', 'HV_5V', 'HV', 'SW'}       # Stromnetze: möglichst 0,3 mm, danach so breit wie der Platz erlaubt
STARK = {'J1', 'J2', 'U1', 'U2', 'U3', 'U19', 'U20', 'U28', 'C6', 'R41', 'D52'}      # hier fließt viel Strom: mehrere Durchkontaktierungen je Anschluss an 5 V und Masse
FEIN = .05
RASTER = .15      # genau Bahn plus Abstand ergibt zwei Schritte
ENGER = dict(clearance=.13, thin=.12), .125      # nur die Hauptplatine: Mit 0,15 mm blieben 11 Verbindungen offen. JLCPCB fertigt vier Lagen ab 0,09 mm
KERNE = 6
sys.path.insert(0, str(SERVER.parent))
from verleger import Verleger  # noqa: E402  (braucht den Ordner des Servers)


def umriss(art, x, y, b, h, rund=0):
    """Pad als Vieleck, um den eigenen Mittelpunkt."""
    if art in ('circle', 'oval'):
        rund = min(b, h)/2
    else:
        rund = rund*min(b, h) if art == 'roundrect' else 0
    if rund <= 0:
        return np.array([(-b/2, -h/2), (b/2, -h/2), (b/2, h/2), (-b/2, h/2)])
    p = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a = np.radians(np.linspace(90*k, 90*k+90, 7))
        p += [(sx*(b/2-rund)+rund*np.cos(q), sy*(h/2-rund)+rund*np.sin(q)) for q in a]
    return np.array(p)


def lesen(datei, ox, oy):
    """Alle Pads und Sperrflächen der Platine; Ursprung (ox, oy) ist die linke obere Ecke."""
    baum = pl.lies(datei.read_text(encoding='utf-8'))
    netze = {n[2].strip('"'): int(n[1]) for n in pl.kinder(baum, 'net') if len(n) > 2}
    pads, sperren = [], []
    for f in pl.kinder(baum, 'footprint'):
        at = pl.kinder(f, 'at')[0]; fx, fy = float(at[1])-ox, float(at[2])-oy; w = np.radians(float(at[3]) if len(at) > 3 else 0)
        dreh = lambda q, a: np.column_stack([q[:, 0]*np.cos(a)+q[:, 1]*np.sin(a), -q[:, 0]*np.sin(a)+q[:, 1]*np.cos(a)])
        ref = next((p[2].strip('"') for p in pl.kinder(f, 'property') if p[1] == '"Reference"'), '')
        for p in pl.kinder(f, 'pad'):
            a, g = pl.kinder(p, 'at')[0], pl.kinder(p, 'size')[0]
            rund = pl.kinder(p, 'roundrect_rratio'); loch = pl.kinder(p, 'drill')
            mitte = dreh(np.array([[float(a[1]), float(a[2])]]), w)[0]+(fx, fy)
            q = dreh(umriss(p[3], 0, 0, float(g[1]), float(g[2]), float(rund[0][1]) if rund else 0), np.radians(float(a[3]) if len(a) > 3 else 0))+mitte
            on = [i.strip('"') for i in pl.kinder(p, 'layers')[0][1:]]
            lagen = [i for i, l in enumerate(LAGEN) if l in on or '*.Cu' in on or ('F&B.Cu' in on and i in (0, 3)) or loch]
            n = pl.kinder(p, 'net'); name = n[0][-1].strip('"') if n else ''
            if lagen:
                pads.append(dict(net=netze.get(name, 0) if name else 0, smd=not loch, extra=0 if name or not loch else .115, layers=dict.fromkeys(lagen, q), ref=ref))
        for z in pl.kinder(f, 'zone'):
            if pl.kinder(z, 'keepout'):
                pts = pl.kinder(pl.kinder(pl.kinder(z, 'polygon')[0], 'pts')[0], 'xy')
                q = np.array([(float(i[1]), float(i[2])) for i in pts])
                sperren.append(q-(ox, oy))       # in Koordinaten der Platine, siehe platzieren.py
    return netze, pads, sperren


def flaeche(name):
    """Erlaubte Fläche als Bild im Raster FEIN, die Löcher mit ihrem Platz für die Schrauben, Breite und Tiefe."""
    if name == 'haupt':
        return pl.flaechen()[0].astype('uint8'), [(x+80, 50-y, 3.3) for x, y in pl.LOECHER], 160, 100
    if name == 'kopf':
        n = round(66/FEIN); i, j = np.indices((n, n)); x, y = (j+.5)*FEIN-33, 33-(i+.5)*FEIN
        return ((np.hypot(x, y) < 33) & ~((abs(x) < 5) & (abs(y) < 5))).astype('uint8'), [(x+33, 33-y, 2.6) for x, y in ((-21.2, 21.2), (-21.2, -21.2), (0, -30))], 66, 66
    if name == 'smd':                              # 54 x 44 mit der Kerbe für den Hebel links vorn, Maße in koepfe/smd/smdkopf.py
        bild = np.ones((round(44/FEIN), round(54/FEIN)), 'uint8'); bild[round(29/FEIN):round(35.6/FEIN), :round(5.5/FEIN)] = 0
        return bild, [(x+27, y+22, 3) for x, y in ((-23.5, -18.5), (23.5, -18.5), (-23.5, 18.5), (23.5, 18.5), (0, -19))], 54, 44
    b, h = pl.LICHT_MASS
    return np.ones((round(h/FEIN), round(b/FEIN)), 'uint8'), [], b, h


DATEI = dict(smd=pl.HIER.parent/'koepfe/smd/elektronik/smd.kicad_pcb', haupt=pl.HIER/'elektronik/probe.kicad_pcb', kopf=pl.HIER.parent/'kamerakopf/elektronik/kamerakopf.kicad_pcb', licht=pl.HIER.parent/'seitenlicht/elektronik/seitenlicht.kicad_pcb', licht_rechts=pl.HIER.parent/'seitenlicht/elektronik/seitenlicht_rechts.kicad_pcb')


def zusammenfassen(bahnen, vias, ebenen):
    """Durchkontaktierungen desselben Netzes, deren Bohrungen sich fast berühren: eine genügt, die andere wird durch ein kurzes Stück Bahn ersetzt."""
    bleibt, weg = [], 0; nah = REGELN['drill']+REGELN['holes']+.01
    for n, x, y in sorted(vias):
        a = next(((u, v) for m, u, v in bleibt if m == n and np.hypot(u-x, v-y) < nah), None)
        if a is None:
            bleibt.append((n, x, y)); continue
        weg += 1
        for l in range(4):
            if l not in ebenen.values() and any(b[0] == n and b[1] == l and (abs(b[2]-x)+abs(b[3]-y) < 1e-3 or abs(b[4]-x)+abs(b[5]-y) < 1e-3) for b in bahnen) or l == 2 and n not in ebenen and any(b[0] == n and b[1] == 2 for b in bahnen):
                bahnen.append((n, l, *a, x, y, REGELN['thin']))
    if weg:
        print(f'  {weg} doppelte Durchkontaktierungen zusammengefasst')
    return bahnen, bleibt


def tote_enden(bahnen, vias, pads):
    """Kurze Stücke entfernen, die an einem Ende nichts mehr berühren."""
    je = {}
    for p in pads:
        for l, q in p['layers'].items():
            je.setdefault((p['net'], l), []).append(q.astype(np.float32))
    weg = 0
    while True:
        gruppe = {}
        for i, b in enumerate(bahnen):
            gruppe.setdefault((b[0], b[1]), []).append(i)
        orte = {}
        for n, x, y in vias:
            orte.setdefault(n, []).append((x, y))
        tot = set()
        for (n, l), ix in gruppe.items():
            A = np.array([bahnen[i][2:6] for i in ix]); d = A[:, 2:]-A[:, :2]; L = np.maximum((d**2).sum(1), 1e-12); v = np.array(orte.get(n, [(-9, -9)]))
            for k, i in enumerate(ix):
                for e in (A[k, :2], A[k, 2:]):
                    s = np.clip(((e-A[:, :2])*d).sum(1)/L, 0, 1); ab = np.hypot(*(A[:, :2]+d*s[:, None]-e).T); ab[k] = 9
                    if ab.min() > .01 and np.hypot(*(v-e).T).min() > REGELN['via']/2 and not any(cv2.pointPolygonTest(q, (float(e[0]), float(e[1])), False) >= 0 for q in je.get((n, l), ())):
                        tot.add(i)
        if not tot:
            return bahnen
        bahnen = [b for i, b in enumerate(bahnen) if i not in tot]; weg += len(tot)


def verstaerken(bahnen, vias, pads, bild, breit, ebenen):
    """Bahnen der Stromnetze verbreitern (bis 1,2 mm) und an stark belasteten Anschlüssen weitere Durchkontaktierungen setzen.
    Gemessen wird auf einem Bild jeder Lage im Raster FEIN, mit etwas Reserve für die Rundung."""
    P = lambda *q: tuple(int(round(v/FEIN*16)) for v in q); H, B = bild.shape; reserve = REGELN['clearance']+.04
    aussen = cv2.distanceTransform(cv2.copyMakeBorder(bild, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1]*FEIN

    def abstand(netz, lage):
        """Abstand jedes Punktes zum nächsten fremden Kupfer dieser Lage und zum Rand."""
        k = np.full((H, B), 255, 'uint8')
        for p in pads:
            if p['net'] != netz and lage in p['layers']:
                cv2.fillPoly(k, [np.round(p['layers'][lage]/FEIN*16).astype(np.int32)], 0, cv2.LINE_8, 4)
        for n, l, x, y, u, v, w in bahnen:
            if n != netz and l == lage:
                cv2.line(k, P(x, y), P(u, v), 0, max(1, int(np.ceil(w/FEIN))), cv2.LINE_8, 4)
        for n, x, y in vias:
            if n != netz:
                cv2.circle(k, P(x, y), int(REGELN['via']/2/FEIN*16), 0, -1, cv2.LINE_8, 4)
        return np.minimum(cv2.distanceTransform(k, cv2.DIST_L2, 5)*FEIN-FEIN, aussen-REGELN['edge']+reserve)

    def hol(d, x, y):
        return d[np.clip((np.asarray(y)/FEIN).astype(int), 0, H-1), np.clip((np.asarray(x)/FEIN).astype(int), 0, B-1)]
    weit = []
    for netz in sorted(breit):
        for lage in range(4):
            wahl = [i for i, b in enumerate(bahnen) if b[0] == netz and b[1] == lage]
            if wahl:
                d = abstand(netz, lage)
                for i in wahl:
                    n, l, x, y, u, v, w = bahnen[i]; s = np.linspace(0, 1, 2+int(np.hypot(u-x, v-y)/FEIN))
                    platz = 2*(hol(d, x+(u-x)*s, y+(v-y)*s).min()-reserve)
                    neu = next((q for q in (1.2, 1., .8, .6, .5, .4, .3) if q <= platz and q > w), w)
                    bahnen[i] = (n, l, x, y, u, v, neu); weit.append((neu, float(np.hypot(u-x, v-y))))
    dazu = 0; loch = REGELN['drill']+REGELN['holes']+.02
    for netz in ebenen:
        d = [abstand(netz, l) for l in range(4)]
        for p in pads:
            if p['net'] != netz or p.get('ref') not in STARK or not p['smd']:
                continue
            q = p['layers'][0]; m = q.mean(0); g = 0
            for rad in np.arange(.5, 2.6, .1):
                for w in np.radians(np.arange(0, 360, 15)):
                    x, y = m[0]+rad*np.cos(w), m[1]+rad*np.sin(w)
                    if g >= 3 or not (0 < x < B*FEIN and 0 < y < H*FEIN) or min(hol(e, x, y) for e in d) < REGELN['via']/2+reserve or hol(d[ebenen[netz]], x, y) < .6:
                        continue
                    if any(cv2.pointPolygonTest(a['layers'][0].astype(np.float32), (float(x), float(y)), True) > -REGELN['via']/2-.05 for a in pads if 0 in a['layers'] and abs(a['layers'][0].mean(0)-(x, y)).max() < 6):
                        continue                      # nicht in ein Lötpad und nicht an die Bohrung eines anderen
                    s = np.linspace(0, 1, 40)
                    if any(np.hypot(x-a, y-b) < loch+.25 for _, a, b in vias) or hol(d[0], m[0]+(x-m[0])*s, m[1]+(y-m[1])*s).min() < .2+reserve:
                        continue
                    vias.append((netz, round(x, 3), round(y, 3))); bahnen.append((netz, 0, round(float(m[0]), 4), round(float(m[1]), 4), round(x, 3), round(y, 3), .4)); g += 1; dazu += 1
    if weit:
        ges = sum(a for _, a in weit); print('  Stromnetze:', ', '.join(f'ab {b} mm {100*sum(a for w, a in weit if w >= b)/ges:.0f} %' for b in (.3, .5, .8)), f'der Länge; {dazu} zusätzliche Durchkontaktierungen')
    return bahnen, vias


def regeln(datei):
    """Dieselben Regeln in das KiCad-Projekt, damit die Prüfung damit rechnet."""
    p = datei.with_suffix('.kicad_pro'); d = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    r = d.setdefault('board', {}).setdefault('design_settings', {}).setdefault('rules', {})
    r.update(min_clearance=REGELN['clearance'], min_track_width=REGELN['thin'], min_via_diameter=REGELN['via'], min_via_annular_width=.075, min_through_hole_diameter=REGELN['drill'], min_copper_edge_clearance=.3, min_hole_to_hole=.25, min_hole_clearance=.2, min_resolved_spokes=1)
    k = d.setdefault('net_settings', {}).setdefault('classes', [])
    if not k:
        k.append(dict(name='Default'))
    k[0].update(clearance=REGELN['clearance'], track_width=REGELN['thin'], via_diameter=REGELN['via'], via_drill=REGELN['drill'])
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')


def main(name, sekunden=60., nach=30., schreiben=True, neu=False, stand=None):
    global RASTER
    if name == 'haupt':
        REGELN.update(ENGER[0]); RASTER = ENGER[1]
    datei = DATEI[name]; bild, loecher, b, h = flaeche(name)
    netze, pads, sperren = lesen(datei, 60, 60)
    alt = datei.read_text(encoding='utf-8')
    if schreiben and '(segment' in alt:
        if not neu:
            raise SystemExit(f'{datei.name} hat schon Leiterbahnen. Mit dem Zusatz "neu" werden sie ersetzt.')
        datei.write_text('\n'.join(z for z in alt.split('\n') if not z.startswith(('(segment ', '(via ', '(zone '))), encoding='utf-8', newline='\n')
    namen = {i: n for n, i in netze.items()}
    kreis = np.column_stack([np.cos(a := np.linspace(0, 2*np.pi, 32, endpoint=False)), np.sin(a)])
    for x, y, r in loecher:                        # Schraubenkopf und Säule brauchen Platz auf allen Lagen
        pads.append(dict(net=0, smd=False, extra=-REGELN['clearance'], layers=dict.fromkeys(range(4), kreis*r+(x, y))))
    for q in sperren:
        pads.append(dict(net=0, smd=True, extra=-REGELN['clearance'], layers=dict.fromkeys(range(4), q)))
    breit = {i for n, i in netze.items() if n.rsplit('/', 1)[-1] in BREIT or name == 'smd' and n in ('K1', 'K2', 'K31', 'K32')}
    ebenen = {netze[n]: l for n, l in (('GND', 1), ('+5V', 2)) if n in netze and (l == 1 or name == 'haupt')}
    # Abstand zum Rand aus dem Bild des Umrisses, mit Schlitzen und Ausschnitten
    rand = cv2.distanceTransform(cv2.copyMakeBorder(bild, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1]*FEIN
    H, B = round(h/RASTER)+1, round(b/RASTER)+1
    rand = rand[np.ix_(np.minimum((np.arange(H)*RASTER/FEIN).astype(int), bild.shape[0]-1), np.minimum((np.arange(B)*RASTER/FEIN).astype(int), bild.shape[1]-1))]
    r = Verleger(b, h, 4, pads, breit-set(ebenen), REGELN, ebenen, rand, RASTER, KERNE, saat=SAAT, geteilt={netze['+5V']} if len(ebenen) > 1 else ())
    if stand:                                      # gemerkten Stand weiterverwenden, ohne neu zu suchen
        for n, w in stand[0].items():
            r.setzen(n, w, stand[1][n])
        r.past[:] = stand[2]; r.flaechen_pruefen()
        vorher = sum(r.offen().values()); schritte = r.nacharbeiten(__import__('time').time()+nach) if vorher and nach else 0
        e = dict(offen=sum(r.offen().values()), vorher=vorher, offene_netze=r.offen(), runden=schritte, vias=sum(len(w[3]) for w in r.ways.values()), laenge=0, sekunden=0)
    else:
        e = r.loesen(sekunden, nach)
    print(f'{datei.name}: {len(r.pins)} Netze, offen {e["offen"]} (vor der Nacharbeit {e["vorher"]}), {e["vias"]} Durchkontaktierungen, {e["laenge"]/1000:.1f} m, {e["runden"]} Runden, {e["sekunden"]:.0f} s')
    if e['offen']:
        print('  offen:', {namen[n]: k for n, k in e['offene_netze'].items()})
    if not schreiben:
        return r, e, namen
    bahnen, vias = zusammenfassen(*r.copper(), ebenen)
    bahnen, vias = verstaerken(tote_enden(bahnen, vias, pads), vias, pads, bild, breit, ebenen)
    NS = uuid.UUID('7b0f0c36-1b7e-4a7c-9a8f-5b1f6c2d4e90'); u = lambda *a: f'"{uuid.uuid5(NS, "/".join(map(str, a)))}"'
    aus = [f'(segment (start {x+60:.4f} {y+60:.4f}) (end {p+60:.4f} {q+60:.4f}) (width {w}) (layer "{LAGEN[l]}") (net {n}) (uuid {u("s", k)}))' for k, (n, l, x, y, p, q, w) in enumerate(bahnen)]
    aus += [f'(via (at {x+60:.4f} {y+60:.4f}) (size {REGELN["via"]}) (drill {REGELN["drill"]}) (layers "F.Cu" "B.Cu") (net {n}) (uuid {u("v", k)}))' for k, (n, x, y) in enumerate(vias)]
    innen = cv2.erode(cv2.copyMakeBorder(bild, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)), borderValue=0)
    rand, _ = cv2.findContours(innen, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    rand = cv2.approxPolyDP(max(rand, key=cv2.contourArea), 1, True)[:, 0]
    pts = ' '.join(f'(xy {(x-.5)*FEIN+60:.3f} {(y-.5)*FEIN+60:.3f})' for x, y in rand)
    for netz, zeig, lagen in (('GND', 'Masse', ('F.Cu', 'In1.Cu', 'B.Cu') if len(ebenen) > 1 else LAGEN), ('+5V', 'Fuenf Volt', ('In2.Cu',))):
        if netze.get(netz) not in ebenen:
            continue
        aus.append(f'(zone (net {netze[netz]}) (net_name "{netz}") (layers {" ".join(chr(34)+l+chr(34) for l in lagen)}) (uuid {u("flaeche", netz)}) (name "{zeig}") (hatch edge 0.5) (connect_pads (clearance 0.17)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3)) (polygon (pts {pts})))')
    text = datei.read_text(encoding='utf-8').rstrip(); assert text.endswith(')')
    datei.write_text(text[:-1].rstrip()+'\n'+'\n'.join(aus)+'\n)\n', encoding='utf-8', newline='\n'); regeln(datei)
    return r, e, namen


if __name__ == '__main__':
    main(sys.argv[1], *(float(a) for a in sys.argv[2:] if a != 'neu'), neu='neu' in sys.argv)
