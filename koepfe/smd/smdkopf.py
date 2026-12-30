"""SMD-Kopf: eine Platine, zwei Deckel. Der Deckel legt das Bauteil an die richtige Stelle und drückt
seine Beinchen direkt auf die Kontaktflächen. Jede Fläche gilt für mehrere Bauformen.

python smdkopf.py            Lagefehler durchrechnen
python smdkopf.py platine    elektronik/smd.kicad_pcb ohne Leiterbahnen, belegung.json, mechanik/masse.scad schreiben
Danach verlegt "python ../../probe/verlegen.py smd" die Leiterbahnen.

Es liegt immer nur ein Bauteil im Kopf. Deshalb dürfen sich Plätze dieselben Sockelpins teilen.
Alle Maße in mm, Ursprung in der Mitte des Kopfs, y nach unten wie in KiCad.
"""
import json
import math
import sys
import uuid
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
B, H = 54, 44
# Hebel des Sockels 3M 232-1285 (Maße: KiCad, DIP_Socket-32 ... 3M_232-1285-00-0602J) bei Pin 1: Drehpunkt x -25,4,
# Breite y 8,0 bis 12,6, flach liegt er nach links hinaus bis x -41,9. Aussparung mit Reserve: x rechts, y oben, y unten
HEBEL = (-21.5, 7.0, 13.6)
LEISTE_LOCH, LEISTE_AUGE = 1.0, 1.7
BAHN = .15
SCHRAUBEN = [(x, y) for x in (-23.5, 23.5) for y in (-18.5, 18.5)]
DREHSCHUTZ = (0, -19)      # fünfte Schraube, nur dort hat der Deckel eine Kerbe
# Kontaktflächen aus der KiCad-Bibliothek: Name, x, y, Breite, Höhe
FLAECHEN = {
    'SOIC': [('1', -2.475, -4.445, 1.95, 0.6), ('2', -2.475, -3.175, 1.95, 0.6), ('3', -2.475, -1.905, 1.95, 0.6), ('4', -2.475, -0.635, 1.95, 0.6), ('5', -2.475, 0.635, 1.95, 0.6), ('6', -2.475, 1.905, 1.95, 0.6), ('7', -2.475, 3.175, 1.95, 0.6), ('8', -2.475, 4.445, 1.95, 0.6), ('9', 2.475, 4.445, 1.95, 0.6), ('10', 2.475, 3.175, 1.95, 0.6), ('11', 2.475, 1.905, 1.95, 0.6), ('12', 2.475, 0.635, 1.95, 0.6), ('13', 2.475, -0.635, 1.95, 0.6), ('14', 2.475, -1.905, 1.95, 0.6), ('15', 2.475, -3.175, 1.95, 0.6), ('16', 2.475, -4.445, 1.95, 0.6)],   # SOIC-16_3.9x9.9mm_P1.27mm
    'SOT-23': [('1', -1.1375, -0.95, 1.325, 0.6), ('2', -1.1375, 0.0, 1.325, 0.6), ('3', -1.1375, 0.95, 1.325, 0.6), ('4', 1.1375, 0.95, 1.325, 0.6), ('5', 1.1375, 0.0, 1.325, 0.6), ('6', 1.1375, -0.95, 1.325, 0.6)],   # SOT-23-6
    '36V': [('1', -1.1375, -0.95, 1.325, 0.6), ('2', -1.1375, 0.95, 1.325, 0.6), ('3', 1.1375, 0.0, 1.325, 0.6)],   # SOT-23 mit drei Beinen
    'SOT-223': [('1', -3.15, -2.3, 2.0, 1.5), ('2', -3.15, 0.0, 2.0, 1.5), ('4', 3.15, 0.0, 2.0, 3.8), ('3', -3.15, 2.3, 2.0, 1.5)],   # SOT-223-3_TabPin2
    'SOD-123': [('1', -1.65, 0.0, 0.9, 1.2), ('2', 1.65, 0.0, 0.9, 1.2)],   # D_SOD-123
    '0603': [('1', -0.825, 0.0, 0.8, 0.95), ('2', 0.825, 0.0, 0.8, 0.95)],   # R_0603_1608Metric
    '0805': [('1', -0.9125, 0.0, 1.025, 1.4), ('2', 0.9125, 0.0, 1.025, 1.4)],   # R_0805_2012Metric
    '1206': [('1', -1.4625, 0.0, 1.125, 1.75), ('2', 1.4625, 0.0, 1.125, 1.75)],   # R_1206_3216Metric
    'MINI': [('1', -1.75, 0.0, 1.3, 1.7), ('2', 1.75, 0.0, 1.3, 1.7)],   # D_MiniMELF
    'MELF': [('1', -2.4, 0.0, 1.5, 2.7), ('2', 2.4, 0.0, 1.5, 2.7)],   # D_MELF
    'SOIC-W': [('1', -4.65, -8.255, 2.05, 0.6), ('2', -4.65, -6.985, 2.05, 0.6), ('3', -4.65, -5.715, 2.05, 0.6), ('4', -4.65, -4.445, 2.05, 0.6), ('5', -4.65, -3.175, 2.05, 0.6), ('6', -4.65, -1.905, 2.05, 0.6), ('7', -4.65, -0.635, 2.05, 0.6), ('8', -4.65, 0.635, 2.05, 0.6), ('9', -4.65, 1.905, 2.05, 0.6), ('10', -4.65, 3.175, 2.05, 0.6), ('11', -4.65, 4.445, 2.05, 0.6), ('12', -4.65, 5.715, 2.05, 0.6), ('13', -4.65, 6.985, 2.05, 0.6), ('14', -4.65, 8.255, 2.05, 0.6), ('15', 4.65, 8.255, 2.05, 0.6), ('16', 4.65, 6.985, 2.05, 0.6), ('17', 4.65, 5.715, 2.05, 0.6), ('18', 4.65, 4.445, 2.05, 0.6), ('19', 4.65, 3.175, 2.05, 0.6), ('20', 4.65, 1.905, 2.05, 0.6), ('21', 4.65, 0.635, 2.05, 0.6), ('22', 4.65, -0.635, 2.05, 0.6), ('23', 4.65, -1.905, 2.05, 0.6), ('24', 4.65, -3.175, 2.05, 0.6), ('25', 4.65, -4.445, 2.05, 0.6), ('26', 4.65, -5.715, 2.05, 0.6), ('27', 4.65, -6.985, 2.05, 0.6), ('28', 4.65, -8.255, 2.05, 0.6)],   # SOIC-28W_7.5x17.9mm_P1.27mm
    'DPAK': [('1', -4.19, -2.28, 2.2, 1.2), ('2', 2.11, 0.0, 6.4, 5.8), ('3', -4.19, 2.28, 2.2, 1.2)],   # TO-252-2, auf die Bauteilmitte verschoben
    'SMA': [('1', -2.0, 0.0, 2.5, 1.8), ('2', 2.0, 0.0, 2.5, 1.8)],   # D_SMA
    'SMB': [('1', -2.15, 0.0, 2.5, 2.3), ('2', 2.15, 0.0, 2.5, 2.3)],   # D_SMB
    '5050': [('1', -2.45, -1.65, 1.5, 0.9), ('2', -2.45, 1.65, 1.5, 0.9), ('3', 2.45, 1.65, 1.5, 0.9), ('4', 2.45, -1.65, 1.5, 0.9)],   # LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm
    'SOT89': [('1', -1.65, -1.5, 1.3, 0.9), ('2', -1.5625, 0.0, 1.475, 0.9), ('3', -1.65, 1.5, 1.3, 0.9)],   # SOT-89-3, auf die Bauteilmitte verschoben
    'SOP4': [('1', -2.75, -1.27, 1.45, 0.55), ('2', -2.75, 1.27, 1.45, 0.55), ('3', 2.75, 1.27, 1.45, 0.55), ('4', 2.75, -1.27, 1.45, 0.55)],   # SOP-4_3.8x4.1mm_P2.54mm
    '1210': [('1', -1.4625, 0.0, 1.125, 2.65), ('2', 1.4625, 0.0, 1.125, 2.65)],   # R_1210_3225Metric
    '3528': [('1', -1.54, 0.0, 1.34, 2.39), ('2', 1.54, 0.0, 1.34, 2.39)],   # CP_EIA-3528-21_Kemet-B
    '2512': [('1', -2.9625, 0.0, 1.225, 3.35), ('2', 2.9625, 0.0, 1.225, 3.35)],   # R_2512_6332Metric
    'SMC': [('1', -3.4, 0.0, 3.3, 2.5), ('2', 3.4, 0.0, 3.3, 2.5)],   # D_SMC
}
# Mitte, Drehung um 90°, Körper (b, h) und Umriss samt Beinchen (b, h) nach der Drehung, Höhe des Bauteils.
# hoch2: Höhe von Kondensatoren gleicher Größe (eigener Deckel). versatz: Gehäusemitte gegen Bauteilmitte
# auf: Deckel drückt oben auf die Enden. Sonst drückt er auf die Füße: fuss = Länge, dick = Dicke
DECKEL = {'klein': {
    'SOIC': dict(mitte=(4.69, 0), dreh=True, koerper=(9.9, 3.9), umriss=(9.9, 6.0), hoch=1.75, bein=.42, teilung=1.27, fuss=.6),
    'SOP4': dict(mitte=(14.215, 0), dreh=True, koerper=(4.1, 3.8), umriss=(4.1, 7), hoch=2.1, bein=.45, teilung=2.54, fuss=.6),
    'SOT-223': dict(mitte=(-12.7, 0), dreh=True, koerper=(6.5, 3.5), umriss=(6.5, 7.0), hoch=1.7, bein=.72, teilung=2.3, fuss=.8, dick=.28),
    'SOT-23': dict(mitte=(12, -13.4), dreh=True, koerper=(2.9, 1.6), umriss=(2.9, 2.8), hoch=1.1, bein=.42, teilung=.95, fuss=.35, dick=.15),
    '36V': dict(mitte=(4.5, -13.4), dreh=True, koerper=(2.9, 1.3), umriss=(2.9, 2.4), hoch=1.1, bein=.42, teilung=1.9, fuss=.35, dick=.15),
    'SOD-123': dict(mitte=(-14.5, -13.4), dreh=False, koerper=(2.7, 1.6), umriss=(3.7, 1.6), hoch=1.1, bein=.55, teilung=9, fuss=.3, dick=.15),
    'MINI': dict(mitte=(-6.3, -13.4), dreh=False, koerper=(2.5, 1.5), umriss=(3.6, 1.5), hoch=1.5, bein=.5, teilung=9, auf=True),
    '0603': dict(mitte=(-13, 12.6), dreh=False, koerper=(1.0, .8), umriss=(1.6, .8), hoch=.45, hoch2=.8, bein=.8, teilung=9, auf=True),
    '0805': dict(mitte=(-5, 12.6), dreh=False, koerper=(1.2, 1.25), umriss=(2.0, 1.25), hoch=.5, hoch2=1.25, bein=1.25, teilung=9, auf=True),
    '1206': dict(mitte=(4, 12.6), dreh=False, koerper=(2.2, 1.6), umriss=(3.2, 1.6), hoch=.6, hoch2=1.6, bein=1.6, teilung=9, auf=True),
    'MELF': dict(mitte=(13.7, 11.8), dreh=False, koerper=(4.0, 2.4), umriss=(5.2, 2.4), hoch=2.4, bein=.6, teilung=9, auf=True),
}, 'gross': {
    'SOIC-W': dict(mitte=(8.5, 0), dreh=True, koerper=(17.9, 7.5), umriss=(17.9, 10.3), hoch=2.65, bein=.42, teilung=1.27, fuss=.6),
    'DPAK': dict(mitte=(-12.7, 0), dreh=True, koerper=(6.5, 6.1), umriss=(6.6, 9.9), versatz=.9, hoch=2.3, bein=.8, teilung=4.56, fuss=.6, dick=.5),
    'SOT89': dict(mitte=(-5.4, 0), dreh=True, koerper=(4.5, 2.5), umriss=(4.5, 4), versatz=.3, hoch=1.5, bein=.5, teilung=1.5, fuss=.4, dick=.4),
    'SMA': dict(mitte=(-14.5, -13.4), dreh=False, koerper=(2.8, 2.6), umriss=(5.2, 2.6), hoch=2.3, bein=1.5, teilung=9, auf=True),
    'SMB': dict(mitte=(-6.3, -13.4), dreh=False, koerper=(2.8, 3.6), umriss=(5.4, 3.6), hoch=2.3, bein=2, teilung=9, auf=True),
    '5050': dict(mitte=(4.5, -13.4), dreh=False, koerper=(3.8, 5), umriss=(5.4, 5), hoch=1.6, bein=.9, teilung=3.3, auf=True),
    '1210': dict(mitte=(-13, 12.6), dreh=False, koerper=(2.2, 2.5), umriss=(3.2, 2.5), hoch=.6, hoch2=2.5, bein=2.5, teilung=9, auf=True),
    '3528': dict(mitte=(-5, 12.6), dreh=False, koerper=(1.9, 2.8), umriss=(3.5, 2.8), hoch=1.9, bein=2.2, teilung=9, auf=True),
    '2512': dict(mitte=(4, 12.6), dreh=False, koerper=(5, 3.2), umriss=(6.35, 3.2), hoch=.6, bein=3.2, teilung=9, auf=True),
    'SMC': dict(mitte=(13.7, 11.8), dreh=False, koerper=(5.2, 5.9), umriss=(7.9, 5.9), hoch=2.3, bein=3, teilung=9, auf=True),
}}
PLAETZE = {n: p for d in DECKEL.values() for n, p in d.items()}
# Bauformen, die sich Flächen teilen
FELDER = {'SO': ('SOIC-W', 'SOIC', 'SOP4'), 'TO': ('DPAK', 'SOT-223'), 'SOT89': ('SOT89',), 'SOT23': ('SOT-23',), 'HV': ('36V',), 'LED': ('5050',),
          'P1': ('1210', '0603'), 'P2': ('3528', '0805'), 'P3': ('2512', '1206'), 'P4': ('SMC', 'MELF'), 'P5': ('SMA', 'SOD-123'), 'P6': ('SMB', 'MINI')}


