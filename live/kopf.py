"""Welcher Kopf steckt? Liest den schwarzen Code links und rechts am Deckel aus einem Graubild. Zuerst mit gezeichneten Testbildern.

Maße in mm wie in koepfe/smd/mechanik/smd.scad: oben ein Balken, darunter vier Felder (Nummer 1 bis 15) und ein Prüffeld.
Im Zweifel heißt es „unlesbar“, dann wählt man den Kopf am Handy oder PC. Das Bild allein schaltet nie etwas ein.
"""
import base64
import math
import random
import struct
import zlib

HEADS = {1: 'SMD-Deckel klein', 2: 'SMD-Deckel klein, für Kondensatoren', 3: 'SMD-Deckel groß', 4: 'SMD-Deckel groß, für Kondensatoren', 5: 'ESP-Kopf', 6: 'Pico-Kopf',
         **{n: f'Adapter oder eigener Kopf Nummer {n}' for n in range(7, 16)}}
SIDE, BAR, FIELD, STEP, TOP = 22.9, (4.4, 2.4, 7.5), 2.4, 3.2, 4.3      # Abstand zur Mitte; Balken (breit, hoch, Mitte y); Feld, Abstand, Mitte y des obersten
SCALE, SIZE = 5, (320, 220)                          # Bildpunkte je mm, Ausschnitt um die Mitte des Sockels


def fields(number):
    bits = [number >> i & 1 for i in (3, 2, 1, 0)]
    return bits+[sum(bits) % 2]


