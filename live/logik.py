"""Logikchips prüfen: jedes Gatter mit allen Eingangskombinationen. Zuerst mit simulierten Chips, gut und defekt.

Pinbelegungen aus der KiCad-Bibliothek (74xx, 4xxx), nur Chips mit 14 Beinen: Minus an 7, Plus an 14.
"""
from itertools import product

import geraet

RULES = {'UND': all, 'ODER': any, 'NAND': lambda x: not all(x), 'NOR': lambda x: not any(x), 'EXOR': lambda x: sum(x) % 2 == 1, 'NICHT': lambda x: not x[0]}
TWO = [((1, 2), 3), ((4, 5), 6), ((9, 10), 8), ((12, 13), 11)]            # 7400 und die meisten mit zwei Eingängen
TWO_NOR = [((2, 3), 1), ((5, 6), 4), ((8, 9), 10), ((11, 12), 13)]        # 7402
TWO_CMOS = [((1, 2), 3), ((5, 6), 4), ((8, 9), 10), ((12, 13), 11)]       # 40xx mit zwei Eingängen
SIX = [((1,), 2), ((3,), 4), ((5,), 6), ((9,), 8), ((11,), 10), ((13,), 12)]
THREE = [((1, 2, 13), 12), ((3, 4, 5), 6), ((9, 10, 11), 8)]
FOUR = [((1, 2, 4, 5), 6), ((9, 10, 12, 13), 8)]
FOUR_CMOS = [((2, 3, 4, 5), 1), ((9, 10, 11, 12), 13)]
TYPES = {   # Typ: (Verknüpfung, Gatter, Volt)
    '74HC00': ('NAND', TWO, 3.3), '74HC02': ('NOR', TWO_NOR, 3.3), '74HC04': ('NICHT', SIX, 3.3), '74HC14': ('NICHT', SIX, 3.3), '74HC86': ('EXOR', TWO, 3.3),
    '74LS08': ('UND', TWO, 5), '74LS10': ('NAND', THREE, 5), '74LS20': ('NAND', FOUR, 5), '74LS27': ('NOR', THREE, 5), '74LS32': ('ODER', TWO, 5),
    '4001': ('NOR', TWO_CMOS, 5), '4002': ('NOR', FOUR_CMOS, 5), '4011': ('NAND', TWO_CMOS, 5), '4012': ('NAND', FOUR_CMOS, 5), '4069': ('NICHT', SIX, 5),
    '4070': ('EXOR', TWO_CMOS, 5), '4071': ('ODER', TWO_CMOS, 5), '4081': ('UND', TWO_CMOS, 5),
}
PLACES = range(10)                                   # freie Kontakte links vom Chip
SAMPLES = {'gut': 'In Ordnung', 'ausgang': 'Ein Ausgang hängt', 'eingang': 'Ein Eingang ist abgerissen', 'kurz': 'Kurzschluss', 'falsch': 'Falsch beschriftet'}


def contact(pin, place):
    """Bein des Chips -> Kontakt im Sockel, richtig herum eingesteckt"""
    return place+pin if pin <= 7 else 18-place+pin


def fits(kind, place):
    gates = TYPES[kind][1]
    return contact(14, place) in geraet.PLUS and contact(7, place) in geraet.MINUS and geraet.routes([contact(p, place) for ins, _ in gates for p in ins]) is not None


class Chip:
    """Simulierter Prüfling. sample: siehe SAMPLES"""

    def __init__(self, kind, place, sample='gut'):
        rule, self.gates, self.least = TYPES[kind]
        if sample == 'falsch':                       # gleiche Beinchen, andere Verknüpfung
            rule = next(r for r, g, _ in TYPES.values() if g is self.gates and r != rule) if len({r for r, g, _ in TYPES.values() if g is self.gates}) > 1 else rule
        self.rule, self.place, self.sample = RULES[rule], place, sample
        self.pins = {contact(p, place): p for p in range(1, 15)}

    def shorted(self, plus, minus):
        return self.sample == 'kurz' and {self.pins.get(plus), self.pins.get(minus)} == {7, 14}

    def level(self, at, power, levels, volt):
        pin = self.pins.get(at)
        if power.get(contact(14, self.place)) != 1 or power.get(contact(7, self.place)) != 0 or volt < self.least:
            return None
        for ins, out in self.gates:
            if out == pin:
                broken = self.gates[-1] == (ins, out)
                if broken and self.sample == 'ausgang':
                    return 0
                seen = [levels.get(contact(p, self.place), 0) for p in ins]
                if broken and self.sample == 'eingang':
                    seen[0] = 1                      # ein offener Eingang wirkt hier wie 1
                return int(self.rule(seen))


def measure(device, kind, place, volt=None):
    """Wahrheitstabelle jedes Gatters: [{Eingänge: Ausgang}]"""
    _, gates, usual = TYPES[kind]
    plus, minus = contact(14, place), contact(7, place)
    device.off()
    try:
        device.precheck(plus, minus)
        device.supply(plus, minus, volt or usual)
        tables, idle = [], {contact(p, place): 0 for ins, _ in gates for p in ins}
        for ins, out in gates:
            table = {}
            for bits in product((0, 1), repeat=len(ins)):
                device.drive({**idle, **{contact(p, place): b for p, b in zip(ins, bits)}})
                table[bits] = device.read(contact(out, place))
            tables.append(table)
        return tables
    finally:
        device.off()                                 # auch bei einem Fehler ist danach alles aus