# Fest zugeordnete Sockelpins: so liegen Plus und Minus der Regler und kleinen ICs auf schaltbaren Kontakten (versorgung.py)
FEST = {'DPAK': {'1': 3, '2': 28, '3': 7}, 'SOT-223': {'2': 6}, 'SOT89': {'1': 7, '2': 9, '3': 10},
        'SOT-23': {'1': 22, '2': 20, '3': 21, '4': 19, '5': 26, '6': 18},
        '36V': {'1': 1, '2': 2, '3': 3}}      # Transistor an den Kontakten für hohe Spannung: Basis oder Gate, Emitter oder Source, Kollektor oder Drain


def leiste():
    """32 Pins wie ein IC im DIP-32-Gehäuse, Reihenabstand 15,24: Nummer -> Ort. Pin 1 links unten."""
    return {**{i+1: (-19.05+2.54*i, 7.62) for i in range(16)}, **{32-i: (-19.05+2.54*i, -7.62) for i in range(16)}}


def anschluesse(n):
    """Einzelflächen einer Bauform auf der Platine: Pin -> (x links, y oben, x rechts, y unten)."""
    p, aus = PLAETZE[n], {}
    for s, x, y, b, h in FLAECHEN[n]:
        if p['dreh']:
            x, y, b, h = y, -x, h, b
        x, y = p['mitte'][0]+x, p['mitte'][1]+y
        aus[s] = (x-b/2, y-h/2, x+b/2, y+h/2)
    return aus


