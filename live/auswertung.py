"""Aus einer Kennlinie erkennen, welches Bauteil es ist. Kennt nur die Messpunkte, nicht den Namen des Teils."""
import math


def number(value, unit):
    """1234.5, 'Ω' -> '1,23 kΩ'"""
    if not value:
        return '0 '+unit
    value = float(f'{value:.3g}')
    step = min(3, max(-4, math.floor(math.log10(abs(value))/3+1e-9)))
    scaled = value/1000**step
    digits = max(0, 2-math.floor(math.log10(abs(scaled))+1e-9))
    return f'{scaled:.{digits}f}'.replace('.', ',')+' '+{-4: 'p', -3: 'n', -2: 'µ', -1: 'm', 0: '', 1: 'k', 2: 'M', 3: 'G'}[step]+unit


def two_pins(points, freq):
    """points: (Volt, Milliampere) über eine Sinusperiode"""
    volt, amp = max(abs(v) for v, _ in points), max(abs(i) for _, i in points)
    if amp < 5e-4:
        return dict(kind='offen', title='Kein Durchgang', fields=[['I', '< 0,5 µA']])
    if volt < 5e-3:
        return dict(kind='kurz', title='Durchgang', fields=[['U', '< 5 mV bei I '+number(amp/1e3, 'A')]])
    turn = [2*math.pi*k/(len(points)-1) for k in range(len(points)-1)]                # Wechselstromwiderstand aus der Grundwelle
    wave = lambda n: complex(sum(p[n]*math.sin(t) for p, t in zip(points, turn)), sum(p[n]*math.cos(t) for p, t in zip(points, turn)))
    z = wave(0)/wave(1)*1e3 if abs(wave(1)) > 0 else 0
    if z and z.imag > .05*abs(z) and z.real > 0:
        coil = z.imag/(2*math.pi*freq)
        return dict(kind='spule', title='Spule', value=coil, fields=[['L', number(coil, 'H')], ['RDC', number(z.real, 'Ω')]])
    small = .1*min(max(v for v, _ in points), -min(v for v, _ in points))            # die kleinere Seite, sonst fällt eine Schottky-Diode hinein
    if max((abs(i) for v, i in points if abs(v) < small), default=0) > .5*amp:       # Strom, wenn die Spannung null ist
        return dict(kind='kondensator', title='Kondensator', value=amp/1e3/(2*math.pi*freq*volt), fields=[['C', number(amp/1e3/(2*math.pi*freq*volt), 'F')]])
    slope = sum(v*i for v, i in points)/sum(v*v for v, _ in points)
    if max(abs(i-slope*v) for v, i in points) < .02*amp:
        return dict(kind='widerstand', title='Widerstand', value=1e3/slope, fields=[['R', number(1e3/slope, 'Ω')]])
    (up, there), (down, back) = max(points), min(points)
    down, back = -down, -back
    if min(there, back) < .02*max(there, back):
        forward, flow = (up, there) if there > back else (down, back)
        led = forward > 1.4
        return dict(kind='led' if led else 'diode', title='LED' if led else 'Schottky-Diode' if forward < .32 else 'Infrarot-LED' if forward > .95 else 'Diode', fields=[
            ['UF', f"{number(forward, 'V')} bei IF {number(flow/1e3, 'A')}"], ['Richtung', 'Anode an Plus' if there > back else 'Anode an Minus']])
    if min(up, down) > 1.4 and max(up, down) < 3.8:
        return dict(kind='gegen', title='Zweifarbige LED', fields=[['UF', number(up, 'V')+' bei Plus an Bein 1'], ['UF', number(down, 'V')+' bei Plus an Bein 2']])
    if max(up, down) < 1.2:
        return dict(kind='gegen', title='Zwei Dioden, gegenparallel', fields=[['UF', number(up, 'V')+' bei Plus an Bein 1'], ['UF', number(down, 'V')+' bei Plus an Bein 2']])
    if min(up, down) < 1.2 and max(up, down) > 1.5*min(up, down):
        side = 1 if up > down else -1                # eine Referenz hält ihre Spannung viel genauer als eine Z-Diode
        flat = [side*v for v, i in points if side*i > .3*(there if up > down else back)]
        if max(flat)-min(flat) < .015*max(flat):
            return dict(kind='zener', title='Spannungsreferenz', fields=[['UREF', number(max(flat), 'V')], ['UF', number(min(up, down), 'V')]])
        return dict(kind='zener', title='Z-Diode', fields=[['UZ', number(max(up, down), 'V')], ['UF', number(min(up, down), 'V')]])
    return dict(kind='unklar', title='Unklar', fields=[['Hinweis', 'Die Kurve passt zu keinem einfachen Bauteil']])


def three_pins(field, volt=2):
    """field: je Basisstrom eine Kurve aus (UCE, IC in mA, UBE). Verstärkung bei etwa 2 V"""
    middle = field[:len(field)//2+1]                 # sehr große Verstärkung: kleinerer Basisstrom, sonst begrenzt der Vorwiderstand den Strom
    curve = next((c for c in reversed(middle) if max(p[0] for p in c['points']) >= .75*volt), middle[0])
    uce, ic, ube = min(curve['points'], key=lambda p: abs(p[0]-volt))
    return dict(kind='transistor', title='Transistor '+('PNP' if field[0].get('sign', 1) < 0 else 'NPN'), fields=[
        ['hFE', f"{ic*1e3/curve['ib']:.0f} bei IC {number(ic/1e3, 'A')}"], ['UBE', number(ube, 'V')]])
