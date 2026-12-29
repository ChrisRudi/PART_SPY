"""USB-Tester, zuerst mit simulierten Kabeln und Netzteilen. Die Urteile gelten später genauso für echte Messwerte.

Die SMD-Platte hat zwei USB-C-Buchsen mit je 16 Kontakten: VBUS, GND, CC1, CC2, DP, DM, SBU1, SBU2.
"""
LINES = ['VBUS', 'GND', 'CC1', 'CC2', 'DP', 'DM', 'SBU1', 'SBU2']
LIMIT = 20                                         # Volt; mehr fordert das Gerät nie an
DROP = dict(VBUS=.5, GND=.25)                      # Volt, die am Kabel beim Nennstrom höchstens verloren gehen dürfen: USB-C-Norm 1.3, Abschnitt 4.4.1
TOLERANCE = .05                                    # Annahme: ±5 % je Stufe, in der USB-PD-Norm noch nachzuschlagen

POWER2 = {('VBUS', 'VBUS'), ('GND', 'GND'), ('CC1', 'CC1')}
DATA = {('DP', 'DP'), ('DM', 'DM')}
CABLES = {   # Name: (Anzeige, Verbindungen rechts-links, Milliohm Plus und Masse, Chip im Stecker: Ampere oder None)
    'daten': ('Ladekabel mit Daten', POWER2 | DATA, (95, 45), None),
    'fuenf': ('Kabel für 5 A', POWER2 | DATA, (60, 30), 5),
    'voll': ('Kabel mit allen Adern', POWER2 | DATA | {('SBU1', 'SBU2'), ('SBU2', 'SBU1')}, (70, 35), 5),
    'laden': ('Kabel ohne Datenadern', POWER2, (95, 45), None),
    'duenn': ('Dünnes, langes Kabel', POWER2 | DATA, (260, 140), None),
    'bruch': ('CC-Ader gebrochen', (POWER2 | DATA) - {('CC1', 'CC1')}, (95, 45), None),
    'tausch': ('Datenadern vertauscht', POWER2 | {('DP', 'DM'), ('DM', 'DP')}, (95, 45), None),
}
SUPPLIES = {   # Name: (Anzeige, [(Volt, Ampere, gemessene Volt oder None)])
    'handy': ('Handy-Netzteil, 20 W', [(5, 3, 5.08), (9, 2.22, 9.05)]),
    'laptop': ('Laptop-Netzteil, 65 W', [(5, 3, 5.1), (9, 3, 9.04), (15, 3, 15.06), (20, 3.25, 20.1)]),
    'gross': ('Laptop-Netzteil, 140 W', [(5, 3, 5.09), (9, 3, 9.06), (15, 3, 15.1), (20, 5, 20.08), (28, 5, None)]),
    'defekt': ('Netzteil mit Fehler', [(5, 3, 5.02), (9, 3, 7.9)]),
}


def check_cable(wires, milliohm, chip):
    """Zeilen (Ader, Urteil, Text). Urteil: ok, normal (fehlt zu Recht), teil, defekt"""
    rows, amps = [], chip or 3
    partner = {a: sorted(y for x, y in wires if x == a) for a in LINES}
    for line, ohm in zip(('VBUS', 'GND'), milliohm):
        name, most = 'Plus (VBUS)' if line == 'VBUS' else 'Masse (GND)', DROP[line]/amps*1e3
        if partner[line] != [line]:
            rows.append((name, 'defekt', 'unterbrochen' if not partner[line] else 'verbunden mit '+', '.join(partner[line])))
        elif ohm > most:
            rows.append((name, 'teil', f'{ohm} mΩ, für {amps} A höchstens {most:.0f} mΩ'))
        else:
            rows.append((name, 'ok', f'{ohm} mΩ'))
    cc = [y for x in ('CC1', 'CC2') for y in partner[x]]     # nur eine CC-Ader läuft durch, je nach Lage des Steckers
    good = len(cc) == 1 and cc[0].startswith('CC')
    rows.append(('Steuerader (CC)', 'ok' if good else 'defekt', 'verbunden' if good else 'unterbrochen, das Netzteil schaltet dann nicht ein' if not cc else 'falsch verbunden'))
    if not partner['DP'] and not partner['DM']:
        rows.append(('Daten (D+, D−)', 'teil', 'nicht vorhanden, das Kabel kann nur laden'))
    else:
        for line, name in (('DP', 'Daten D+'), ('DM', 'Daten D−')):
            other = 'D−' if line == 'DP' else 'D+'
            rows.append((name, *(('ok', 'verbunden') if partner[line] == [line] else ('defekt', 'unterbrochen' if not partner[line] else 'vertauscht mit '+other if len(partner[line]) == 1 and partner[line][0] in ('DP', 'DM') else 'falsch verbunden'))))
    sbu = [partner['SBU1'], partner['SBU2']]
    if sbu == [[], []]:
        rows.append(('Zusatzadern (SBU)', 'normal', 'nicht vorhanden, das ist bei vielen Kabeln so'))
    else:
        good = sorted(sbu) == [['SBU1'], ['SBU2']]
        rows.append(('Zusatzadern (SBU)', 'ok' if good else 'defekt', 'verbunden' if good else 'falsch verbunden'))
    rows.append(('Chip im Stecker', 'ok' if chip else 'normal', f'meldet {chip} A' if chip else 'keiner, also höchstens 3 A'))
    return dict(rows=rows, **verdict(rows, 'Kabel in Ordnung', 'Kabel mit Einschränkung', 'Kabel defekt'))


def check_supply(steps):
    rows = []
    for volt, amp, seen in steps:
        name, offer = f'{volt} V', f'{amp:g}'.replace('.', ',')+f' A, {volt*amp:.0f} W'
        if volt > LIMIT:
            rows.append((name, 'normal', offer+'. Nur gelesen, über 20 V schaltet das Gerät nie'))
        elif seen is None:
            rows.append((name, 'teil', offer+'. Nicht gemessen'))
        else:
            good = abs(seen-volt) <= TOLERANCE*volt
            rows.append((name, 'ok' if good else 'defekt', offer+'. Gemessen: '+f'{seen:.2f} V'.replace('.', ',')))
    return dict(rows=rows, **verdict(rows, 'Netzteil in Ordnung', 'Nicht vollständig geprüft', 'Netzteil defekt'))


def verdict(rows, good, partly, bad):
    marks = {r[1] for r in rows}
    return dict(signal='defekt', title=bad) if 'defekt' in marks else dict(signal='teil', title=partly) if 'teil' in marks else dict(signal='ok', title=good)


def check(kind, name):
    """Wirft KeyError bei unbekannten Namen"""
    if kind == 'kabel':
        shown, wires, ohm, chip = CABLES[name]
        return dict(name=shown, simulated=True, **check_cable(wires, ohm, chip))
    shown, steps = {'netzteil': SUPPLIES}[kind][name]
    return dict(name=shown, simulated=True, **check_supply(steps))