def kontakte():
    """Gemeinsame Flächen: Was von verschiedenen Bauformen näher als 0,5 beieinander liegt, wird eine Fläche.
    Liefert {Name: (x, y, Breite, Höhe)} und {Bauform: {Pin: Name}}."""
    aus, wer = {}, {n: {} for n in PLAETZE}
    for feld, formen in FELDER.items():
        teile = [[set([(n, s)]), list(k)] for n in formen for s, k in anschluesse(n).items()]
        i = 0
        while i < len(teile):
            for j in range(len(teile)-1, i, -1):
                a, b = teile[i][1], teile[j][1]
                fremd = not ({n for n, _ in teile[i][0]} & {n for n, _ in teile[j][0]})
                if fremd and max(a[0]-b[2], b[0]-a[2]) < .5 and max(a[1]-b[3], b[1]-a[3]) < .5:
                    teile[i] = [teile[i][0] | teile[j][0], [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]]
                    del teile[j]
                    i = -1
                    break
            i += 1
        for i, (pins, k) in enumerate(teile):
            name = f'{feld}-{i+1}'
            aus[name] = ((k[0]+k[2])/2, (k[1]+k[3])/2, k[2]-k[0], k[3]-k[1])
            for n, s in pins:
                wer[n][s] = name
    for n in PLAETZE:
        assert len(set(wer[n].values())) == len(FLAECHEN[n]), f'{n}: zwei Pins auf einer Fläche'
    return aus, wer