def judge(kind, tables):
    """Zeilen (Gatter, Urteil, Text) und die auffälligen Beine"""
    rule, gates, _ = TYPES[kind]
    rows, pins = [], []
    for n, ((ins, out), table) in enumerate(zip(gates, tables), 1):
        name, seen = f'Gatter {n}', set(table.values())
        wrong = [bits for bits, got in table.items() if got != int(RULES[rule](bits))]
        if not wrong:
            rows.append((name, 'ok', f'{rule}, Ausgang Pin {out}'))
            continue
        lazy = [p for i, p in enumerate(ins) if all(table[b] == table[b[:i]+(1-b[i],)+b[i+1:]] for b in table)]     # ohne jede Wirkung
        if None in seen:
            text, bad = f'Pin {out} antwortet nicht', [out]
        elif len(seen) == 1:
            text, bad = f'Pin {out} bleibt immer auf {seen.pop()}', [out]
        elif lazy:
            text, bad = f'Eingang Pin {lazy[0]} hat keine Wirkung', lazy
        else:
            text, bad = f'Pin {out} ist bei {len(wrong)} von {len(table)} Kombinationen falsch', [out]
        rows.append((name, 'defekt', text)); pins += bad
    return rows, pins


def alike(kind, tables):
    """Andere Typen mit denselben Beinchen, zu denen die Messung passt"""
    return [k for k, (rule, gates, _) in TYPES.items() if gates is TYPES[kind][1] and rule != TYPES[kind][0] and all(got == int(RULES[rule](b)) for t in tables for b, got in t.items())]


# ---- Typ finden, ohne dass ihn jemand wählt ----
def seat(used, ways):
    """Wo steckt ein Chip mit 14 Beinen? (Platz, verkehrt herum?) aus den Wegen der Suche. An der Masse beginnt zu jedem Bein eine Schutzdiode, an Plus nicht"""
    best = None
    for place in PLACES:
        if set(used) <= {contact(p, place) for p in range(1, 15)}:
            starts = [sum((contact(p, place), k) in ways for k in used) for p in (7, 14)]
            if max(starts) >= .8*(len(used)-1) and (best is None or max(starts) > best[0]):
                best = max(starts), place, starts[1] > starts[0]
    return best and best[1:]


def powered(place):
    return contact(14, place) in geraet.PLUS and contact(7, place) in geraet.MINUS


def layout(outs):
    """Gatter, deren Ausgänge zu den gefundenen passen. Ein toter Ausgang darf fehlen"""
    found = [(len(gates)-len(outs), n, gates) for n, (_, gates, _) in enumerate(TYPES.values()) if set(outs) <= {out for _, out in gates}]
    missing, _, gates = min(found, key=lambda x: x[:2]) if found else (9, 0, None)
    return gates if missing < 2 else None


def closest(gates, tables):
    """(falsche Gatter, Typen), die am besten zur Messung passen"""
    wrong = {rule: sum(any(got != int(RULES[rule](b)) for b, got in t.items()) for t in tables) for rule, g, _ in TYPES.values() if g is gates}
    rule = min(sorted(wrong), key=lambda r: wrong[r])
    return wrong[rule], [k for k, (r, g, _) in TYPES.items() if g is gates and r == rule]


def move(place, good):
    """Titel und Zeile, wenn der Chip an dieser Stelle nicht versorgt werden kann"""
    step = min((p-place for p in good), key=abs)
    return dict(signal='teil', title=f"Bitte {abs(step)} {'Loch' if abs(step) == 1 else 'Löcher'} nach {'rechts' if step > 0 else 'links'} stecken", rows=[('Versorgung', 'teil', 'an dieser Stelle nicht möglich, es wurde nichts eingeschaltet')])


def check(kind, sample, place, device=None):
    """Wirft KeyError bei unbekannten Namen. device: das echte Gerät, sonst ein simuliertes mit diesem Chip"""
    place = int(place)
    if kind not in TYPES or sample not in SAMPLES or place not in PLACES:
        raise KeyError(kind)
    base = blank(kind, place, device is None)
    if not fits(kind, place):
        return dict(base, **move(place, [p for p in PLACES if fits(kind, p)]))
    try:
        tables = measure(device or geraet.Device(Chip(kind, place, sample)), kind, place)
    except geraet.Refused as e:
        return dict(base, signal='defekt', title='Chip defekt', rows=[('Vorprüfung', 'defekt', str(e))], bad=base['power'])
    return verdict(base, kind, place, tables)


def blank(kind, place, simulated):
    return dict(name=kind, simulated=simulated, pins={contact(p, place): p for p in range(1, 15)}, gatter=(TYPES[kind][0], len(TYPES[kind][1][0][0])), power=[contact(14, place), contact(7, place)], bad=[], rows=[])


def verdict(base, kind, place, tables):
    rows, bad = judge(kind, tables)
    if not bad:
        return dict(base, signal='ok', title='Chip in Ordnung', rows=rows, kurz=[('Typ', 'ok', kind), ('Gatter', 'ok', f'{len(rows)} × {TYPES[kind][0]}')])
    other = alike(kind, tables)
    if other:
        return dict(base, signal='defekt', title='Falsch beschriftet', rows=[('Verhält sich wie', 'defekt', ' oder '.join(other))]+rows)
    whole = all(r[1] == 'defekt' for r in rows)
    return dict(base, signal='defekt' if whole else 'teil', title='Chip defekt' if whole else 'Fehler an Pin '+', '.join(map(str, bad)), rows=rows, kurz=[r for r in rows if r[1] != 'ok'], bad=[contact(p, place) for p in bad])
