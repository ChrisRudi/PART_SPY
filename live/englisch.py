"""Texte fürs Display auf Englisch, mit demselben Wörterbuch wie die Oberfläche. Gleiche Regeln wie suche() in englisch.js"""
import json
import re
from pathlib import Path

an = False                                           # start.py --englisch
WORDS = json.loads((Path(__file__).resolve().parent/'englisch.json').read_text(encoding='utf-8'))
NUMBER = re.compile(r'(?:(?<![^\W_])|(?<=\bGP)|(?<=\bGPIO))\d+(?:[.,]\d+)*(?![A-Za-z\d])')
CODE = re.compile(r'[^\W_]*\d[^\W_]*')
SPLIT = {' | ': ' | ', '. ': '. ', '; ': '; ', ' · ': ' · ', ': ': ': ', ', ': ', ', ' / ': ' / ', ' + ': ' + ', ' = ': ' = ', ' oder ': ' or ', ' und ': ' and ', ' bei ': ' at ', ' bis ': ' to '}
UNITS = set('V mV µV kV A mA µA nA W mW k M Ω kΩ MΩ mΩ F pF nF µF mF H nH µH mH mm ns Hz kHz MHz s ms µs C K x e g b c d a f Pin Pico Code LED LEDs Typ'.split())


def number(z):
    swap = re.fullmatch(r'\d{1,3}(\.\d{3}){1,2}(,\d+)?|\d+,\d+', z)
    return '.'.join(x.replace('.', ',') for x in z.split(',')) if swap else z


def find(text):
    bare = NUMBER.sub('#', text)
    for key in (bare, CODE.sub('§', bare)):
        if key in WORDS:
            numbers, codes = iter(NUMBER.findall(text)), iter(CODE.findall(bare))
            return re.sub('[#§]', lambda m: number(next(numbers)) if m[0] == '#' else next(codes), WORDS[key])
    for de, en in SPLIT.items():
        if de in text:
            parts = [find(p) for p in text.split(de)]
            if None not in parts:
                return en.join(parts)
    if all(w in UNITS or re.search(r'\d', w) or not re.search('[a-zäöüß]', w) for w in re.findall(r'[^\W_]+', text)):
        return NUMBER.sub(lambda m: number(m[0]), text)
    return None


def t(text):
    return (find(text) or text) if an else text
