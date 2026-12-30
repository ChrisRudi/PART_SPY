"""python -m unittest"""
import json
import threading
import unittest
import urllib.error
import urllib.request
from itertools import permutations

import aufdruck
import auswertung
import bauteile
import beine
import geraet
import ki
import kopf
import licht
import logik
import module
import muster
import qr
import quelle
import selbsttest
import start
import usb
import zugang


class Curves(unittest.TestCase):
    def test_resistor_is_a_line(self):
        for v, i in quelle.measure('widerstand', '1k'):
            self.assertAlmostEqual(i, v, places=3)

    def test_diode_conducts_one_way(self):
        points = quelle.measure('diode', '1k')
        self.assertTrue(.5 < max(v for v, _ in points) < .8)
        self.assertAlmostEqual(min(i for _, i in points), 0, places=3)

    def test_open_short_and_limit(self):
        self.assertEqual(max(abs(i) for _, i in quelle.measure('offen', '1k')), 0)
        self.assertEqual(max(abs(v) for v, _ in quelle.measure('kurz', '1k')), 0)
        for part in quelle.PARTS:
            for area, ohm in quelle.RANGES.items():
                self.assertLessEqual(max(abs(i) for _, i in quelle.measure(part, area)), quelle.PEAK/ohm*1e3+1e-4)

    def test_capacitor_is_a_loop(self):
        points = quelle.measure('kondensator', '1k')
        self.assertGreater(max(abs(i) for v, i in points if abs(v) < .2), 1)


class Recognise(unittest.TestCase):
    def test_every_part_in_every_range(self):
        want = dict(offen='offen', kurz='kurz', widerstand='widerstand', diode='diode', schottky='diode', led_rot='led', led_blau='led', zener='zener', kondensator='kondensator', spule='spule')
        for part in quelle.PARTS:
            for area in quelle.RANGES:
                self.assertEqual(auswertung.two_pins(quelle.measure(part, area), quelle.FREQ)['kind'], 'kurz' if part == 'spule' and area == '100k' else want[part], (part, area))     # 12 Ω sind dort zu wenig

    def test_values(self):
        value = lambda part: auswertung.two_pins(quelle.measure(part, '1k'), quelle.FREQ)['fields'][0][1]
        self.assertEqual((value('widerstand'), value('kondensator')), ('1,00 kΩ', '1,00 µF'))
        coil = auswertung.two_pins(quelle.measure('spule', '1k'), quelle.FREQ)
        self.assertEqual([f[1] for f in coil['fields']], ['10,0 mH', '12,0 Ω'])
        self.assertAlmostEqual(auswertung.two_pins(quelle.measure('widerstand', '1k'), quelle.FREQ)['value'], 1000, delta=1)
        turned = [(-v, -i) for v, i in quelle.measure('diode', '1k')]
        self.assertEqual(auswertung.two_pins(turned, 100)['fields'][1][1], 'Anode an Minus')
        self.assertEqual([auswertung.number(v, 'Ω') for v in (0, .047, 9.999, 999.9999, 4700, 1e6)], ['0 Ω', '47,0 mΩ', '10,0 Ω', '1,00 kΩ', '4,70 kΩ', '1,00 MΩ'])

    def test_every_part_has_a_place_in_the_menu(self):
        self.assertEqual(set(quelle.KIND), {*quelle.PARTS, *quelle.TRANSISTORS})


