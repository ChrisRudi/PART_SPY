"""Farbringe mit der Kamera lesen und mit dem Messwert vergleichen: Widerstände, bedrahtete Spulen und NTCs mit drei Ringen.

Das Board macht ein Foto und schickt nur die Farben entlang einiger Linien zwischen den zwei Kontakten (Befehl „farben“), hier werden daraus Ringe.
Bis zum Vorversuch gerechnet: Lage und Maßstab des Bildes, und die Farben der Ringe. Ist das Lesen unsicher, gibt es keine Aussage.
NTCs von Vishay tragen drei Ringe wie ein Widerstand, zwei Ziffern und die Zahl der Nullen: https://www.vishay.com/docs/29049/ntcle100.pdf
"""
import math

from auswertung import number

NAMES = 'Schwarz', 'Braun', 'Rot', 'Orange', 'Gelb', 'Grün', 'Blau', 'Violett', 'Grau', 'Weiß', 'Gold', 'Silber'
LOOKS = (35, 32, 32), (115, 65, 40), (195, 40, 40), (235, 115, 45), (230, 200, 60), (50, 130, 70), (45, 85, 165), (125, 70, 145), (135, 135, 135), (235, 235, 235), (175, 135, 65), (190, 190, 195)
GOLD, SILVER = 10, 11
PERCENT = {1: 1., 2: 2., 5: .5, 6: .25, 7: .1, 8: .05, 3: .05, 4: .02, GOLD: 5., SILVER: 10.}      # Toleranzring
E24 = 10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91
SCALE, MIDDLE = 10., (320, 240)                      # Bildpunkte je mm und Mitte des Sockels im kleinen Foto
COUNT, LINES, GAP = 128, 5, 6                        # Farben je Linie, Linien nebeneinander, Abstand in Bildpunkten


def line(a, b, turned=False):
    """Linie im Foto entlang des Bauteils: (x, y, x2, y2). Welche Seite oben ist, zeigt erst das echte Gerät, darum turned"""
    (x, y), (x2, y2) = (((k-8.5)*2.54, 7.62) if k <= 16 else ((24.5-k)*2.54, -7.62) for k in (a, b))
    if math.sqrt((x-x2)**2+(y-y2)**2) < 7:           # so eng ist es umgebogen und liegt quer über dem Sockel, siehe Biegelehre in gehaeuse/README.md
        x = x2 = (x+x2)/2
        y2 = y-math.copysign(18, y)
    way = -SCALE if turned else SCALE
    return round(MIDDLE[0]+x*way), round(MIDDLE[1]+y*way), round(MIDDLE[0]+x2*way), round(MIDDLE[1]+y2*way)


def apart(a, b):
    """Abstand zweier Farben. Die Helligkeit zählt weniger, sie hängt vom Licht ab"""
    light = (sum(a)-sum(b))/3
    return math.sqrt((a[0]-a[1]-b[0]+b[1])**2+(a[1]-a[2]-b[1]+b[2])**2+.35*light*light)


def bodies(row):
    """Die drei häufigsten Farben einer Linie. Eine davon ist der Körper, die anderen sind Drähte und Sockel"""
    left, out = list(row), []
    while len(left) > len(row)//10 and len(out) < 3:
        out.append(max(left[::6], key=lambda c: sum(apart(c, x) < 22 for x in left[::3])))
        left = [x for x in left if apart(x, out[-1]) >= 30]
    return out


