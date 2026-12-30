"""Aufgaben aus Messdaten. Keine Hardware und kein Netzwerk nötig."""
import random
import unittest

import englisch
import spiel
import start


class Labor(unittest.TestCase):
    def setUp(self):
        self.live = start.Live()
        self.live.portrait = lambda kind: None

    def game(self, mode, **values):
        g = self.live.game = spiel.Challenge(self.live, mode)
        g.dice.seed(4)
        self.assertTrue(g.ask(dict({'signal': 'ok', 'rows': [], 'pins': {}}, **values)))
        public = g.shown()
        self.assertNotIn('answer', public)
        self.assertNotIn('rechnung', public)
        self.assertEqual(len(set(g.choices.values())), 4)
        return g

    def test_polarity(self):
        for mode, answer in [('basis', 'Transistor'), ('plus', 'Transistor NPN'), ('labor', 'gain')]:
            lines = [dict(name='5 µA', points=[(2, 1)])]
            g = self.game(mode, title='Transistor NPN', pins={1:'Basis', 2:'Kollektor', 3:'Emitter'},
                          charts=[dict(lines=lines)], field=[dict(ib=5, points=[(2, 1, .7)])])
            if mode == 'labor':
                self.assertEqual(g.choices[g.answer], '200')
            else:
                self.assertEqual(g.answer, answer)
            self.assertTrue(g.given)
            g.join('handy-01', 'rot', g.answer)
            g.solve()
            self.assertEqual(g.last['rot'], 1000)

    def test_legs(self):
        for order in ((2, 1, 3), (5, 9, 7), (30, 4, 6)):
            pins = dict(zip(order, ('Basis', 'Kollektor', 'Emitter')))
            base = order[0]
            right = str(sorted(order).index(base)+1)
            for kind in ('NPN', 'PNP'):
                ways = [(base, k) if kind == 'NPN' else (k, base) for k in order[1:]]
                sample = dict(title='Transistor '+kind, pins=pins, wege=ways)
                g, sample = spiel.Challenge(self.live, 'basis'), dict(sample, signal='ok', rows=[])
                self.assertTrue(g.ask(sample))
                self.assertEqual((g.answer, g.given[0], len(g.choices)), (right, kind, 3))
                g = spiel.Challenge(self.live, 'plus')
                self.assertTrue(g.ask(sample))
                self.assertEqual((g.answer, len(g.choices)), (kind+right, 4))
                self.assertFalse(any(kind in x for x in g.given))      # verrät die Lösung nicht
            lines = [dict(name='5 µA', points=[(2, 1)])]
            leaky = dict(sample, wege=ways+[(order[1], order[2])], charts=[dict(lines=lines)])
            g = self.game('basis', **leaky)
            self.assertEqual(g.what, 'art')          # die Wege zeigen es nicht eindeutig: andere Frage

    def test_led(self):
        g = self.game('basis', title='LED', points=[(-3,0),(1.2,.1),(1.9,1)])
        self.assertEqual(g.answer, 'LED')

    def test_bridge(self):
        g = self.game('labor', title='Brückengleichrichter', pins={7:'+', 2:'~', 9:'~', 11:'−'})
        self.assertEqual(g.answer, '7')

    def test_readings_not_material(self):
        for kind in ('Germaniumdiode', 'Schottky-Diode'):
            g = self.game('labor', title=kind, rows=[('UF','ok','161 mV bei IF 0,1 mA'), ('UF','ok','596 mV bei IF 5 mA')])
            self.assertEqual(g.choices[g.answer], '435 mV')
            self.assertNotIn(kind, str(g.shown()))
            self.assertFalse(g.ask(dict(title=kind, signal='teil')))

    def test_ctr(self):
        g = self.game('labor', title='Optokoppler', rows=[('CTR','ok','80 % bei IF 300 µA')])
        self.assertEqual(g.choices[g.answer], '240 µA')

    def test_calculated_and_measured(self):
        task = spiel.two('reihe', dict(werte=[1000,2200], art_teil='widerstand', reihe=3250), random.Random(1))
        self.assertEqual(task[2][task[3]], '3,20 kΩ')
        self.assertIn('Gemessen: 3,25 kΩ', task[-1])

    def test_two_parts_in_english(self):
        for part, values, tasks in (('widerstand', [1000, 2200], ('reihe', 'parallel', 'teiler', 'leistung')), ('kondensator', [1e-7, 2.2e-7], ('reihe', 'parallel')), ('spule', [1e-3, 2.2e-3], ('reihe', 'parallel'))):
            for what in tasks:
                question, given, choices, _, hints, rule = spiel.two(what, dict(werte=values, art_teil=part, reihe=sum(values)), random.Random(1))
                for text in (question, *choices.values(), *hints, rule):
                    self.assertIsNotNone(englisch.find(text), text)

    def test_combinational(self):
        for name in spiel.GATES:
            rule, gates, _ = spiel.logik.TYPES[name]
            width = len(gates[0][0])
            sample = dict(name=name, title='Chip in Ordnung', gatter=(rule,width),
                          rows=[('Gatter 1','ok',''), ('Gatter 2','ok','')])
            g = self.game('kombi', **sample)
            self.assertNotIn(name, str(g.shown()))
            inputs = [int(x[-1]) for x in g.given[1:]]
            def output(values):
                return int({'UND': all(values), 'ODER': any(values), 'NICHT': not values[0],
                            'NAND': not all(values), 'NOR': not any(values), 'EXOR': sum(values)==1}[rule])
            x = output(inputs[:width])
            self.assertEqual(g.answer, str(x)+str(output([x]+inputs[width:])))
            self.assertFalse(g.ask(dict(sample, signal='defekt')))
            self.assertFalse(g.ask(dict(sample, signal='ok', rows=[])))
