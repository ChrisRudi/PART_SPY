"""python -m unittest test_echt      Messen mit der nachgebauten Platine"""
import json
import math
import random
import re
import threading
import time
import unittest
import urllib.error
import urllib.request
import sys
import tempfile
from pathlib import Path

import bauteile
import display
import echt
import englisch
import farbringe
import geraet
import kennwerte
import ki
import logik
import messplatz
import nachbau
import schaltzeichen
import versuche
import spiel
import start
from nachbau import led, Chip, Jfet, Koppler, Mosfet, Nachbau, Regler, Relais, Speicher, Taster, Thyristor, Transistor, Viele, diode, widerstand


def tester(part=None, **more):
    board = Nachbau(part, **more)

    def ask(text):
        board.log.append(text)
        r = board.answer(text)[0]
        if 'fehler' in r:
            raise echt.Trouble(r['fehler'])
        return r
    return echt.Tester(ask), board


class Case(unittest.TestCase):
    def auto(self, part):
        t, board = tester(part)
        r = t.auto()
        self.assertTrue(board.quiet, 'nach der Messung muss alles aus sein')
        return r

    def near(self, got, want, part=.03):
        self.assertLess(abs(got/want-1), part, (got, want))


class TwoLegs(Case):
    def test_resistors(self):
        for ohm in (10, 470, 4700, 47e3, 470e3):
            r = self.auto(widerstand(5, 9, ohm))
            self.assertEqual(r['title'], 'Widerstand', ohm)
            self.near(r['result']['value'], ohm)

    def test_diodes(self):
        r = self.auto(diode(11, 7))
        self.assertEqual((r['title'], r['pins']), ('Diode', {11: 'Anode', 7: 'Kathode'}))
        self.assertEqual(self.auto(diode(3, 20, 1e-18, 1.9))['title'], 'LED')
        self.assertEqual(self.auto(diode(3, 4, 2e-7, 1.05))['title'], 'Schottky-Diode')
        self.assertEqual(self.auto(diode(1, 2, breakdown=2.4))['title'], 'Z-Diode')

    def test_capacitors(self):
        for farad in (22e-9, 1e-6, 47e-6):
            r = self.auto(Speicher(3, 5, farad=farad))
            self.assertEqual(r['title'], 'Kondensator', farad)
            self.near(r['result']['value'], farad, .05)

    def test_small_capacitor_by_hand(self):
        t, _ = tester(Speicher(3, 5, farad=1e-9))
        r = t.show_two(3, 5)
        self.near(r['result']['value'], 1e-9, .08)

    def test_coils(self):
        for henry, wire in ((1e-3, 2), (10e-3, 12), (.1, 60)):
            r = self.auto(Speicher(3, 5, henry=henry, ohm=wire))
            self.assertEqual(r['title'], 'Spule', henry)
            self.near(r['result']['value'], henry, .06)

    def test_losses(self):
        """Güte, Verlustfaktor, Wechselstromwiderstand und Winkel. Was das Gerät nicht unterscheiden kann, steht als Grenze da"""
        def seen(part, freq):
            t, board = tester(part)
            rows = {n: v for n, _, v in t.show_two(3, 5, None, freq)['rows']}
            self.assertTrue(board.quiet)
            return rows
        coil = seen(Speicher(3, 5, henry=10e-3, ohm=12), 1000)
        self.assertEqual((coil['Q'], coil['φ']), ('5,2', '79°'))
        self.near(float(coil['Z'].split()[0].replace(',', '.')), 63.97, .02)
        self.assertEqual(seen(Speicher(3, 5, farad=1e-6, ohm=20), 1000)['D'], '0,13')
        clean = seen(Speicher(3, 5, farad=1e-6, ohm=.01), 1000)
        self.assertEqual((clean['D'][0], clean['φ']), ('<', '≈ −90°'))
        self.assertNotIn('ESR', clean)

    def test_big_resistor_is_no_coil(self):
        """Der leere Sockel streut nicht überall gleich, daraus darf kein Bauteil werden"""
        usual = nachbau.BESIDE
        try:
            for ready in (False, True):
                for there in (0, 20e-12, 38e-12, 80e-12):
                    t, board = tester()
                    if ready:
                        self.assertEqual(t.selftest()['signal'], 'ok')
                    nachbau.BESIDE = there
                    self.assertEqual(t.show_two(3, 5)['title'], 'Kein Durchgang', (ready, there))
                    for ohm in (100e3, 1e6, 4.7e6):
                        board.part = widerstand(3, 5, ohm)
                        self.assertEqual(t.show_two(3, 5)['title'], 'Widerstand', (ready, there, ohm))
                    nachbau.BESIDE = usual
        finally:
            nachbau.BESIDE = usual

    def test_all_frequencies(self):
        t, board = tester(Speicher(3, 5, farad=1e-6))
        r = t.course(3, 5)
        self.assertEqual((r['title'], len(r['rows']), len(r['charts'][0]['lines'][0]['points'])), ('Kondensator', 7, 7))
        self.assertTrue(board.quiet)
        board.part = widerstand(3, 5, 1000)
        self.assertEqual(t.course(3, 5)['title'], 'Widerstand')

    def test_leads_are_taken_off(self):
        t, board = tester()
        self.assertEqual(t.shorted(3, 5)['signal'], 'teil')
        board.part = widerstand(3, 5, .3)
        self.near(float(t.shorted(3, 5)['rows'][0][2].split()[0]), 300)
        board.part = widerstand(3, 5, 5.3)
        self.near(t.show_two(3, 5)['result']['value'], 5, .01)
        board.part = widerstand(3, 6, 5.3)           # andere Kontakte, andere Leitungen
        self.near(t.show_two(3, 6)['result']['value'], 5.3, .01)

    def test_calibration_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            store = Path(d)/'abgleich.json'
            t = echt.Tester(tester()[0].ask, store)
            t.selftest()
            self.assertAlmostEqual(echt.Tester(t.ask, store).stray, nachbau.BESIDE, delta=5e-12)
            store.write_text('{"abstand": 0, "streu": 1}')
            self.assertIsNone(echt.Tester(t.ask, store).stray)

    def test_nothing_and_short(self):
        self.assertEqual(self.auto(None)['title'], 'Kein Bauteil gefunden')
        self.assertEqual(self.auto(widerstand(5, 9, .1))['title'], 'Durchgang')


class Quick(unittest.TestCase):
    """Nachgestellt werden nur Punkte, die noch nicht stimmen. Sonst dauert ein Transistor am Gerät fast zehn Sekunden"""

    def test_transistor_does_not_dawdle(self):
        for sign, most, title in ((1, 800, 'Transistor NPN'), (-1, 1200, 'Transistor PNP')):
            t, board = tester(Transistor(6, 5, 7, 280, sign))
            self.assertEqual(t.auto()['title'], title)
            self.assertLess(sum(x.count(',')-x.split()[4].count(',')+1 for x in board.log if x.startswith('folge')), most, title)

    def test_high_gain_has_all_curves(self):
        for sign in (1, -1):
            t, _ = tester(Transistor(10, 9, 11, 800, sign))
            field = t.bipolar(10, 9, 11, sign)
            self.assertGreaterEqual(len(field), 12)


class Edges(Case):
    """Ränder, an denen die Suche einmal falsch lag, siehe Messbericht"""
    def auto(self, part):
        r = super().auto(part)
        self.assertEqual([x for x in (r['title'], *(x for n, _, v in r['rows'] for x in (n, v)), *r['pins'].values()) if englisch.find(x) is None], [])
        return r

    def test_big_coils(self):
        """Der Strom steigt langsam: kein MOSFET und kein Absturz"""
        for henry in (.33, .47, 1, 1.5, 2.2, 4.7, 10, 100):
            with self.subTest(henry):
                r = self.auto(Speicher(3, 5, henry=henry, ohm=200*math.sqrt(henry)))
                self.assertEqual(r['title'], 'Spule')
                self.assertLess(abs(r['result']['value']/henry-1), .02)

    def test_big_resistors(self):
        """Rauschen ist keine Spule"""
        for seed in range(1, 21):
            t, _ = tester(widerstand(3, 5, 4.7e6), seed=seed)
            r = t.show_two(3, 5)
            self.assertEqual(r['title'], 'Widerstand', seed)
            self.assertLess(abs(r['result']['value']/4.7e6-1), .05)

    def test_gain(self):
        """Nach dem Selbsttest: Bei 1 µA in die Basis zählt schon der Versatz der Steuerleitung von 1,5 mV"""
        for gain in (10, 20, 1000, 1500, 3000, 6000):
            for sign, (b, c, e) in ((1, (5, 6, 7)), (-1, (5, 6, 7)), (1, (10, 9, 11))):
                with self.subTest(gain=gain, sign=sign, base=b):
                    t, board = tester()
                    t.selftest()
                    board.part = Transistor(b, c, e, gain, sign)
                    r = t.auto()
                    self.assertEqual((r['title'], r['pins'][b], r['pins'][c]), ('Transistor NPN' if sign > 0 else 'Transistor PNP', 'Basis', 'Kollektor'))
                    self.assertLess(abs(float(dict(row[::2] for row in r['rows'])['hFE'].split()[0])/gain-1), .1)
        self.assertEqual(self.auto(Transistor(5, 6, 7, gain=5))['title'], 'Transistor NPN, verstärkt kaum')
        self.assertIn('Doppeldiode', self.auto(Viele(diode(5, 6), diode(5, 7)))['title'])

    def test_high_threshold(self):
        """4,1 V am Gate reichen nicht, 5 V schon"""
        for part, name in ((nachbau.Mosfet(5, 6, 7, 4.5), 'MOSFET N-Kanal'), (nachbau.Mosfet(4, 5, 6, 4), 'MOSFET N-Kanal'), (nachbau.Mosfet(8, 9, 10, 4.4, sign=-1), 'MOSFET P-Kanal')):
            r = self.auto(part)
            self.assertEqual((r['title'], [r['pins'][k] for k in part.pins]), (name, ['Gate', 'Drain', 'Source']))
        self.assertEqual(self.auto(diode(7, 11))['title'], 'Diode')

    def test_blue_led(self):
        for volt in (3.2, 3.5, 3.8):
            self.assertEqual(self.auto(nachbau.led(7, 11, volt))['title'], 'LED', volt)

    def test_zener_volts(self):
        """Der Spannungsabfall an den Schaltern im Rückweg zählt nicht mit"""
        t, board = tester(diode(1, 2, breakdown=12))
        board.pressed = True
        r = t.auto()
        volt = float(dict(row[::2] for row in r['rows'])['UZ'].split()[0].replace(',', '.'))
        self.assertAlmostEqual(volt, 12+.05*math.log(5e-3/1e-6), delta=.1)


