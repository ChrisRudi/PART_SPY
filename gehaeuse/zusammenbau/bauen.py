"""Baut die 3D-Ansicht des Zusammenbaus: index.html aus vorlage.html, dem Gehäusemodell und den Platinen aus KiCad.
Aufruf: py -3.12 bauen.py        braucht OpenSCAD, KiCad 11 und die Pakete trimesh, numpy, opencv-python
"""
import base64, gzip, json, os, re, subprocess, sys, tempfile, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, trimesh

HIER = Path(__file__).resolve().parent; WURZEL = HIER.parents[1]
KICAD = Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/11.0/bin/kicad-cli.exe'
SCAD = os.environ.get('OPENSCAD', r'C:\Program Files\OpenSCAD (Nightly)\openscad.com')
TEILE = '''unten oben kopfplatte winkel kopfdeckel kamerakopf ring leuchten armdeckel taste tastenhalter taster6 summer schirmmodul rote schwarze buchsenkoerper
buchsenmuttern schrift ablage ablageschrauben deckelgelb deckelschrift stifteisolator magnete smdstifte smdschrauben sockel hebel ic icpins
unterbau schublade psst picoplatte picoleisten picostifte espplatte espleisten espstifte'''.split()
DECK, ZK, KOPF = 35, 144, (-30, 10)         # wie deck, zk und kopf im Modell


def hauptplatine(ziel):
    """Hauptplatine ohne die anderen Platinen der Bestelltafel."""
    sys.dont_write_bytecode = True; sys.path.insert(0, str(WURZEL/'probe'))
    import platzieren as pl
    kopf, *es = (WURZEL/'probe/elektronik/probe.kicad_pcb').read_text(encoding='utf-8').rstrip().removesuffix(')').rstrip().split('\n\t(')
    kante = lambda e: e.startswith('gr_poly') and '"Edge.Cuts"' in e
    muster = next(e for e in es if kante(e)); aus = [e for e in es if not kante(e) and not e.startswith('gr_text')]
    wo = next(i for i, e in enumerate(aus) if e.startswith('footprint'))
    for r in pl.umrisse(pl.flaechen()[0]):
        punkte = '\n'.join(f'\t\t\t(xy {x+140:.3f} {110-y:.3f})' for x, y in r)
        neu = re.sub(r'\(uuid "[^"]*"\)', f'(uuid "{uuid.uuid4()}")', muster)
        aus.insert(wo, re.sub(r'\(pts.*?\n\t\t\)', lambda m: '(pts\n'+punkte+'\n\t\t)', neu, count=1, flags=re.S))
    ziel.write_text(kopf+''.join('\n\t('+e.rstrip() for e in aus)+'\n)\n', encoding='utf-8')


