"""Grobe Kosten- und Platzrechnung für PART_SPY Probe. Keine Schaltung, nur Kandidaten.

python kosten.py [Dollar je Euro]
Preise: JLCPCB-Katalog und Angebotsrechner, abgerufen am 28.12.2026. "Annahme" ist nicht belegt.
"""
import sys

KURS = float(sys.argv[1]) if __name__ == '__main__' and len(sys.argv) > 1 else 1.0677  # EZB, 28.12.2026

# Name, Stück, Dollar je Stück, Fläche mm² (KiCad-Courtyard), Lötstellen, Ladegebühr (1 = ja)
TEILE = [
    ('ESP32-S3-WROOM-1-N16R8 (C2913202)', 1, 5.358, 1978, 41, 1),
    ('Analogschalter 74HC4067PW (C179326)', 8, .482, 63, 24, 1),
    ('Portbaustein MCP23S17 (C128577)', 2, 1.724, 101, 28, 1),
    ('Messwandler ADS131M02 (C2922448)', 1, 3.293, 54, 20, 1),
    ('Spannungsgeber MCP4822 (C16040)', 1, 2.544, 40, 8, 1),
    ('Verstärker TLV9062 (C398355)', 4, .120, 40, 8, 1),
    ('Strommessung INA219 (C138706)', 1, .956, 40, 8, 1),
    ('Strombegrenzer TPS2553 (C55266)', 2, .543, 14, 6, 1),
    ('Referenz REF3025 (C11334)', 1, .529, 13, 3, 1),
    ('Regler AMS1117-3.3 (C6186)', 1, .209, 63, 4, 0),
    ('Schieberegister 74HC595 (C5947)', 6, .114, 80, 16, 0),
    ('Schalter AO3400A (C20917)', 24, .089, 13, 3, 0),
    ('Schalter AO3401A (C15127)', 24, .102, 13, 3, 0),
    ('Schutzdiode BAT54S (C7420333)', 32, .014, 13, 3, 0),
    ('USB-C (C2765186)', 1, .075, 100, 16, 1),
    ('USB-Schutz USBLC6 (C2827654)', 1, .045, 14, 6, 1),
    ('Kamerastecker 24-polig (C262669)', 1, .121, 143, 26, 1),
    ('Qwiic-Stecker (C160404)', 1, .215, 51, 6, 1),
    ('Licht und Signal: LED SK6812 RGBW (C5378724)', 12, .1315, 30, 4, 1),
    ('Taster (C318884)', 2, .021, 40, 4, 0),
    ('Widerstände/Kondensatoren, Annahme', 150, .005, 4.5, 2, 0),
    ('Kleinteile, Annahme', 1, 1.0, 100, 20, 3),
]
FEST = [('Hebelsockel 32-polig (hochgerechnet)', 25.1*68.8),
        ('Buchsen für Prüfspitzen', 400), ('4 Befestigungslöcher', 200)]
# Euro je Gerät ohne Umsatzsteuer, alles Annahme (Display: Angebote von 2,41 bis 17,50 Dollar)
ZUKAUF = [('Hebelsockel ohne Marke', 4), ('Kamera OV2640', 4), ('Display 1,54 Zoll', 4), ('Halter und Kabel für die Lichter', 2),
          ('Buchsenleisten, Buchsen, Licht', 3), ('Gehäusematerial', 3)]
VERSAND, STEUER = 25, 1.20
THT = 70
# Leiterplatte 4 Lagen, 10 Stück: Festbetrag und Betrag je Stück in Euro (5 und 25 daraus hochgerechnet)
PLATINE = {'160x100': (23.33, 1.848, 16000), '100x100': (0, 1.307, 10000)}


def vorgabe():
    """Versorgung: 16 Kontakte schalten Plus, 16 schalten Minus, siehe versorgung.py."""
    # Plus braucht zwei Transistoren je Kontakt, Stückzahlen aus dem Schaltplan (probe/README.md)
    stueck = {'AO3400A': 22, 'AO3401A': 32, '74HC595': 5, '74HC4067PW': 9, 'TLV9062': 3, 'REF3025': 0, 'TPS2553': 3, 'BAT54S': 36}
    neu = [(t[0], next((n for k, n in stueck.items() if k in t[0]), t[1]), *t[2:]) for t in TEILE]
    return [t for t in neu if t[1]]


def geraet(n, form, standard=False, TEILE=TEILE):
    fest, je, _ = PLATINE[form]
    arten = sum(t[5] for t in TEILE)
    loet = sum(t[1]*t[4] for t in TEILE)
    teile = sum(t[1]*t[2] for t in TEILE)/KURS
    einmal = ((25.56+8.21+1.53*len(TEILE)) if standard else (8.18+1.53+3.07*arten)) + 3.58
    summe = fest + max(je*n, 13.07 if not fest else 0) + einmal/KURS + VERSAND
    return (summe/n + teile + (loet*.0017 + THT*.0164)/KURS + sum(z[1] for z in ZUKAUF))*STEUER


if __name__ == '__main__':
    print(f'Bauteile je Platine: {sum(t[1]*t[2] for t in TEILE)/KURS:.2f} €, Zukauf {sum(z[1] for z in ZUKAUF)} €, '
          f'{sum(t[1] for t in TEILE)} Teile, {sum(t[5] for t in TEILE)} Arten mit Ladegebühr')
    for form in PLATINE:
        for std in (False, True):
            print(form, 'Standard ' if std else 'Economic ', ' '.join(f'{n} Stück: {geraet(n, form, std):.0f} €' for n in (5, 10, 25, 50)))
    print('160x100 Vorgabe ', ' '.join(f'{n} Stück: {geraet(n, "160x100", False, vorgabe()):.0f} €' for n in (5, 10, 25, 50)))
    a, b = sum(t[1]*t[3] for t in TEILE), sum(f[1] for f in FEST)
    for form, (_, _, q) in PLATINE.items():
        print(f'{form}: Elektronik {a:.0f} mm² + feste Flächen {b:.0f} mm² = {100*(a+b)/q:.0f} % belegt')