class Trials(Case):
    def test_relay_misses_count(self):
        """Auch der Durchgang für das Bild zählt"""
        for misses in (1, 2, 4):
            _, rows = self.go(Relais(7, 8, 11, 12, 13, misses=misses), versuche.relay)
            self.assertEqual(rows['Aussetzer'], f'{misses} von 20')
        self.assertEqual(self.go(Relais(7, 8, 11, 12, 13, ohm=50), versuche.relay)[0]['title'], 'Relais in Ordnung')

    def test_long_bounce(self):
        """Am Ende des Bildes noch offen: keine negative Zeit"""
        r, rows = self.go(Taster(5, 9, (30, 30)), lambda t: versuche.bounce(t, 5, 9))
        self.assertEqual(r['title'], 'Taster prellt')
        self.assertTrue(rows['Prellen'].startswith('länger als 30 ms'))
        self.assertNotIn('-', rows['Entprellt'])
        self.assertIsNotNone(englisch.find(rows['Prellen']))

    """Versuche mit Zeit, siehe versuche.py"""
    def go(self, part, work):
        t, board = tester(part)
        r = work(t)
        self.assertTrue(board.quiet, 'nach dem Versuch muss alles aus sein')
        return r, {n: v for n, _, v in r['rows']}

    def test_charge(self):
        for farad in (33e-9, 1e-6, 100e-6, 1e-3):
            r, rows = self.go(Speicher(3, 5, farad=farad), lambda t: versuche.charge(t, 3, 5))
            self.assertEqual((r['signal'], len(r['charts'])), ('ok', 2), farad)
            volt = r['charts'][0]['lines'][0]['points']
            self.near(max(v for _, v in volt), 4.1, .02)
            self.assertLess(volt[-1][1], .1)
        self.assertEqual(self.go(widerstand(3, 5, 1000), lambda t: versuche.charge(t, 3, 5))[0]['title'], 'Kein Kondensator')
        self.assertEqual(self.go(Speicher(3, 5, farad=1e-9), lambda t: versuche.charge(t, 3, 5))[0]['signal'], 'teil')

    def test_button_bounces(self):
        r, rows = self.go(Taster(5, 9), lambda t: versuche.bounce(t, 5, 9))
        self.assertEqual((rows['Prellen'], rows['Flanken']), ('3,2 ms', '4 statt 1'))
        self.assertEqual([x['name'] for x in r['charts'][0]['lines']], ['Finger', 'Kontakt', 'ruhig'])
        r, rows = self.go(Taster(5, 9, ()), lambda t: versuche.bounce(t, 5, 9))
        self.assertEqual(r['title'], 'Taster prellt nicht')
        self.assertEqual(self.go(None, lambda t: versuche.bounce(t, 5, 9))[0]['title'], 'Kein Druck erkannt')

    def test_settled(self):
        self.assertEqual(versuche.settled([0, 1, 0, 1, 1, 1, 1], 1, 3), [0, 0, 0, 0, 0, 1, 1])
        self.assertEqual(versuche.settled([1, 0, 1, 1], 1, 2), [1, 1, 1, 1])

    def test_relay(self):
        for pins in ((7, 8, 11, 12, 13), (8, 7, 13, 11, 12), (28, 5, 6, 30, 2)):
            r, rows = self.go(Relais(*pins), versuche.relay)
            self.assertEqual((r['title'], [k for k, n in r['pins'].items() if n in ('COM', 'Öffner', 'Schließer')]), ('Relais in Ordnung', list(pins[2:])), pins)
            self.assertEqual((rows['Anziehen'], rows['Abfallen'], rows['Aussetzer']), ('5,2 ms, prellt 1,3 ms', '3,1 ms, prellt 2,2 ms', '0 von 20'))
        self.assertEqual(self.go(Relais(7, 8, 11, 12, 13, misses=4), versuche.relay)[0]['signal'], 'defekt')

    def test_relay_only_where_it_is_safe(self):
        """Zu viel Strom oder ein Kontakt ohne Schutzdiode zu 5 V: Die Spule bekommt nie Spannung"""
        for part in (Relais(7, 8, 11, 12, 13, ohm=30), Relais(3, 2, 11, 12, 13), Relais(11, 12, 7, 8, 9), None, widerstand(7, 8, 70)):
            t, board = tester(part)
            self.assertEqual(versuche.relay(t)['signal'], 'teil')
            self.assertFalse([x for x in board.log if 'volt=50' in x])
        t, board = tester(Relais(7, 8, 11, 12, 13))
        t.put(volt=50, plus={3}, minus={2})
        self.assertRaises(echt.Trouble, t.ask, 'zeit 64 1 0 0 0:m0')

    def test_led_gets_warm(self):
        r, rows = self.go(led(11, 7), lambda t: versuche.warming(t, 7, 11, 2.))
        self.assertEqual((r['pins'], rows['Erwärmung'].split(' mit')[0]), ({11: 'Anode', 7: 'Kathode'}, 'rund 12 °C'))
        self.assertNotIn('Erwärmung', self.go(led(11, 7), lambda t: versuche.warming(t, 7, 11))[1])      # ohne Datenblatt keine Grad
        self.assertEqual(self.go(widerstand(7, 11, 500), lambda t: versuche.warming(t, 7, 11))[0]['title'], 'Keine Diode gefunden')

    def test_coupler_curve(self):
        for pins in ((5, 6, 28, 27), (6, 5, 27, 28)):
            r, rows = self.go(Koppler(*pins), versuche.transfer)
            if r['signal'] == 'ok':
                self.near(float(rows['Größte CTR'].split()[0]), 80, .06)
                self.assertGreater(len(r['charts'][0]['lines'][0]['points']), 10)
            else:
                self.assertEqual(r['title'], 'Hier nicht messbar')

    def test_pairs(self):
        t, board = tester()
        for gain in (200, 280, 283, 150):
            board.part = Transistor(6, 5, 7, gain)
            r = versuche.pair(t)
        rows = {n: v for n, _, v in r['rows']}
        self.assertEqual(rows['Bestes Paar'], 'Nr. 2 und Nr. 3')
        board.part = Transistor(6, 5, 7, 150, -1)    # andere Art zählt nicht als Paar
        self.assertEqual({n: v for n, _, v in versuche.pair(t)['rows']}['Bestes Paar'], 'Nr. 2 und Nr. 3')
        versuche.pair(t, True)
        self.assertEqual(t.known, [])

    def test_texts_and_pages(self):
        """Jeder Versuch passt aufs Display und ist auf Englisch da"""
        have = set(json.loads((Path(__file__).resolve().parent/'schrift.json').read_text(encoding='utf-8'))['zeichen'])
        for part, work in ((Speicher(3, 5, farad=1e-6), lambda t: versuche.charge(t, 3, 5)), (Taster(5, 9), lambda t: versuche.bounce(t, 5, 9)), (Relais(7, 8, 11, 12, 13), versuche.relay),
                           (Relais(7, 8, 11, 12, 13, misses=30), versuche.relay), (led(11, 7), lambda t: versuche.warming(t, 7, 11)), (led(11, 7), lambda t: versuche.warming(t, 7, 11, 2.)), (None, versuche.relay), (None, versuche.transfer),
                           (Koppler(5, 6, 28, 27), versuche.transfer), (Transistor(6, 5, 7, 200), versuche.pair), (None, lambda t: versuche.bounce(t, 5, 9)), (Relais(7, 8, 11, 12, 13, ohm=30), versuche.relay)):
            r = self.go(part, work)[0]
            self.assertLessEqual(set(''.join(''.join(p) for p in display.pages(r))), have)
            for text in [r['title'], *(x for n, _, v in r['rows'] for x in (n, v)), *r['pins'].values(), *(c['title'] for c in r['charts']), *(x['name'] for c in r['charts'] for x in c['lines'])]:
                if re.search('[A-Za-zÄÖÜäöü]{4}', text):
                    self.assertIsNotNone(englisch.find(text), text)


class ThreeLegs(Case):
    def test_transistors_in_every_order(self):
        for pins in ((5, 6, 7), (6, 7, 5), (7, 5, 6)):
            for sign, name, gain in ((1, 'NPN', 280), (-1, 'PNP', 160)):
                r = self.auto(Transistor(*pins, gain, sign))
                self.assertEqual((r['title'], r['pins']), ('Transistor '+name, dict(zip(pins, ('Basis', 'Kollektor', 'Emitter')))))
                self.near(float(r['rows'][0][2].split()[0]), gain, .1)
                self.assertEqual(r['shown'], [5, 10, 15, 20, 25])

    def test_mosfets(self):
        for sign, name, start in ((1, 'N', 2.1), (-1, 'P', 1.9)):
            r = self.auto(Mosfet(8, 9, 10, start, .4, sign))
            self.assertEqual((r['title'], r['pins']), (f'MOSFET {name}-Kanal', {8: 'Gate', 9: 'Drain', 10: 'Source'}))
            seen = float(re.search(r'[\d,]+', dict((a, c) for a, _, c in r['rows'])['UGS(th)'])[0].replace(',', '.'))
            self.assertLess(abs(seen-start), .15)
            self.assertTrue(r['charts'][0]['lines'])
            self.assertTrue(float(re.search(r'UGS −?([\d,]+) V', r['rows'][1][2])[1].replace(',', '.')) >= 3.2)      # Source liegt fest

    def test_standard_mosfet_is_not_open_at_low_gate(self):
        rows = dict((a, c) for a, _, c in self.auto(Mosfet(8, 9, 10, 3.6, .4))['rows'])
        self.assertTrue(rows['Logikpegel'].startswith('nein'))

    def test_jfet(self):
        r = self.auto(Jfet(5, 6, 7))
        self.assertEqual(r['title'], 'JFET N-Kanal')
        text = dict((a, c) for a, _, c in r['rows'])
        self.near(float(text['IDSS'].split()[0].replace(',', '.')), 5.9, .15)
        self.assertIn(text['UGS(off)'], ('ca. −2,4 V', 'ca. −2,5 V', 'ca. −2,6 V'))

    def test_thyristor(self):
        r = self.auto(Thyristor(11, 10, 9))
        self.assertEqual((r['title'], r['pins']), ('Thyristor', {11: 'Gate', 10: 'Anode', 9: 'Kathode'}))

    def test_pot_and_bridge(self):
        r = self.auto(Viele(widerstand(12, 13, 3000), widerstand(13, 14, 7000)))
        self.assertEqual((r['title'], r['pins'][13]), ('Potentiometer', 'Schleifer'))
        d = lambda a, k: diode(a, k, 1e-12, 1)
        r = self.auto(Viele(d(4, 2), d(4, 3), d(2, 1), d(3, 1)))
        self.assertEqual((r['title'], r['pins'][1], r['pins'][4]), ('Brückengleichrichter', '+', '−'))


