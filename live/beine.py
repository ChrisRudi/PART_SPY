"""Drei Beine, unbekannte Reihenfolge: Welches ist Basis, Kollektor, Emitter (oder Gate, Drain, Source)?

Das Finden kennt nur, was man messen kann: Wo leitet es, und wie viel Strom fließt mit Ansteuerung? Zuerst mit simulierten Teilen.
"""
from itertools import permutations

KINDS = {'npn': 'Transistor NPN', 'pnp': 'Transistor PNP', 'nmos': 'MOSFET N-Kanal', 'pmos': 'MOSFET P-Kanal', 'jfet': 'JFET N-Kanal'}
ORDERS = {'npn': 'BCE', 'pnp': 'BCE', 'nmos': 'GDS', 'pmos': 'GDS', 'jfet': 'GDS'}
NAMES = dict(B='Basis', C='Kollektor', E='Emitter', G='Gate', D='Drain', S='Source')


class Part:
    """Simuliertes Teil: order sagt, was an Kontakt 1, 2, 3 liegt"""

    def __init__(self, kind, order, broken=False):
        if kind not in KINDS or sorted(order) != sorted(ORDERS[kind]):
            raise KeyError(order)
        self.kind, self.order, self.broken = kind, order, broken

    def conducts(self, plus, minus):
        """Fließt mit 1 kΩ und offenem drittem Bein Strom von plus nach minus?"""
        way = self.order[plus]+self.order[minus]
        return not self.broken and way in {'npn': ('BC', 'BE'), 'pnp': ('CB', 'EB'), 'nmos': ('SD',), 'pmos': ('DS',), 'jfet': ('GD', 'GS', 'DS', 'SD')}[self.kind]

    def gain(self, control, a, b, polarity):
        """Strom zwischen a und b geteilt durch Steuerstrom. polarity 1: a an Plus, Steuerung nach Plus; -1 umgekehrt"""
        if self.broken or self.order[control] != 'B' or polarity != (1 if self.kind == 'npn' else -1):
            return 0
        return 250 if self.order[a] == 'C' else 4       # vertauscht verstärkt er kaum

    def switches(self, gate, drain, source, polarity):
        """Schaltet das Gate den Weg zwischen drain und source ein? polarity 1: Gate nach Plus, -1: Gate nach Minus"""
        return not self.broken and self.kind == {1: 'nmos', -1: 'pmos'}[polarity] and self.order[gate]+self.order[drain]+self.order[source] == 'GDS'


def find(part, contacts=(1, 2, 3)):
    """contacts: So heißen die drei Kontakte im Text. pins zählt immer 1 bis 3"""
    ways = {(a, b) for a, b in permutations(range(3), 2) if part.conducts(a, b)}
    rows = [('Leitet', 'normal', ', '.join(f'{contacts[a]} → {contacts[b]}' for a, b in sorted(ways)) or 'nirgends')]
    for base in range(3):
        a, b = [p for p in range(3) if p != base]
        for polarity, want in ((1, {(base, a), (base, b)}), (-1, {(a, base), (b, base)})):
            if ways != want:
                continue
            ab, ba = part.gain(base, a, b, polarity), part.gain(base, b, a, polarity)
            high, low = max(ab, ba), min(ab, ba)
            if high < 3:
                return dict(signal='defekt', title='Verstärkt nicht', pins={}, rows=rows+[('hFE', 'defekt', f'{high}'), ('hFE rev.', 'defekt', f'{low}')])
            if high < 1.5*low:                       # in beide Richtungen fast gleich wenig
                return dict(signal='teil', title='Transistor '+('NPN' if polarity == 1 else 'PNP')+', verstärkt kaum', pins={base+1: 'Basis', a+1: 'C oder E', b+1: 'C oder E'},
                            rows=rows+[('hFE', 'teil', f'{high}'), ('Hinweis', 'normal', 'Wahrscheinlich beschädigt. Kollektor und Emitter sind so nicht zu unterscheiden')])
            c, e = (a, b) if ab > ba else (b, a)
            return dict(signal='ok', title='Transistor '+('NPN' if polarity == 1 else 'PNP'), pins={base+1: 'Basis', c+1: 'Kollektor', e+1: 'Emitter'},
                        rows=rows+[('hFE', 'ok', f'{high}'), ('hFE rev.', 'normal', f'{low}')])
    if len(ways) == 1:
        (a, b), = ways                               # die eingebaute Diode: beim N-Kanal von Source nach Drain, beim P-Kanal umgekehrt
        gate = 3-a-b
        for polarity, drain, source in ((1, b, a), (-1, a, b)):
            if part.switches(gate, drain, source, polarity):
                return dict(signal='ok', title='MOSFET '+('N-Kanal' if polarity > 0 else 'P-Kanal'), pins={gate+1: 'Gate', drain+1: 'Drain', source+1: 'Source'},
                            rows=rows+[('Gate', 'ok', 'schaltet ein, wenn es um 5 V '+('über' if polarity > 0 else 'unter')+' der Source liegt')])
    for gate in range(3):
        a, b = [p for p in range(3) if p != gate]
        if ways == {(gate, a), (gate, b), (a, b), (b, a)}:
            return dict(signal='ok', title='JFET N-Kanal', pins={gate+1: 'Gate', a+1: 'D oder S', b+1: 'D oder S'}, rows=rows+[('Hinweis', 'normal', 'Drain und Source sind elektrisch gleich')])
    return dict(signal='teil' if ways else 'defekt', title='Nicht erkannt' if ways else 'Kein Transistor oder defekt', pins={}, rows=rows)


def check(kind, order, state):
    if state not in ('gut', 'defekt'):
        raise KeyError(state)
    return dict(find(Part(kind, order, state == 'defekt')), simulated=True)
