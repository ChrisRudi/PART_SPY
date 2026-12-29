"""Grobe Kosten- und Platzrechnung für PART_SPY Probe. Keine Schaltung, nur Kandidaten.

python kosten.py [Dollar je Euro]
Preise: JLCPCB-Katalog und Angebotsrechner, abgerufen am 28. und 29.12.2026. "Annahme" ist nicht belegt.
TEILE ist die erste Schätzung, STUECKLISTE zählt die drei gezeichneten Schaltpläne.
"""
import csv
import sys
from pathlib import Path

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
# Euro je Gerät ohne Umsatzsteuer, alles Annahme (Display: Waveshare 2,8 Zoll 16,99 Dollar)
ZUKAUF = [('Hebelsockel ohne Marke', 4), ('Kamera OV2640', 4), ('Display 2,8 Zoll', 15), ('Flachkabel Kamera und zwei Lichter, LCSC', 2),
          ('Buchsenleisten', 1), ('zwei Buchsen Electro-PJP 3265, Reichelt 1,99 € mit Steuer', 3.35), ('Summer 5 V, Annahme', 1), ('Gehäusematerial', 3)]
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


# Aus den Schaltplänen: Hauptplatine 356 Teile, Kopfplatine 55, SMD-Platte 10, zwei Seitenlichter zu je 6 (Fläche hier nicht gerechnet). Letzte Zahl: Sorten mit Ladegebühr
STUECKLISTE = [(n, s, d, 0, l, g) for n, s, d, l, g in [
    ('ESP32-S3-WROOM-1-N16R8 (C2913202)', 1, 5.358, 41, 1), ('74HC4067PW (C179326)', 9, .482, 24, 1), ('MCP23S17 (C128577)', 4, 1.724, 28, 1),
    ('ADS131M02 (C2922448)', 1, 3.293, 20, 1), ('MCP4822 (C16040)', 1, 2.544, 8, 1), ('TLV9062 (C398355)', 3, .120, 8, 1), ('INA219 (C138706)', 1, .956, 8, 1),
    ('TPS2553 (C55266)', 3, .543, 6, 1), ('74HC595PW (C5948)', 8, .1113, 16, 1), ('74HCT245PW (C5980)', 1, .4869, 20, 1), ('TPS61170 (C15163)', 1, .9376, 7, 1),
    ('INA168 (C134294)', 1, .9526, 5, 1), ('TPS3823-33 (C7719)', 1, .3672, 5, 1), ('SN74LV4T125 (C90755)', 1, .6634, 14, 1), ('CD74HC4066 (C111285)', 1, .5425, 14, 1), ('MCP9700A (C127949)', 1, .3873, 3, 1),
    ('AMS1117-3.3 (C6186)', 2, .209, 4, 0), ('ME6211C28 (C53099)', 1, .0663, 5, 1), ('ME6211C15 (C53100)', 1, .0663, 5, 1),
    ('AO3400A (C20917)', 31, .0895, 3, 0), ('AO3401A (C15127)', 32, .1025, 3, 0), ('AO3422, Annahme', 5, .10, 3, 1), ('BAT54S (C7420333)', 2, .014, 3, 0), ('BAT54SDW (C77323)', 18, .0589, 6, 1),
    ('2N7002DW (C83571)', 7, .0902, 6, 1), ('BCP53-16 (C148109)', 1, .068, 4, 1), ('MMBT5401 (C8326)', 5, .0146, 3, 0), ('MMBT5551 (C2145)', 8, .0148, 3, 0), ('1N4148W (C81598)', 13, .0123, 2, 0),
    ('SMAJ5.0A (C2925443)', 1, .0389, 2, 0), ('SMAJ40A (C22378367)', 1, .0216, 2, 1),
    ('USB-C (C2765186)', 3, .075, 16, 1), ('FUSB302B (C132291)', 1, .9016, 15, 1), ('USBLC6 (C2827654)', 1, .045, 6, 1), ('Kamerastecker 24-polig (C262669)', 1, .121, 26, 1),
    ('Kabelstecker 30-polig (C262671)', 2, .117, 32, 1), ('Stecker Seitenlicht (C563728)', 4, .152, 6, 1), ('LED SKC6812RGBW-WS (C5378724)', 12, .1315, 4, 1),
    ('Taster (C318884)', 2, .021, 4, 0), ('Widerstände, Kondensatoren, Annahme', 200, .005, 2, 0), ('Widerstandsnetze (C25725, C25510)', 23, .0061, 8, 0),
    ('Spule, Tantal, 1210 (C167937, C7198, C778722), Annahme', 4, .10, 2, 3), ('Diode B5819W, Messwiderstand, 1 kΩ 1206', 3, .02, 2, 0)]]
SORTEN_JLC = sum(t[5] for t in STUECKLISTE)      # Sorten mit Ladegebühr
ENTWUERFE = 5                                   # Hauptplatine, Kopfplatine, zwei Seitenlichter, SMD-Adapter


