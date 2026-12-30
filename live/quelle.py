"""Messquelle „Simulation“: Sinus über einen Vorwiderstand an ein Bauteil, wie bei einem echten Kennlinientester.

Eine Messquelle ist ein Modul mit PARTS, RANGES und measure(part, range). Der echte Tester bekommt später dieselbe Form.
"""
import math

RANGES = {'1k': 1e3, '10k': 1e4, '100k': 1e5}      # Vorwiderstand in Ohm, begrenzt den Strom
PEAK, FREQ, POINTS = 3.7, 100, 128                 # Volt, Hertz, Punkte je Periode


def junction(sat, factor):
    """Diodenstrom nach Shockley, bei Zimmertemperatur"""
    return lambda v: sat*(math.exp(min(v/(factor*.02585), 200))-1)


red, blue, silicon = junction(1e-18, 1.9), junction(1e-20, 2.7), junction(2.5e-9, 1.75)
PARTS = {   # Name: (Anzeige, Strom bei Spannung v); typische Werte zum Zeigen, keine Datenblattwerte
    'offen': ('Nichts angeschlossen', lambda v: 0.),
    'kurz': ('Kurzschluss', None),
    'widerstand': ('Widerstand 1 kΩ', lambda v: v/1e3),
    'diode': ('Siliziumdiode', silicon),
    'schottky': ('Schottky-Diode', junction(2e-7, 1.05)),
    'led_rot': ('LED rot', red),
    'led_blau': ('LED blau', blue),
    'zener': ('Z-Diode 2,7 V', lambda v: silicon(v)-1e-6*(math.exp(min((-v-2.3)/.09, 200))-math.exp(-2.3/.09))),
    'kondensator': ('Kondensator 1 µF', 1e-6),
    'spule': ('Spule 10 mH', (12., 10e-3)),            # Ohm des Drahts, Henry
}

KIND = {'offen': 'durchgang', 'kurz': 'durchgang', 'widerstand': 'widerstand', 'diode': 'diode', 'schottky': 'diode', 'led_rot': 'diode', 'led_blau': 'diode',
        'zener': 'diode', 'kondensator': 'kondensator', 'spule': 'spule', 'npn_300': 'transistor', 'npn_120': 'transistor', 'pnp_200': 'transistor'}     # Reiter in der Oberfläche

# Transistoren für das Kennlinienfeld mit vier Quadranten: Anzeige, Stromverstärkung, Early-Spannung
TRANSISTORS = {
    'npn_300': ('Transistor NPN, Verstärkung um 300', 300, 70),
    'npn_120': ('Transistor NPN, Verstärkung um 120', 120, 90),
    'pnp_200': ('Transistor PNP, Verstärkung um 200', 200, 90),
}
PNP = {'pnp_200'}                                    # gemessen wird mit umgekehrten Vorzeichen, gezeigt werden Beträge
BASE = [.1, .5, 1, 2.5, 5, 7.5, 10, 12.5, 15, 17.5, 20, 22.5, 25]     # Basisströme in µA
SHOWN = [5, 10, 15, 20, 25]                                           # diese werden als Kurven gezeichnet
DRIVE, PATH = 4.1, 280                             # Volt und Ohm: 200 Ω im Gerät, dazu geschätzt 80 Ω für die Analogschalter


def transistor(part):
    """Je Basisstrom eine Kurve: Liste aus (UCE in V, IC in mA, UBE in V), nach Ebers und Moll"""
    _, gain, early = TRANSISTORS[part]
    sat, back, heat, feedback = 2e-14, 5, .02585, 2e-4     # typische Werte zum Zeigen, keine Datenblattwerte

    def at(base, uce):
        k = math.exp(-uce/heat)
        e = (base*1e-6/sat+1/gain+1/back)/(1/gain+k/back)
        return sat*(e*(1-k)*(1+uce/early)-(e*k-1)/back)*1e3, heat*math.log(e)+feedback*uce

    out = []
    for base in BASE:
        low, high = 0., DRIVE                      # so weit reicht die Spannung des Geräts bei diesem Strom
        for _ in range(40):
            mid = (low+high)/2
            low, high = (mid, high) if mid+at(base, mid)[0]/1e3*PATH < DRIVE else (low, mid)
        steps = [i*.02 for i in range(20)]+[.4+i*.2 for i in range(19)]
        out.append(dict(ib=base, sign=-1 if part in PNP else 1, points=[(round(u, 4), round(max(0, i), 5), round(b, 5)) for u in [s for s in steps if s < low]+[low] for i, b in [at(base, u)]]))
    return out


def measure(part, area, spread=1.):
    """Eine Periode: Liste aus (Spannung am Bauteil in V, Strom in mA). spread: So viel weicht dieses Teil vom üblichen ab"""
    law, series = PARTS[part][1], RANGES[area]
    if spread != 1:
        law = law*spread if isinstance(law, float) else tuple(x*spread for x in law) if isinstance(law, tuple) else law and (lambda v, usual=law: usual(v/spread))
    out = []
    for i in range(POINTS+1):
        turn = 2*math.pi*i/POINTS
        drive = PEAK*math.sin(turn)
        if law is None:
            volt = 0.
        elif isinstance(law, float):               # Kondensator: Strom eilt vor
            shift = 2*math.pi*FREQ*law*series
            volt = PEAK/math.hypot(1, shift)*math.sin(turn-math.atan(shift))
        elif isinstance(law, tuple):               # Spule: Strom eilt nach
            wire, wave = law[0], 2*math.pi*FREQ*law[1]
            volt = PEAK*math.hypot(wire, wave)/math.hypot(series+wire, wave)*math.sin(turn+math.atan2(wave, wire)-math.atan2(wave, series+wire))
        else:                                      # Strom durch Bauteil = Strom durch Vorwiderstand
            low, high = -PEAK, PEAK
            for _ in range(40):
                volt = (low+high)/2
                if law(volt) > (drive-volt)/series:
                    high = volt
                else:
                    low = volt
        out.append((round(volt, 4), round((drive-volt)/series*1e3, 5)))
    return out
