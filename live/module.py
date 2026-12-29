"""Sensoren, ESP, Pico und Operationsverstärker prüfen. Zuerst mit simulierten Teilen, gut und defekt.

Jede Prüfung urteilt nur nach dem, was sie misst. Firmware wird nie ohne Erlaubnis überschrieben.
"""
import math

# ---- Sensor am I²C-Bus ----
KNOWN = [   # Adressen, (Register, Kennung) oder None, Name
    ({0x76, 0x77}, (0xD0, 0x60), 'BME280: Druck, Feuchte, Temperatur'), ({0x76, 0x77}, (0xD0, 0x58), 'BMP280: Druck, Temperatur'),
    ({0x68, 0x69}, (0x75, 0x68), 'MPU-6050: Beschleunigung und Drehung'), ({0x68}, None, 'DS3231: Uhr'), ({0x44, 0x45}, None, 'SHT31: Feuchte, Temperatur'),
    ({0x38}, None, 'AHT20: Feuchte, Temperatur'), ({0x3C, 0x3D}, None, 'SSD1306: kleines Display'), ({0x23, 0x5C}, None, 'BH1750: Helligkeit'), ({0x29}, (0xC0, 0xEE), 'VL53L0X: Abstand'),
    (set(range(0x48, 0x4C)), None, 'ADS1115: Spannung messen'), (set(range(0x20, 0x28)), None, 'PCF8574 oder MCP23017: mehr Pins')]
SENSORS = {   # Anzeige, Strom in mA, {Adresse: {Register: Wert}}
    'bme280': ('BME280', .6, {0x76: {0xD0: 0x60}}), 'bmp280': ('BMP280, als BME280 verkauft', .5, {0x76: {0xD0: 0x58}}), 'mpu6050': ('MPU-6050', 3.9, {0x68: {0x75: 0x68}}),
    'uhr': ('Uhr DS3231', .2, {0x68: {}}), 'sht31': ('SHT31', .3, {0x44: {}}), 'stumm': ('Antwortet nicht', .4, {}), 'kurz': ('Kurzschluss', None, {})}


def sensor(sample):
    _, current, bus = SENSORS[sample]
    if current is None:
        return dict(signal='defekt', title='Kurzschluss', rows=[('Vorprüfung', 'defekt', 'Versorgung bleibt aus')])
    rows = [('Strom', 'ok' if current < 50 else 'teil', f'{current:.1f} mA bei 3,3 V'.replace('.', ',', 1))]
    if not bus:
        return dict(signal='teil', title='Kein Sensor antwortet', rows=rows+[('I²C-Adressen', 'teil', 'keine gefunden'), ('Prüfen', 'normal', 'Sind SDA und SCL vertauscht? Hat das Modul Pull-up-Widerstände?')])
    names = []
    for address, registers in bus.items():
        sure = [name for where, mark, name in KNOWN if address in where and mark and registers.get(mark[0]) == mark[1]]
        maybe = [name for where, mark, name in KNOWN if address in where and not mark]
        rows.append(('Adresse', 'ok', f'0x{address:02X}'))
        rows.append(('Typ', 'ok' if sure else 'normal', sure[0]+', Kennung gelesen' if sure else 'vermutlich '+' oder '.join(maybe) if maybe else 'unbekannt'))
        names += [(sure or maybe or ['Unbekannter Baustein'])[0].split(':')[0]+('' if sure else ' (vermutet)')]
    return dict(signal='ok', title=', '.join(names), rows=rows)


# ---- ESP und Pico ----
ESP_PINS = [2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33]     # frei benutzbar; 34 bis 39 können nur lesen
ESP_READ = [34, 35, 36, 39]
ESPS = {'gut': 'In Ordnung', 'pin': 'Ein Pin defekt', 'stumm': 'Antwortet nicht', 'kurz': 'Kurzschluss'}


def esp(sample, allowed):
    """allowed '1': Die Testfirmware darf die vorhandene ersetzen, vorher wird sie gesichert"""
    ESPS[sample]
    if allowed not in ('0', '1'):
        raise KeyError(allowed)
    if sample == 'kurz':
        return dict(signal='defekt', title='Kurzschluss', rows=[('Vorprüfung', 'defekt', 'Versorgung bleibt aus')])
    if sample == 'stumm':
        return dict(signal='defekt', title='Kein Lebenszeichen', rows=[('Strom', 'teil', '12 mA, zu wenig'), ('Startprogramm', 'defekt', 'antwortet nicht'), ('Prüfen', 'normal', 'GPIO0 beim Start auf Minus, TX und RX nicht vertauscht?')])
    rows = [('Strom', 'ok', '41 mA'), ('Chip', 'ok', 'ESP32, zwei Kerne'), ('Speicher', 'ok', '4 MB')]
    if allowed == '0':
        return dict(signal='ok', title='ESP32 lebt', rows=rows+[('Pins', 'normal', 'nicht geprüft, dafür braucht es die Testfirmware')])
    seen = {p: (0, 1) if not (sample == 'pin' and p == 14) else (0, 0) for p in ESP_PINS}     # gemessen bei Ausgang 0 und 1
    bad = [p for p, levels in seen.items() if levels != (0, 1)]
    rows += [('Sicherung', 'ok', 'vorhandene Firmware gelesen und gemerkt'), ('Ausgänge', 'teil' if bad else 'ok', f'{len(seen)-len(bad)} von {len(seen)} schalten richtig'),
             *[(f'GPIO {p}', 'defekt', 'bleibt immer auf 0') for p in bad], ('Eingänge', 'ok', 'GPIO '+', '.join(map(str, ESP_READ))+' lesen richtig'), ('Zurück', 'ok', 'alte Firmware wieder eingespielt')]
    return dict(signal='teil' if bad else 'ok', title='GPIO '+', '.join(map(str, bad))+' defekt' if bad else 'ESP32 in Ordnung', rows=rows)


