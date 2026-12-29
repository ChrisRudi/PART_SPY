"""Welches Licht zeigt den Aufdruck am besten? Probiert zehn Einstellungen und nimmt die schärfste. Zuerst mit gezeichneten Oberflächen.

Licht ist eine Zahl mit 12 Bit: Bit 0 bis 7 die Felder des Rings (0 = rechts, dann gegen den Uhrzeigersinn), Bit 8 bis 11 die LEDs an den Säulen.
"""
import base64
import math
from functools import lru_cache

import kopf

W, H = 200, 56
RING, SIDE = 0xFF, 0xF00
TRIES = {'Ring ganz': RING, 'Ring rechts': 0b10000011, 'Ring oben': 0b00001110, 'Ring links': 0b00111000, 'Ring unten': 0b11100000,
         'Seite hinten rechts': 1 << 8, 'Seite hinten links': 1 << 9, 'Seite vorne links': 1 << 10, 'Seite vorne rechts': 1 << 11, 'Seite alle vier': SIDE}
SURFACES = {'graviert': 'Graviert (Laser, kaum sichtbar)', 'bedruckt': 'Weiß bedruckt', 'glanz': 'Bedruckt und glänzend'}
FONT = {'7': '1F1E1D1C1A1911', '4': '02060A121F0202', 'H': '1111111F111111', 'C': '0E11101010110E', '0': '0E11131519110E'}
FONT['7'] = '1F010204080808'


@lru_cache
def relief():
    """1 = Buchstabe. „74HC00“, je Punkt 4 Bildpunkte, leicht weichgezeichnet"""
    flat = [[0.]*W for _ in range(H)]
    for n, letter in enumerate('74HC00'):
        for row in range(7):
            bits = int(FONT[letter][2*row:2*row+2], 16)
            for col in range(5):
                if bits >> 4-col & 1:
                    for y in range(4):
                        for x in range(4):
                            flat[14+row*4+y][22+n*26+col*4+x] = 1.
    return [[sum(flat[min(H-1, max(0, y+j))][min(W-1, max(0, x+i))] for i in (-1, 0, 1) for j in (-1, 0, 1))/9 for x in range(W)] for y in range(H)]


def picture(surface, light):
    """Graubild mit diesem Licht. Flaches Licht wirft an Kanten Schatten, steiles Licht spiegelt auf Glanz"""
    SURFACES[surface]
    if not 0 <= light < 4096:
        raise KeyError(light)
    r = relief()
    ring, side = [i for i in range(8) if light >> i & 1], [i for i in range(4) if light >> 8+i & 1]
    total = 30+10*len(ring)+20*len(side)
    ways = [(math.radians(45*i), 1.2) for i in ring]+[(math.radians(45+90*i), 22) for i in side]
    dx, dy = sum(k*math.cos(a) for a, k in ways), -sum(k*math.sin(a) for a, k in ways)
    out = bytearray()
    for y in range(H):
        for x in range(W):
            slope = (r[y][min(W-1, x+1)]-r[y][max(0, x-1)])*dx+(r[min(H-1, y+1)][x]-r[max(0, y-1)][x])*dy
            v = total*.45
            if surface == 'graviert':
                v += slope*4+r[y][x]*total*.03
            else:
                v += r[y][x]*total*.9
                if surface == 'glanz':
                    v += sum(170*math.exp(-((x-W/2-60*math.cos(math.radians(45*i)))**2+(y-H/2+20*math.sin(math.radians(45*i)))**2)/500) for i in ring)
            out.append(max(0, min(255, int(v+(x*7919+y*104729) % 7-3))))      # kleines festes Rauschen
    return bytes(out)


def sharp(grey):
    """Kontrast an Kanten: mittlerer Unterschied benachbarter Bildpunkte, übersteuerte Stellen zählen dagegen"""
    edges = sum(max(0, abs(grey[y*W+x+2]-grey[y*W+x])-8) for y in range(H) for x in range(W-2))+sum(max(0, abs(grey[(y+2)*W+x]-grey[y*W+x])-8) for y in range(H-2) for x in range(W))
    burnt = sum(v > 250 for v in grey)
    return edges/(2*W*H)*(1-min(1, 3*burnt/(W*H)))


def image(grey):
    return 'data:image/png;base64,'+base64.b64encode(kopf.png(grey, W, H)).decode()


def check(surface, light):
    """light 'auto' oder eine Zahl"""
    if light != 'auto':
        grey = picture(surface, int(light))
        return dict(signal='normal', title=f'Schärfe {sharp(grey):.1f}'.replace('.', ','), rows=[], image=image(grey), simulated=True)
    ranked = sorted(((sharp(picture(surface, m)), name, m) for name, m in TRIES.items()), reverse=True)
    best = ranked[0]
    return dict(signal='ok', title='Bestes Licht: '+best[1], light=best[2], image=image(picture(surface, best[2])), simulated=True,
                rows=[(name, 'ok' if i == 0 else 'normal', f'Schärfe {s:.1f}'.replace('.', ',')) for i, (s, name, _) in enumerate(ranked)])
