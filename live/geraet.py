"""Simuliertes Gerät: 32 Kontakte mit den Schaltern und Grenzen aus dem Schaltplan. Verbotenes lehnt es ab.

Das echte Gerät bekommt später dieselben Befehle. Was welcher Kontakt kann, prüft probe/messplan.py in der Netzliste.
"""
PLUS = frozenset({3, 4, 5, 7, 9, 10, 17, 18, 19, 21, 22, 24, 25, 26, 28, 30})
MINUS = frozenset({2, 3, 6, 7, 8, 9, 10, 16, 20, 21, 22, 23, 26, 27, 28, 29, 30, 32})
DIGITAL = frozenset({1, 2, 4, 5, 6, 8, 11, 12, 15, 27, 29, 31})
HIGH = frozenset({1, 2, 3, 4})
HIGH_MOST, HIGH_TEST = 36, 35                     # V: Mehr lässt das Gerät nie zu | so weit fährt eine Messung


class Refused(Exception):
    """Das Gerät schaltet nicht. Der Text ist für den Benutzer"""


def routes(contacts):
    """Womit jeder Kontakt auf 0 und 1 gelegt wird: eigener Schalter ('S') oder Messleitung A, B, D. None, wenn es sich nicht ausgeht.
    Leitung C bleibt frei zum Lesen. Leitung B zieht nur nach unten, dort muss der Kontakt selbst Plus haben."""
    free = lambda k: ['S'] if k in DIGITAL or k in PLUS & MINUS else ['A', 'D']+(['B'] if k in PLUS else [])
    order = sorted(contacts, key=lambda k: len(free(k)))

    def next_one(i, used):
        if i == len(order):
            return used
        for way in free(order[i]):
            if way == 'S' or way not in used.values():
                found = next_one(i+1, {**used, order[i]: way})
                if found is not None:
                    return found
    return next_one(0, {})


class Device:
    def __init__(self, part=None):
        self.part = part                             # Prüfling im Sockel, siehe logik.Chip
        self.off()

    def off(self):
        self.volt, self.checked = 0, False
        self.power, self.levels, self.high = {}, {}, None

    def precheck(self, plus, minus):
        """Mit sehr kleinem Strom: Ist zwischen Plus und Minus ein Kurzschluss? Vorher gibt es keine Versorgung"""
        if self.volt:
            raise Refused('Vorprüfung nur ohne Versorgung')
        if self.part and self.part.shorted(plus, minus):
            raise Refused('Kurzschluss zwischen Plus und Minus, Versorgung bleibt aus')
        self.checked = (plus, minus)

    def supply(self, plus, minus, volt):
        if volt not in (3.3, 5):
            raise Refused('Es gibt nur 3,3 V oder 5 V')
        if self.volt and self.volt != volt:
            raise Refused('Zum Umschalten zuerst alles ausschalten')
        if plus not in PLUS:
            raise Refused(f'Kontakt {plus} kann kein Plus')
        if minus not in MINUS:
            raise Refused(f'Kontakt {minus} kann kein Minus')
        if plus == minus:
            raise Refused('Plus und Minus am selben Kontakt')
        if self.checked != (plus, minus):
            raise Refused('Zuerst mit kleinem Strom vorprüfen')
        if self.high:
            raise Refused('Die hohe Spannung ist noch an')
        self.volt, self.power = volt, {plus: 1, minus: 0}

    def drive(self, levels):
        """Eingänge des Prüflings setzen: Kontakt -> 0 oder 1"""
        if set(levels) & set(self.power):
            raise Refused('Dieser Kontakt versorgt gerade den Prüfling')
        if not self.volt:
            raise Refused('Zuerst versorgen, sonst fließt Strom über die Eingänge')
        if routes(levels) is None:
            raise Refused('So viele Kontakte kann das Gerät nicht zugleich steuern')
        self.levels = dict(levels)

    def read(self, contact):
        if contact in self.levels or contact in self.power:
            raise Refused('Dieser Kontakt wird gerade gesteuert')
        return self.part.level(contact, self.power, self.levels, self.volt) if self.part else None

    def high_voltage(self, contact, volt, pressed=False):
        if contact not in HIGH:
            raise Refused('Hohe Spannung gibt es nur an Kontakt 1 bis 4')
        if not 0 < volt <= HIGH_MOST:
            raise Refused(f'Höchstens {HIGH_MOST} V')
        if self.volt:
            raise Refused('Zuerst die normale Versorgung ausschalten')
        if not pressed:
            raise Refused('Dafür muss die blaue Taste gedrückt werden')
        self.high = (contact, volt)
