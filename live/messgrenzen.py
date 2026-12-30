"""Kleinster und größter sinnvoll messbarer Wert, mit den Programmen des Geräts an der nachgebildeten Platine ermittelt.

python messgrenzen.py            schreibt MESSGRENZEN.md
"""
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import echt
from auswertung import number
from nachbau import Nachbau, Speicher, widerstand

GOOD, SEEDS = .05, 3                                 # so weit darf der Wert danebenliegen, und das bei jedem Rauschen
STEPS = [m*10**e for e in range(-12, 8) for m in (1, 2.2, 4.7)]
KINDS = {
    'Widerstand': ('Ω', .1, 2.2e7, lambda x: widerstand(3, 5, x)),
    'Kondensator': ('F', 2.2e-11, 1e-2, lambda x: Speicher(3, 5, farad=x, ohm=.05)),
    'Spule': ('H', 1e-6, 1e2, lambda x: Speicher(3, 5, henry=x, ohm=min(20*x**.5*10, 2000.))),      # großer Wert, langer Draht
}


def tester(seed):
    board = Nachbau(None, seed=seed)

    def ask(text):
        r = board.answer(text)[0]
        if 'fehler' in r:
            raise echt.Trouble(r['fehler'])
        return r
    t = echt.Tester(ask)
    t.selftest()
    return t, board


def off(job):
    """Größte Abweichung bei diesem Wert, inf wenn nicht erkannt"""
    kind, value, freq = job
    worst = 0.
    for seed in range(1, SEEDS+1):
        t, board = tester(seed)
        board.part = KINDS[kind][3](value)
        r = t.show_two(3, 5, None, freq)
        worst = max(worst, abs(r['result']['value']/value-1) if r['title'] == kind else math.inf)
    return worst


def span(values, wrong):
    """Längster zusammenhängender Bereich, in dem es passt"""
    best = run = []
    for v, w in zip(values, wrong):
        run = run+[v] if w < GOOD else []
        best = run if len(run) > len(best) else best
    return best


def report():
    jobs = {(kind, freq): [x for x in STEPS if low*.99 <= x <= high*1.01] for kind, (_, low, high, _) in KINDS.items() for freq in ((None,) if kind == 'Widerstand' else (None, 20, 100, 1000, 2000))}
    flat = [(kind, x, freq) for (kind, freq), values in jobs.items() for x in values]
    with ProcessPoolExecutor(4) as pool:
        wrong = dict(zip(flat, pool.map(off, flat, chunksize=4)))
    lines = []
    for (kind, freq), values in jobs.items():
        good, unit = span(values, [wrong[kind, x, freq] for x in values]), KINDS[kind][0]
        lines.append(f"| {kind} | {'automatisch' if freq is None and kind != 'Widerstand' else 'Gleichstrom' if freq is None else f'{freq} Hz'} | {number(good[0], unit)} | {number(good[-1], unit)}{' *' if good[-1] == values[-1] else ''} |" if good else f'| {kind} | {freq} Hz | – | – |')
    return lines


if __name__ == '__main__':
    page = Path(__file__).with_name('MESSGRENZEN.md')
    lines = report()
    text = page.read_text(encoding='utf-8') if page.exists() else '<!-- Tabelle -->\n<!-- Ende -->\n'
    head, rest = text.split('<!-- Tabelle -->', 1)
    page.write_text(head+'<!-- Tabelle -->\n| Bauteil | Messung | von | bis |\n|---|---|---|---|\n'+'\n'.join(lines)+'\n<!-- Ende -->'+rest.split('<!-- Ende -->', 1)[1], encoding='utf-8', newline='\n')
    print('\n'.join(lines))
    sys.exit(0)