def geraet(n, form, standard=False, TEILE=TEILE, entwuerfe=1, beidseitig=False):
    """entwuerfe: Zahl verschiedener Platinen in der Tafel, jede weitere kostet bei der Bestückung einen Aufschlag.
    beidseitig: gibt es nur bei "Standard", mit doppelter Grundgebühr, zwei Schablonen, Handhabung (14,93) und zwei Aufnahmen (je 8,21)."""
    fest, je, _ = PLATINE[form]
    arten = sum(t[5] for t in TEILE)
    loet = sum(t[1]*t[4] for t in TEILE)
    teile = sum(t[1]*t[2] for t in TEILE)/KURS
    einmal = ((25.56+8.21+1.53*len(TEILE)) if standard else (8.18+1.53+3.07*arten)) + 3.58 + 8.18*(entwuerfe-1)
    if standard:
        einmal += 25.56*(entwuerfe-1)-8.18*(entwuerfe-1)
    if beidseitig:
        einmal += 25.56*entwuerfe + 8.21 + 14.93 + 2*8.21
    summe = fest + max(je*n, 13.07 if not fest else 0) + einmal/KURS + VERSAND
    return (summe/n + teile + (loet*.0017 + THT*.0164)/KURS + sum(z[1] for z in ZUKAUF))*STEUER


def anbieter(n):
    """Ganze Bestellung für n Geräte (1 bis 5) in Euro mit Steuer, je Anbieter (von, bis). Quellen und Annahmen stehen in KOSTEN.md."""
    with open(Path(__file__).resolve().parent/'fertigung/bestellung/part_spy-stueckliste.csv', encoding='utf-8') as f:
        zeilen = list(csv.DictReader(f))
    flaeche, sorten, stueck = 160, len(zeilen), sum(len(z['Designator'].split(',')) for z in zeilen)      # cm², Zahlen aus der Stückliste
    teile = sum(t[1]*t[2] for t in STUECKLISTE)/KURS
    loet = sum(t[1]*t[4] for t in STUECKLISTE)

    def platte(m1, p1, m2, p2, m):                   # aus zwei Mengen einer Vergleichsplatine mit 80 cm²
        je = (p2-p1)/((m2-m1)*80)
        return p1-je*m1*80+je*m*flaeche
    jlc = max(n, 2)                                  # mindestens 2 bestückt, 5 Leiterplatten
    a = platte(5, 25.5, 10, 32.4, 5)/KURS + (8.18+1.53+.45+(ENTWUERFE-1)*8.18+SORTEN_JLC*3.07)/KURS + jlc*(teile+(loet*.0016+1.64)/KURS) + VERSAND
    p = platte(5, 55.93, 10, 81.36, 5)/KURS + 28     # mindestens 5 Stück
    ais = 14+flaeche*.13*3*-(-n//3)                  # Leiterplatten nur in Dreiersätzen
    je_stueck = n*(flaeche*.01+stueck*.04)
    e = platte(2, 168.08, 10, 327, n)
    return {k: tuple(x*STEUER for x in v) for k, v in {
        'JLCPCB': (a, a),
        'PCBWay': (p+142/KURS+5*teile, p+142*5*stueck/810/KURS+10*teile),
        'AISLER': (ais+sorten*7.5+je_stueck+2*n*teile+10, ais+(sorten-10)*7.5+150+je_stueck+3*n*teile+15),
        'Eurocircuits': (e+sorten*7.5+je_stueck+2*n*teile+10, e+2*(sorten*7.5+je_stueck)+3*n*teile+15)}.items()}


if __name__ == '__main__':
    print(f'Bauteile je Platine: {sum(t[1]*t[2] for t in TEILE)/KURS:.2f} €, Zukauf {sum(z[1] for z in ZUKAUF)} €, '
          f'{sum(t[1] for t in TEILE)} Teile, {sum(t[5] for t in TEILE)} Arten mit Ladegebühr')
    print('Sorten mit Ladegebühr', SORTEN_JLC, 'Bauteile je Tafel in $', round(sum(t[1]*t[2] for t in STUECKLISTE), 2))
    for form in PLATINE:
        for std in (False, True):
            print(form, 'Standard ' if std else 'Economic ', ' '.join(f'{n} Stück: {geraet(n, form, std):.0f} €' for n in (5, 10, 25, 50)))
    print('160x100 Schaltpläne, einseitig  ', ' '.join(f'{n} Stück: {geraet(n, "160x100", False, STUECKLISTE, ENTWUERFE):.1f} €' for n in (5, 10, 25, 50)))
    print('160x100 Schaltpläne, beidseitig ', ' '.join(f'{n} Stück: {geraet(n, "160x100", True, STUECKLISTE, ENTWUERFE, True):.1f} €' for n in (5, 10, 25, 50)))
    print('160x100 Vorgabe ', ' '.join(f'{n} Stück: {geraet(n, "160x100", False, vorgabe()):.0f} €' for n in (5, 10, 25, 50)))
    a, b = sum(t[1]*t[3] for t in TEILE), sum(f[1] for f in FEST)
    for form, (_, _, q) in PLATINE.items():
        print(f'{form}: Elektronik {a:.0f} mm² + feste Flächen {b:.0f} mm² = {100*(a+b)/q:.0f} % belegt')
    for n in (1, 2, 3, 5):
        print(f'Bestellung für {n}:', ', '.join(f'{k} {v:.0f} bis {b:.0f} €' for k, (v, b) in anbieter(n).items()))