class Device(unittest.TestCase):
    def refused(self, call, *a, **k):
        with self.assertRaises(geraet.Refused):
            call(*a, **k)

    def test_limits(self):
        d = geraet.Device()
        self.refused(d.supply, 25, 8, 3.3)           # ohne Vorprüfung
        d.precheck(25, 8)
        for bad in ((1, 8, 5), (25, 1, 5), (25, 8, 12), (28, 8, 5)):
            self.refused(d.supply, *bad)
        self.refused(d.drive, {1: 1})                # ohne Versorgung
        d.supply(25, 8, 5)
        self.refused(d.supply, 25, 8, 3.3)
        self.refused(d.drive, {25: 0})
        self.refused(d.high_voltage, 1, 30, pressed=True)
        self.refused(d.drive, {13: 1, 14: 1, 16: 1})  # nur zwei Messleitungen dafür frei
        d.off()
        for bad in ((5, 30, True), (1, 40, True), (1, 30, False)):
            self.refused(d.high_voltage, *bad)
        d.high_voltage(1, 30, pressed=True)
        d.precheck(25, 8)
        self.refused(d.supply, 25, 8, 5)

    def test_same_contacts_as_the_plan(self):
        plan = start.HERE.parent/'versorgung.py'
        if plan.exists():
            text = plan.read_text(encoding='utf-8')
            wanted = [frozenset(map(int, text.split(name+' = frozenset({')[1].split('}')[0].split(','))) for name in ('VORGABE_PLUS', 'VORGABE_MINUS')]
            self.assertEqual([geraet.PLUS, geraet.MINUS], [wanted[0], wanted[1] | {30, 32}])


class Logic(unittest.TestCase):
    def results(self, sample):
        return {k: logik.check(k, sample, next(p for p in logik.PLACES if logik.fits(k, p))) for k in logik.TYPES}

    def test_good_and_broken(self):
        for sample, want in (('gut', {'ok'}), ('kurz', {'defekt'}), ('ausgang', {'teil'}), ('eingang', {'teil'})):
            self.assertEqual({r['signal'] for r in self.results(sample).values()}, want, sample)
        self.assertIn('Pin 11', logik.check('74HC00', 'ausgang', self.results('gut')['74HC00']['power'][1]-7)['title'])

    def test_wrong_label(self):
        for kind, r in self.results('falsch').items():
            several = len({rule for rule, gates, _ in logik.TYPES.values() if gates is logik.TYPES[kind][1]}) > 1
            self.assertEqual(r['title'], 'Falsch beschriftet' if several else 'Chip in Ordnung', kind)

    def test_wrong_place_switches_nothing(self):
        bad = next(p for p in logik.PLACES if not logik.fits('74HC00', p))
        r = logik.check('74HC00', 'gut', bad)
        self.assertEqual((r['signal'], r['title'].startswith('Bitte')), ('teil', True))

    def test_every_pin_used_once(self):
        for kind, (_, gates, _) in logik.TYPES.items():
            pins = [p for ins, out in gates for p in (*ins, out)]
            self.assertEqual(len(pins), len(set(pins)), kind)
            self.assertFalse({7, 14} & set(pins))

    def test_all_off_afterwards(self):
        for sample in logik.SAMPLES:
            d = geraet.Device(logik.Chip('74HC00', 1, sample))
            try:
                logik.measure(d, '74HC00', 1)
            except geraet.Refused:
                pass
            self.assertEqual((d.volt, d.power, d.levels, d.high), (0, {}, {}, None))


class Entry(unittest.TestCase):
    def test_code(self):
        now = [0]
        a = zugang.Access(lambda: now[0])
        self.assertIsNone(a.enter('000000'))
        self.assertFalse(a.allows('') or a.allows(None))
        code = a.new_code()
        now[0] = zugang.VALID+1                      # abgelaufen
        self.assertIsNone(a.enter(code))
        code = a.new_code()
        for _ in range(zugang.TRIES):
            self.assertIsNone(a.enter('falsch'))
        self.assertIsNone(a.enter(code))             # zu oft geraten
        code = a.new_code()
        a.close()
        self.assertIsNone(a.enter(code))
        token = a.enter(a.new_code())
        self.assertTrue(a.allows(token) and not a.allows(token+'x') and not a.allows('ä'))
        now[0] += zugang.SESSION+1                   # nach einem Schultag ist Schluss
        self.assertFalse(a.allows(token))
        token = a.enter(a.new_code())
        a.out()
        self.assertFalse(a.allows(token))


