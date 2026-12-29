"""Geht sich jede Messung in jeder Lage aus? Spielt alle Belegungen gegen die Netzliste durch.

python messplan.py NETZLISTE      Netzliste vorher: kicad-cli sch export netlist --format kicadsexpr -o NETZLISTE elektronik/probe.kicad_sch
Geprüft wird nur, ob Leitungen und Schalter reichen. Genauigkeit, Schwingen und Wärme zeigt erst der Versuch.
"""
import re
import sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.dont_write_bytecode = True
import versorgung as v

ALLE = range(1, 33)


def einlesen(pfad):
    """Was hängt laut Netzliste an jedem Kontakt?"""
    t = Path(pfad).read_text(encoding='utf-8'); netz, wert = {}, {}
    for b in re.split(r'\(comp\s', t)[1:]:
        wert[re.search(r'\(ref "([^"]+)"', b)[1]] = re.search(r'\(value "([^"]*)"', b)[1]
    for b in re.split(r'\(net\s', t[t.find('(nets'):])[1:]:
        netz[re.search(r'\(name "(?:[^"]*/)?([^"/]*)"', b)[1]] = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', b)
    mux = {r: n[-1] for n in ('MESS_A', 'MESS_B', 'MESS_C', 'MESS_D') for r, p in netz[n] if wert[r].startswith('74HC4067') and p == '1'}
    linien = {k: {mux[r] for r, _ in netz[f'K{k}'] if r in mux} for k in ALLE}
    return dict(linien=linien, plus={k for k in ALLE if any(wert[r] == 'AO3401A' for r, _ in netz[f'K{k}'])},
                minus={k for k in ALLE if any(wert[r] == 'AO3400A' for r, _ in netz[f'K{k}'])},
                hv={k for k in ALLE if f'HB{k}' in netz}, senke={k for k in ALLE if f'SENKE{k}' in netz},
                digital={k for k in ALLE if any(wert[r].startswith('MCP23S17') for r, _ in netz.get(f'D{k}', []))})


def loesbar(hw, wuensche):
    """Wünsche: Liste (Kontakt, Aufgabe). Jede Messleitung erreicht gleichzeitig nur einen Kontakt."""
    wahl = []
    for k, w in wuensche:
        m = {('L', x) for x in hw['linien'][k]}
        o = {'speisen': [('L', 'A')], 'rueck': [('L', 'B')], 'fuehlen': [('L', 'C'), ('L', 'D')], 'basis': [('L', 'D')],
             'plus': [('S', k)] if k in hw['plus'] else [], 'minus': [('S', k)] if k in hw['minus'] else [],
             'masse': ([('S', k)] if k in hw['minus'] else [])+[('L', 'B')],
             'hv': [('S', k)] if k in hw['hv'] else [], 'senke': [('S', k)] if k in hw['senke'] else [],
             'logik': ([('S', k)] if k in hw['digital'] or k in hw['plus'] & hw['minus'] else [])+[('L', 'A'), ('L', 'D')]+([('L', 'B')] if k in hw['plus'] else [])}[w]
        wahl.append([x for x in o if x[0] == 'S' or x in m])
    wahl.sort(key=len)

    def weiter(i, belegt):
        return i == len(wahl) or any(weiter(i+1, belegt | ({x} if x[0] == 'L' else set())) for x in wahl[i] if x not in belegt)
    return weiter(0, frozenset())


REIHEN = [(k, k+1, k+2) for k in [*range(1, 15), *range(17, 31)]]


def dreibein(hw, schritte, wo=REIHEN):
    """schritte(a, b, c) -> Liste von Schaltstellungen. Zählt alle Lagen und alle Reihenfolgen der Beinchen."""
    gut = {r: [w for w in wo if all(loesbar(hw, s) for s in schritte(*[w[i] for i in r]))] for r in permutations(range(3))}
    return sum(map(len, gut.values())), 6*len(wo), sum(bool(x) for x in gut.values())


def npn(c, b, e): return [[(c, 'speisen'), (b, 'basis'), (e, 'rueck'), (x, 'fuehlen')] for x in (c, b, e)]
def npn_hv(c, b, e): return [[(c, 'hv'), (b, 'basis'), (e, 'rueck')]]
def pnp_hv(c, b, e): return [[(e, 'hv'), (b, 'senke'), (c, 'rueck')]]
# Einschaltwiderstand R_DS(on): Spannung zwischen Drain und Source mit eigenen Leitungen (C, D) messen
def rds_n(g, d, s): return [[(d, 'plus'), (s, 'minus'), (g, 'speisen'), (d, 'fuehlen'), (s, 'fuehlen')]]
def rds_p(g, d, s): return [[(s, 'plus'), (d, 'minus'), (g, 'masse'), (d, 'fuehlen'), (s, 'fuehlen')]]
def rds_hv(g, d, s): return [[(g, 'hv'), (d, 'speisen'), (s, 'rueck'), (d, 'fuehlen'), (s, 'fuehlen')]]
def triac_13(m1, m2, g): return [[(m2, 'plus'), (m1, 'minus'), (g, 'speisen')], [(m1, 'plus'), (m2, 'minus'), (g, 'rueck')]]
def triac_24(m1, m2, g): return [[(m2, 'plus'), (m1, 'speisen'), (g, 'masse')], [(m2, 'masse'), (m1, 'speisen'), (g, 'logik')]]


def einheiten(datei, name):
    alle = {s[1]: s for s in datei if isinstance(s, list) and s[0] == 'symbol'}; s = alle[name]
    basis = next((e[1] for e in s if isinstance(e, list) and e[0] == 'extends'), None); aus = defaultdict(dict)
    for u in alle.get(basis, s):
        if isinstance(u, list) and u[0] == 'symbol' and u[1].rsplit('_', 1)[1] in '01':
            for p in u:
                if isinstance(p, list) and p[0] == 'pin':
                    w = {e[0]: e[1] for e in p if isinstance(e, list)}; aus[u[1].rsplit('_', 2)[1]][w['number']] = (p[1], w['name'])
    return aus