class More(Case):
    """Weitere Arten aus arten.py"""
    def kind(self, part, title, pins=None, signal='ok'):
        t, board = tester(part)
        r = t.auto()
        self.assertEqual((r['signal'], r['title']), (signal, title), r['rows'])
        self.assertTrue(board.quiet and not board.light, 'nach der Messung muss alles aus sein, auch das Licht')
        if pins:
            self.assertEqual({k: r['pins'][k] for k in pins}, pins)
        return {n: x for n, _, x in r['rows']}

    def test_diodes(self):
        self.kind(diode(7, 11, 1e-7, 1.05), 'Schottky-Diode', {7: 'Anode', 11: 'Kathode'})
        self.kind(nachbau.PARTS['Germaniumdiode an 7 und 11'](), 'Germaniumdiode')
        self.kind(nachbau.fotodiode(5, 9), 'Fotodiode', {5: 'Anode'})
        self.kind(led(5, 9, 1.2), 'Infrarot-LED')
        self.kind(nachbau.Zwei(5, 6, lambda u: 2.5e-9*(nachbau.grow(u/1.75/nachbau.VT)-1)-1e-6*nachbau.grow((-u-2.49)/.001)), 'Spannungsreferenz', {5: 'Anode', 6: 'Kathode'})
        self.kind(Viele(led(5, 6, 1.9), led(6, 5, 2.2)), 'Zweifarbige LED')
        self.kind(Viele(diode(5, 6), diode(6, 5)), 'Zwei Dioden, gegenparallel')

    def test_common_leg(self):
        self.kind(Viele(diode(5, 6), diode(7, 6)), 'Doppeldiode, gemeinsame Kathode', {6: 'Kathode'})
        self.kind(Viele(diode(6, 5), diode(6, 7)), 'Doppeldiode, gemeinsame Anode', {6: 'Anode'})
        for a, m, k in ((5, 6, 7), (7, 5, 6), (1, 2, 3)):      # an Kontakt 1 bis 3 sieht das fast wie ein Spannungsregler aus
            self.kind(Viele(diode(a, m), diode(m, k)), 'Doppeldiode, in Reihe', {a: 'Anode', m: 'Mitte', k: 'Kathode'})
        self.kind(Viele(led(5, 6, 1.9), led(7, 6, 2.2)), 'Zweifarbige LED, gemeinsame Kathode')
        self.kind(Viele(led(6, 5, 2.7), led(6, 7, 1.9), led(6, 8, 2.75)), 'RGB-LED, gemeinsame Anode', {7: 'Rot', 6: 'Anode'})

    def test_displays(self):
        legs = 1, 2, 4, 5, 28, 29, 31, 32
        for turn, side in ((lambda a, b: led(a, b), 'Kathode'), (lambda a, b: led(b, a), 'Anode')):
            rows = self.kind(Viele(*(turn(k, 3) for k in legs), widerstand(3, 30, .1)), '7-Segment-Anzeige', {29: 'a', 3: 'gemein', 30: 'gemein'})
            self.assertEqual(rows['Gemeinsam'], side)
        self.kind(Viele(*(led(k, 3) for k in legs if k != 28), widerstand(3, 30, .1)), 'Segment b bleibt dunkel', signal='teil')
        rows = self.kind(Viele(*(led(a, k) for a in range(1, 9) for k in (27, 28) if (a, k) != (2, 28))), 'LED-Matrix 8 × 2', signal='teil')
        self.assertIn('2 → 28', rows['Hinweis'])

    def test_rectifier_faults(self):
        whole = [(4, 2), (4, 3), (2, 1), (3, 1)]
        for bad in whole:
            self.assertIn('offen', self.kind(Viele(*(diode(*w) for w in whole if w != bad)), 'Gleichrichter defekt', signal='defekt')['Hinweis'])
            self.assertIn('durchlegiert', self.kind(Viele(*(diode(*w) for w in whole), widerstand(*bad, .5)), 'Gleichrichter defekt', signal='defekt')['Hinweis'])

    def test_networks(self):
        self.kind(Viele(*(widerstand(9, k, 10e3) for k in range(1, 9))), 'Netzwerk 8 × 9,95 kΩ', {9: 'gemein'})
        self.kind(Viele(*(widerstand(k, 33-k, 10e3) for k in (5, 6, 7, 8))), 'Netzwerk 4 × 9,95 kΩ, einzeln')
        self.kind(Viele(widerstand(5, 7, 1000), diode(8, 10)), '2 einzelne Bauteile')

    def test_transistors_with_resistors(self):
        for order in ((5, 6, 7), (6, 7, 5), (7, 5, 6)):
            pins = dict(zip(order, ('Basis', 'Kollektor', 'Emitter')))
            for sign, name in ((1, 'NPN'), (-1, 'PNP')):
                self.kind(nachbau.darlington(*order, sign), 'Darlington '+name, pins)
                self.kind(nachbau.darlington(*order, sign, True), 'Darlington '+name, pins)
                for first, second in ((4.7e3, 4.7e3), (10e3, 10e3), (47e3, 47e3), (2.2e3, 47e3)):
                    rows = self.kind(nachbau.digital(*order, first, second, sign), 'Digitaltransistor '+name, pins)
                    self.near(float(rows['R1'].split()[1].replace(',', '.'))*1e3, first, .3)
                rows = self.kind(Transistor(*order, 90, sign, 80, 3e-7), f'Transistor {name}, Germanium', pins)
                self.near(float(rows['hFE'].split()[0]), 90, .15)

    def test_field_effect(self):
        for order in ((5, 6, 7), (6, 7, 5)):
            rows = self.kind(Jfet(*order, 3e-3, 1.8, -1), 'JFET P-Kanal', {order[0]: 'Gate'})
            self.assertRegex(rows['UGS(off)'], r'^ca\. 1,[789] V$')
            self.kind(Mosfet(*order, -2, .001), 'MOSFET N-Kanal, selbstleitend', dict(zip(order, ('Gate', 'Drain', 'Source'))))
            self.kind(nachbau.igbt(*order), 'IGBT', dict(zip(order, ('Gate', 'Kollektor', 'Emitter'))))
        for volt, name in ((2.495, 'TL431'), (1.24, 'TLV431')):
            rows = self.kind(nachbau.Referenz(5, 6, 7, volt), f'Einstellbare Referenz, wie {name}', {5: 'Referenz', 6: 'Anode', 7: 'Kathode'})
            self.near(float(rows['UREF'].split()[0].replace(',', '.')), volt, .01)

    def test_light(self):
        self.kind(nachbau.ldr(5, 9), 'Fotowiderstand')
        self.kind(nachbau.fototransistor(5, 6), 'Fototransistor', {5: 'Kollektor', 6: 'Emitter'})
        rows = self.kind(nachbau.Koppler(5, 6, 28, 27), 'Optokoppler', {5: 'Anode', 6: 'Kathode', 28: 'Kollektor', 27: 'Emitter'})
        self.assertTrue(rows['CTR'].startswith('80 %'))
        self.kind(Viele(nachbau.Koppler(5, 6, 27, 28), Transistor(26, 27, 28, 100)), 'Optokoppler', {26: 'Basis', 27: 'Kollektor'})


