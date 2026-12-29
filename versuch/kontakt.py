"""Kontakttest für die Deckel: 100-mal einlegen, mindestens 98-mal müssen alle Beinchen Kontakt haben (VERSUCH.md).

Das Board zieht der Reihe nach jeden Kontakt auf Masse und sieht nach, welche anderen mitgehen. Das ergibt eine Menge von Verbindungen (von, nach).
Zuerst lernt der Test an einem gut eingelegten Bauteil, welche Verbindungen es hat. Danach müssen sie jedes Mal alle wieder da sein.
"""
import json
from pathlib import Path

# Eingang des Bausteins → Kontakt des Hebelsockels. GPA7 und GPB7 des MCP23017 sind laut Datenblatt nur Ausgänge, deshalb 28 statt 32
CONTACTS = [*range(1, 12), 13, 15, *range(17, 32)]
PINS = [f'{chip} GP{side}{n}' for chip in ('0x20', '0x21') for side in 'AB' for n in range(7)]
TIMES, GOOD = 100, 98
PLACES = {n: p for n, p in json.loads((Path(__file__).resolve().parent.parent/'koepfe/smd/belegung.json').read_text(encoding='utf8'))['sockelpin'].items() if set(p.values()) <= set(CONTACTS)}
LEGS = {'SOIC': 16, 'SOT-23': 3, 'SOT-223': 4, 'DPAK': 3}      # übliche Zahl der Anschlüsse, sonst alle des Platzes. SOT-223: drei Beine und die Lasche
NEEDED = ('SOIC', 'SOT-23', '36V', 'SOT-223', 'SOD-123', 'MINI', 'MELF', '0603', '0805', '1206')      # Plätze, für die Testteile auf der Einkaufsliste stehen


class Wrong(Exception):
    """Verständliche Meldung für die Seite"""


def links(rows):
    """Antwort des Boards → Verbindungen als Paare von Kontakten"""
    if len(rows) != len(CONTACTS):
        raise Wrong('Antwort des Boards passt nicht, bitte Sketch neu aufspielen')
    return {(CONTACTS[i], CONTACTS[k]) for i, row in enumerate(rows) for k in range(len(CONTACTS)) if k != i and int(row, 16) >> k & 1}


def names(contacts):
    return ', '.join(map(str, sorted(contacts)))


class Test:
    def __init__(self, folder):
        self.file = Path(folder)/'kontakt.json'
        self.data = json.loads(self.file.read_text(encoding='utf8')) if self.file.exists() else {}
        self.base = None                             # Verbindungen der leeren Platine, etwa durch den USB-Baustein
        self.free = False                            # war der Platz seit der letzten Prüfung leer?

    def _save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        new = self.file.with_suffix('.neu')
        new.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding='utf8')
        new.replace(self.file)

    def look(self, now):
        """Laufend: merkt sich, ob das Bauteil herausgenommen wurde"""
        if self.base is not None and not now-self.base:
            self.free = True
        return dict(empty=self.base is not None and not now-self.base, ready=self.free, base=self.base is not None)

    def empty(self, now):
        self.base, self.free = now, True
        return dict(signal='ok', text='Leere Platine gemerkt'+(f', {len(now)} eigene Verbindungen werden abgezogen' if now else ''))

    def _part(self, place, now):
        if place not in PLACES:
            raise Wrong('Diesen Platz gibt es nicht')
        if self.base is None:
            raise Wrong('Bitte zuerst die leere Platine messen, ohne Bauteil')
        return now-self.base, set(PLACES[place].values())

    def learn(self, place, legs, now):
        part, mine = self._part(place, now)
        seen = {c for pair in part for c in pair}
        if type(legs) is not int or not 2 <= legs <= len(mine):
            raise Wrong(f'An diesem Platz sind 2 bis {len(mine)} Anschlüsse möglich')
        if not part:
            raise Wrong('Keine Verbindung gefunden. Für zweipolige Plätze einen Widerstand bis 10 kΩ oder eine Diode nehmen, keine LED und keinen Kondensator')
        if seen-mine:
            raise Wrong(f'Verbindung an fremden Kontakten: {names(seen-mine)}. Richtiger Platz gewählt? Verdrahtung vertauscht?')
        if len(seen) != legs:
            raise Wrong(f'{len(seen)} von {legs} Anschlüssen gefunden (Kontakt {names(seen)}). Neu einlegen oder ein anderes Bauteil nehmen')
        self.data.setdefault(place, dict(log=[]))['links'] = sorted(map(list, part))
        self.free = False                            # das gelernte Einlegen zählt nicht mit
        self._save()
        return dict(signal='ok', text=f'Gelernt: Kontakt {names(seen)}. Jetzt herausnehmen')

    def check(self, place, now):
        part, mine = self._part(place, now)
        d = self.data.get(place)
        if not d:
            raise Wrong('Bitte zuerst ein gut eingelegtes Bauteil lernen')
        if len(d['log']) >= TIMES:
            raise Wrong(f'Dieser Platz ist mit {TIMES} Versuchen fertig')
        if not self.free:
            raise Wrong('Bitte das Bauteil zuerst herausnehmen, sonst zählt dasselbe Einlegen doppelt')
        want = {tuple(p) for p in d['links']}
        lost, foreign = want-part, {c for p in part for c in p}-mine
        all_, there = {c for p in want for c in p}, {c for p in want & part for c in p}
        if foreign:
            text = f'Verbindung an fremden Kontakten: {names(foreign)}'
        elif lost:
            text = f'Kein Kontakt: {names(all_-there)}' if all_-there else 'Verbindung unsicher'
        else:
            text = 'Alle Anschlüsse haben Kontakt'
        good = not lost and not foreign
        d['log'].append('' if good else text)        # leer = gut
        self.free = False
        self._save()
        return dict(signal='ok' if good else 'defekt', text=text)

    def undo(self, place):
        """Letzten Versuch streichen, etwa wenn die Taste zu früh kam"""
        if place not in self.data or not self.data[place]['log']:
            raise Wrong('Hier gibt es nichts zu streichen')
        self.data[place]['log'].pop()
        self._save()
        return dict(signal='normal', text='Letzter Versuch gestrichen')

    def verdict(self):
        rows = []
        for place, d in self.data.items():
            n, bad = len(d['log']), sum(map(bool, d['log']))
            text = f'{n-bad} von {n} mit Kontakt'
            if bad > TIMES-GOOD:
                rows.append(('defekt', f'{place}: durchgefallen', text))
            elif n >= TIMES:
                rows.append(('ok', f'{place}: bestanden', text))
            else:
                rows.append(('normal', f'{place}: noch nicht fertig', f'{text}, es fehlen {TIMES-n}'))
        missing = [p for p in NEEDED if p not in self.data]
        if rows and missing:
            rows.append(('normal', 'Noch nicht begonnen', ', '.join(missing)))
        return rows