def lauf(befehl):
    e = subprocess.run(befehl, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if e.returncode: raise SystemExit(f'{befehl[-1]}: {e.stderr[-600:]}')


def packen(p, f):
    """Punkte in 1/100 mm als int16, doppelte Punkte zusammengefasst."""
    q = np.round(np.asarray(p)*100).astype(np.int32); assert abs(q).max() < 32767
    e, inv = np.unique(q, axis=0, return_inverse=True); f = inv.reshape(-1)[np.asarray(f)]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    art = np.uint16 if len(e) < 65536 else np.uint32
    b = lambda a: base64.b64encode(gzip.compress(a.tobytes(), 9, mtime=0)).decode()
    return dict(p=b(e.astype(np.int16)), f=b(f.astype(art)), weit=int(art is np.uint32), n=len(f))


def netze(glb, lage):
    """Alle Flächen eines KiCad-Exports, nach Farbe zusammengefasst und an ihren Platz im Gehäuse gelegt."""
    szene = trimesh.load(glb); farben = {}
    for knoten in szene.graph.nodes_geometry:
        m, name = szene.graph[knoten]; g = szene.geometry[name]
        c = getattr(g.visual.material, 'baseColorFactor', None); c = tuple(int(x) for x in (c if c is not None else (150, 150, 150, 255))[:3])
        p = trimesh.transform_points(g.vertices, m)*1000; f = g.faces
        if np.linalg.det(m[:3, :3]) < 0: f = f[:, ::-1]
        farben.setdefault(c, []).append((lage(*p.T), f))
    aus = []
    for c, teile in farben.items():
        n = np.cumsum([0]+[len(p) for p, _ in teile[:-1]])
        aus.append(dict(farbe='#%02x%02x%02x' % c, **packen(np.vstack([p for p, _ in teile]), np.vstack([f+k for (_, f), k in zip(teile, n)]))))
    return aus


def licht(seite):
    """wie geneigt() und je_seite() im Modell. Die Platinen sind spiegelbildlich: der Stecker nah an der Säule, die Öffnung nach unten"""
    w = np.radians(25)
    def lage(X, Y, Z):
        x, y, z = (Y-1.6, 62.6-Z, 64-X) if seite < 0 else (Y-1.6, Z-92.6, X-64)
        x, z = x*np.cos(w)+z*np.sin(w), -x*np.sin(w)+z*np.cos(w)+37
        if seite > 0: x, y = -x, -y-30
        return np.c_[KOPF[0]+seite*49+x, KOPF[1]+17+y, DECK+z]
    return lage


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); hauptplatine(tmp/'haupt.kicad_pcb')
        for n, q in dict(kopf='kamerakopf/elektronik/kamerakopf', licht='seitenlicht/elektronik/seitenlicht', licht2='seitenlicht/elektronik/seitenlicht_rechts', smd='koepfe/smd/elektronik/smd').items():
            (tmp/f'{n}.kicad_pcb').write_bytes((WURZEL/f'{q}.kicad_pcb').read_bytes())
        befehle = [[SCAD, '-D', f'teil="{t}"', '--backend=manifold', '--export-format=binstl', '-o', str(tmp/f'{t}.stl'), str(HIER.parent/'part_spy.scad')] for t in TEILE]
        platinen = [[str(KICAD), 'pcb', 'export', 'glb', '--force', '--subst-models', '--no-dnp', '--include-pads', '--user-origin', '140x110mm' if n == 'haupt' else '0x0mm',
                     '-o', str(tmp/f'{n}.glb'), str(tmp/f'{n}.kicad_pcb')] for n in ('haupt', 'kopf', 'licht', 'licht2', 'smd')]
        with ThreadPoolExecutor(10) as p:      # Platinen nacheinander: gleichzeitig gestartet liefert KiCad manchmal kaputte Dateien
            nebenbei = p.submit(lambda: [lauf(b) for b in platinen]); list(p.map(lauf, befehle)); nebenbei.result()
        daten = {}
        for t in TEILE:
            m = trimesh.load(tmp/f'{t}.stl')
            daten[t] = [packen(m.vertices, m.faces)]
            if t in ('buchsenkoerper', 'buchsenmuttern', 'leuchten', 'armdeckel'):      # links und rechts getrennt
                links = m.triangles_center[:, 0] < KOPF[0]
                for name, w in (('links', links), ('rechts', ~links)): daten[f'{t}_{name}'] = [packen(m.vertices, m.faces[w])]
                del daten[t]
            if t == 'ablageschrauben':
                unten = m.triangles_center[:, 2] < DECK
                for name, w in (('unten', unten), ('oben', ~unten)): daten[f'{t}_{name}'] = [packen(m.vertices, m.faces[w])]
                del daten[t]
        daten['haupt'] = netze(tmp/'haupt.glb', lambda X, Y, Z: np.c_[X, -Z, 6.4+Y])
        daten['kopf'] = netze(tmp/'kopf.glb', lambda X, Y, Z: np.c_[KOPF[0]-(X-93), KOPF[1]-(Z-93), ZK+11.1-Y])
        daten['licht_links'] = netze(tmp/'licht.glb', licht(-1)); daten['licht_rechts'] = netze(tmp/'licht2.glb', licht(1))
        daten['smd'] = netze(tmp/'smd.glb', lambda X, Y, Z: np.c_[-61+X-87, 63+5-1.2+4.5-(Y-1.6), 39.5-(Z-82)])
    seite = (HIER/'vorlage.html').read_text(encoding='utf-8').replace('/*DATEN*/null', json.dumps(daten, separators=(',', ':')))
    (HIER/'index.html').write_text(seite, encoding='utf-8', newline='\n')
    print('index.html', round(len(seite)/1e6, 1), 'MB,', len(daten), 'Teile,', sum(n['n'] for d in daten.values() for n in d), 'Dreiecke')


if __name__ == '__main__': main()