class Rings(Case):
    """Farbringe aus gezeichneten Farben, siehe farbringe.py"""
    def rows(self, part):
        t, board = tester(part)
        r = t.auto()
        self.assertTrue(board.quiet and not board.light)
        return r['signal'], {n: x for n, _, x in r['rows']}

    def test_reads_or_stays_silent(self):
        good = total = 0
        for v in farbringe.E24[::3]:
            for m in (0, 2, 4):
                for rings, value in (((v//10, v % 10, m, 10), v*10**m), ((v//10, v % 10, 0, m, 1), v*10*10**m)):
                    t, _ = tester(widerstand(5, 9, value, rings), seed=v)
                    seen = farbringe.look(t, 5, 9, value*2.7)
                    total += 1
                    if seen:
                        good += 1
                        self.near(seen['value'], value, .001)
        self.assertGreater(good, .8*total)

    def test_compare(self):
        signal, rows = self.rows(widerstand(5, 9, 4700, (4, 7, 2, 10)))
        self.assertEqual((signal, rows['Farbringe']), ('ok', 'Gelb, Violett, Rot, Gold'))
        signal, rows = self.rows(widerstand(5, 28, 9100, (4, 7, 2, 10)))
        self.assertEqual(signal, 'teil')
        self.assertIn('passen nicht zusammen', rows['Hinweis'])
        for warm in (7300, 14000):
            signal, rows = self.rows(widerstand(5, 6, warm, (1, 0, 3)))
            self.assertIn('NTC', rows['Hinweis'])
            self.assertTrue(rows['RN'].startswith('10,0 kΩ'))

    def test_without_rings_or_camera(self):
        self.assertEqual(self.rows(widerstand(5, 9, 4700))[1].keys(), {'R'})
        t, board = tester(widerstand(5, 9, 4700, (4, 7, 2, 10)))
        board.do_farben = lambda *n: dict(fehler='Die Kamera liefert kein Bild')
        self.assertEqual([x[0] for x in t.auto()['rows']], ['R'])
        self.assertFalse(board.light)

    def test_every_line_stays_in_the_picture(self):
        for a in range(1, 33):
            for b in range(a+1, 33):
                for turned in (False, True):
                    x, y, x2, y2 = farbringe.line(a, b, turned)
                    self.assertTrue(20 < min(x, x2) and max(x, x2) < 620 and 20 < min(y, y2) and max(y, y2) < 460)


class Chips(Case):
    def test_all_types(self):
        for kind in logik.TYPES:
            place = next(p for p in logik.PLACES if logik.fits(kind, p))
            t, board = tester(Chip(kind, place))
            r = t.logic(kind, place)
            self.assertEqual((r['title'], r['simulated']), ('Chip in Ordnung', False), kind)
            self.assertTrue(board.quiet)

    def test_chip_faults_without_a_choice(self):
        for sample, title in (('ausgang', 'Fehler an Pin 11'), ('eingang', 'Fehler an Pin 12'), ('kurz', 'Chip defekt')):
            t, board = tester(Chip('74HC00', 2, sample))
            self.assertEqual(t.auto()['title'], title)
            self.assertTrue(board.quiet)

    def test_chip_in_the_wrong_place(self):
        ways = lambda chip, plus, minus: {(minus, k) for k in chip}|{(k, plus) for k in chip}
        pins = [logik.contact(p, 2) for p in range(1, 15)]
        t, board = tester()
        r = t.chip(sorted(pins), {w for w in ways(pins, logik.contact(7, 2), logik.contact(14, 2)) if w[0] != w[1]})
        self.assertEqual(r['title'], 'Bitte Chip umdrehen')
        place = next(p for p in logik.PLACES if not logik.powered(p))
        pins = [logik.contact(p, place) for p in range(1, 15)]
        r = t.chip(sorted(pins), {w for w in ways(pins, logik.contact(14, place), logik.contact(7, place)) if w[0] != w[1]})
        self.assertIn('stecken', r['title'])
        self.assertFalse([x for x in board.log if 'volt' in x])      # in beiden Fällen blieb die Versorgung aus

    def test_faults(self):
        for sample, title in (('ausgang', 'Fehler an Pin'), ('kurz', 'Chip defekt'), ('falsch', 'Falsch beschriftet')):
            t, board = tester(Chip('74HC00', 2, sample))
            self.assertTrue(t.logic('74HC00', 2)['title'].startswith(title), sample)
            self.assertTrue(board.quiet)


class Find0(Case):
    part = 0

    def test_type_is_found(self):
        """Ohne Auswahl: Jeder Typ wird an seinem Verhalten erkannt, und nie treibt das Gerät gegen einen Ausgang"""
        for kind, (_, gates, _) in list(logik.TYPES.items())[self.part::3]:
            place = next(p for p in logik.PLACES if logik.fits(kind, p))
            t, board = tester(Chip(kind, place))
            r = t.auto()
            self.assertEqual(r['title'], 'Chip in Ordnung', kind)
            self.assertIn(kind, r['rows'][0][2].split(' oder '))
            outs, line = {logik.contact(out, place) for _, out in gates}, {}
            for text in board.log:
                if text.startswith('stelle'):
                    line = dict(x.split('=') for x in text.split()[1:])
                    driven = {k for name in ('dig', 'plus', 'minus') for k in range(1, 33) if int(line.get(name, '0'), 16) >> k-1 & 1}
                    weak = {int(line.get(name, 0)) for name in 'abd'} if line.get('bereich') != '3' else set()
                    self.assertFalse(outs & driven, (kind, text))
                    if 'dig' in line:                # beim Prüfen auch nicht über die Messleitungen
                        self.assertFalse(outs & weak, (kind, text))
            self.assertTrue(board.quiet)


class Find1(Find0):
    part = 1


class Find2(Find0):
    part = 2


class High(Case):
    def test_only_with_the_button(self):
        t, board = tester(diode(1, 2, breakdown=11.6))
        with self.assertRaisesRegex(echt.Trouble, 'Taste'):
            t.high(1, 2)
        self.assertTrue(board.quiet)
        board.press()
        r = t.high(1, 2)
        self.assertEqual(r['title'], 'Z-Diode')
        self.assertTrue(board.quiet)

    def test_short_is_reported(self):
        """Kurzschluss am Eingang: So tief misst der Strommesser nicht richtig, das darf kein Ergebnis werden"""
        t, board = tester(widerstand(1, 2, 1))
        board.press()
        with self.assertRaisesRegex(echt.Trouble, 'JP1'):
            t.regulator(1, 2, 3)
        self.assertTrue(board.quiet)

    def test_happens_by_itself(self):
        """Passt das Bauteil, misst die Taste gleich bis 36 V mit"""
        def auto(part, press=True):
            t, board = tester(part)
            if press:
                board.press()
            r = t.auto()
            self.assertTrue(board.quiet)
            return r, any('hv=' in x for x in board.log if x.startswith('stelle')), board
        for a, k in ((1, 2), (2, 1)):
            self.assertEqual(auto(diode(a, k, breakdown=11.6))[0]['title'], 'Z-Diode')
            self.assertRegex(auto(diode(a, k))[0]['rows'][-1][2], '^> 3[45] V$')
        r, _, _ = auto(diode(1, 2), press=False)       # ohne Taste bleibt es beim normalen Ergebnis
        self.assertEqual((r['title'], r['rows'][-1][0]), ('Diode', 'Hinweis'))
        for part in (diode(1, 2, 1e-18, 1.9), diode(1, 2, 2e-7, 1.05), Transistor(2, 1, 3), Viele(widerstand(1, 2, 300), widerstand(2, 3, 700)), Viele(diode(2, 1), diode(1, 3))):
            self.assertFalse(auto(part)[1])           # LED, Schottky, Transistor, Poti, zwei Dioden: nie

    def test_regulator_by_itself(self):
        for pins in ((1, 2, 3), (3, 2, 1), (4, 3, 2)):
            for volt, most in ((3.3, 6), (5., 35), (12., 35)):
                t, board = tester(Regler(*pins, volt, 1.1 if volt < 4 else 2))
                board.press()
                r = t.auto()
                self.assertEqual((r['title'], r['pins'][pins[0]]), (f"Spannungsregler {echt.de(volt, 1).replace(',0', '')} V", 'Eingang'))
                self.assertLessEqual(max(int(x.split()[2]) for x in board.log if x.startswith('hv ')), most*1000)
                self.assertTrue(board.quiet)

    def test_wrong_contacts(self):
        t, board = tester()
        board.press()
        for way in ((5, 6), (1, 1), (0, 2)):
            with self.assertRaises(echt.Trouble):
                t.high(*way)
        with self.assertRaises(echt.Trouble):
            t.regulator(1, 4, 3)

    def test_regulators(self):
        for volt, broken, title in ((5., 0, 'Spannungsregler 5 V'), (12., 0, 'Spannungsregler 12 V'), (12., 1, 'Regelt nicht')):
            t, board = tester(Regler(1, 2, 3, volt, broken=broken))
            board.press()
            self.assertEqual(t.regulator(1, 2, 3)['title'], title)
            self.assertTrue(board.quiet)


class Judge(Case):
    """Nur behaupten, was gemessen ist"""
    def high(self, part, a, b):
        t, board = tester(part)
        board.press()
        return t.high(a, b), any(x.startswith('hv ') for x in board.log)

    def test_reverse_voltage(self):
        value = lambda r, name: [x[1:] for x in r['rows'] if x[0] == name]
        r, high = self.high(diode(1, 5), 1, 5)       # die Kathode steckt in Kontakt 5, dort gibt es nur 4 V
        self.assertFalse(high)
        self.assertEqual((r['title'], r['signal']), ('Diode', 'teil'))
        self.assertRegex(value(r, 'UR')[0][1], r'^nur bis [34],\d V geprüft$')
        r, high = self.high(diode(5, 1), 1, 5)
        self.assertTrue(high)
        self.assertEqual(r['signal'], 'ok')
        self.assertRegex(value(r, 'UR')[0][1], '^> 3[45] V$')
        r, _ = self.high(None, 1, 5)
        self.assertEqual(r['title'], 'Leitet nicht')
        self.assertRegex(' | '.join(x[1] for x in value(r, 'UBR')), r'^> 3[45] V \| nur bis [34],\d V geprüft$')

    def test_regulator_course(self):
        up = [5+k/4 for k in range(12)]
        for volts, title, signal in (([5, 1, 7, 2, 6, 0, 5, 4, 0, 2, 3, 5], 'Regelt nicht stabil', 'teil'), ([0]*12, 'Kein Ausgang', 'defekt'), ([u-.3 for u in up], 'Regelt nicht', 'defekt'),
                                     ([5]*6+[3, 2, 1, .4, .2, .1], 'Regelt nicht', 'defekt'), ([5]*5, 'Messung unvollständig', 'teil'), ([], 'Messung unvollständig', 'teil'), ([5, 5.01]*6, 'Spannungsregler 5 V', 'ok')):
            r = bauteile.judge_regulator(dict(points=list(zip(up, volts)), own=4))
            self.assertEqual((r['title'], r['signal']), (title, signal), volts)
        r = bauteile.judge_regulator(dict(points=[(u, u-.3) for u in up], own=4, most=35))      # Strombegrenzung hat vorher abgeschaltet
        self.assertEqual(r['title'], 'Messung unvollständig')

    def test_unstable_regulator_gets_no_more_voltage(self):
        class Unruhig(Regler):
            def flow(self, v):
                self.volt = 3.3 if int(v[self.pins[0]]*4) % 2 else 1.5
                return super().flow(v)
        t, board = tester(Unruhig(1, 2, 3, 3.3, 1.1))
        board.press()
        self.assertEqual(t.auto()['title'], 'Regelt nicht stabil')
        self.assertLessEqual(max(int(x.split()[2]) for x in board.log if x.startswith('hv ')), 7500)
        self.assertTrue(board.quiet)


class Device(Case):
    def test_selftest_good_and_calibration(self):
        t, board = tester()
        r = t.selftest()
        self.assertEqual(r['title'], 'Gerät in Ordnung', r['rows'])
        self.assertTrue(board.quiet)
        for area in (1, 2):
            self.near(t.ohm[area], nachbau.BACK[area], .004)

    def test_selftest_faults(self):
        t, _ = tester(broken=[7])
        r = t.selftest()
        self.assertEqual(r['signal'], 'defekt')
        self.assertIn(('Messleitungen', 'defekt', 'fehlt an Kontakt 7'), r['rows'])
        self.assertEqual(tester(widerstand(3, 4, 100))[0].selftest()['title'], 'Sockel leer machen')

    def test_chip_is_not_a_transistor(self):
        for kind in ('74HC00', '4069'):
            r = tester(Chip(kind, 2))[0].auto()
            self.assertEqual((r['signal'], r['title'], len(r['pins'])), ('ok', 'Chip in Ordnung', 14), r)

    def test_joined(self):
        r = tester(Viele(widerstand(1, 28, .1), widerstand(28, 30, .1), widerstand(2, 27, .1), diode(5, 6)))[0].joined()
        self.assertEqual([x[2] for x in r['rows']], ['1 – 28 – 30', '2 – 27'])

    def test_lid_contact_test_with_the_main_board(self):
        fake = Nachbau(Viele(widerstand(1, 28, .1), widerstand(2, 5, .1)))
        rows = messplatz.board.Board(lambda: fake).do('kontakt')[0]['zeilen']
        self.assertEqual({(a, b) for a, b in messplatz.board.kontakt.links(rows)}, {(1, 28), (28, 1), (2, 5), (5, 2)})

    def test_off_after_an_error(self):
        t, board = tester(Transistor(5, 6, 7))
        ask, count = t.ask, [0]

        def fails(text):
            count[0] += 1
            if count[0] == 12:
                raise echt.Trouble('Kabel weg')
            return ask(text)
        t.ask = fails
        with self.assertRaises(echt.Trouble):
            t.auto()
        self.assertTrue(board.quiet)


class Tasks(unittest.TestCase):
    """Die Rechenaufgaben der Challenge, siehe spiel.py"""
    def right(self, what, kind, a, b, chain=False):
        make = {'widerstand': widerstand, 'kondensator': lambda x, y, v: Speicher(x, y, farad=v), 'spule': lambda x, y, v: Speicher(x, y, henry=v, ohm=5)}[kind]
        t, _ = tester(Viele(make(5, 7, a), make(*((7, 9) if chain else (8, 10)), b)))
        r = t.pair((kind,))
        self.assertEqual(r['signal'], 'ok')
        self.assertEqual(bool(r['reihe']), chain)
        _, _, choices, answer, _, _ = spiel.two(what, r, random.Random(1))
        self.assertEqual(len(set(choices.values())), 4)
        return choices[answer]

    def test_two_parts(self):
        for what, kind, a, b, chain, want in (('reihe', 'widerstand', 1000, 1000, False, 2e3), ('reihe', 'widerstand', 1000, 2200, True, 3.2e3), ('parallel', 'widerstand', 1000, 1000, False, 500), ('teiler', 'widerstand', 1000, 3000, False, 7.5), ('leistung', 'widerstand', 1000, 1000, False, .05),
                                              ('reihe', 'kondensator', 1e-6, 1e-6, False, .5e-6), ('parallel', 'kondensator', 1e-6, 1e-6, False, 2e-6), ('reihe', 'spule', .01, .03, False, .04), ('parallel', 'spule', .01, .01, False, .005)):
            got = self.right(what, kind, a, b, chain)
            size = float(got.split()[0].replace(',', '.'))*{'k': 1e3, 'm': 1e-3, 'µ': 1e-6, 'n': 1e-9}.get(got.split()[1][0], 1)
            self.assertAlmostEqual(size/want, 1, delta=.03, msg=f'{what} {kind} {got}')

    def test_place_of_the_answer_tells_nothing(self):
        dice = random.Random(3)
        for what in ('reihe', 'parallel', 'teiler', 'leistung'):
            seen = [0]*4
            for _ in range(800):
                r = dict(werte=sorted(dice.choice((1e3, 2.2e3, 4.7e3, 33e3))*dice.uniform(.98, 1.02) for _ in 'ab'), art_teil='widerstand', reihe=None)
                choices, answer = spiel.two(what, r, dice)[2:4]
                self.assertEqual(len(set(choices.values())), 4)
                seen[int(answer)] += 1
            self.assertTrue(all(130 < x < 270 for x in seen) or what == 'teiler' and min(seen) > 60, (what, seen))

    def test_no_tiny_resistors(self):
        game = spiel.Challenge(start.Live(), 'erste')
        for ohm, fits in ((2.2, False), (15, True)):
            game.live.portrait, game.live.game = lambda kind: None, game
            self.assertEqual(game.ask(tester(widerstand(5, 9, ohm))[0].pair(('widerstand',))), fits)
        for n in range(200):
            shown = spiel.resistor('wert', dict(werte=[15], points=[(1, 66)]), random.Random(n))[2].values()
            self.assertEqual(len(shown), 4)
            self.assertFalse([x for x in shown if 'm' in x])

    def test_colour_rings(self):
        for ohm, want in ((4700, 'Gelb, Violett, Rot'), (10, 'Braun, Schwarz, Schwarz'), (1e6, 'Braun, Schwarz, Grün'), (220e3, 'Rot, Rot, Gelb'), (3.3, 'Orange, Orange, Gold'), (.47, 'Gelb, Violett, Silber')):
            self.assertEqual(spiel.rings(ohm), want)

    def test_wrong_kind_is_refused(self):
        for part in (widerstand(5, 9, 1000), Viele(widerstand(5, 7, 1000), Speicher(8, 10, farad=1e-6)), None):
            self.assertEqual(tester(part)[0].pair(('kondensator', 'spule'))['signal'], 'teil')


class Server(unittest.TestCase):
    """Ganzer Weg: Seite -> Programm -> Zeilen am Anschluss -> Nachbau"""

    def setUp(self):
        self.server, address = start.serve(port=0, device='nachbau')
        self.base = address.rstrip('/')
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.live = next(c.cell_contents for c in self.server.RequestHandlerClass.do_GET.__closure__ if isinstance(c.cell_contents, start.Live))
        self.platz, self.board = self.live.platz, self.live.platz.sample

    def tearDown(self):
        self.platz.stop.set()
        self.server.shutdown()
        self.server.server_close()

    def post(self, path, **data):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base+path, json.dumps(data).encode()), timeout=40) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def until(self, what):
        end = time.monotonic()+10
        while not what():
            self.assertLess(time.monotonic(), end, 'dauert zu lange')
            time.sleep(.05)

    def test_measure_and_show(self):
        self.post('/einlegen', teil='Diode an 7 und 11')
        self.assertEqual(self.post('/messen', art='auto'), (200, dict(title='Diode')))
        state = self.live.state
        self.assertEqual((state['part'], state['simulated'], state['messung']['pins']), ('gemessen', True, {7: 'Anode', 11: 'Kathode'}))
        self.assertTrue(state['points'])
        self.assertTrue(self.board.screen.startswith('anzeige ok|Diode'))
        self.assertTrue(self.board.quiet)
        json.dumps(state)

    def test_transistor_field_and_point(self):
        self.post('/einlegen', teil='Transistor PNP an 5, 6, 7')
        self.assertEqual(self.post('/messen', art='auto')[0], 200)
        self.assertEqual(self.post('/set', part='', range='', point=[20, 1.5])[0], 200)
        self.assertEqual(self.live.state['point'], [20, 1.5])
        self.assertEqual(self.post('/set', part='', range='', point=[21, 1.5])[0], 400)
        self.assertEqual(self.post('/set', part='diode', range='1k')[0], 200)
        self.assertNotIn('messung', self.live.state)

    def test_wrong_wishes(self):
        for wish in (dict(), dict(art='x'), dict(art='zwei', a=1, b=1), dict(art='zwei', a=0, b=1), dict(art='zwei', a='1', b=2), dict(art='logik', typ='x', platz=1), dict(art='hoch', a=33, b=1)):
            self.assertEqual(self.post('/messen', **wish)[0], 400, wish)

    def test_button_starts(self):
        self.post('/einlegen', teil='LED rot an 11 und 7')
        self.board.press()
        self.until(lambda: self.live.state.get('messung', {}).get('title') == 'LED')
        by_hand = self.live.state['messung']
        self.assertTrue(by_hand['taste'])                # daran erkennt die Seite, dass sie zum Ergebnis springen soll
        self.post('/messen', art='auto')
        self.assertFalse(self.live.state['messung']['taste'])
        self.assertGreater(self.live.state['messung']['lauf'], by_hand['lauf'])

    def test_long_press_shows_the_code(self):
        self.board.press('lang')
        self.until(lambda: self.board.screen.startswith('qr '))
        self.until(lambda: self.board.drawn)
        _, size, code, place = self.board.screen.split()
        self.assertEqual(len(code), -(-int(size)**2//4))
        self.assertIn(place, self.base)
        self.assertTrue(self.live.access.enter(''.join(re.findall(r'\b\d{3}(?=\||$)', self.board.drawn[0]))))
        self.until(lambda: 'Bauteil einlegen' in self.board.screen)      # der Code ist verbraucht, der QR-Code verschwindet

    def test_short_press_leaves_the_code(self):
        self.board.press('lang')
        self.until(lambda: self.board.screen.startswith('qr '))
        self.board.press()
        self.until(lambda: 'Bauteil einlegen' in self.board.screen)
        self.assertIsNone(self.live.access.code)
        self.assertNotIn('messung', self.live.state)

    def test_view_is_what_the_board_shows(self):
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.post('/messen', art='auto')
        with urllib.request.urlopen(self.base+'/geraet', timeout=20) as r:
            view = json.loads(r.read())
        self.assertEqual(view['zeigt'], [self.board.screen, *self.board.drawn])
        self.assertIn(' C 5', view['zeigt'][1])         # am Schaltzeichen
        self.assertEqual(view['licht'], [255, 0, '003000'])

    def test_points_are_counted(self):
        """PC und MCP nennen dieselbe Zahl, und sie passt zu dem, was wirklich ans Board ging"""
        self.live.allowed['werte'] = True
        for part in ('Transistor NPN an 5, 6, 7', 'Kondensator 1 µF an 3 und 5'):
            self.post('/einlegen', teil=part)
            self.board.log.clear()
            self.post('/messen', art='auto')
            seen = dict(self.live.state['messung']['punkte'])
            self.assertEqual(ki.call('status', {}, self.live)['gemessen'], seen)
            self.assertEqual(ki.call('verlauf', {}, self.live)['messungen'][0]['gemessen'], seen)
            sent = lambda word: [x.split() for x in self.board.log if x.startswith(word+' ')]
            self.assertEqual(seen['Messpunkte'], sum(len(x[5].split(',')) for x in sent('folge'))+len(sent('lies')))
            self.assertEqual(seen.get('Abtastwerte', 0), sum(int(x[4]) for x in sent('welle')))
            self.assertGreaterEqual(seen['Kontaktpaare'], 32*31)

    def test_result_light_does_not_disturb(self):
        """Nach der ersten Messung leuchtet der Ring grün. Die zweite muss trotzdem im Dunkeln anfangen"""
        self.post('/einlegen', teil='Fototransistor an 5 und 6')
        for _ in range(2):
            self.assertEqual(self.post('/messen', art='auto'), (200, dict(title='Fototransistor')))

    def test_ai_and_language(self):
        self.until(lambda: self.platz.kind == 'bereit')
        self.live.propose(tool='chip_pruefen', typ='74HC00')
        self.until(lambda: '74HC00 prüfen?' in self.board.screen)
        try:
            self.assertEqual(self.post('/sprache', englisch=True)[0], 200)
            self.until(lambda: 'Test 74HC00?' in self.board.screen)
            self.post('/wunsch')
            self.until(lambda: 'Insert a part' in self.board.screen)
            self.live.tell(note='Hallo '*20)
            self.until(lambda: 'Hallo' in self.board.screen)
        finally:
            messplatz.englisch.an = False

    def tool(self, name, **given):
        r = ki.answer(dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name=name, arguments=given)), self.live)['result']
        return r['content'][0]['text'] if r['isError'] else json.loads(r['content'][0]['text'])

    def offered(self, text):
        """Warten, bis der Vorschlag am Display steht und lang genug zu lesen war"""
        self.until(lambda: self.platz.offer and text in self.board.screen)
        self.platz.offer = self.platz.offer[0], self.platz.offer[1]-messplatz.HURRY

    def ready(self):
        self.until(lambda: self.platz.kind == 'bereit' and self.platz.there)
        self.live.allowed.update(dict.fromkeys(ki.GROUPS, True))

    def test_ai_proposal_runs_once(self):
        self.ready()
        self.post('/einlegen', teil='Widerstand 4,7 kΩ an 5 und 9')
        self.assertTrue(self.tool('messen', messbereich='100 kΩ')['vorgeschlagen'])
        self.offered('Messen?')
        self.board.press()
        self.until(lambda: self.live.state.get('messung'))
        now = self.tool('status')
        self.assertEqual((now['range'], now['result']['kind'], now['vorschlag']), ('100 kΩ', 'widerstand', None))
        self.assertEqual(self.tool('verlauf', anzahl=1)['messungen'][0]['nr'], now['nr'])
        self.assertIsNone(self.live.take(self.live.asked))      # ein Vorschlag gilt einmal
        self.tool('chip_pruefen', typ='74HC00')
        self.offered('74HC00')
        self.board.press()
        self.until(lambda: self.live.state['messung']['art'] == 'logik')

    def test_only_what_the_display_shows(self):
        """Die KI tauscht den Vorschlag aus, während jemand drückt: Gemessen wird nichts, erst nach neuem Drücken"""
        self.ready()
        self.live.propose(tool='chip_pruefen', typ='74HC00')
        self.offered('74HC00')
        with self.platz.lock:                        # genau zwischen zwei Durchgängen
            self.live.propose(tool='chip_pruefen', typ='74HC04')
            self.board.press()
        self.until(lambda: '74HC04' in self.board.screen)
        self.board.press()                           # zu schnell, das galt noch dem alten Bild
        self.until(lambda: not self.board.event)
        with self.platz.lock:
            self.assertIn('74HC04', self.board.screen)
        self.assertNotIn('messung', self.live.state)
        self.tool('vorschlag_loeschen')
        self.until(lambda: self.platz.kind == 'bereit')
        self.live.propose(tool='chip_pruefen', typ='74HC04')
        self.offered('74HC04')
        self.platz.offer = self.platz.offer[0], self.platz.offer[1]-messplatz.OFFER
        self.until(lambda: 'wish' not in self.live.state)      # abgelaufen
        self.assertNotIn('messung', self.live.state)

    def test_long_press_is_never_a_yes(self):
        self.ready()
        self.platz.code = None                       # ohne WLAN startet langes Drücken gleich den Selbsttest
        self.live.propose(tool='chip_pruefen', typ='74HC00')
        self.offered('74HC00')
        self.board.part = None
        self.board.press('lang')
        self.until(lambda: self.live.state.get('messung'))
        self.assertEqual(self.live.state['messung']['art'], 'selbsttest')

    def test_ai_sees_no_old_result(self):
        """Misslungen oder ohne Kurve: Alle Werkzeuge sagen dasselbe"""
        self.ready()
        self.post('/einlegen', teil='Diode an 7 und 11')
        self.post('/messen', art='auto')
        self.assertTrue(self.tool('kennlinie')['points'])
        self.post('/einlegen', teil='Logikchip 74HC00 ab Kontakt 3')
        self.post('/messen', art='logik', typ='74HC00', platz=2)
        self.assertNotIn('points', self.tool('kennlinie'))
        self.platz.tester.auto = lambda area: (_ for _ in ()).throw(echt.Trouble('Kontaktfehler'))
        self.assertEqual(self.post('/messen', art='auto')[0], 409)
        status, curve, last = self.tool('status'), self.tool('kennlinie'), self.tool('verlauf', anzahl=1)['messungen'][0]
        self.assertEqual({x['nr'] for x in (status, curve, last)}, {status['nr']})
        self.assertEqual({x['result']['kind'] for x in (status, curve, last)}, {'fehler'})
        self.assertNotIn('points', curve)

    def test_compare_needs_the_same_conditions(self):
        self.ready()
        def nr(teil, **wish):
            self.post('/einlegen', teil=teil)
            self.assertEqual(self.post('/messen', **wish)[0], 200)
            return self.tool('status')['nr']
        one = nr('Diode an 7 und 11', art='zwei', a=7, b=11, bereich=1)
        same, other, turned = (nr('Diode an 7 und 11', art='zwei', a=a, b=b, bereich=r) for a, b, r in ((7, 11, 1), (7, 11, 2), (11, 7, 1)))
        self.assertEqual([self.tool('vergleichen', muster=one, pruefling=x)['title'] for x in (same, other, turned)], ['Gut', 'Nicht direkt vergleichbar', 'Nicht direkt vergleichbar'])

    def test_ai_photo(self):
        self.ready()
        self.assertFalse(self.platz.photo(ki=True)[:4] != b'\x89PNG')
        self.assertTrue(any('Foto für die KI' in x for x in self.board.log))
        self.assertIn('Bauteil einlegen', self.board.screen)
        with self.platz.lock:                        # beschäftigt: verständliche Antwort statt Absturz
            self.assertIn('beschäftigt', self.tool('foto'))
        self.live.allowed['kamera'] = False
        self.assertIn('Nicht freigegeben', self.tool('foto'))

    def play(self, who, **more):
        g = self.live.game
        code, body = self.post('/spielen', **dict(dict(id=who, session=g.session, runde=g.round), **more))
        return body if code == 200 else code

    def test_next_question_without_votes(self):
        self.ready()
        self.post('/spiel', tu='start', modus='basis')
        self.play('handy-0001', team='rot')
        npn = 'Transistor NPN an 5, 6, 7'
        self.post('/einlegen', teil=npn)
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        first = self.live.state['spiel']
        self.assertEqual(first['count'], 0)
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.live.state['spiel']['phase'], 'geloest')
        # Erst exakt dieselbe Aufgabe ziehen, dann eine andere.
        sequence = iter([npn, 'LED rot an 11 und 7'])
        self.live.random_part = lambda: nachbau.PARTS[next(sequence)]()
        self.assertEqual(self.post('/spiel', tu='weiter', zufall=True)[0], 200)
        second = self.live.state['spiel']
        self.assertEqual((second['runde'], second['phase'], second['count']), (2, 'offen', 0))
        self.assertNotEqual(first['frage'], second['frage'])
        self.assertEqual(self.live.game.answer, 'LED')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.live.game.answer, 'LED')

    def test_beamer(self):
        self.ready()
        with urllib.request.urlopen(self.base+'/beamer', timeout=5) as reply:
            html = reply.read().decode()
        self.assertIn("new EventSource('/live')", html)
        self.assertNotIn('/spiel/loesung', html)
        self.post('/spiel', tu='start', modus='basis')
        teams = self.live.state['spiel']['teams']
        self.assertEqual(len(teams), 10)
        self.assertEqual(len(set(teams.values())), 10)
        for i, team in enumerate(teams):
            self.play('handy-%04d' % i, team=team)
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.post('/spiel', tu='weiter')
        for i in range(10):
            self.play('handy-%04d' % i, choice='1' if i == 0 else '2')
        q = self.live.state['spiel']
        self.assertEqual(q['count'], 10)
        self.assertNotIn('answer', q)
        self.assertTrue(all(g['fertig'] == 1 for g in q['gruppen'].values()))
        self.post('/spiel', tu='weiter')
        q = self.live.state['spiel']
        self.assertEqual(list(q['teams']), list(teams))
        self.assertEqual(list(q['stand'].values()), [0]+[1000]*9)

    def test_quiz_board_restart(self):
        self.ready()
        self.board.do_taste = lambda: dict(taste='', start='boot-a')
        self.until(lambda: self.platz.boot_id == 'boot-a')
        self.post('/spiel', tu='start', modus='basis')
        self.play('handy-0001', team='rot')
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.post('/spiel', tu='weiter')
        self.play('handy-0001', choice='2')
        self.post('/spiel', tu='weiter')
        game = self.live.game
        access = self.live.quiz_access
        key = access.enter(access.new_code())
        self.platz.alone(self.platz.poll)
        self.assertTrue(access.allows(key))
        self.board.do_taste = lambda: dict(taste='', start='boot-b')
        self.until(lambda: self.platz.boot_id == 'boot-b')
        self.assertFalse(access.allows(key))
        self.assertIs(game, self.live.game)
        self.assertEqual((game.round, game.totals), (1, {'rot': 1000}))

    def test_quiz_teacher_qr(self):
        self.ready()
        self.board.press('lehrer')
        self.until(lambda: self.platz.kind == 'lehrercode' and self.board.screen.startswith('qr '))
        code = self.live.quiz_access.code
        link = self.board.screen.split()[-1]
        self.assertEqual(link, f'localhost:{self.server.server_port}/#{code}')
        self.assertLessEqual(len(link), 26)
        self.assertNotIn(self.board.screen, self.platz.view['zeigt'])
        self.assertNotIn(link, str(self.live.state))
        self.assertIsNone(self.live.access.enter(code))
        def send(path, data, key=''):
            request = urllib.request.Request(self.base+path, data, {'Host':'klasse.local', 'X-Zugang':key})
            with urllib.request.urlopen(request, timeout=5) as r:
                return json.load(r)
        token = send('/lehrkraft', code.encode())['token']
        self.assertTrue(send('/info', None, token)['quizleiter'])
        with self.assertRaises(urllib.error.HTTPError) as error:
            send('/lehrkraft', code.encode())
        self.assertEqual(error.exception.code, 403)
        self.until(lambda: self.platz.kind == 'bereit')
        send('/spiel', b'{"tu":"start","modus":"basis"}', token)
        self.assertEqual(self.live.game.phase, 'bereit')
        self.post('/abmelden')
        self.assertFalse(send('/info', None, token)['quizleiter'])

    def test_class_cannot_lead(self):
        self.ready()
        away = {'Host': 'klasse.local'}
        def request(path, data=None, token=''):
            headers = dict(away, **{'X-Zugang': token})
            with urllib.request.urlopen(urllib.request.Request(self.base+path, data, headers), timeout=5) as r:
                return r.read()
        self.assertEqual(request('/klasse.svg'), start.qr.svg(self.base+'/?handy').encode())
        operator = self.live.access.enter(self.live.access.new_code())
        for token in ('', operator):
            self.assertFalse(json.loads(request('/info', token=token))['quizleiter'])
            for path, body in [('/spiel', b'{"tu":"start","modus":"basis"}'),
                               ('/spiel', b'{"tu":"weiter"}'), ('/spiel', b'{"tu":"ende"}'),
                               ('/spiel/loesung', None), ('/messen', b'{"art":"raetsel"}')]:
                with self.assertRaises(urllib.error.HTTPError) as error:
                    request(path, body, token)
                self.assertEqual(error.exception.code, 403)
        self.assertIsNone(self.live.game)

    def test_teacher_solution(self):
        self.ready()
        url = self.base + '/spiel/loesung'
        self.post('/spiel', tu='start', modus='basis')
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.post('/spiel', tu='weiter')
        q = self.live.state['spiel']
        self.assertNotIn('answer', q)
        with urllib.request.urlopen(url, timeout=5) as reply:
            self.assertEqual(json.load(reply), dict(session=q['session'], runde=q['runde'], antwort='Bein 2'))
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(urllib.request.Request(url, headers={'Host': 'klasse.local'}), timeout=5)
        self.assertEqual(error.exception.code, 403)
        self.post('/spiel', tu='weiter')
        with urllib.request.urlopen(url, timeout=5) as reply:
            self.assertEqual(json.load(reply), {})

    def test_challenge(self):
        self.ready()
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 400)
        self.assertEqual(self.post('/spiel', tu='start', modus='gemischt')[0], 200)
        self.assertEqual(self.post('/messen', art='auto')[0], 409)      # sonst stünde die Lösung da
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.play('handy-0001', team='blau')
        self.play('handy-0002', team='blau')
        self.play('handy-0003', team='rot')
        for shown in (json.dumps(self.live.state).replace('"Transistor NPN": "Transistor NPN"', ''), json.dumps([dict(x) for x in self.live.history]), json.dumps(self.platz.view), json.dumps(self.tool('status')), json.dumps(self.tool('verlauf', anzahl=5))):
            self.assertNotIn('NPN', shown)
            self.assertNotIn('hFE', shown)
        self.assertIn('Challenge', self.tool('foto'))
        self.assertIn('Challenge', self.tool('messen'))
        self.assertEqual(self.play('handy-0001', choice='Transistor NPN')['hints'], [])
        one = self.play('handy-0002', hint=1)
        self.assertEqual(self.play('handy-0002', hint=1), one)      # noch einmal geschickt, weil die Bestätigung fehlte: kostet nichts
        self.assertEqual(len(one['hints']), 1)
        self.assertIsNone(one['points'])
        self.play('handy-0002', choice='Transistor NPN')
        self.play('handy-0003', choice='Widerstand')
        for bad in (dict(choice='Unfug'), dict(choice=['LED'])):
            self.assertEqual(self.play('handy-0003', **bad), 400)
        self.assertEqual(self.play('handy-0009'), dict(team=None))
        self.assertEqual(self.play('handy-0009', team='lila'), 400)
        self.board.press()                           # Auflösen geht auch mit der Taste
        self.until(lambda: self.live.state['spiel']['phase'] == 'geloest')
        s = self.live.state
        self.assertEqual((s['spiel']['answer'], s['spiel']['stand'], s['spiel']['tally']), ('Transistor NPN', dict(blau=950, rot=0), {'Transistor NPN': 2, 'Widerstand': 1}))
        self.assertEqual((s['messung']['title'], self.live.history[0]['name']), ('Transistor NPN', 'Transistor NPN'))
        self.assertEqual(self.play('handy-0002')['points'], 900)
        self.assertEqual(self.play('handy-0002', choice='Widerstand'), 409)      # zu spät
        self.post('/einlegen', teil='Nichts')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 409)      # nichts gefunden: keine Frage
        self.post('/spiel', tu='ende')
        self.assertNotIn('spiel', self.live.state)
        self.assertEqual(self.post('/messen', art='auto')[0], 200)

    def test_identification_choices(self):
        for name in nachbau.PLAIN:
            meter, board = tester(nachbau.PARTS[name]())
            board.pressed = True
            r = meter.auto()
            kind = next(k for k in spiel.KINDS if r['title'].startswith(k))
            for mode in ('basis', 'plus', 'labor', 'gemischt'):
                if mode == 'basis' and kind in ('Thyristor', 'Spannungsregler'):
                    continue
                for seed in range(32):
                    q = spiel.identification(kind, r, mode, random.Random(seed))
                    self.assertIsNotNone(q, (name, mode))
                    _, _, facts, choices, answer, _, _ = q
                    self.assertIn(answer, choices)
                    self.assertEqual(len(set(choices.values())), 10 if mode == 'gemischt' else 4)
                    self.assertLessEqual(len(set(choices) & {'LED', 'Diode', 'Z-Diode'}), 1)
                    self.assertTrue(any('Anschlüsse' not in f for f in facts))
                    self.assertNotIn('Dazu je ein Punkt dazwischen', facts)
                    if answer == 'Transistor':
                        self.assertFalse(any(k.startswith(('MOSFET', 'Transistor ')) for k in choices))
                    else:
                        self.assertEqual(answer, kind)
                if kind in ('Widerstand', 'Spule', 'Kondensator'):
                    self.assertIsNone(spiel.identification(kind, dict(r, points=[]), mode, random.Random()))
                    other = 'Spule' if kind == 'Kondensator' else 'Kondensator'
                    self.assertIsNone(spiel.identification(other, r, mode, random.Random()))
                if kind.startswith('MOSFET') and mode != 'basis':
                    self.assertIsNone(spiel.identification(kind, dict(r, rows=[]), mode, random.Random()))

    def test_challenge_hints(self):
        """Messwerte zuerst, das Bild zuletzt und nur für den, der es geholt hat. Kein Hinweis nennt die Lösung"""
        self.ready()
        self.assertEqual(self.post('/spiel', tu='start', modus='unfug')[0], 400)
        self.post('/spiel', tu='start', modus='gemischt')
        self.play('handy-0001', team='rot')
        for part in ('LED rot an 11 und 7', 'MOSFET P-Kanal an 8, 9, 10', 'Thyristor an 9, 10, 11', 'Diode an 7 und 11'):
            self.post('/einlegen', teil=part)
            self.assertEqual(self.post('/spiel', tu='weiter')[0], 200, part)
            g = self.live.game
            self.assertNotIn(g.answer.split()[0], json.dumps(g.hints, ensure_ascii=False))
            self.assertEqual(g.hints[-1], spiel.PHOTO)
            self.assertGreater(len(g.given), 1)
            for i in range(1, len(g.hints)):
                self.play('handy-0001', hint=i)
            self.assertIsNone(g.picture('handy-0001'))
            self.assertIn({'foto': True}, self.play('handy-0001', hint=len(g.hints))['hints'])
            with urllib.request.urlopen(self.base+'/raetselbild/handy-0001', timeout=5) as x:
                self.assertIn(b'<svg', x.read())
            self.play('handy-0001', choice=g.answer if part.startswith('Diode') else 'Widerstand')
            self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
            self.assertEqual(bool(self.play('handy-0001')['points']), part.startswith('Diode'))

    def test_challenge_is_fair(self):
        """Verspätetes zählt nicht, Fehlendes fällt auf, und wer mitten in der Runde kommt, zieht sein Team nicht hinunter"""
        self.ready()
        self.post('/spiel', tu='start', modus='basis')
        for who, team in (('handy-0001', 'blau'), ('handy-0002', 'rot')):
            self.play(who, team=team)
        self.post('/einlegen', teil='Transistor NPN an 5, 6, 7')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        q = self.live.state['spiel']
        self.assertEqual((q['frage'], q['angaben']), ('Welches Bein ist die Basis?', ['NPN', '2 → 1 leitet', '2 → 3 leitet']))
        old = dict(session=q['session'], runde=q['runde'])
        for wrong in (dict(session=1), dict(session=None), dict(runde=0), dict(runde=None)):
            self.assertEqual(self.play('handy-0001', choice='2', **wrong), 409)
        self.play('handy-0001', choice='2')
        self.play('handy-0003', team='blau')         # kommt mitten in der Runde
        seen = lambda: (self.live.state['spiel']['dabei'], self.live.state['spiel']['count'])
        self.assertEqual(seen(), (2, 1))
        self.board.press()                           # Rot fehlt noch: Die Taste fragt nach
        self.until(lambda: '1 Antwort fehlt' in self.board.screen)
        self.assertEqual(self.live.state['spiel']['phase'], 'offen')
        self.board.press()
        self.until(lambda: self.live.state['spiel']['phase'] == 'geloest')
        self.assertEqual(self.live.state['spiel']['stand'], dict(blau=1000, rot=0))
        self.assertEqual(self.play('handy-0002', choice='1'), 409)
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.play('handy-0002', choice='2', **old), 409)      # verspätet aus der ersten Runde
        self.assertIsNone(self.play('handy-0002')['choice'])
        self.assertEqual(seen(), (3, 0))             # ab jetzt zählt auch das dritte Handy

    def test_unanswered_question_goes_on(self):
        """Ein einzelner Druck gilt nur kurz, danach steht wieder die Frage da"""
        self.ready()
        self.post('/spiel', tu='start', modus='basis')
        self.play('handy-0001', team='blau')
        self.post('/einlegen', teil='LED rot an 11 und 7')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        real, messplatz.SURE = messplatz.SURE, .3
        try:
            self.board.press()
            self.until(lambda: 'fehlt' in self.board.screen)
            self.until(lambda: 'fehlt' not in self.board.screen)
        finally:
            messplatz.SURE = real
        self.assertEqual(self.live.state['spiel']['phase'], 'offen')

    def test_challenge_for_one_kind(self):
        """Nur Widerstände: anderes wird abgelehnt, zwei Teile werden gemessen und aufgelöst"""
        self.ready()
        self.post('/spiel', tu='start', modus='erste')
        self.post('/einlegen', teil='Diode an 7 und 11')
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 409)
        self.board.part = nachbau.Viele(widerstand(5, 7, 1000), widerstand(8, 10, 2200))
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertIn(self.live.state['spiel']['sorte'], ('reihe', 'parallel', 'teiler', 'leistung'))
        self.assertNotIn('rechnung', self.live.state['spiel'])
        self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.live.state['messung']['title'], 'Zwei Widerstände')
        for _ in range(4):                           # dasselbe Set, immer eine andere Frage
            before = self.live.game.what
            self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
            self.assertNotEqual(self.live.game.what, before)
            self.assertEqual(self.post('/spiel', tu='weiter')[0], 200)
        self.assertEqual(self.post('/spiel', tu='weiter', zufall=True)[0], 200)

    def test_old_press_starts_no_high_voltage(self):
        self.ready()
        self.post('/einlegen', teil='Z-Diode 12 V an 1 und 2')
        messplatz.WAIT, real = 1, messplatz.WAIT
        try:
            with self.platz.lock:
                t = threading.Thread(target=lambda: self.post('/messen', art='hoch', a=1, b=2))
                t.start()
                time.sleep(.3)
                self.board.press()
                self.platz.stop.set()                # die Schleife soll den Druck nicht vorher abholen
            t.join(20)
        finally:
            messplatz.WAIT = real
        self.assertFalse(any('hv=' in x for x in self.board.log))

    def test_high_voltage_waits_for_the_button(self):
        self.post('/einlegen', teil='Z-Diode 12 V an 1 und 2')
        out = []
        t = threading.Thread(target=lambda: out.append(self.post('/messen', art='hoch', a=1, b=2)))
        t.start()
        self.until(lambda: 'Taste drücken startet' in self.board.screen)
        self.assertFalse(any('hv=' in x for x in self.board.log))
        self.board.press()
        t.join(20)
        self.assertEqual(out, [(200, dict(title='Z-Diode'))])
        self.assertTrue(self.board.quiet)

    def test_photo(self):
        with urllib.request.urlopen(self.base+'/echtbild/klein/255/80', timeout=20) as r:
            self.assertEqual(r.read(4), b'\x89PNG')
        self.assertEqual(self.board.light, 0)

    def test_display_lines(self):
        long = display.pages(dict(signal='ok', title='Ein sehr langer Titel mit | darin', rows=[('Zeile', 'ok', 'wort '*60)]))
        self.assertEqual(sum(x.count('wort') for p in long for x in p), 60)      # nichts geht verloren
        self.assertTrue(all(p[0].count('|') <= 9 and len(x.encode()) < 900 for p in long for x in p))

    def test_marking_from_the_camera(self):
        """Abgelesener Aufdruck: am Display, beim nächsten Ergebnis dabei, danach weg"""
        self.until(lambda: self.platz.kind == 'bereit')
        self.assertEqual(self.post('/gelesen', text='SN74HC00N <b>')[0], 200)
        self.until(lambda: 'Aufdruck gelesen' in self.board.screen)
        self.assertIn('SN74HC00N', self.board.drawn[0])
        self.assertEqual((self.live.state['gelesen']['typ'], self.live.state['gelesen']['sicher']), ('74HC00', True))
        self.post('/einlegen', teil='Diode an 7 und 11')
        self.post('/messen', art='auto')
        self.assertEqual(self.live.state['messung']['aufdruck']['typ'], '74HC00')
        self.assertNotIn('gelesen', self.live.state)

    def test_every_page_fits(self):
        """Der Nachbau lehnt ab, was auch das Board ablehnt"""
        for name, part in nachbau.PARTS.items():
            self.board.part = part()
            wish = dict(art='logik', typ='74HC00', platz=2) if 'Logik' in name else dict(art='auto')
            with self.platz.lock:
                pass
            self.platz.run(wish)
            for page in list(self.platz.leaves):
                for text in page:
                    self.platz.ask(text)
                    self.assertTrue(all(len(x) <= 26 for x in text.split('|')[1:]) or not text.startswith('anzeige'), text)


