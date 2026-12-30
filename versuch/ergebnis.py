"""Merkt sich, was der Versuch ergeben hat, und vergleicht mit „Bestanden, wenn“ aus VERSUCH.md. Je Kamera getrennt."""
import json
import re
import zlib
from pathlib import Path

import licht

PRINTS, HEADS = 10, (1, 2, 3, 4)


def slug(text):
    return re.sub(r'[^A-Za-z0-9]+', '-', text).strip('-')[:40] or 'ohne-namen'


class Results:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder/'ergebnis.json'
        self.data = json.loads(self.file.read_text(encoding='utf8')) if self.file.exists() else {}

    def _put(self, camera, kind, key, value):
        """Derselbe Name nochmal ersetzt den alten Eintrag"""
        self.data.setdefault(camera, dict(aufdruck={}, kopf={}))[kind][key] = value
        self.folder.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix('.neu')
        new.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding='utf8')
        new.replace(self.file)

    def print_(self, camera, name, top, side):
        if not (isinstance(name, str) and 0 < len(name.strip()) <= 60 and isinstance(top, bool) and isinstance(side, bool)):
            raise ValueError
        self._put(camera, 'aufdruck', name.strip(), dict(oben=top, seite=side))

    def head(self, camera, number, seen):
        """seen: je Licht die gelesene Nummer, 0 = unlesbar oder kein Code"""
        if type(number) is not int or number not in HEADS or not isinstance(seen, dict) or set(seen) != set(licht.TRIES) or any(type(n) is not int or not 0 <= n < 16 for n in seen.values()):
            raise ValueError
        self._put(camera, 'kopf', str(number), seen)

    def save(self, camera, name, light, image):
        """Kein Bild ersetzt ein anderes: NE555/P und NE555-P bekommen eigene Ordner, Wiederholungen eine Nummer"""
        name, end = name.strip(), '.jpg' if image[:2] == b'\xff\xd8' else '.png'
        folder = self.folder/slug(camera)/f'{slug(name)}-{zlib.crc32(name.encode()):08x}'
        folder.mkdir(parents=True, exist_ok=True)
        n = 1
        while True:
            try:
                with open(folder/f"{slug(light)}{f'-{n}' if n > 1 else ''}{end}", 'xb') as f:
                    return f.write(image)
            except FileExistsError:
                n += 1

    def verdict(self):
        out = []
        for camera, d in self.data.items():
            prints, heads = d['aufdruck'], d['kopf']
            good = sum(p['oben'] or p['seite'] for p in prints.values())
            text = f"{good} von {len(prints)} lesbar (Licht von oben {sum(p['oben'] for p in prints.values())}, von der Seite {sum(p['seite'] for p in prints.values())})"
            if len(prints) < PRINTS:
                a = ('normal', 'Aufdruck: noch nicht fertig', f'{text}, es fehlen {PRINTS-len(prints)} verschiedene ICs')
            else:
                a = ('ok', 'Aufdruck: bestanden', text) if good >= .9*len(prints) else ('defekt', 'Aufdruck: durchgefallen', text)
            read = [(int(n), v) for n, seen in heads.items() for v in seen.values()]
            right, wrong = sum(n == v for n, v in read), sum(v not in (0, n) for n, v in read)
            never = [n for n, seen in heads.items() if int(n) not in seen.values()]
            text = f'{right} richtig, {len(read)-right-wrong} unlesbar, {wrong} verwechselt'
            if wrong:
                k = ('defekt', 'Kopf-Code: durchgefallen', text)
            elif len(heads) < len(HEADS):
                k = ('normal', 'Kopf-Code: noch nicht fertig', f'{text}, es fehlen {len(HEADS)-len(heads)} Deckel')
            elif never:                              # nie verwechselt, aber auch nie gelesen: das hilft niemandem
                k = ('defekt', 'Kopf-Code: durchgefallen', f"{text}. Bei keinem Licht lesbar: Deckel {', '.join(never)}")
            else:
                k = ('ok', 'Kopf-Code: bestanden', text)
            out.append(dict(title='Kamera '+camera, rows=[a, k]))
        return out