def treffer(platz, spiel, n=100000):
    """Anteil, bei dem jedes Beinchen mindestens 0,15 breit auf seiner Fläche liegt und keine Nachbarfläche berührt.
    Annahmen: Bauteil im Deckel ±spiel, verdreht soweit das Spiel es zulässt (höchstens 3°),
    Deckel gegen Platine ±0,2, alles gleichverteilt."""
    r = np.random.default_rng(1)
    p = PLAETZE[platz]
    breite = FLAECHEN[platz][0][4]
    winkel = min(math.radians(3), 2*spiel/max(p['umriss']))
    quer = np.abs(r.uniform(-spiel, spiel, n)+r.uniform(-.2, .2, n)+r.uniform(-winkel, winkel, n)*p['umriss'][1 if p['dreh'] else 0]/2)
    return ((quer < (breite+p['bein'])/2-.15) & (quer < p['teilung']-(breite+p['bein'])/2)).mean()


def zuordnung(k, wer):
    """Jede Fläche geht zur nächsten Stiftreihe. IC-Feld, innere und äußere Plätze werden getrennt verteilt."""
    from scipy.optimize import linear_sum_assignment
    l, gruppen = leiste(), {}
    zu = {wer[n][s]: i for n, w in FEST.items() for s, i in w.items()}
    fest = {i for n, i in zu.items() if abs(k[n][1]) > 7.62 and k[n][1]*l[i][1] > 0}
    for n, (x, y, *_) in k.items():
        if n in zu:
            continue
        gruppen.setdefault((7.62 if y > 0 else -7.62, abs(y) > 7.62, n.startswith('SO-')), []).append((n, x))
    for (reihe, aussen, _), g in gruppen.items():
        pins = [i for i in sorted(l) if l[i][1] == reihe and not (aussen and i in fest)]
        assert len(g) <= len(pins)
        kosten = np.array([[abs(x-l[i][0])**1.6 for i in pins] for _, x in g])
        zu.update({g[a][0]: pins[b] for a, b in zip(*linear_sum_assignment(kosten))})
    return zu


