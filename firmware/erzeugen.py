"""Schreibt pruefwerte.h aus der Netzliste und schrift.h aus einer freien Schrift.

python erzeugen.py NETZLISTE            (kicad-cli sch export netlist --format kicadsexpr -o NETZLISTE ../probe/elektronik/probe.kicad_sch)
python erzeugen.py schrift SCHRIFT.ttf  (DejaVuSansMono.ttf, braucht Pillow)

Die Prüfwerte kommen Bauteil für Bauteil aus dem Schaltplan, nicht aus grenzen.h. So fällt ein Fehler in einem von beiden auf.
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent/'partspy'


def netlist(path):
    text, pins, value = Path(path).read_text(encoding='utf-8'), {}, {}
    value = dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"', text))
    for block in re.split(r'\(net\s', text[text.find('(nets'):])[1:]:
        name = re.search(r'\(name "(?:[^"]*/)?([^"/]*)"', block)[1]
        for ref, pin in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', block):
            pins[ref, pin] = name
    return pins, value


class Circuit:
    """Rechnet aus gewünschten Schaltern die Pegel an den Bausteinen, nur nach den Netznamen an ihren Beinen"""
    CHAIN = ('U5', 'U6', 'U7', 'U8', 'U25', 'U30', 'U31', 'U37')
    OUTPUT = {'15': 0, **{str(p): p for p in range(1, 8)}}
    PORT = {**{str(p): p+7 for p in range(1, 9)}, **{str(p): p-21 for p in range(21, 29)}}       # MCP23S17: Bein -> Bit, GPA unten

    def __init__(self, path):
        self.pins, self.value = netlist(path)
        self.bit = {self.pins[u, p]: 8*n+b for n, u in enumerate(self.CHAIN) for p, b in self.OUTPUT.items()}
        self.port = {u: {self.pins[u, p]: b for p, b in self.PORT.items()} for u in ('U17', 'U18', 'U33')}
        self.mux = {}                                # (Leitung, Kontakt) -> (Kanal, Freigabe)
        for (u, p), net in self.pins.items():
            if self.value.get(u) == '74HC4067PW' and re.fullmatch(r'K\d+', net):
                self.mux[self.pins[u, '1'][-1], int(net[1:])] = (9-int(p) if int(p) < 10 else 31-int(p), self.pins[u, '15'])
        self.gate = {'+': {}, '-': {}}               # Kontakt -> Netz am Gate
        for (q, p), net in self.pins.items():
            kind = {'AO3401A': '+', 'AO3400A': '-'}.get(self.value.get(q))
            if kind and p == '3' and re.fullmatch(r'K\d+', net):
                self.gate[kind][int(net[1:])] = self.pins[q, '1']
        self.place = {self.pins['U24', p]: (9-int(p) if int(p) < 10 else 31-int(p)) for p in [*map(str, range(2, 10)), *map(str, range(16, 24))]}

    def register(self, s):
        on = set(self.gate['+'].values())
        on -= {self.gate['+'][k] for k in s['plus']}                         # P-Kanal: 0 schaltet ein
        on |= {self.gate['-'][k] for k in s['minus']}
        on |= {f'SEL{i}' for i in range(4) if self.place[s['wahl']] >> i & 1}
        ohm = {'100': 1, '3.3k': 2, '100k': 3}
        for q in ('Q52', 'Q53', 'Q54'):
            other = next(r for (r, p), n in self.pins.items() if n == self.pins[q, '3'] and r != q)
            if ohm[self.value[other]] == s['bereich']:
                on.add(self.pins[q, '1'])
        near = {k for k in s['plus'] | s['minus'] | s['dig'] | {s[x] for x in 'abcd'} if 1 <= k <= 4}
        on |= {f'TRENN{k}' for k in range(1, 5) if k not in near}            # 1 zieht das Gate des Trennschalters auf Masse
        on |= {f'SENKE{k}' for k in range(1, 4) if k != s['senke']}          # der Emitter hängt am Register: 0 schaltet ein
        if s['hv']:
            on |= {f"HV{s['hv']}", 'HV_ZU', 'HV_TEIL'}
        if s['teiler']:
            on.add('HV_TEIL')
        if s['ref']:
            on.add('REF')
        if s['volt'] == 33:
            on.add('DIG_3V3')
        return sum(1 << self.bit[n] for n in on)

    def ports(self, s):
        out = []
        for u, lines in (('U17', 'AB'), ('U18', 'CD')):
            high = set()
            for line in lines:
                free = {f'{line}_E1', f'{line}_E2'}
                if s[line.lower()]:
                    channel, enable = self.mux[line, s[line.lower()]]
                    free.remove(enable)
                    high |= {f'{line}_S{i}' for i in range(4) if channel >> i & 1}
                high |= free
            high |= {'EN_5V'} if s['volt'] == 50 else {'EN_3V3'} if s['volt'] == 33 else set()
            high |= ({'ILIM_HOCH'} if s['gross'] else set()) | ({'HV_EN'} if s['hv'] else set())
            out.append(sum(1 << b for n, b in self.port[u].items() if n in high))
        return out

    def digital(self, contacts):
        return sum(1 << self.port['U33'][f'D{k}'] for k in contacts)


def examples(count=60):
    """Erlaubte Stellungen: erst einzeln, dann gemischt"""
    sys.path.insert(0, str(OUT.parents[1]/'live')); sys.dont_write_bytecode = True
    import geraet
    zero = dict(plus=set(), minus=set(), dig=set(), volt=0, gross=0, a=0, b=0, c=0, d=0, bereich=0, hv=0, senke=0, teiler=0, ref=0, wahl='GND')
    yield zero
    for k in range(1, 33):
        yield dict(zero, a=k, b=33-k, c=k, d=33-k, bereich=k % 3+1)
    for k in sorted(geraet.PLUS):
        yield dict(zero, plus={k}, volt=50)
    for k in sorted(geraet.MINUS):
        yield dict(zero, minus={k})
    for wahl in ('MESS_B', 'MESS_A', 'MESS_C', 'MESS_D', 'HV_MESS', 'HV_STROM', 'DUT_V', '+3V3', 'KRAFT', 'DAC_B', 'T1', 'T2', 'T3', 'T4', 'TEMP'):
        yield dict(zero, wahl=wahl)
    for k in range(1, 5):
        yield dict(zero, hv=k, wahl=f'T{k}', b=9, bereich=1)
    yield from (dict(zero, senke=k) for k in (1, 2, 3))
    yield from (dict(zero, ref=1), dict(zero, teiler=1), dict(zero, volt=33, gross=1, plus={3}, minus={7}))
    dice = random.Random(1)
    for _ in range(count):
        plus = set(dice.sample(sorted(geraet.PLUS), 3)); minus = set(dice.sample(sorted(geraet.MINUS-plus), 3)); dig = set(dice.sample(sorted(geraet.DIGITAL-plus-minus), 3))
        yield dict(zero, plus=plus, minus=minus, dig=dig, volt=dice.choice((33, 50)), gross=dice.randrange(2), bereich=dice.randrange(4), senke=dice.randrange(4), **{x: dice.randrange(33) for x in 'abcd'})


def check_values(path):
    c = Circuit(path)
    mask = lambda ks: sum(1 << k-1 for k in ks)
    rows = []
    for s in examples():
        u17, u18 = c.ports(s)
        st = [f"0x{mask(s['plus']):X}u", f"0x{mask(s['minus']):X}u", f"0x{mask(s['dig']):X}u", '0', s['volt'], s['gross'], s['a'], s['b'], s['c'], s['d'], s['bereich'], s['hv'], s['senke'], s['teiler'], s['ref'], c.place[s['wahl']]]
        rows.append(f"  {{{{{', '.join(map(str, st))}}}, 0x{c.register(s):016X}ull, 0x{u17:04X}, 0x{u18:04X}, 0x{c.digital(s['dig']):03X}}},")
    (OUT/'pruefwerte.h').write_text('''// Von erzeugen.py aus der Netzliste geschrieben, nicht von Hand ändern. Der Übersetzer rechnet jede Zeile nach.
#pragma once
#include "grenzen.h"

struct Pruefwert { Stellung s; uint64_t register64; uint16_t u17, u18, u33; };
constexpr Pruefwert PRUEFWERTE[] = {
'''+'\n'.join(rows)+'''
};
constexpr int falsch() {      // Nummer der ersten falschen Zeile, -1 = alles richtig
  int n = 0;
  for (const Pruefwert &p : PRUEFWERTE) {
    if (wort(p.s) != p.register64 || port17(p.s, true) != p.u17 || port18(p.s, true) != p.u18 || port33(p.s.dig) != p.u33 || verboten(p.s, true)) return n;
    n++;
  }
  return -1;
}
static_assert(falsch() == -1, "grenzen.h passt nicht zum Schaltplan");

// Was nie erlaubt sein darf
constexpr Stellung mit(uint32_t plus, uint32_t minus, int volt, int a = 0, int hv = 0, int senke = 0, uint32_t dig = 0) { Stellung s; s.plus = plus, s.minus = minus, s.volt = volt, s.a = a, s.hv = hv, s.senke = senke, s.dig = dig; return s; }
static_assert(verboten(mit(K(3), K(3), 50), true), "Plus und Minus zugleich");
static_assert(verboten(mit(K(1), 0, 50), true), "Plus an Kontakt 1");
static_assert(verboten(mit(0, K(5), 0), true), "Minus an Kontakt 5");
static_assert(verboten(mit(K(3), 0, 0), true), "Plus ohne Spannung");
static_assert(verboten(mit(0, 0, 120), true), "12 V");
static_assert(verboten(mit(0, 0, 0, 0, 1), false), "hohe Spannung ohne Taste");
static_assert(!verboten(mit(0, 0, 0, 0, 1), true), "hohe Spannung mit Taste");
static_assert(verboten(mit(0, 0, 50, 0, 1), true), "hohe Spannung und Versorgung");
static_assert(verboten(mit(0, 0, 0, 1, 1), true), "Messleitung am Kontakt mit hoher Spannung");
static_assert(verboten(mit(0, K(2), 0, 0, 2), true), "Minus am Kontakt mit hoher Spannung");
static_assert(verboten(mit(0, 0, 0, 0, 5), true), "hohe Spannung an Kontakt 5");
static_assert(verboten(mit(0, 0, 0, 0, 1, 1), true), "Senke am Kontakt mit hoher Spannung");
static_assert(verboten(mit(0, K(2), 0, 0, 0, 0, K(2)), true), "digital und Minus");
static_assert(!(wort(Stellung{}) & 0xFFFF0000ull) && (wort(Stellung{}) & 0xFFFF) == 0xFFFF, "in Ruhe ist jeder Versorgungsschalter aus");
''', encoding='utf-8', newline='\n')
    print(len(rows), 'Prüfwerte')


def browser_font():
    """schrift.h, wie sie die Oberfläche braucht: damit zeigt die Geräteansicht dieselben Punkte wie das Display"""
    text = (OUT/'schrift.h').read_text(encoding='utf-8')
    letters = ''.join(chr(int(x)) for x in re.search(r'ZEICHEN\[\] = \{([^}]*)', text)[1].split(','))
    rows = [''.join(re.findall(r'0x([0-9A-F]{3})0', x)).lower() for x in re.findall(r'^  \{(.*)\},$', text, re.M)]
    return json.dumps(dict(zeichen=letters, reihen=rows), ensure_ascii=False, indent=0)+'\n'


def for_browser():
    (OUT.parent.parent/'live/schrift.json').write_text(browser_font(), encoding='utf-8', newline='\n')


def font(path, wide=12, high=24, size=20):
    from PIL import Image, ImageDraw, ImageFont
    letters = ''.join(map(chr, range(32, 127)))+'äöüÄÖÜßΩµ°±−–„“×→✓✗…'
    face, rows = ImageFont.truetype(path, size), []
    for ch in letters:
        image = Image.new('L', (wide, high)); ImageDraw.Draw(image).text((0, 0), ch, 255, face)
        rows.append('  {'+', '.join(f'0x{sum((image.getpixel((x, y)) > 110) << 15-x for x in range(wide)):04X}' for y in range(high))+'},')
    (OUT/'schrift.h').write_text(f'''// Von erzeugen.py aus DejaVu Sans Mono gerechnet (freie Schrift, Lizenz: https://dejavu-fonts.github.io/License.html)
#pragma once
#include <stdint.h>
const int BUCHSTABE_B = {wide}, BUCHSTABE_H = {high};
const uint16_t ZEICHEN[] = {{{', '.join(str(ord(c)) for c in letters)}}};
const uint16_t SCHRIFT[][{high}] = {{
'''+'\n'.join(rows)+'\n};\n', encoding='utf-8', newline='\n')
    for_browser()
    print(len(letters), 'Zeichen')


if __name__ == '__main__':
    font(sys.argv[2]) if sys.argv[1] == 'schrift' else check_values(sys.argv[1])