def bands(row, body):
    """Ringe auf einem Körper dieser Farbe: Liste aus mittleren Farben, von links nach rechts"""
    n = len(row)
    same = [apart(c, body) < 30 for c in row]
    inside = [i for i in range(n) if same[i] and sum(same[max(0, i-2):i+3]) >= 3]      # einzelne Treffer außerhalb zählen nicht
    if len(inside) < n//12:
        return []
    out, run = [], []
    for i in range(inside[0], inside[-1]+1):
        if not same[i]:
            run.append(row[i])
        elif run:
            if len(run) >= 3:
                keep = run[len(run)//4:len(run)-len(run)//4]      # die Ränder sind verwaschen
                out.append(tuple(sum(c[j] for c in keep)/len(keep) for j in range(3)))
            run = []
    return out


def values(seen):
    """Alle sinnvollen Lesarten: (Fehler, Wert, Toleranz in %, Farben)"""
    out = []
    costs = [[apart(c, look) for look in LOOKS] for c in seen]
    for turn in (False, True):
        row = costs[::-1] if turn else costs
        digits = 2 if len(row) < 5 else 3
        if not 3 <= len(row) <= 5:
            return []
        best = lambda c, allowed: sorted(allowed, key=lambda k: c[k])[:3]
        reads = [((), 0.)]
        for i in range(digits):
            reads = [(ks+(k,), e+row[i][k]) for ks, e in reads for k in best(row[i], range(1 if i == 0 else 0, 10))]
        for ks, e in reads:
            whole = 0
            for k in ks:
                whole = whole*10+k
            two = whole if digits == 2 else whole/10
            odd = 0 if min(abs(two/x-1) for x in E24) < (.001 if digits == 2 else .05) else 40      # solche Werte gibt es kaum
            for m in best(row[digits], range(12)):
                if m in (8, 9):
                    continue
                size = whole*(.1 if m == GOLD else .01 if m == SILVER else 10**m)
                if len(row) == digits+1:
                    out.append((e+row[digits][m]+odd, size, 20., (*ks, m)))
                    continue
                for t in best(row[digits+1], tuple(PERCENT)):
                    rare = 0 if t in (1, 2, GOLD, SILVER) else 25
                    out.append((e+row[digits][m]+row[digits+1][t]+odd+rare, size, PERCENT[t], (*ks, m, t)))
    return sorted((e/len(ks), size, tol, ks) for e, size, tol, ks in out)


def read(rows, near=None):
    """rows: Linien aus (R, G, B). near: Messwert, hilft nur zwischen fast gleich guten Lesarten. dict oder None"""
    votes = {}
    for row in rows:
        reads = sorted(x for body in bodies(row) for x in values(bands(row, body)))
        if not reads or reads[0][0] > 40:
            continue
        good = [x for x in reads if x[0] < reads[0][0]+4]
        fits = [x for x in good if near and abs(near/x[1]-1) < x[2]/100+.02]
        good = fits or good
        if near and not fits and len(good[0][3]) == 3:       # drei Ringe lassen sich in beide Richtungen lesen. Beim NTC ist nur eine davon nahe am Messwert
            away = lambda x: abs(math.log(near/x[1]))
            close = [x for x in good if away(x) < 1.1]
            if close and all(away(x) > 3 for x in good if x not in close):
                good = close
        if any(abs(x[1]/good[0][1]-1) > .01 for x in good):
            continue                                 # zwei verschiedene Werte passen gleich gut
        _, size, tol, ks = good[0]
        votes[size, tol, ks] = votes.get((size, tol, ks), 0)+1
    if not votes:
        return None
    (size, tol, ks), most = max(votes.items(), key=lambda x: x[1])
    if most < 2 or most <= sum(votes.values())/2:    # mehrere Linien müssen dasselbe sagen
        return None
    return dict(value=size, tol=tol, colours=[NAMES[k] for k in ks])


def look(t, a, b, near):
    """Foto machen lassen und lesen, None ohne Kamera oder ohne lesbare Ringe"""
    rows = []
    t.ask('licht 255 80')
    try:
        for turned in (False, True):
            text = t.ask('farben '+' '.join(map(str, (*line(a, b, turned), COUNT, LINES, GAP))))['farben']
            dots = [tuple(int(text[i+j:i+j+2], 16) for j in (0, 2, 4)) for i in range(0, len(text), 6)]
            seen = read([dots[i:i+COUNT] for i in range(0, len(dots), COUNT)], near)
            if seen:
                return seen
    finally:
        t.ask('licht 0 0')
    return None


def compare(t, r):
    """Widerstand oder Spule: Nennwert von den Ringen dazuschreiben. Passt er nicht, steht es dabei"""
    a, b = sorted(r['pins'])
    coil = r['title'] == 'Spule'
    value, unit = r['result']['value'], 'H' if coil else 'Ω'
    try:
        seen = look(t, a, b, value*1e6 if coil else value)      # auf Spulen stehen µH
    except Exception as e:                           # ohne Kamera gilt die Messung allein
        if type(e).__name__ != 'Trouble':
            raise
        return r
    if not seen:
        return r
    want = seen['value']*(1e-6 if coil else 1)
    off = (value/want-1)*100
    good = abs(off) <= seen['tol']+(8 if coil else 2)      # so ungenau darf die Messung selbst sein
    rows = r['rows']+[('LN' if coil else 'RN', 'ok' if good else 'teil', f"{number(want, unit)} bei ±{seen['tol']:g} %, gemessen {off:+.1f} %".replace('.', ',').replace('-', '−')), ('Farbringe', 'ok' if good else 'teil', ', '.join(seen['colours']))]
    if not good:
        three = len(seen['colours']) == 3 and not coil
        rows.append(('Hinweis', 'teil', 'Drei Ringe und ein anderer Messwert: vielleicht ein NTC, der Nennwert gilt bei 25 °C. Mit den Fingern wärmen und noch einmal messen' if three else 'Messwert und Farbringe passen nicht zusammen: überlastet, defekt oder falsch gelesen'))
    return dict(r, rows=rows, signal='ok' if good else 'teil')