def ics(dateien, bauform='DIP'):
    for f in dateien:
        d = v.lesen(v.SYMBOLE/f'{f}.kicad_sym')
        for name, pins, geh in v.symbole(v.SYMBOLE/f'{f}.kicad_sym'):
            strom = [p for p, (a, n) in pins.items() if a == 'power_in' and 'REF' not in n.upper()]
            minus = [p for p in strom if v.MINUS.match(pins[p][1])]; plus = [p for p in strom if p not in minus]
            if minus and plus and bauform in geh:
                n = v.polzahl(pins)
                for bau, wo in v.lagen(n, 'DIP', {}):
                    wo = [w for w in wo+[v.umgedreht(w, n) for w in wo] if all(p in w for p in pins)]
                    if wo: yield f, name, pins, plus, minus, wo, einheiten(d, name)


def logik(hw, liste):
    da = gut = 0
    for _, _, pins, plus, minus, wo, _ in liste:
        ein = [p for p, (a, _) in pins.items() if a in ('input', 'bidirectional')]
        wo = [w for w in wo if all(w[p] in hw['plus'] for p in plus) and all(w[p] in hw['minus'] for p in minus)]
        da += bool(wo); gut += any(loesbar(hw, [(w[p], 'logik') for p in ein]) for w in wo)
    return da, gut


def opv(hw, liste, hoch):
    """Alle Verstärker eines Chips: einer misst (Eingänge A und D, Ausgang C), die anderen werden ruhig gehalten."""
    da = gut = oben = 0
    for _, _, pins, plus, minus, wo, eh in liste:
        amps = []
        for u in eh.values():
            i, o = [p for p, (a, _) in u.items() if a == 'input'], [p for p, (a, _) in u.items() if a in ('output', 'open_collector')]
            if len(o) == 1 and len(i) >= 2: amps.append((i[:2], o[0]))
        wo = [w for w in wo if all(w[p] in hw['hv' if hoch else 'plus'] for p in plus) and all(w[p] in hw['minus'] for p in minus)]
        if not amps: continue
        da += bool(wo)

        def geht(w, k):
            (a, b), o = amps[k]; rest = [(w[p], 'logik') for j, (i, _) in enumerate(amps) if j != k for p in i]
            return loesbar(dict(hw, linien={x: hw['linien'][x]-({'C'} if x != w[o] else set()) for x in ALLE}), [(w[a], 'speisen'), (w[b], 'basis'), (w[o], 'fuehlen')]+rest)
        gut += any(all(geht(w, k) for k in range(len(amps))) for w in wo)
        oben += any(any(w[o] in hw['hv'] and geht(w, k) for k, (_, o) in enumerate(amps)) for w in wo)
    return len(liste), da, gut, oben


def main():
    jetzt = einlesen(sys.argv[1])
    print('Aus der Netzliste: Plus', sorted(jetzt['plus']), '| Minus', sorted(jetzt['minus']), '| alle vier Messleitungen an', sum(len(x) == 4 for x in jetzt['linien'].values()), 'Kontakten')
    print('Bis 36 V', sorted(jetzt['hv']), '| Senke', sorted(jetzt['senke']), '| digital', sorted(jetzt['digital']))
    L, O = list(ics(['74xx', '4xxx'])), list(ics(['Amplifier_Operational', 'Comparator'])); erste = [(1, 2, 3), (2, 3, 4)]
    for name, hw in (('SCHALTPLAN', jetzt),):
        print(f'\n=== {name}')
        paare = [(a, b) for a in ALLE for b in ALLE if a != b]
        print('Zweipole, vier Leitungen    ', sum(loesbar(hw, [(a, 'speisen'), (b, 'rueck'), (a, 'fuehlen'), (b, 'fuehlen')]) for a, b in paare), 'von', len(paare))
        print('Zweipole bis 36 V           ', sum(loesbar(hw, [(a, 'hv'), (b, 'rueck')]) for a, b in permutations(range(1, 5), 2)), 'von 12 an Kontakt 1 bis 4')
        for t, s, wo in (('Transistor bis 4 V', npn, REIHEN), ('NPN bis 36 V', npn_hv, erste), ('PNP bis 36 V', pnp_hv, erste), ('R_DS(on) N-Kanal, 110 mA', rds_n, REIHEN), ('R_DS(on) P-Kanal, 110 mA', rds_p, REIHEN), ('R_DS(on), 10 V am Gate', rds_hv, erste), ('Triac I und III, 110 mA', triac_13, REIHEN), ('Triac II und IV, um 10 mA', triac_24, REIHEN)):
            a, b, c = dreibein(hw, s, wo); print(f'{t:28}', a, 'von', b, f'Lagen, {c} von 6 Beinfolgen irgendwo')
        print('Logik: versorgbar, alle Eingänge steuerbar', *logik(hw, L), 'von', len(L))
        for t, h in (('5 V', False), ('bis 36 V', True)):
            print(f'OPV mit {t}: gesamt, versorgbar, alle Verstärker, einer bis zum oberen Anschlag', *opv(hw, O, h))
        nano = [w for _, n, pins, plus, minus, wo, _ in ics(['MCU_Module'], '') if n == 'Arduino_Nano_v3.x' for w in wo]
        print('Arduino Nano, Lagen mit 5 V und Masse', sum(w['27'] in hw['plus'] and bool({w['4'], w['29']} & hw['minus']) for w in nano), 'von', len(nano))


if __name__ == '__main__':
    main()
