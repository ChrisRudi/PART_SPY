"""Packt die Oberfläche aus live/ in eine einzige Datei für das Gerät. Die Dateien in live/ bleiben die einzige Quelle.

Ein Handy lädt sie mit einer Anfrage, danach fragt es nur noch nach neuen Messwerten (seite/geraet.js).
"""
import gzip
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = HERE.parent/'live'
DATA = {'englisch.json': LIVE/'englisch.json', 'schrift.json': LIVE/'schrift.json', 'belegung.json': HERE.parent/'koepfe/smd/belegung.json'}


def read(p):
    return p.read_text(encoding='utf-8').replace('\r\n', '\n')


def page():
    def script(text):
        if '</script' in text.lower():
            raise SystemExit('In einem Skript steht </script>')
        return f'<script>\n{text}</script>'
    data = json.dumps({k: json.loads(read(p)) for k, p in DATA.items()}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = read(LIVE/'seite.html')
    done, n = re.subn(r'<link rel="stylesheet" href="/(\w+\.css)">', lambda m: f'<style>\n{read(LIVE/m[1])}</style>', html)
    done, k = re.subn(r'<script src="/(\w+\.js)"></script>', lambda m: script(read(LIVE/m[1])), done)
    first = '<script>\n// Schlüssel'
    if (n, k) != (1, html.count('<script src=')) or not k or done.count(first) != 1:
        raise SystemExit('live/seite.html sieht anders aus als erwartet')
    return done.replace(first, f'<script type="application/json" id="daten">{data}</script>\n{script(read(HERE/"seite/geraet.js"))}\n{first}')


def files():
    """Name -> gepackte Seite"""
    return {'haupt': gzip.compress(page().encode(), 9, mtime=0), 'einrichten': gzip.compress(read(HERE/'seite/einrichten.html').encode(), 9, mtime=0)}


def mark(data):
    """ändert sich mit dem Inhalt, damit kein Handy eine alte Seite zeigt"""
    return hashlib.sha256(data).hexdigest()[:12]


if __name__ == '__main__':
    for name, data in files().items():
        print(f'{name:12}{len(data):8}  {mark(data)}')