def dark_spots(grey, width, height, scale):
    """Dunkle Flecken etwa in Balkengröße: (x, y). Dunkel heißt deutlich dunkler als die Umgebung, damit Schatten nicht stören"""
    half = int(6*scale)
    total = [[0]*(width+1)]
    for y in range(height):
        run, above, row = 0, total[-1], [0]
        for x, v in enumerate(grey[y*width:(y+1)*width]):
            run += v
            row.append(above[x+1]+run)
        total.append(row)
    dark = bytearray(width*height)
    for y in range(height):
        y0, y1 = max(0, y-half), min(height, y+half+1)
        a, b = total[y0], total[y1]
        for x in range(width):
            x0, x1 = max(0, x-half), min(width, x+half+1)
            if grey[y*width+x]*(y1-y0)*(x1-x0) < .7*(b[x1]-b[x0]-a[x1]+a[x0]):
                dark[y*width+x] = 1
    spots, want = [], BAR[0]*BAR[1]*scale*scale
    for start in range(width*height):
        if not dark[start]:
            continue
        dark[start], todo, seen = 0, [start], []
        while todo:
            at = todo.pop()
            seen.append(at)
            x = at % width
            for n in ((at-1 if x else -1), (at+1 if x < width-1 else -1), at-width, at+width):
                if 0 <= n < width*height and dark[n]:
                    dark[n] = 0
                    todo.append(n)
        if .6*want < len(seen) < 1.5*want:
            spots.append((sum(a % width for a in seen)/len(seen), sum(a//width for a in seen)/len(seen)))
    return spots


def read(grey, width, height, scale=SCALE):
    """dict(state='ok', number, angle) oder state 'unlesbar' (Code da, aber nicht eindeutig) oder 'kein'"""
    def mean(at, x, y, r):                           # Mittelwert um einen Punkt in mm; None außerhalb des Bildes
        cx, cy = at(x, y)
        n = max(1, int(r*scale))
        if not (n <= cx < width-n-1 and n <= cy < height-n-1):
            return None
        cx, cy = round(cx), round(cy)
        return sum(sum(grey[j*width+cx-n:j*width+cx+n+1]) for j in range(cy-n, cy+n+1))/(2*n+1)**2

    def one(at, side):
        """Nummer eines der zwei Codes, 0 wenn er nicht sicher lesbar ist, None wenn da kein Balken ist"""
        bar = [mean(at, side+x, BAR[2], .5) for x in (-1.4, 0, 1.4)]
        round_ = [mean(at, side+x, y, .25) for x, y in ((-3.1, BAR[2]), (3.1, BAR[2]), (0, 9.5))]
        if None in bar+round_ or max(bar) > .6*min(round_):
            return None
        black, bits = sum(bar)/3, []
        for i in range(5):
            y = TOP-i*STEP
            here, white = mean(at, side, y, .7), [mean(at, side+x, y, .3) for x in (-2.2, 2.2)]
            if here is None or None in white or min(white)-black < 30:
                return 0
            fill = (sum(white)/2-here)/(sum(white)/2-black)
            if .3 < fill < .7 or not -.3 < fill < 1.3:
                return 0
            bits.append(fill > .5)
        number = sum(b << 3-i for i, b in enumerate(bits[:4]))
        return number if number and sum(bits) % 2 == 0 else 0

    spots, found, near = dark_spots(grey, width, height, scale), set(), False
    for i, (ax, ay) in enumerate(spots):
        for bx, by in spots[i+1:]:
            real = math.hypot(bx-ax, by-ay)/(2*SIDE)
            if not .85*scale < real < 1.15*scale:
                continue
            for flip in (1, -1):                     # welcher Balken ist der linke?
                ux, uy = flip*(bx-ax)/2/SIDE, flip*(by-ay)/2/SIDE
                mx, my = (ax+bx)/2, (ay+by)/2
                at = lambda x, y, ux=ux, uy=uy, mx=mx, my=my: (mx+x*ux+(y-BAR[2])*uy, my+x*uy-(y-BAR[2])*ux)
                left, right = one(at, -SIDE), one(at, SIDE)
                if left is None or right is None:
                    continue
                near = True
                if left and left == right:
                    found.add((left, round(math.degrees(math.atan2(uy, ux)))))
    if len(found) == 1:
        number, angle = found.pop()
        return dict(state='ok', number=number, angle=angle)
    return dict(state='unlesbar' if near or found or spots else 'kein')


# ---- Testbilder ----
SAMPLES = {'gut': 'Gutes Bild', 'schief': 'Schief gesteckt', 'dunkel': 'Wenig Licht, verrauscht', 'schatten': 'Licht von der Seite', 'gedreht': 'Um 180° gedreht',
           'glanz': 'Glanz auf einem Feld', 'verdeckt': 'Eine Seite verdeckt', 'ohne': 'Kein Kopf aufgesteckt'}


def picture(number, sample='gut', angle=0., shift=(0, 0), seed=1):
    """Graubild des Deckels von oben"""
    dice, (width, height) = random.Random(seed), SIZE
    angle += {'schief': 5, 'gedreht': 180}.get(sample, 0)
    c, s, ink = math.cos(math.radians(angle)), math.sin(math.radians(angle)), 45
    boxes = [] if sample == 'ohne' else [(sx, y, w/2, h/2) for sx in (-SIDE, SIDE) for y, w, h in
                                         [(BAR[2], BAR[0], BAR[1])]+[(TOP-i*STEP, FIELD, FIELD) for i, f in enumerate(fields(number)) if f]]
    out = bytearray(width*height)
    for py in range(height):
        for px in range(width):
            dx, dy = (px-width/2-shift[0])/SCALE, (py-height/2-shift[1])/SCALE
            x, y = dx*c+dy*s, dx*s-dy*c
            v = 215 if abs(x) < 27 and abs(y) < 22 and sample != 'ohne' else 95
            if abs(x) > 20:
                for bx, by, w, h in boxes:
                    if abs(x-bx) < w and abs(y-by) < h:
                        v = ink
            if sample == 'glanz' and math.hypot(x-SIDE, y-TOP+3*STEP) < 1.6:
                v = 250
            if sample == 'verdeckt' and x > 17 and -6 < y < 4:
                v = 120
            if sample == 'dunkel':
                v = v*.35+dice.gauss(0, 5)
            else:
                v += dice.gauss(0, 4)
            if sample == 'schatten':
                v *= .5+.5*(px/width)
            out[py*width+px] = max(0, min(255, int(v)))
    # etwas unscharf, wie durch eine echte Linse
    soft = bytearray(out)
    for y in range(1, height-1):
        a, b, d = out[(y-1)*width:y*width], out[y*width:(y+1)*width], out[(y+1)*width:(y+2)*width]
        soft[y*width+1:(y+1)*width-1] = bytes((a[x]+d[x]+b[x-1]+b[x+1]+2*b[x])//6 for x in range(1, width-1))
    return bytes(soft)


def png(grey, width, height):
    part = lambda kind, data: struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data))
    rows = b''.join(b'\0'+grey[y*width:(y+1)*width] for y in range(height))
    return b'\x89PNG\r\n\x1a\n'+part(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, 0))+part(b'IDAT', zlib.compress(rows, 6))+part(b'IEND', b'')


def check(number, sample):
    """Wirft KeyError oder ValueError bei unbekannten Namen"""
    number = int(number)
    HEADS[number], SAMPLES[sample]
    grey = picture(number, sample)
    r = read(grey, *SIZE)
    if r['state'] == 'ok':
        turn = abs(r['angle']) > 90
        lean = (r['angle']+90) % 180-90
        rows = [('Nummer', 'ok', f"{r['number']}, links und rechts gleich gelesen"), ('Lage', 'teil' if turn else 'ok', ('um 180° gedreht' if turn else 'richtig herum')+(f', {abs(lean)}° schief' if lean else ''))]
        signal, title = 'ok', HEADS[r['number']]
    elif r['state'] == 'kein':
        signal, title, rows = 'normal', 'Kein Code gesehen', [('Bedeutet', 'normal', 'nur der Hebelsockel, oder die SMD-Platte ohne Deckel'), ('Weiter', 'normal', 'am Handy oder PC bestätigen')]
    else:
        signal, title, rows = 'teil', 'Code nicht lesbar', [('Weiter', 'teil', 'Kopf am Handy oder PC wählen, oder abwischen und neu versuchen')]
    return dict(signal=signal, title=title, rows=rows, simulated=True, image='data:image/png;base64,'+base64.b64encode(png(grey, *SIZE)).decode())
