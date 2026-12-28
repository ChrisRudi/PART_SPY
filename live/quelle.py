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
    'led_rot': ('LED rot', red),
    'led_blau': ('LED blau', blue),
    'zener': ('Z-Diode 2,7 V', lambda v: silicon(v)-1e-6*(math.exp(min((-v-2.3)/.09, 200))-math.exp(-2.3/.09))),
    'kondensator': ('Kondensator 1 µF', 1e-6),
}


def measure(part, area):
    """Eine Periode: Liste aus (Spannung am Bauteil in V, Strom in mA)"""
    law, series = PARTS[part][1], RANGES[area]
    out = []
    for i in range(POINTS+1):
        turn = 2*math.pi*i/POINTS
        drive = PEAK*math.sin(turn)
        if law is None:
            volt = 0.
        elif isinstance(law, float):               # Kondensator: Strom eilt vor
            shift = 2*math.pi*FREQ*law*series
            volt = PEAK/math.hypot(1, shift)*math.sin(turn-math.atan(shift))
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
