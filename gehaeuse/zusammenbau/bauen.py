"""Baut die 3D-Ansicht des Zusammenbaus: docs/zusammenbau/index.html aus vorlage.html, dem Gehäusemodell und den Platinen aus KiCad.
GitHub Pages zeigt sie unter https://chrisrudi.github.io/PART_SPY/zusammenbau/
Aufruf: py -3.12 bauen.py --text  übernimmt nur Texte und Programm aus vorlage.html, die 3D-Daten bleiben
        py -3.12 bauen.py --teil schrift   erneuert nur dieses Teil des Gehäuses, braucht nur OpenSCAD
        py -3.12 bauen.py         braucht OpenSCAD, KiCad 11 und die Pakete trimesh, numpy, opencv-python
"""
import base64, gzip, json, os, re, subprocess, sys, tempfile, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, trimesh

HIER = Path(__file__).resolve().parent; WURZEL = HIER.parents[1]; SEITE = WURZEL/'docs/zusammenbau/index.html'
KICAD = Path(os.environ['LOCALAPPDATA'])/'Programs/KiCad/11.0/bin/kicad-cli.exe'
SCAD = os.environ.get('OPENSCAD', r'C:\Program Files\OpenSCAD (Nightly)\openscad.com')
TEILE = '''unten oben kopfplatte saeule rueckwand adapterplatte adapterstecker steckdraehte kopfdeckel kamerakopf ring schlitten kameraboard boardteile kameramodul ledstreifen leds
leuchten armdeckel seitenstreifen taste tastenhalter taster6 summer schirmmodul rote schwarze buchsenkoerper
buchsenmuttern schrift ablage ablageschrauben deckelgelb deckelschrift stifteisolator magnete smdstifte smdschrauben sockel hebel ic icpins
unterbau schublade psst picoplatte picoleisten picostifte espplatte espleisten espstifte'''.split()
DECK, KOPF = 35, (-30, 10)         # wie deck und kopf im Modell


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


def schreiben(daten):
    seite = (HIER/'vorlage.html').read_text(encoding='utf-8').replace('/*DATEN*/null', daten)
    SEITE.write_text(seite, encoding='utf-8', newline='\n'); print(SEITE.name, round(len(seite)/1e6, 1), 'MB')


def scad(teil, ordner):
    return [SCAD, '-D', f'teil="{teil}"', '--backend=manifold', '--export-format=binstl', '-o', str(ordner/f'{teil}.stl'), str(HIER.parent/'part_spy.scad')]


def main():
    alt = lambda: re.search(r'window\.DATEN=(.*);</script>', SEITE.read_text(encoding='utf-8'))[1]
    if '--text' in sys.argv: return schreiben(alt())
    if '--teil' in sys.argv:
        t = sys.argv[-1]; daten = json.loads(alt())
        if t not in TEILE or t not in daten: raise SystemExit(f'Einzeln geht das nicht: {t}')
        with tempfile.TemporaryDirectory() as tmp:
            lauf(scad(t, Path(tmp))); m = trimesh.load(Path(tmp)/f'{t}.stl'); daten[t] = [packen(m.vertices, m.faces)]
        return schreiben(json.dumps(daten, separators=(',', ':')))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); hauptplatine(tmp/'haupt.kicad_pcb')
        for n, q in dict(smd='koepfe/smd/elektronik/smd').items():
            (tmp/f'{n}.kicad_pcb').write_bytes((WURZEL/f'{q}.kicad_pcb').read_bytes())
        befehle = [scad(t, tmp) for t in TEILE]
        platinen = [[str(KICAD), 'pcb', 'export', 'glb', '--force', '--subst-models', '--no-dnp', '--include-pads', '--user-origin', '140x110mm' if n == 'haupt' else '0x0mm',
                     '-o', str(tmp/f'{n}.glb'), str(tmp/f'{n}.kicad_pcb')] for n in ('haupt', 'smd')]
        with ThreadPoolExecutor(10) as p:      # Platinen nacheinander: gleichzeitig gestartet liefert KiCad manchmal kaputte Dateien
            nebenbei = p.submit(lambda: [lauf(b) for b in platinen]); list(p.map(lauf, befehle)); nebenbei.result()
        daten = {}
        for t in TEILE:
            m = trimesh.load(tmp/f'{t}.stl')
            daten[t] = [packen(m.vertices, m.faces)]
            if t in ('buchsenkoerper', 'buchsenmuttern', 'leuchten', 'armdeckel', 'seitenstreifen'):      # links und rechts getrennt
                links = m.triangles_center[:, 0] < KOPF[0]
                for name, w in (('links', links), ('rechts', ~links)): daten[f'{t}_{name}'] = [packen(m.vertices, m.faces[w])]
                del daten[t]
            if t == 'ablageschrauben':
                unten = m.triangles_center[:, 2] < DECK
                for name, w in (('unten', unten), ('oben', ~unten)): daten[f'{t}_{name}'] = [packen(m.vertices, m.faces[w])]
                del daten[t]
        daten['haupt'] = netze(tmp/'haupt.glb', lambda X, Y, Z: np.c_[X, -Z, 6.4+Y])
        daten['smd'] = netze(tmp/'smd.glb', lambda X, Y, Z: np.c_[-61+X-87, 63+5-1.2+4.5-(Y-1.6), 39.5-(Z-82)])
    schreiben(json.dumps(daten, separators=(',', ':')))
    print(len(daten), 'Teile,', sum(n['n'] for d in daten.values() for n in d), 'Dreiecke')


if __name__ == '__main__': main()
