"""Welche ICs lassen sich versorgen, wenn nur ein Teil der 32 Kontakte Plus und Minus schalten kann?

python versorgung.py              prüft die Vorgabe
python versorgung.py vergleich    vergleicht verschieden viele Schalter
Pinbelegungen kommen aus den installierten KiCad-Bibliotheken, die Lage der SMD-Teile aus koepfe/smd/belegung.json.
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HIER = Path(__file__).resolve().parent
# Vorgabe: je 16 Kontakte, gesucht mit Vorrang für die typischen ICs, richtig herum eingesteckt
VORGABE_PLUS = frozenset({3, 4, 5, 7, 9, 10, 17, 18, 19, 21, 22, 24, 25, 26, 28, 30})
VORGABE_MINUS = frozenset({2, 3, 6, 7, 8, 9, 10, 16, 20, 21, 22, 23, 26, 27, 28, 29})
SYMBOLE = Path(os.environ.get('LOCALAPPDATA', ''))/'Programs/KiCad/11.0/share/kicad/symbols'
GRUPPEN = {
    'Logik 74xx': ['74xx'], 'Logik 40xx': ['4xxx'], 'Operationsverstärker': ['Amplifier_Operational'], 'Komparatoren': ['Comparator'],
    'Timer und Uhren': ['Timer', 'Timer_RTC'], 'Speicher': ['Memory_EEPROM', 'Memory_Flash', 'Memory_RAM', 'Memory_NVRAM'],
    'AVR (ATtiny, ATmega)': ['MCU_Microchip_ATtiny', 'MCU_Microchip_ATmega'],
    'PIC': ['MCU_Microchip_PIC10', 'MCU_Microchip_PIC12', 'MCU_Microchip_PIC16', 'MCU_Microchip_PIC18'],
    'Wandler (ADC, DAC)': ['Analog_ADC', 'Analog_DAC'], 'Schnittstellen': ['Interface_Expansion', 'Interface_UART', 'Interface_CAN_LIN', 'Interface'],
    'Treiber': ['Transistor_Array', 'Driver_Motor', 'Driver_FET', 'Driver_LED'], 'Spannungsregler': ['Regulator_Linear'], 'Audioverstärker': ['Amplifier_Audio'], 'Sensoren': ['Sensor_Temperature', 'Sensor_Energy', 'Sensor_Current', 'Sensor_Magnetic'],
}
MINUS = re.compile(r'^(~\{)?(.*GND.*|VSS.*|AVSS|DVSS|V-|VEE|V-.*|EP|PAD|-VS|VS-)$', re.I)


def lesen(pfad):
    """S-Ausdrücke einer Symboldatei als Listen."""
    stapel, oben = [], None
    for z in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', pfad.read_text(encoding='utf-8')):
        if z[2] == '(':
            stapel.append([])
        elif z[2] == ')':
            fertig = stapel.pop()
            if not stapel:
                oben = fertig
                break
            stapel[-1].append(fertig)
        else:
            stapel[-1].append(z[1] if z[1] is not None else z[3])
    return oben


def symbole(pfad):
    alle = {s[1]: s for s in lesen(pfad) if isinstance(s, list) and s[0] == 'symbol'}

    def eigen(s, n):
        return {e[1]: e[2] for e in s if isinstance(e, list) and e[0] == 'property'}.get(n, '')
    for name, s in alle.items():
        basis = next((e[1] for e in s if isinstance(e, list) and e[0] == 'extends'), None)
        kette = [s] + ([alle[basis]] if basis in alle else [])
        pins = {}
        for u in kette[-1]:
            if isinstance(u, list) and u[0] == 'symbol' and u[1].rsplit('_', 1)[1] in '01':
                for p in u:
                    if isinstance(p, list) and p[0] == 'pin':
                        werte = {e[0]: e[1] for e in p if isinstance(e, list)}
                        pins[werte['number']] = (p[1], werte['name'])
        gehaeuse = ' '.join(eigen(k, e) for k in kette[:1 if eigen(s, 'Footprint') or eigen(s, 'ki_fp_filters') else 2] for e in ('Footprint', 'ki_fp_filters'))
        yield name, pins, gehaeuse


def polzahl(pins):
    """KiCad lässt unbenutzte Pins oft weg, deshalb zählt die höchste Pinnummer."""
    n = max((int(p) for p in pins if p.isdigit()), default=0)
    return n+n % 2 if n > 6 else n


def lagen(n, gehaeuse, smd):
    """Mögliche Lagen: Name -> {IC-Pin: Sockelpin}. Bedrahtet an jeder Stelle, SMD an einem der beiden Enden des Fensters."""
    gehaeuse = re.sub(r'\S*(SSOP|MSOP|QSOP|HSOP|TSOP|DFN|QFN)\S*', '', gehaeuse)   # passt nicht in den SMD-Kopf
    reihe = lambda k: {str(i): (k+i if i <= n//2 else 32-n-k+i) for i in range(1, n+1)}
    if n % 2 == 0 and 4 <= n <= 32:
        if re.search(r'DIP', gehaeuse):
            yield 'DIP', [reihe(k) for k in range(16-n//2+1)]
        if re.search(r'SO(IC|P)?[-_*0-9]|SO(IC|P)\b', gehaeuse) and n >= 8:
            if n <= 16:
                yield 'SOIC', [reihe(2), reihe(10-n//2)]
            elif n <= 28:
                yield 'SOIC-W', [reihe(2), reihe(16-n//2)]
    if re.search(r'SOT-23-[56]|SOT-23(?!-)', gehaeuse) and n in (3, 5, 6):
        ort = {3: {'1': '1', '2': '3', '3': '5'}, 5: {'1': '1', '2': '2', '3': '3', '4': '4', '5': '6'}, 6: {str(i): str(i) for i in range(1, 7)}}[n]
        yield 'SOT-23', [{p: smd['SOT-23'][q] for p, q in ort.items()}]
    if 'SOT-223' in gehaeuse and n in (3, 4):
        yield 'SOT-223', [smd['SOT-223']]
    if 'SOT-89' in gehaeuse and n == 3:
        yield 'SOT-89', [smd['SOT89']]
    if 'TO-252' in gehaeuse and n == 3:
        yield 'DPAK', [smd['DPAK']]


def umgedreht(lage, n):
    """Um 180° gedreht an derselben Stelle: Pin i sitzt dort, wo sonst der gegenüberliegende Pin i + n/2 sitzt."""
    return {str(i): lage[str((i-1+n//2) % n+1)] for i in range(1, n+1)}


def sammeln(drehen=False):
    smd, aus = json.loads((HIER/'koepfe/smd/belegung.json').read_text(encoding='utf-8'))['sockelpin'], []
    for gruppe, dateien in GRUPPEN.items():
        for d in dateien:
            for name, pins, gehaeuse in symbole(SYMBOLE/f'{d}.kicad_sym'):
                # Referenzeingänge brauchen kaum Strom, sie laufen über den Messweg
                strom = {p: n for p, (art, n) in pins.items() if art == 'power_in' and 'REF' not in n.upper()}
                minus = [p for p, n in strom.items() if MINUS.match(n)]
                plus = [p for p in strom if p not in minus]
                if not minus:
                    continue
                for bau, wo in lagen(polzahl(pins), gehaeuse, smd):
                    if drehen and bau in ('DIP', 'SOIC', 'SOIC-W'):
                        wo = wo+[umgedreht(w, polzahl(pins)) for w in wo]
                    if all(p in w for w in wo for p in strom):
                        aus.append((gruppe, name, bau, polzahl(pins), [(frozenset(w[p] for p in plus), frozenset(w[p] for p in minus)) for w in wo]))
    return aus


def geht(lage, plus, minus):
    return any(p <= plus and m <= minus for p, m in lage)


def beste(ics, getrennt, anzahl=8):
    """Tauschsuche: jede Gruppe zählt gleich viel, jede Bauform in ihr auch."""
    zahl = Counter((g, b) for g, _, b, _, _ in ics)
    arten = defaultdict(float)
    for g, _, b, _, l in ics:
        arten[tuple(sorted(set(l), key=str))] += 1/zahl[g, b]
    arten = list(arten.items())
    wert = lambda a, b: sum(w for l, w in arten if geht(l, a, b))
    beste_wahl = (0, None)
    import random
    for start in range(12):
        random.seed(start)
        a = set(random.sample(range(1, 33), anzahl))
        b = set(random.sample(range(1, 33), anzahl)) if getrennt else a
        jetzt, weiter = wert(a, b), True
        while weiter:
            weiter = False
            for menge in ((a, b) if getrennt else (a,)):
                for raus in list(menge):
                    menge.discard(raus)
                    best = max((q for q in range(1, 33) if q not in menge), key=lambda q: (wert(a | {q} if menge is a else a, b | {q} if menge is b or not getrennt else b), -q))
                    menge.add(best)
                    neu = wert(a, b)
                    if neu > jetzt+1e-9:
                        jetzt, weiter = neu, True
                    elif neu < jetzt:
                        menge.discard(best)
                        menge.add(raus)
        if jetzt > beste_wahl[0]:
            beste_wahl = (jetzt, (frozenset(a), frozenset(b)))
    return beste_wahl[1]


def kosten(plus, minus):
    """Euro je Gerät bei 25 Stück mit so vielen Schaltern."""
    from kosten import TEILE, geraet
    neu = {'Schalter AO3400A (C20917)': minus, 'Schalter AO3401A (C15127)': plus, 'Schieberegister 74HC595 (C5947)': -(-(plus+minus)//8)}
    return geraet(25, '160x100', False, [(t[0], neu.get(t[0], t[1]), *t[2:]) for t in TEILE])


VARIANTEN = [(False, 8), (True, 8), (True, 10), (True, 12), (True, 16), (True, 20), (False, 24)]
TYPISCH = """NE555P|LM358$|LM324$|TL072$|TL074$|LM741$|LM393$|LM339$|LM311$|LM386$|74HC00$|74HC04$|74HC14$|74LS47$|74LS90$|74LS93$|74HC138$|74HC165$|74HC595$|74HC245$|74HC4051$
|4011$|4017$|4060$|24LC256$|W25Q32JVSS$|ATtiny13A-P|ATtiny85-20P|ATtiny84A-P|ATtiny2313A-P|ATmega328P?-P|ATmega8A?-.*P|PIC12F675|PIC16F84A|PIC16F628A|PIC18F2550|MCP23008-xP|MCP23017|MCP23S17
|PCF8574A?T?$|PCF8591$|MCP3008$|MCP3204$|MCP4921$|MCP4725|ULN2003A?$|ULN2803A?$|L293D$|MAX232$|MAX48.E?$|MCP2551|MCP2515|SN65HVD230$|TJA1051T$|DS1307|DS3231M$|PCF8563T$|INA219.ID$|LM75B|TMP102|LM35-D$|AMS1117-3.3$|AP2112K-3.3$|MCP1700.-33.*TT|L78L05_SO8|L78L05_SOT89|LM7805|L7805""".replace('\n', '').split('|')


def rechnen(v):
    return v, *beste(sammeln(), *v)


def vergleich():
    from concurrent.futures import ProcessPoolExecutor
    ics = sammeln()
    print(len(ics), 'Kombinationen aus IC und Bauform,', len({i[1] for i in ics}), 'ICs')
    with ProcessPoolExecutor(5) as pool:
        ergebnis = list(pool.map(rechnen, VARIANTEN))
    for (getrennt, n), a, b in ergebnis:
        gut = [i for i in ics if geht(i[4], a, b)]
        print(f"\n{n} Plus und {n} Minus, {'verschiedene Kontakte' if getrennt else 'dieselben Kontakte'}: {100*len(gut)/len(ics):.0f} %, {kosten(n, n):.1f} € je Gerät")
        print('  Plus ', *sorted(a), '\n  Minus', *sorted(b))
        for feld in (0, 2):
            alle, ok = Counter(i[feld] for i in ics), Counter(i[feld] for i in gut)
            print('  '+', '.join(f'{k} {100*ok[k]/m:.0f} %' for k, m in alle.items()))
    print('\nTypische ICs, Reihenfolge wie oben, x = geht')
    for m in TYPISCH:
        treffer = [i for i in ics if re.match(m, i[1])]
        if not treffer:
            print(f'{m:20} nicht in der Bibliothek')
            continue
        name = min((i[1] for i in treffer), key=len)
        print(f'{name:20}', ' '.join(f"{i[2]}{i[3]}:{''.join('x' if geht(i[4], a, b) else '.' for _, a, b in ergebnis)}" for i in treffer if i[1] == name))


def vorgabe():
    for drehen in (False, True):
        ics = sammeln(drehen)
        typisch = {min((i[1] for i in ics if re.match(m, i[1])), key=len) for m in TYPISCH if any(re.match(m, i[1]) for i in ics)}
        gut = [i for i in ics if geht(i[4], VORGABE_PLUS, VORGABE_MINUS)]
        ok = {i[1] for i in gut}
        print(f"{'umgedreht erlaubt' if drehen else 'nur richtig herum'}: {100*len(gut)/len(ics):.0f} % aller ICs, {len(typisch & ok)} von {len(typisch)} typischen", *sorted(typisch-ok))
        alle, je = Counter(i[2] for i in ics), Counter(i[2] for i in gut)
        print('  '+', '.join(f'{k} {100*je[k]/m:.0f} %' for k, m in alle.items()))
    print('\nStellen, an denen es sofort geht (alle Stellen im Sockel, beide Richtungen):')
    for _, name, bau, n, lage in ics:
        if name in typisch and bau == 'DIP':
            print(f'{name:16} {sum(geht([l], VORGABE_PLUS, VORGABE_MINUS) for l in lage)} von {len(lage)}')


if __name__ == '__main__':
    vergleich() if 'vergleich' in sys.argv else vorgabe()
