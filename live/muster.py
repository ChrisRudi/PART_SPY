"""Vergleich mit einem Gutmuster: gut, unklar oder schlecht. Zeigt Abweichungen, beweist aber nicht, dass ein Teil echt ist."""
import auswertung
import quelle

GOOD, BAD = 3, 8                                     # Abweichung in Prozent: darunter gut, darüber schlecht
SPREAD = {'gleich': ('Wie das Muster', 1.01), 'grenz': ('Weicht etwas ab', 1.2), 'anders': ('Weicht stark ab', 1.8)}


def differ(a, b):
    """Mittlere Abweichung zweier Kurven in Prozent des Messbereichs"""
    if len(a) != len(b) or not a:
        raise ValueError('Kurven passen nicht zusammen')
    big = [max(abs(p[n]) for p in [*a, *b]) or 1 for n in (0, 1)]
    return 100*max((sum((p[n]-q[n])**2 for p, q in zip(a, b))/len(a))**.5/big[n] for n in (0, 1))


def judge(a, b, kinds=(None, None)):
    off = differ(a, b)
    text = f'{off:.1f} %'.replace('.', ',')
    if kinds[0] != kinds[1]:
        return dict(signal='defekt', title='Schlecht: andere Bauteilart', rows=[('Abweichung', 'defekt', text)])
    mark, title = ('ok', 'Gut') if off < GOOD else ('defekt', 'Schlecht') if off > BAD else ('teil', 'Unklar')
    return dict(signal=mark, title=title, rows=[('Abweichung der Kurve', mark, text+f'. Gut unter {GOOD} %, schlecht über {BAD} %')])


def check(part, other, spread, area):
    """part ist das Muster, other liegt jetzt im Sockel"""
    a, b = quelle.measure(part, area), quelle.measure(other, area, SPREAD[spread][1])
    kinds = [auswertung.two_pins(p, quelle.FREQ)['kind'] for p in (a, b)]
    return dict(judge(a, b, kinds), simulated=True)