# USB-C: zwei Buchsen an der Vorderkante, dazwischen der Baustein für Power Delivery. Rechts Netzteil oder Kabel, links das andere Kabelende.
# Jede Leitung hat einen eigenen Sockelkontakt. Die Netzteil-Spannung liegt an 1 und 2, nur diese (und 3, 4) vertragen bis 36 V.
# Der Baustein hängt an 32 (Masse), 30 (3,3 V), 14 und 16 (I2C): Dort stört er nur breite ICs, weil 32 sonst offen ist.
USB_RECHTS = dict(VBUS=1, GND=32, CC1=12, CC2=8, DP=13, DM=15, SBU1=11, SBU2=10)
USB_LINKS = dict(VBUS=2, GND=31, CC1=3, CC2=4, DP=5, DM=6, SBU1=7, SBU2=9)
PD_VDD, PD_SDA, PD_SCL = 30, 14, 16
UEBERSTAND = .7            # so weit schaut die Buchse über die Vorderkante
KANTE_Y = H/2+UEBERSTAND-3.65


def buchse(k):
    return {**dict.fromkeys(('A1', 'A12', 'B1', 'B12', 'SH'), k['GND']), **dict.fromkeys(('A4', 'A9', 'B4', 'B9'), k['VBUS']), 'A5': k['CC1'], 'B5': k['CC2'],
            'A6': k['DP'], 'B6': k['DP'], 'A7': k['DM'], 'B7': k['DM'], 'A8': k['SBU1'], 'B8': k['SBU2']}