class Symbols(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = [bauteile.check(k, 'gut') for k in bauteile.KINDS]+[logik.check(k, 'gut', next(p for p in logik.PLACES if logik.fits(k, p))) for k in logik.TYPES]+[tester(f())[0].auto() for f in nachbau.PARTS.values()]

    def test_every_part_has_one(self):
        for r in self.results:
            if r['signal'] != 'ok':
                continue
            for us in (False, True):
                parts = schaltzeichen.draw(r, us)
                self.assertTrue(parts, r['title'])
                for art, *rest in parts:             # nichts ragt aus dem Feld
                    x, y = (rest[0][::2], rest[0][1::2]) if art == 'L' else ((rest[0], rest[0]+12*len(rest[2])), (rest[1], rest[1]+24))
                    self.assertTrue(min(x) >= 0 and max(x) <= schaltzeichen.WIDE and min(y) >= 0 and max(y) <= schaltzeichen.HIGH+6, (r['title'], art, rest))

    def test_contacts_at_the_legs(self):
        said = lambda r: {p[3] for p in schaltzeichen.draw(r, False) if p[0] == 'T'}
        self.assertEqual(said(dict(title='Transistor PNP', pins={5: 'Kollektor', 6: 'Basis', 7: 'Emitter'})), {'C 5', 'B 6', 'E 7'})
        self.assertEqual(said(dict(title='Widerstand', pins={9: 'Bein 2', 5: 'Bein 1'})), {'5', '9'})
        self.assertEqual(said(dict(title='Diode')), {'A', 'K'})

    def test_two_styles(self):
        differ = lambda title: schaltzeichen.draw(dict(title=title), False) != schaltzeichen.draw(dict(title=title), True)
        self.assertTrue(all(map(differ, ('Widerstand', 'Potentiometer', 'Heißleiter (NTC)', 'Z-Diode'))))
        self.assertFalse(any(map(differ, ('Kondensator', 'Transistor NPN', 'MOSFET P-Kanal'))))

    def test_one_way_to_write_values(self):
        """Jede Angabe hat ein Kurzzeichen aus kennwerte.py oder ist eine der wenigen Ausnahmen"""
        free = {'Hinweis', 'Farbringe', 'Kontakt', 'Leitet', 'Dioden', 'Gemeinsam', 'Änderung', 'Beine', 'Zum Prüfen', 'Typ', 'Gatter', 'Verhält sich wie', 'Vorprüfung'}
        for r in [*self.results, *(bauteile.check(k, 'defekt') for k in bauteile.KINDS)]:
            for name, _, text in r['rows']:
                self.assertTrue(name in kennwerte.NAMES or name in free or re.fullmatch(r'R\d|UF ([a-g]|Punkt)|Gatter \d|Kontakt \d+ – \d+', name), (r['title'], name))
                if name in kennwerte.NAMES:
                    self.assertLessEqual(len(kennwerte.split(name, text)[0]), 14, (r['title'], text))


class Firmware(unittest.TestCase):
    """Zahlen, die im Sketch und hier gleich sein müssen"""
    CODE = Path(__file__).resolve().parent.parent/'firmware/partspy'

    def test_contacts(self):
        text = (self.CODE/'grenzen.h').read_text(encoding='utf-8')
        numbers = lambda name: {int(x) for x in re.search(name+r'\[\d+\] = \{([\d, ]+)\}', text)[1].split(',')}
        self.assertEqual((numbers('PLUS_AN'), numbers('MINUS_AN') | {30, 32}, numbers('DIGITAL_AN')), (geraet.PLUS, geraet.MINUS, geraet.DIGITAL))
        self.assertEqual(int(re.search(r'HOECHSTENS_V = (\d+)', text)[1]), geraet.HIGH_MOST)

    def test_every_command_exists(self):
        text = (self.CODE/'partspy.ino').read_text(encoding='utf-8')
        known = set(re.findall(r'ist\("(\w+)"\)', text))
        self.assertEqual({n[3:] for n in dir(Nachbau) if n.startswith('do_')} | {'anzeige', 'qr', 'bild'}, known)

    def test_view_draws_like_the_board(self):
        board, page = (self.CODE/'anzeige.h').read_text(encoding='utf-8'), (Path(__file__).resolve().parent/'geraeteansicht.js').read_text(encoding='utf-8')
        rgb = lambda s: [tuple(map(int, x)) for x in re.findall(r'(\d+), (\d+), (\d+)', s)]
        ground, rest = rgb(re.search(r'GRUND = (rgb.*);', board)[1]), rgb(re.search(r'PALETTE\[\] = (.*);', board)[1])
        self.assertEqual(rgb(re.search(r'PALETTE = (.*);', page)[1]), ground+[(255, 255, 255)]+rest)
        for name in ('BREIT', 'HOCH', 'ZEILEN', 'SPALTEN'):
            self.assertEqual(re.search(name+r' = (\d+)', board)[1], re.search(name+r' = (\d+)', page)[1])
        sys.path.append(str(self.CODE.parent))
        import erzeugen
        font = erzeugen.browser_font()
        self.assertEqual((Path(__file__).resolve().parent/'schrift.json').read_text(encoding='utf-8'), font)
        self.assertEqual({len(x) for x in json.loads(font)['reihen']}, {72})

    def test_letters(self):
        """Alles, was im Wörterbuch steht, kann das Display auch schreiben"""
        have = set(json.loads((Path(__file__).resolve().parent/'schrift.json').read_text(encoding='utf-8'))['zeichen'])
        used = set()
        for part in nachbau.PARTS.values():
            for page in display.pages(tester(part())[0].auto()):
                used |= set(''.join(page))
        self.assertLessEqual(used, have)


if __name__ == '__main__':
    unittest.main()
