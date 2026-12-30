"""Vom gelesenen Aufdruck zum Typ. Die Buchstaben liest ein Mensch oder eine KI vom Foto ab, hier wird nur verglichen.

Was auf dem Bauteil steht, ist nur ein Vorschlag und schaltet nichts ein.
"""
import re

import logik

OTHERS = {'NE555': 'Zeitgeber', 'LM358': 'Operationsverstärker, zweifach', 'TL072': 'Operationsverstärker, zweifach', 'NE5532': 'Operationsverstärker, zweifach', 'LM324': 'Operationsverstärker, vierfach', 'LM393': 'Komparator, zweifach',
          '74HC595': 'Schieberegister', '74HC138': 'Dekoder 3 auf 8', '74HC74': 'zwei D-Flipflops', 'ATMEGA328P': 'Mikrocontroller', 'ATTINY85': 'Mikrocontroller', 'ULN2003': 'sieben Schalttransistoren', 'L7805': 'Spannungsregler 5 V', 'LM317': 'einstellbarer Spannungsregler'}
ALIKE = str.maketrans('OQDILBSZG', '000118526')            # leicht zu verwechseln
FAMILY = re.compile(r'74(HCT|HC|LS|ACT|AC|ALS|AHC|LVC|F|S)?(\d{2,4})')


def distance(part, name):
    """0 gleich, 0,5 nur leicht verwechselbare Zeichen, 0,9 ein Buchstabe anders, sonst 9. Eine andere Ziffer ist nie ein Vorschlag"""
    if part == name:
        return 0
    if len(part) != len(name):
        return 9
    wrong = [n for p, n in zip(part, name) if p.translate(ALIKE) != n.translate(ALIKE)]
    return .5 if not wrong else .9 if len(wrong) == 1 and wrong[0].isalpha() and len(name) > 4 else 9


def suggest(text):
    """Bis zu drei Vorschläge: (Typ, Beschreibung, sicher?)"""
    words = [re.sub(r'[^A-Z0-9]', '', w) for w in text.upper()[:80].split()]
    known = {**{k: f'{len(g)} × {r}' for k, (r, g, _) in logik.TYPES.items()}, **OTHERS}
    found = {}
    for w in words:
        if len(w) < 4:
            continue
        for name, what in known.items():
            for cut in {w, re.sub(r'^(SN|MC|CD|HEF|HCF|TC|MM|DM|NE|LM|TL|KA|UA|L)(?=\d)', '', w)}:
                off = distance(cut[:len(name)], name)                    # Endungen wie N, P, AN gehören zum Gehäuse
                if off < 1:
                    found[name] = min(found.get(name, 9), off)
        m = FAMILY.search(re.sub(r'O', '0', w))
        for name in known if m else ():
            other = FAMILY.fullmatch(name)
            if other and other[2] == m[2] and name not in found:
                found[name] = .8                               # gleiche Nummer, andere Familie
    if 0 in found.values():
        found = {n: off for n, off in found.items() if off == 0}
    return [(n, known[n], off == 0) for n, off in sorted(found.items(), key=lambda x: (x[1], x[0]))[:3]]


def check(text):
    hits = suggest(text)
    if not hits:
        return dict(signal='normal', title='Kein Vorschlag', rows=[('Weiter', 'normal', 'genauer lesen, anderes Licht probieren oder den Typ von Hand wählen')], types=[])
    sure = hits[0][2]
    return dict(signal='ok' if sure else 'teil', title=('Vorschlag: ' if sure else 'Vielleicht: ')+hits[0][0], rows=[(n, 'ok' if s else 'normal', w) for n, w, s in hits], typ=hits[0][0], types=[n for n, _, _ in hits if n in logik.TYPES])
