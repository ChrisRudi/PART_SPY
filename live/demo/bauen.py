"""Stellt die Demo für GitHub Pages zusammen, zu sehen unter https://chrisrudi.github.io/PART_SPY/demo/
GitHub ruft das bei jedem Hochladen auf main selbst auf (.github/workflows/seite.yml), im Repo liegt keine Kopie.
Aufruf: python demo/bauen.py ORDNER
Die Oberfläche und das Python-Programm sind die echten Dateien, nur Adressen und ein Hinweis kommen dazu.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE, ROOT = HERE.parent, HERE.parent.parent
sys.path.insert(0, str(LIVE))
import qr  # noqa: E402

ADDRESS = 'https://chrisrudi.github.io/PART_SPY/demo/'
SCRIPTS = 'englisch kennlinie typen decoder pruefungen messen geraeteansicht oberflaeche'.split()
NOTE = '''<p id="demo"><b>Demo</b> <span id="demohinweis" role="status">Das Programm startet, beim ersten Mal dauert das etwas …</span> <a href="../zusammenbau/">Zusammenbau in 3D</a> <a href="https://github.com/ChrisRudi/PART_SPY">Projekt auf GitHub</a></p>
<style>#demo{display:flex;flex-wrap:wrap;gap:.2rem .9rem;margin:0;padding:.5rem 1rem;background:#ffe9a8;color:#191c20;font-size:.92rem}#demo a{color:#1f4e9c}</style>
'''


JOIN = 'In der Demo spielen Fenster im selben Browser mit: „Handyansicht“ öffnen, für jedes Team eines.'


def swap(text, *pairs):
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f'Nicht genau einmal gefunden: {old}')
        text = text.replace(old, new)
    return text


def files():
    read = lambda p: p.read_text(encoding='utf-8').replace('\r\n', '\n')
    page = swap(read(LIVE/'seite.html'), ('<title>PART_SPY</title>', '<title>PART_SPY demo</title>\n<meta name="description" content="Try the PART_SPY component tester software in your browser, with simulated values">'),
                ('href="/stil.css"', 'href="stil.css"'), ('src="/qr.svg"', 'src="qr.svg"'), ('</header>\n', '</header>\n'+NOTE),
                ('<script>\n', '<script src="demo.js"></script>\n<script>\n'), *((f'src="/{s}.js"', f'src="{s}.js"') for s in SCRIPTS))
    done = {'index.html': page, 'stil.css': read(LIVE/'stil.css'), 'qr.svg': qr.svg(ADDRESS), 'englisch.json': read(LIVE/'englisch.json'), 'belegung.json': read(ROOT/'koepfe/smd/belegung.json'), 'schrift.json': read(LIVE/'schrift.json'),
            'demo.js': read(HERE/'demo.js'), 'arbeiter.js': read(HERE/'arbeiter.js'), **{s+'.js': read(LIVE/(s+'.js')) for s in SCRIPTS}}
    done['pruefungen.js'] = swap(done['pruefungen.js'], ('src="/qr.svg?', 'src="qr.svg?'),
                                  ('<a href="/beamer" target', '<a href="beamer.html" target'), ('class="beamerlink" href="/beamer"', 'class="beamerlink" href="beamer.html"'),
                                  ('''`<div class="mitmachen"><b>QR-Code für die Klasse</b><img src="/klasse.svg" alt="QR-Code zum Mitspielen">${info.address}?handy</div>`''', '`<p>'+JOIN+'</p>`'))
    done['beamer.html'] = swap(read(LIVE/'beamer.html'), ('href="/stil.css"', 'href="stil.css"'), ('<script>\n', '<script src="demo.js"></script>\n<script>\n'),
                               ('<img alt="QR-Code für die Klasse" src="/klasse.svg"><span>Mitspielen<br>QR-Code scannen</span>', '<span>Mitspielen: Handyansicht im selben Browser öffnen</span>'))
    done['oberflaeche.js'] = swap(done['oberflaeche.js'], ('${location.port || 80}', '8088'))
    code = {f'live/{p.name}': read(p) for p in sorted(LIVE.glob('*.py')) if not p.name.startswith('test_')}
    code.update({f'versuch/{n}.py': read(ROOT/f'versuch/{n}.py') for n in ('board', 'kontakt')}, **{'live/antwort.py': read(HERE/'antwort.py')})
    done['programm.json'] = json.dumps(code, ensure_ascii=False, indent=0)+'\n'
    return done


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Aufruf: python demo/bauen.py ORDNER')
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, text in files().items():
        (out/name).write_text(text, encoding='utf-8', newline='\n')
    print(out, round(sum(p.stat().st_size for p in out.iterdir())/1e3), 'kB')
