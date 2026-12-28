"""Trifft ein Feld aus 5 x 5 Federstiften (Raster 1,27 mm, eine Ecke frei) die Anschlüsse kleiner SMD-Teile?

Übliche Nennmaße in mm. Ein Anschluss gilt als getroffen, wenn eine Stiftspitze mindestens RAND innerhalb liegt.
"""
import numpy as np

RAND, N = .05, 60000


def zwei(l, b, t):
    return [(-(l-t)/2, 0, t, b), ((l-t)/2, 0, t, b)]


TEILE = {   # Anschluss: Mitte x, y, Breite, Höhe
    '0603': zwei(1.6, .8, .35), '0805': zwei(2.0, 1.25, .5), '1206': zwei(3.2, 1.6, .5),
    'SOD-123 (Diode)': zwei(3.7, .55, .45),
    'SOT-23': [(-.95, -1.0, .42, .4), (.95, -1.0, .42, .4), (0, 1.0, .42, .4)],
    'SOT-223': [(x, -3.1, .7, .8) for x in (-2.3, 0, 2.3)] + [(0, 3.1, 3.0, .8)],
}


def treffer(teil, raster=1.27, n=5):
    r = np.random.default_rng(1)
    g = (np.arange(n)-(n-1)/2)*raster
    P = np.array([(x, y) for x in g for y in g][:-1])
    mitte = r.uniform(-raster/2, raster/2, (N, 2))
    w = r.uniform(0, 2*np.pi, N)
    D = P[None]-mitte[:, None]
    c, s = np.cos(w)[:, None], np.sin(w)[:, None]
    x, y = D[..., 0]*c+D[..., 1]*s, -D[..., 0]*s+D[..., 1]*c
    ok = np.ones(N, bool)
    for a, b, bx, by in teil:
        ok &= ((abs(x-a) < bx/2-RAND) & (abs(y-b) < by/2-RAND)).any(1)
    return ok.mean()


if __name__ == '__main__':
    print('Zufällig aufgelegt, alle Anschlüsse getroffen:')
    for name, teil in TEILE.items():
        print(f'{name:16} Raster 1,27 mm: {100*treffer(teil):5.1f} %   Raster 0,5 mm (11 x 11 = 120 Stifte): {100*treffer(teil, .5, 11):5.1f} %')
