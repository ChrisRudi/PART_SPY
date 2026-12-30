import json
import re
import unittest

import bauteile
import display
import englisch
import kopf
import logik
import module
import muster
import quelle
import selbsttest
import usb


def texts(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from texts(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from texts(v)
    elif isinstance(x, str) and not re.fullmatch(r'data:.*|[a-z_0-9]+', x, re.S):
        yield x


class English(unittest.TestCase):
    def test_words(self):
        for de, en in englisch.WORDS.items():
            self.assertEqual((de.count('#'), de.count('§')), (en.count('#'), en.count('§')), de)
            self.assertNotRegex(en, '[äöüß]', de)

    def test_numbers(self):
        self.assertEqual(englisch.find('Widerstand 4,7 kΩ an 5 und 9'), 'Resistor 4.7 kΩ on 5 and 9')
        self.assertEqual(englisch.find('Logikchip 74HC00 ab Kontakt 3'), 'Logic chip 74HC00 from contact 3')
        self.assertEqual(englisch.find('http://127.0.0.1:8088/'), None)
        self.assertEqual(englisch.find('1.234,5 mV'), '1,234.5 mV')

    def test_everything_from_the_server(self):
        """Jeder Text der simulierten Prüfungen hat eine Übersetzung"""
        all_of = [[quelle.PARTS[k][0] for k in quelle.PARTS], bauteile.info(), bauteile.GROUPS, logik.SAMPLES, kopf.HEADS, kopf.SAMPLES, module.INFO, selbsttest.SAMPLES, [v[0] for v in muster.SPREAD.values()]]
        all_of += [bauteile.check(k, s) for g in bauteile.info().values() for k in g for s in ('gut', 'defekt')]
        all_of += [usb.check('kabel', k) for k in usb.CABLES]+[usb.check('netzteil', k) for k in usb.SUPPLIES]
        all_of += [selbsttest.check(k) for k in selbsttest.SAMPLES]
        all_of += [logik.check(k, s, str(p)) for k in ('74HC00', '4069') for s in logik.SAMPLES for p in logik.PLACES if logik.fits(k, p)]
        missing = sorted({x for x in texts(json.loads(json.dumps(all_of))) if englisch.find(x) is None})
        self.assertEqual(missing, [])

    def test_display(self):
        englisch.an = True
        try:
            self.assertEqual(display.pages(dict(signal='ok', title='Widerstand', rows=[('Widerstand', 'ok', '4,7 kΩ')])), [['anzeige ok|Resistor|Resistor: 4.7 kΩ']])
            self.assertIn('Insert a part', display.text_page('normal', 'x', 'Bauteil einlegen,')[0])
        finally:
            englisch.an = False
        self.assertIn('Bauteil einlegen', display.text_page('normal', 'x', 'Bauteil einlegen,')[0])


if __name__ == '__main__':
    unittest.main()