PICO_TASKS = {'blinken': ('LED blinkt mit 1 Hz', 1., .5), 'pwm': ('PWM 1 kHz, 25 %', 1000., .25), 'servo': ('Servo 50 Hz, 1,5 ms', 50., .075)}
PICOS = {'gut': 'Programm richtig', 'pin': 'Falscher Pin im Programm', 'zeit': 'Falsche Zeit im Programm', 'stumm': 'Pico meldet sich nicht'}


def pico(task, pin, sample):
    title, hertz, share = PICO_TASKS[task]
    pin = int(pin)
    PICOS[sample]
    if pin not in {*range(23), 26, 27, 28}:
        raise KeyError(pin)
    if sample == 'stumm':
        return dict(signal='teil', title='Kein Pico gefunden', rows=[('Weiter', 'normal', 'Taste BOOTSEL halten und neu anstecken')])
    out = {(pin+1 if pin not in (22, 28) else 0) if sample == 'pin' else pin: (hertz*(2 if sample == 'zeit' else 1), share)}      # was das Gerät an den Pins misst
    de = lambda x: f'{x:g}'.replace('.', ',')
    if pin not in out:
        other = next(iter(out))
        return dict(signal='defekt', title=f'GP{pin} bleibt still', rows=[('Erwartet', 'normal', f'{title} an GP{pin}'), ('Gemessen', 'defekt', f'das Signal kommt an GP{other}')])
    got = out[pin]
    ok = [abs(got[0]/hertz-1) < .02, abs(got[1]-share) < .02]
    return dict(signal='ok' if all(ok) else 'defekt', title='Aufgabe erfüllt' if all(ok) else 'Signal stimmt nicht', rows=[
        ('Frequenz', 'ok' if ok[0] else 'defekt', f'{de(got[0])} Hz, erwartet {de(hertz)} Hz'), ('Anteil an', 'ok' if ok[1] else 'defekt', f'{de(got[1]*100)} %, erwartet {de(share*100)} %')])


# ---- Operationsverstärker ----
OPAMPS = {'LM358': 1e6, 'TL072': 3e6, 'NE5532': 1e7}     # Verstärkung mal Bandbreite in Hz, typisch und gerundet
OPAMP_STATES = {'gut': 'In Ordnung', 'langsam': 'Zu langsam (anderer Typ?)', 'haengt': 'Ausgang hängt'}
GAINS, MOST = (1, 10, 100, 1000), 1e5                 # Rückkopplung im Gerät; höchste Prüffrequenz


def opamp(kind, gain, sample):
    gain, typical = int(gain), OPAMPS[kind]
    OPAMP_STATES[sample]
    if gain not in GAINS:
        raise KeyError(gain)
    real = typical*(.2 if sample == 'langsam' else 1)
    points = [(f, 0 if sample == 'haengt' else gain/math.hypot(1, f*gain/real)) for f in (10*10**(i/10) for i in range(41))]
    return dict(judge_opamp(points, gain, typical), chart=dict(points=[(round(f, 1), round(a, 4)) for f, a in points], gain=gain))


def judge_opamp(points, gain, typical):
    low = points[0][1]
    if low < gain/2:
        return dict(signal='defekt', title='Verstärkt nicht', rows=[('Verstärkung', 'defekt', f'{low:.0f} statt {gain}'), ('Ausgang', 'defekt', 'folgt dem Eingang nicht')])
    edge = next((f for f, a in points if a < low/math.sqrt(2)), None)
    khz = lambda f: f'{f/1e3:.3g} kHz'.replace('.', ',')
    rows = [('Verstärkung', 'ok', f'{low:.0f}')]
    if edge is None:
        return dict(signal='ok', title=f'Verstärkt {gain}-fach', rows=rows+[('Grenzfrequenz', 'normal', f'über {khz(MOST)}, für den Vergleich mehr Verstärkung wählen')])
    slow = edge*gain < typical/2
    return dict(signal='teil' if slow else 'ok', title='Langsamer als üblich' if slow else f'Verstärkt {gain}-fach', rows=rows+[
        ('Grenzfrequenz', 'teil' if slow else 'ok', f'{khz(edge)}, üblich etwa {khz(typical/gain)}')])


CHECKS = dict(sensor=sensor, esp=esp, pico=pico, opv=opamp)


def check(kind, *rest):
    return dict(CHECKS[kind](*rest), simulated=True)


INFO = dict(sensors={k: v[0] for k, v in SENSORS.items()}, esps=ESPS, tasks={k: v[0] for k, v in PICO_TASKS.items()}, picos=PICOS, opamps={k: k for k in OPAMPS}, opamp_states=OPAMP_STATES, gains={g: f'{g}-fach' for g in GAINS})
