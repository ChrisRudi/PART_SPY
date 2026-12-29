"""python -m unittest"""
import json
import threading
import unittest
import urllib.error
import urllib.request

import auswertung
import geraet
import ki
import logik
import qr
import quelle
import start
import usb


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
        want = dict(offen='offen', kurz='kurz', widerstand='widerstand', diode='diode', led_rot='led', led_blau='led', zener='zener', kondensator='kondensator')
        for part in quelle.PARTS:
            for area in quelle.RANGES:
                self.assertEqual(auswertung.two_pins(quelle.measure(part, area), quelle.FREQ)['kind'], want[part], (part, area))

    def test_values(self):
        value = lambda part: auswertung.two_pins(quelle.measure(part, '1k'), quelle.FREQ)['fields'][0][1]
        self.assertEqual((value('widerstand'), value('kondensator')), ('1,00 kΩ', '1,00 µF'))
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
        for path, kind in (('/', 'text/html'), ('/stil.css', 'text/css'), ('/kennlinie.js', 'text/javascript'), ('/oberflaeche.js', 'text/javascript'), ('/belegung.json', 'application/json'), ('/usb/kabel/daten', 'application/json'), ('/logik/74HC00/gut/1', 'application/json')):
            with self.ask(path) as r:
                self.assertTrue(r.headers['Content-Type'].startswith(kind))
                self.assertTrue(r.read())
        for bad in ('/usb/kabel/nix', '/usb/nix/daten', '/usb/', '/usb/kabel/daten/x', '/logik/74HC00/gut/99', '/logik/74HC00/gut/x', '/logik/nix/gut/1', '/quelle.py'):
            self.assertEqual(self.code(bad), 404)

    def mcp(self, method, params=None, **headers):
        with self.ask('/mcp', dict(jsonrpc='2.0', id=7, method=method, params=params or {}), **headers) as r:
            return json.load(r)

    def test_mcp(self):
        self.assertEqual(self.mcp('initialize', dict(protocolVersion='2025-06-18'))['result']['protocolVersion'], '2025-06-18')
        self.assertEqual(self.mcp('initialize', dict(protocolVersion='1999'))['result']['protocolVersion'], ki.VERSIONS[0])
        self.assertEqual({t['name'] for t in self.mcp('tools/list')['result']['tools']}, set(ki.TOOLS))
        self.ask('/set', dict(part='diode', range='1k')).close()
        read = lambda name, **a: json.loads(self.mcp('tools/call', dict(name=name, arguments=a))['result']['content'][0]['text'])
        self.assertEqual((read('status')['result']['kind'], read('status')['simulated']), ('diode', True))
        self.assertTrue(read('kennlinie')['points'])
        self.assertEqual(len(read('verlauf', anzahl=1)['messungen']), 1)
        self.assertTrue(self.mcp('tools/call', dict(name='verlauf', arguments=dict(anzahl=0)))['result']['isError'])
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
