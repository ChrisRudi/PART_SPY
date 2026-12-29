"""Selbsttest mit leerem Sockel. Zuerst mit einem simulierten Gerät, gesund und mit Fehlern. Urteilt nur nach den Messwerten."""
SAMPLES = {'gut': 'Gesundes Gerät', 'nullpunkt': 'Nullpunkt verschoben', 'referenz': 'Misst falsch', 'kontakt': 'Kontakt 7 ohne Verbindung', 'belegt': 'Bauteil noch im Sockel'}
REFERENCE = 1000.                                    # eingebauter genauer Widerstand in Ohm


def measured(sample):
    return dict(empty=.8 if sample == 'belegt' else 0, zero=.4 if sample == 'nullpunkt' else .02, reference=1041. if sample == 'referenz' else 1000.7,
                supplies={3.3: 3.31, 5: 4.98}, contacts=[k for k in range(1, 33) if not (sample == 'kontakt' and k == 7)], high=0.)


def judge(m):
    """empty, zero in mA; reference in Ohm; supplies in V; contacts: Kontakte mit Verbindung; high: Restspannung am 36-V-Teil"""
    de = lambda x, n: f'{x:.{n}f}'.replace('.', ',')
    if m['empty'] > .05:
        return dict(signal='teil', title='Sockel leer machen', rows=[('Sockel', 'teil', 'da steckt noch etwas, der Test hat nichts eingeschaltet')])
    off, gone = 100*(m['reference']/REFERENCE-1), sorted(set(range(1, 33))-set(m['contacts']))
    rows = [('Sockel', 'ok', 'leer'), ('Hohe Spannung', 'ok' if m['high'] < .5 else 'defekt', 'aus' if m['high'] < .5 else 'liegt noch an'),
            ('Nullpunkt', 'ok' if m['zero'] < .1 else 'teil', de(m['zero'], 2)+' mA'+('' if m['zero'] < .1 else ', wird ab jetzt abgezogen')),
            ('Referenz 1 kΩ', 'ok' if abs(off) < .5 else 'defekt', f"{de(m['reference'], 1)} Ω, Fehler {de(abs(off), 2)} %"),
            *[(f'Versorgung {de(v, 1)} V', 'ok' if abs(u/v-1) < .03 else 'defekt', de(u, 2)+' V') for v, u in m['supplies'].items()],
            ('Kontakte', 'defekt' if gone else 'ok', 'keine Verbindung: '+', '.join(map(str, gone)) if gone else 'alle 32 in Ordnung')]
    worst = 'defekt' if any(r[1] == 'defekt' for r in rows) else 'teil' if any(r[1] == 'teil' for r in rows) else 'ok'
    return dict(signal=worst, title={'ok': 'Gerät in Ordnung', 'teil': 'Gerät in Ordnung, Nullpunkt angepasst', 'defekt': 'Gerät nicht verwenden'}[worst], rows=rows)


def check(sample):
    SAMPLES[sample]
    return dict(judge(measured(sample)), simulated=True)