class Head(unittest.TestCase):
    def look(self, *a, **k):
        r = kopf.read(kopf.picture(*a, **k), *kopf.SIZE)
        return r.get('number', r['state'])

    def test_every_number(self):
        for n in kopf.HEADS:
            self.assertEqual(self.look(n, angle=3, shift=(8, -6)), n)

    def test_bad_pictures(self):
        for sample in ('schief', 'dunkel', 'schatten', 'gedreht'):
            self.assertEqual([self.look(n, sample) for n in (1, 6, 15)], [1, 6, 15], sample)
        for sample, want in (('glanz', {'unlesbar'}), ('verdeckt', {'unlesbar'}), ('ohne', {'kein'})):
            self.assertEqual({self.look(n, sample) for n in (1, 3)}, want, sample)

    def test_check_field_and_both_sides(self):
        good, real = kopf.fields, kopf.picture
        try:
            for i in range(5):                       # ein Feld falsch: nie eine andere Nummer
                kopf.fields = lambda n: [b ^ (k == i) for k, b in enumerate(good(n))]
                self.assertEqual(self.look(3), 'unlesbar')
        finally:
            kopf.fields = good
        w, h = kopf.SIZE
        a, b = real(1), real(2)                      # links steht 1, rechts 2
        mixed = b''.join(a[y*w:y*w+w//2]+b[y*w+w//2:(y+1)*w] for y in range(h))
        self.assertEqual(kopf.read(mixed, w, h)['state'], 'unlesbar')
        self.assertEqual(kopf.read(bytes([128])*(w*h), w, h)['state'], 'kein')

    def test_same_sizes_as_the_model(self):
        model = start.HERE.parent/'koepfe/smd/mechanik/smd.scad'
        if model.exists():
            self.assertIn('translate([s*22.9,0]) { translate([-2.2,6.3]) square([4.4,2.4]); for (i=[0:4]) if (felder[i]==1) translate([-1.2,3.1-i*3.2]) square(2.4);', model.read_text(encoding='utf-8'))


class Legs(unittest.TestCase):
    def test_every_order(self):
        for kind, letters in beine.ORDERS.items():
            for order in permutations(letters):
                r = beine.check(kind, ''.join(order), 'gut')
                self.assertEqual(r['title'], beine.KINDS[kind])
                self.assertEqual([r['pins'][i] for i in (1, 2, 3)], [beine.NAMES[x] if kind != 'jfet' or x == 'G' else 'D oder S' for x in order])
                self.assertEqual(beine.check(kind, ''.join(order), 'defekt')['signal'], 'defekt')


class Parts(unittest.TestCase):
    def test_good_and_broken(self):
        for kind in bauteile.KINDS:
            r = {s: bauteile.check(kind, s) for s in bauteile.STATES}
            json.dumps(r)
            self.assertEqual(r['gut']['signal'], 'teil' if kind == 'triac_gross' else 'ok', kind)      # mehr als 12 mA fürs Gate hat das Gerät nicht
            self.assertIn(r['defekt']['signal'], ('teil', 'defekt'), kind)
            self.assertTrue(r['gut']['simulated'])
        for bad in (('nix', 'gut'), ('triac', 'nix')):
            self.assertRaises(KeyError, bauteile.check, *bad)

    def test_values_are_found_again(self):
        row = lambda kind, name: next(x[2] for x in bauteile.check(kind, 'gut')['rows'] if x[0].startswith(name))
        self.assertIn('1,56 V', row('n_logik', 'UGS(th)'))
        self.assertTrue(row('n_logik', 'Logikpegel').startswith('ja'))
        self.assertTrue(row('n_normal', 'Logikpegel').startswith('nein'))
        self.assertTrue(row('n_logik', 'RDS(on)').startswith('< 50 mΩ'))
        self.assertEqual(row('jfet', 'UGS(off)'), 'ca. −2,5 V')
        self.assertTrue(row('zener_12', 'UZ').startswith('12,'))
        self.assertEqual(row('bruecke', 'UF'), '0,65 V')
        self.assertEqual(bauteile.check('regler_33', 'gut')['title'], 'Spannungsregler 3,3 V')

    def test_limits_of_the_circuit(self):
        most = {'mosfet': 15, 'verwandt': 15, 'hoch': bauteile.HIGH_MA}
        for kind, (group, *_) in bauteile.KINDS.items():
            for c in bauteile.check(kind, 'gut')['charts']:
                for x, y in (p for line in c['lines'] for p in line['points']):
                    self.assertLessEqual(abs(x), geraet.HIGH_MOST)
                    self.assertLessEqual(abs(y), most.get(group, 36))
                    if group == 'hoch':
                        self.assertLessEqual(abs(x*y)/1e3, bauteile.WATT*1.05)
        self.assertLess(max(x for x, _ in bauteile.check('regler_33', 'gut')['charts'][0]['lines'][0]['points']), 15)      # manche 3,3-V-Regler halten nicht mehr aus

    def test_places_fit_the_circuit(self):
        both = geraet.PLUS & geraet.MINUS
        can = {'mosfet': dict(Gate=geraet.HIGH, Drain=geraet.PLUS, Source=geraet.MINUS), 'thyristor': dict(Kathode=both, Anode=both, MT1=both, MT2=both), 'regler': dict(Eingang=geraet.HIGH, Masse=geraet.MINUS),
               'optokoppler': dict(Kathode=geraet.MINUS, Kollektor=geraet.PLUS), 'hoch': {n: geraet.HIGH for n in ('Anode', 'Kathode', 'Bein 1', 'Bein 2')}}
        for kind, (group, *_, pins) in bauteile.KINDS.items():
            for contact, name in (pins or {}).items():
                allowed = dict(Gate=range(1, 33), Drain=geraet.MINUS, Source=geraet.PLUS) if kind == 'p_kanal' else can.get(group, {})
                self.assertIn(contact, allowed.get(name, range(1, 33)), (kind, name))


class Modules(unittest.TestCase):
    def test_sensors(self):
        title = lambda s: module.check('sensor', s)['title']
        self.assertEqual((title('bme280'), title('bmp280'), title('uhr')), ('BME280', 'BMP280', 'DS3231 (vermutet)'))      # falsche Ware fällt an der Kennung auf
        self.assertEqual([module.check('sensor', s)['signal'] for s in ('stumm', 'kurz')], ['teil', 'defekt'])

    def test_firmware_only_with_permission(self):
        for s in module.ESPS:
            self.assertNotIn('Ausgänge', [r[0] for r in module.check('esp', s, '0')['rows']])
        self.assertEqual(module.check('esp', 'pin', '1')['title'], 'GPIO 14 defekt')
        self.assertFalse({0, 1, 3, 6, 7, 8, 9, 10, 11} & set(module.ESP_PINS))

    def test_pico_and_opamp(self):
        for task in module.PICO_TASKS:
            for pin in ('0', '22', '28'):
                self.assertEqual([module.check('pico', task, pin, s)['signal'] for s in ('gut', 'pin', 'zeit')], ['ok', 'defekt', 'defekt'])
        for kind in module.OPAMPS:
            self.assertEqual({module.check('opv', kind, str(g), 'gut')['signal'] for g in module.GAINS}, {'ok'})
            self.assertEqual([module.check('opv', kind, '1000', s)['signal'] for s in ('langsam', 'haengt')], ['teil', 'defekt'])
        for bad in (('opv', 'LM358', '5', 'gut'), ('pico', 'pwm', '24', 'gut'), ('esp', 'gut', 'ja'), ('x',)):
            with self.assertRaises(KeyError):
                module.check(*bad)


class Camera(unittest.TestCase):
    def test_print(self):
        first = lambda t: (aufdruck.suggest(t) or [(None,)])[0][0]
        self.assertEqual([first(t) for t in ('SN74HC00N', '74HCOO', 'CD4011BE', 'SN74HCT04N', 'TLO72CP', 'LM358N 1234')], ['74HC00', '74HC00', '4011', '74HC04', 'TL072', 'LM358'])
        for t in ('', 'hallo welt', '74HC03', '40123', 'schalte alles ein'):      # eine andere Ziffer ist nie ein Vorschlag
            self.assertNotIn(first(t), ('74HC00', '74HC04', '4011'))

    def test_light(self):
        best = {s: licht.check(s, 'auto')['title'] for s in licht.SURFACES}
        self.assertIn('Seite', best['graviert'])
        self.assertNotIn('Ring ganz', best['glanz'])
        with self.assertRaises(KeyError):
            licht.check('graviert', '4096')


class Compare(unittest.TestCase):
    def test_sample(self):
        for part in ('widerstand', 'kondensator', 'spule', 'led_rot'):
            self.assertEqual([muster.check(part, part, s, '1k')['signal'] for s in ('gleich', 'anders')], ['ok', 'defekt'])
        self.assertIn('andere', muster.check('diode', 'widerstand', 'gleich', '1k')['title'])

    def test_self_test(self):
        self.assertEqual({s: selbsttest.check(s)['signal'] for s in selbsttest.SAMPLES}, dict(gut='ok', nullpunkt='teil', referenz='defekt', kontakt='defekt', belegt='teil'))


class Usb(unittest.TestCase):
    def test_cables(self):
        want = dict(daten='ok', fuenf='ok', voll='ok', laden='teil', duenn='teil', bruch='defekt', tausch='defekt')
        self.assertEqual({k: usb.check('kabel', k)['signal'] for k in usb.CABLES}, want)

    def test_turned_plug_and_short(self):
        base = usb.CABLES['daten'][1]
        turned = (base-{('CC1', 'CC1')}) | {('CC1', 'CC2')}
        self.assertEqual(usb.check_cable(turned, (95, 45), None)['signal'], 'ok')
        self.assertEqual(usb.check_cable(base | {('VBUS', 'GND')}, (95, 45), None)['signal'], 'defekt')
        self.assertEqual(usb.check_cable(base | {('DP', 'DM')}, (95, 45), None)['signal'], 'defekt')
        self.assertEqual(usb.check_cable(base-{('GND', 'GND')}, (95, 45), None)['signal'], 'defekt')

    def test_supplies(self):
        self.assertEqual({k: usb.check('netzteil', k)['signal'] for k in usb.SUPPLIES}, dict(handy='ok', laptop='ok', gross='ok', defekt='defekt'))
        self.assertEqual(usb.check_supply([(28, 5, 28.0)])['rows'][0][1], 'normal')      # über 20 V zählt nie als gemessen


class Transistor(unittest.TestCase):
    def test_gain_and_saturation(self):
        for part, (_, gain, _) in quelle.TRANSISTORS.items():
            for c in quelle.transistor(part):
                uce, ic, ube = c['points'][-1]
                self.assertTrue(gain*.98 < ic*1e3/c['ib'] < gain*1.07)
                self.assertTrue(.45 < ube < .7)
                self.assertAlmostEqual(c['points'][0][1], 0, places=3)     # ohne UCE kein Kollektorstrom

    def test_stays_within_the_device(self):
        for part in quelle.TRANSISTORS:
            for c in quelle.transistor(part):
                for uce, ic, _ in c['points']:
                    self.assertLessEqual(uce+ic/1e3*quelle.PATH, quelle.DRIVE+1e-3)

    def test_more_base_current_means_more_of_everything(self):
        ends = [c['points'][10] for c in quelle.transistor('npn_300')]
        self.assertEqual(ends, sorted(ends, key=lambda p: (p[1], p[2])))

    def test_shown_curves_are_measured(self):
        self.assertTrue(set(quelle.SHOWN) <= set(quelle.BASE))


class Code(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual([len(qr.matrix('x'*n)) for n in (17, 18, 53, 78, 106)], [21, 25, 29, 33, 37])
        with self.assertRaises(ValueError):
            qr.matrix('x'*107)


    def test_known_checksum(self):                    # Beispiel aus der Fachliteratur: „HELLO WORLD“, Version 1-M
        data = [32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17]
        self.assertEqual(qr.check_bytes(data, 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])


class Server(unittest.TestCase):
    def setUp(self):
        self.server, _ = start.serve(port=0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def ask(self, path, data=None, **headers):
        r = urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', None if data is None else json.dumps(data).encode(), headers)
        return urllib.request.urlopen(r, timeout=5)

    def code(self, *a, **k):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.ask(*a, **k)
        e.exception.close()
        return e.exception.code

    def test_change_reaches_the_viewers(self):
        views = [self.ask('/live') for _ in range(3)]
        for v in views:
            self.assertEqual(json.loads(v.readline()[6:])['part'], 'diode')
            v.readline()
        self.ask('/set', dict(part='led_rot', range='10k')).close()
        for v in views:
            self.assertEqual(json.loads(v.readline()[6:])['part'], 'led_rot')
            v.close()

    def test_working_point_reaches_the_viewers(self):
        self.ask('/set', dict(part='npn_300', range='1k', point=[20, 1.5])).close()
        with self.ask('/live') as v:
            state = json.loads(v.readline()[6:])
        self.assertEqual((state['point'], state['shown']), ([20, 1.5], quelle.SHOWN))
        self.assertEqual(len(state['field']), len(quelle.BASE))
        for bad in ([20, 99], [3, 1], [20, 'x'], 5, [1], [20, float('nan')]):
            self.assertEqual(self.code('/set', dict(part='npn_300', range='1k', point=bad)), 400)
        self.assertEqual(self.code('/set', [1]), 400)

    def test_pages(self):
        for path, kind in (('/', 'text/html'), ('/stil.css', 'text/css'), ('/kennlinie.js', 'text/javascript'), ('/oberflaeche.js', 'text/javascript'), ('/belegung.json', 'application/json'), ('/usb/kabel/daten', 'application/json'), ('/logik/74HC00/gut/1', 'application/json'), ('/kopf/1/gut', 'application/json'), ('/decoder.js', 'text/javascript'), ('/pruefungen.js', 'text/javascript'), ('/livebild', 'image/png'), ('/modul/opv/LM358/100/gut', 'application/json'), ('/aufdruck/SN74HC00%20N%2F1', 'application/json'), ('/muster/diode/diode/gleich/1k', 'application/json'), ('/selbsttest/gut', 'application/json'), ('/licht/glanz/255', 'application/json'), ('/beine/npn/CBE/gut', 'application/json'), ('/teil/n_logik/gut', 'application/json'), ('/typen.js', 'text/javascript')):
            with self.ask(path) as r:
                self.assertTrue(r.headers['Content-Type'].startswith(kind))
                self.assertTrue(r.read())
        for bad in ('/usb/kabel/nix', '/usb/nix/daten', '/usb/', '/usb/kabel/daten/x', '/logik/74HC00/gut/99', '/logik/74HC00/gut/x', '/logik/nix/gut/1', '/kopf/0/gut', '/kopf/16/gut', '/kopf/1/nix', '/beine/npn/BBE/gut', '/teil/nix/gut', '/teil/n_logik/x', '/modul/opv/LM358/7/gut', '/licht/glanz/9999', '/licht/glanz/x', '/muster/a/b/c/d', '/selbsttest/', '/quelle.py'):
            self.assertEqual(self.code(bad), 404)

    def test_operate_with_the_code(self):
        away = dict(Host='192.168.0.5:8088')         # wie ein Handy im WLAN
        wish = dict(part='led_rot', range='1k')

        def enter(code):
            r = urllib.request.Request(f'http://127.0.0.1:{self.port}/anmelden', code.encode(), away)
            with urllib.request.urlopen(r, timeout=5) as a:
                return json.load(a)['token']
        for path, data in (('/set', wish), ('/code', {}), ('/mcp', {}), ('/logik/74HC00/gut/2', None), ('/usb/kabel/daten', None)):
            self.assertEqual(self.code(path, data, **away), 403, path)
        with self.ask('/code', {}) as r:
            code = json.load(r)['code']
        first = enter(code)
        with self.assertRaises(urllib.error.HTTPError) as e:     # gilt nur einmal
            enter(code)
        e.exception.close()
        self.ask('/set', wish, **away, **{'X-Zugang': first}).close()
        for path in ('/code', '/mcp'):               # weitergeben und KI nur am Gerät selbst
            self.assertEqual(self.code(path, {}, **away, **{'X-Zugang': first}), 403)
        with self.ask('/code', {}) as r:
            second = enter(json.load(r)['code'])
        self.assertEqual(self.code('/set', wish, **away, **{'X-Zugang': first}), 403)     # der Neue löst ab
        self.ask('/set', wish, **away, **{'X-Zugang': second}).close()

    def state(self):
        with self.ask('/live') as v:
            return v.readline()[6:].decode()

    def test_class_guesses(self):
        away = dict(Host='192.168.0.5:8088')
        self.assertEqual(self.code('/quiz', dict(part='zener'), **away), 403)
        self.ask('/quiz', dict(part='zener')).close()
        hidden = self.state()
        for word in ('zener', 'Z-Diode 2'):              # die Lösung darf nirgends stehen, nur in der Auswahl
            self.assertNotIn(word, hidden.replace('"zener": "Z-Diode"', ''))
        self.assertIsNone(json.loads(hidden)['result'])
        self.ask('/ki', dict.fromkeys(ki.GROUPS, True)).close()
        self.assertIsNone(json.loads(self.mcp('tools/call', dict(name='status'))['result']['content'][0]['text'])['result'])
        for who, choice in (('handy-0001', 'led'), ('handy-0002', 'zener'), ('handy-0001', 'zener'), ('handy-0003', 'diode')):
            self.ask('/vote', dict(id=who, choice=choice), **away).close()
        for bad in (dict(id='x', choice='led'), dict(id='handy-0009', choice='npn'), dict(id=5, choice='led'), [], dict(id='handy-0009', choice=['led'])):
            self.assertEqual(self.code('/vote', bad, **away), 400)
        self.assertEqual(json.loads(self.state())['quiz']['count'], 3)
        self.assertNotIn('tally', json.loads(self.state())['quiz'])
        self.ask('/quiz', dict(solve=True)).close()
        q = json.loads(self.state())['quiz']
        self.assertEqual((q['answer'], q['tally']), ('zener', dict(zener=2, diode=1)))
        self.assertEqual(self.code('/vote', dict(id='handy-0004', choice='led')), 400)
        self.assertEqual(self.code('/quiz', dict(solve=True)), 400)
        self.ask('/set', dict(part='diode', range='1k')).close()
        self.assertNotIn('quiz', json.loads(self.state()))

    def test_wlan_and_head(self):
        real, start.own_address = start.own_address, lambda: '127.0.0.2'
        try:
            self.assertEqual(self.code('/wlan', dict(on=True), Host='192.168.0.5:8088'), 403)
            self.ask('/wlan', dict(on=True)).close()
            with urllib.request.urlopen(f'http://127.0.0.2:{self.port}/info', timeout=5) as r:
                seen = json.load(r)
            self.assertEqual((seen['teacher'], seen['wlan'], '127.0.0.2' in seen['address']), (False, 'an', True))
            self.ask('/wlan', dict(on=False)).close()
            with self.assertRaises(OSError):
                urllib.request.urlopen(f'http://127.0.0.2:{self.port}/info', timeout=2)
            start.own_address = lambda: '127.0.0.1'
            self.assertEqual(self.code('/wlan', dict(on=True)), 503)
        finally:
            start.own_address = real
        self.ask('/head', dict(head=5)).close()
        self.assertEqual(json.loads(self.state())['head'], 5)
        self.assertEqual(self.code('/head', dict(head=99)), 400)
        self.ask('/head', dict(head=None)).close()
        self.assertNotIn('head', json.loads(self.state()))

    def mcp(self, method, params=None, **headers):
        with self.ask('/mcp', dict(jsonrpc='2.0', id=7, method=method, params=params or {}), **headers) as r:
            return json.load(r)

    def test_mcp(self):
        self.assertEqual(self.mcp('initialize', dict(protocolVersion='2025-06-18'))['result']['protocolVersion'], '2025-06-18')
        self.assertEqual(self.mcp('initialize', dict(protocolVersion='1999'))['result']['protocolVersion'], ki.VERSIONS[0])
        self.assertEqual({t['name'] for t in self.mcp('tools/list')['result']['tools']}, set(ki.TOOLS))
        for name in ki.TOOLS:                        # nach dem Start ist nichts freigegeben
            self.assertTrue(self.mcp('tools/call', dict(name=name, arguments=dict(typ='74HC00') if name == 'chip_pruefen' else dict(text='x') if name == 'anzeigen' else dict(muster=1, pruefling=1) if name == 'vergleichen' else {}))['result']['isError'], name)
        self.assertEqual(self.code('/ki', dict(werte=True), Host='192.168.0.5:8088'), 403)
        self.assertEqual(self.code('/ki', dict(werte=True)), 400)
        self.ask('/ki', dict.fromkeys(ki.GROUPS, True)).close()
        self.ask('/set', dict(part='diode', range='1k')).close()
        read = lambda name, **a: json.loads(self.mcp('tools/call', dict(name=name, arguments=a))['result']['content'][0]['text'])
        self.assertEqual((read('status')['result']['kind'], read('status')['simulated']), ('diode', True))
        self.assertTrue(read('kennlinie')['points'])
        self.assertEqual(len(read('verlauf', anzahl=1)['messungen']), 1)
        self.assertTrue(self.mcp('tools/call', dict(name='verlauf', arguments=dict(anzahl=0)))['result']['isError'])
        now = read('status')
        self.assertTrue(self.mcp('tools/call', dict(name='messen'))['result']['isError'])      # ohne Gerät gibt es nichts vorzuschlagen
        self.assertEqual(read('vergleichen', muster=now['nr'], pruefling=now['nr'])['title'], 'Gut')
        self.ask('/set', dict(part='diode', range='10k')).close()      # dieselbe Diode, anderer Bereich: kein Urteil
        other = read('vergleichen', muster=now['nr'], pruefling=read('status')['nr'])
        self.assertEqual((other['title'], other['simulated']), ('Nicht direkt vergleichbar', True))
        self.assertTrue(read('anzeigen', text='Bitte Chip drehen')['angezeigt'])
        self.assertEqual(read('erkennen', aufdruck='SN74HC00N')['aufdruck']['types'], ['74HC00'])
        photo = self.mcp('tools/call', dict(name='foto'))['result']['content'][1]
        self.assertEqual((photo['mimeType'], photo['data'][:8]), ('image/png', 'iVBORw0K'))
        for name, args in (('messen', dict(messbereich='1')), ('chip_pruefen', {}), ('anzeigen', dict(text='x'*61)), ('verlauf', dict(anzahl=True)), ('status', dict(x=1)), ('vergleichen', dict(muster=1, pruefling=99999))):
            self.assertTrue(self.mcp('tools/call', dict(name=name, arguments=args))['result']['isError'], name)
        for name in (*ki.PLANNED, 'x', ['x']):               # Geplantes und Unbekanntes tut nichts
            self.assertIn('error', self.mcp('tools/call', dict(name=name)))
        self.assertIn('error', self.mcp('gibtsnicht'))
        with self.ask('/mcp', dict(jsonrpc='2.0', method='notifications/initialized')) as r:
            self.assertEqual(r.status, 202)
        self.assertEqual(self.code('/mcp'), 405)
        self.assertEqual(self.code('/mcp', {}, Host='192.168.0.5:8088'), 403)
        self.assertEqual(self.code('/mcp', {}, Origin='http://fremd.example'), 403)

    def test_only_the_teacher_sets(self):
        wish = dict(part='kurz', range='1k')
        self.assertEqual(self.code('/set', wish, Host='192.168.0.5:8088'), 403)
        self.assertEqual(self.code('/set', wish, Origin='http://fremd.example'), 403)
        self.assertEqual(self.code('/set', dict(part='gibtsnicht', range='1k')), 400)
        self.assertEqual(self.code('/../start.py'), 404)


if __name__ == '__main__':
    unittest.main()