_R, _C, _M = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0402_1005Metric', USB_RECHTS['GND']
# Name: Bauform, Wert, x, y, Drehung, {Pin: Sockelkontakt}
USB_TEILE = {
    'J2': ('Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'USB-C rechts', 13.7, KANTE_Y, 0, buchse(USB_RECHTS)),
    'J3': ('Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'USB-C links', -11, KANTE_Y, 0, buchse(USB_LINKS)),
    # Pin 2 (VBUS) hängt an 3,3 V statt an der Buchse: Kontakt 1 kann 36 V führen, der Baustein verträgt 28 V. Die Spannung misst das Gerät selbst
    'U1': ('Package_DFN_QFN:WQFN-14-1EP_2.5x2.5mm_P0.5mm_EP1.45x1.45mm', 'FUSB302BMPX', 1.2, 18, 0,
           {'1': USB_RECHTS['CC2'], '14': USB_RECHTS['CC2'], '10': USB_RECHTS['CC1'], '11': USB_RECHTS['CC1'], '2': PD_VDD, '3': PD_VDD, '4': PD_VDD, '12': PD_VDD, '13': PD_VDD,
            '6': PD_SCL, '7': PD_SDA, '8': _M, '9': _M, '15': _M}),
    'R1': (_R, '5.1k', -3.6, 15.9, 0, {'1': PD_VDD, '2': PD_SDA}), 'R2': (_R, '5.1k', -3.6, 17.1, 0, {'1': PD_VDD, '2': PD_SCL}),
    'C1': (_C, '0.1u', -3.6, 18.3, 0, {'1': PD_VDD, '2': _M}), 'C2': (_C, '0.1u', -3.6, 19.5, 0, {'1': PD_VDD, '2': _M}),
    'C3': (_C, '220p', 5.6, 15.9, 0, {'1': USB_RECHTS['CC1'], '2': _M}), 'C4': (_C, '220p', 5.6, 17.1, 0, {'1': USB_RECHTS['CC2'], '2': _M}),
    'C5': ('Capacitor_SMD:C_0805_2012Metric', '10u', 5.2, 19.2, 0, {'1': PD_VDD, '2': _M}),
}


def platine():
    k, wer = kontakte()
    zu = zuordnung(k, wer)
    ox, oy = 60+B/2, 60+H/2
    u = lambda: f'(uuid "{uuid.uuid4()}")'
    netz = lambda i: f'(net {i} "K{i}")'
    o = ['(kicad_pcb (version 20241229) (generator "part_spy") (generator_version "9.0") (general (thickness 1.6)) (paper "A4")',
         '(title_block (title "PART_SPY SMD-Kopf") (date "2026-12-29") (rev "4") (comment 1 "Bauteilplätze 1:1 zum Sockel, vergoldet (ENIG), ohne Lotpaste. Dazu USB-C mit FUSB302B."))',
         '(layers (0 "F.Cu" signal) (4 "In1.Cu" signal) (6 "In2.Cu" signal) (2 "B.Cu" signal) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user))',
         '(setup (pad_to_mask_clearance 0.03))', '(net 0 "")', *[netz(i) for i in range(1, 33)]]

    def teil(ref, wert, x, y, augen, art, extra=''):
        o.append(f'(footprint "part_spy:{wert}" (layer "F.Cu") {u()} (at {ox+x:.3f} {oy+y:.3f}) (property "Reference" "{ref}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15))))'
                 f'(property "Value" "{wert}" (at 0 0) (layer "F.Fab") (hide yes) {u()} (effects (font (size 1 1) (thickness .15)))) (attr {art} exclude_from_bom)')
        o.extend(augen)
        o.append(extra+')')

    def text(t, x, y, g=1.2):
        o.append(f'(gr_text "{t}" (at {ox+x:.3f} {oy+y:.3f}) (layer "F.SilkS") {u()} (effects (font (size {g} {g}) (thickness {g*.15:.2f}))))')

    for feld, formen in FELDER.items():
        eigen = {n: v for n, v in k.items() if n.rsplit('-', 1)[0] == feld}
        mx, my = PLAETZE[formen[0]]['mitte']
        teil(feld, feld, mx, my, [f'(pad "{n.rsplit("-", 1)[1]}" smd rect (at {x-mx:.4f} {y-my:.4f}) (size {b:.4f} {h:.4f}) (layers "F.Cu" "F.Mask") {netz(zu[n])} {u()})' for n, (x, y, b, h) in eigen.items()], 'smd')
    teil('J1', 'DIP-32-Stiftleiste', 0, 0, [f'(pad "{i}" thru_hole {"rect" if i == 1 else "circle"} (at {x:.3f} {y:.3f}) (size {LEISTE_AUGE} {LEISTE_AUGE}) (drill {LEISTE_LOCH}) (layers "*.Cu" "*.Mask") {netz(i)} {u()})' for i, (x, y) in leiste().items()], 'through_hole')
    for i, (x, y) in enumerate(SCHRAUBEN+[DREHSCHUTZ]):
        teil(f'H{i+1}', 'M3', x, y, [f'(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") {u()})'], 'through_hole')
    text('USB 1', 21.2, 13.6, .8)
    text('USB 2', -18.6, 14.9, .8)
    sys.path.insert(0, str(HIER.parents[1]/'probe'))
    import platzieren as pl
    for ref, (fp, wert, x, y, w, pins) in USB_TEILE.items():
        f = [g for g in pl.lies(pl.schreib(pl.grund(fp)[0])) if not (isinstance(g, list) and g[0] in ('version', 'generator', 'generator_version', 'uuid'))]
        f[1] = f'"{fp}"'
        for g in f:
            if isinstance(g, list) and g[0] == 'property' and g[1] in ('"Reference"', '"Value"'):
                g[2] = f'"{ref}"' if g[1] == '"Reference"' else f'"{wert}"'
                pl.kinder(g, 'layer')[0][1] = '"F.Fab"'
            if isinstance(g, list) and g[0] == 'pad' and g[1].strip('"') in pins:
                i = pins[g[1].strip('"')]
                g.append(['net', str(i), f'"K{i}"'])
        f[3:3] = [['at', f'{ox+x:.3f}', f'{oy+y:.3f}', str(w)]]
        o.append(pl.schreib(f))
    text('1', -21, 5.2)
    hx, h0, h1 = HEBEL
    rahmen = [(-B/2, -H/2), (B/2, -H/2), (B/2, H/2), (-B/2, H/2), (-B/2, h1), (hx, h1), (hx, h0), (-B/2, h0)]
    for a, b in zip(rahmen, rahmen[1:]+rahmen[:1]):
        o.append(f'(gr_line (start {ox+a[0]} {oy+a[1]}) (end {ox+b[0]} {oy+b[1]}) (stroke (width .1) (type solid)) (layer "Edge.Cuts") {u()})')
    o.append(')')
    ziel = HIER/'elektronik'
    ziel.mkdir(exist_ok=True)
    (ziel/'smd.kicad_pcb').write_text('\n'.join(o), encoding='utf-8')
    print(len(k), 'Flächen für', len(PLAETZE), 'Plätze,', len(USB_TEILE), 'Teile für USB-C')
    (HIER/'belegung.json').write_text(json.dumps(dict(sockelpin={n: {s: zu[f] for s, f in w.items()} for n, w in wer.items()}, usb=dict(rechts=USB_RECHTS, links=USB_LINKS, baustein=dict(VDD=PD_VDD, SDA=PD_SDA, SCL=PD_SCL, GND=_M))), indent=1, ensure_ascii=False), encoding='utf-8')
    mech = HIER/'mechanik'
    mech.mkdir(exist_ok=True)
    platz = lambda n, p: [n, [p['mitte'][0], -p['mitte'][1]], p['koerper'], p['umriss'], p['hoch'], p.get('hoch2', p['hoch']), p.get('auf', False), p.get('versatz', 0), p['dreh'], p.get('fuss', 0), p.get('dick', .2)]
    wahl = ' : '.join(f'kopf=="{d}" ? {json.dumps([platz(n, p) for n, p in v.items()])}' for d, v in DECKEL.items())+' : []'
    (mech/'masse.scad').write_text('// von smdkopf.py geschrieben, nicht von Hand ändern\n'
        f'platte = [{B}, {H}]; hebel = [{HEBEL[0]}, {-HEBEL[2]}, {-HEBEL[1]}]; schrauben = {json.dumps([[x, -y] for x, y in SCHRAUBEN])}; drehschutz = [{DREHSCHUTZ[0]}, {-DREHSCHUTZ[1]}];\n'
        '// Name, Mitte, Körper, Umriss, Höhe, Höhe von Kondensatoren, drückt auf die Enden, Versatz des Gehäuses, Beinchen oben und unten, Fußlänge, Fußdicke\n'
        f'plaetze = {wahl};\n'
        f'flaechen = {json.dumps([[round(x, 3), round(-y, 3), round(b, 3), round(h, 3)] for x, y, b, h in k.values()])};\n'
        f'buchsen = {json.dumps([v[2] for v in USB_TEILE.values() if "USB_C" in v[0]])}; buchsenkante = {-round(KANTE_Y-3.65, 3)}; usbteile = [{min(v[2] for v in USB_TEILE.values() if "USB_C" not in v[0])-1.6}, {max(v[2] for v in USB_TEILE.values() if "USB_C" not in v[0])+2.2}];     // Mitten der USB-C-Buchsen, ihre Hinterkante, Bereich der kleinen Teile dazwischen\n'
        f'leiste = {json.dumps([[round(x, 3), round(-y, 3)] for x, y in leiste().values()])};\n', encoding='utf-8')


if __name__ == '__main__':
    if 'platine' in sys.argv:
        platine()
    else:
        for n in PLAETZE:
            print(f'{n:8}', '   '.join(f'Spiel ±{s:.2f}: {100*treffer(n, s):5.1f} %' for s in (.1, .2, .3)))
