"""Rückt die beweglichen Bauteile einer Platine auf kurze Wege (simuliertes Abkühlen). Wird von platzieren.py benutzt.

Jedes Teil ist ein Kasten im Raster, jedes Netz kostet seinen halben Umfang. Überlappung ist am Anfang billig und am Ende verboten."""
import numpy as np
from numba import njit, prange


@njit(cache=True)
def _netz(n, na, nt, np_, px, py, fx0, fy0, fx1, fy1):
    x0, y0, x1, y1 = fx0[n], fy0[n], fx1[n], fy1[n]
    for k in range(na[n], na[n+1]):
        a, b = px[nt[k], np_[k]], py[nt[k], np_[k]]
        x0, x1, y0, y1 = min(x0, a), max(x1, a), min(y0, b), max(y1, b)
    return x1-x0+y1-y0 if x1 >= x0 else 0.


@njit(cache=True, fastmath=True)
def _eng(a, i, j, h, b, p, hh, bb, summe):
    """Überlappung eines Kastens mit allen anderen und mit der gesperrten Fläche, in Rasterfeldern."""
    s = 4*(summe[i+h, j+b]-summe[i, j+b]-summe[i+h, j]+summe[i, j])
    for t in range(len(hh)):
        if t != a:
            y = min(i+h, p[t, 0]+hh[t])-max(i, p[t, 0])
            if y > 0:
                x = min(j+b, p[t, 1]+bb[t])-max(j, p[t, 1])
                if x > 0:
                    s += x*y
    return s


@njit(parallel=True, cache=True)
def kuehlen(saat, schritte, t0, t1, summe, hoch, breit, dx, dy, zahl, pos, dreh, na, nt, np_, gew, ta, tn, fx0, fy0, fx1, fy1, raster, gruppe, s0, s1, weit):
    """Alle Startwerte zugleich; zurück kommen Lage, Drehung, Weglänge und Überlappung je Lauf."""
    n, laeufe = len(zahl), len(saat)
    P, D, W, U = np.zeros((laeufe, n, 2), np.int64), np.zeros((laeufe, n), np.int64), np.zeros(laeufe), np.zeros(laeufe)
    H, B = summe.shape[0]-1, summe.shape[1]-1
    for l in prange(laeufe):
        np.random.seed(saat[l])
        p = pos.copy(); d = dreh.copy(); hh, bb = np.zeros(n, np.int64), np.zeros(n, np.int64)
        m = dx.shape[2]
        px, py = np.zeros((n, m)), np.zeros((n, m))

        for t in range(n):
            hh[t], bb[t] = hoch[t, d[t]], breit[t, d[t]]
            for k in range(zahl[t]):
                px[t, k], py[t, k] = p[t, 1]*raster+dx[t, d[t], k], p[t, 0]*raster+dy[t, d[t], k]
        for s in range(schritte):
            f = s/schritte
            T = t0*(t1/t0)**f
            strafe = s0*(s1/s0)**min(1., f*1.3)
            a = np.random.randint(n); b = -1
            if np.random.random() < .3:
                b = np.random.randint(n)
                if b == a or gruppe[a] != gruppe[b]:
                    b = -1
            alt_a = (p[a, 0], p[a, 1], d[a])
            neu_d = d[a]
            if b >= 0:
                neu_i, neu_j, neu_d = p[b, 0], p[b, 1], d[b]
            else:
                w = np.random.random()
                if w < .25:
                    neu_d = np.random.randint(4)
                if w < .35 and ta[a+1] > ta[a]:          # in die Mitte eines seiner Netze
                    q = tn[np.random.randint(ta[a], ta[a+1])]
                    k = np.random.randint(na[q], na[q+1])
                    neu_i = int(py[nt[k], np_[k]]/raster)+np.random.randint(-16, 17)-hoch[a, neu_d]//2; neu_j = int(px[nt[k], np_[k]]/raster)+np.random.randint(-16, 17)-breit[a, neu_d]//2
                else:
                    r = max(3, int(weit*(1-f)**2)) if np.random.random() < .9 else 60
                    neu_i, neu_j = p[a, 0]+np.random.randint(-r, r+1), p[a, 1]+np.random.randint(-r, r+1)
                neu_i, neu_j = min(max(neu_i, 0), H-hoch[a, neu_d]), min(max(neu_j, 0), B-breit[a, neu_d])
            vor = nach = 0.
            for t in (a, b):
                if t >= 0:
                    for k in range(ta[t], ta[t+1]):
                        vor += gew[tn[k]]*_netz(tn[k], na, nt, np_, px, py, fx0, fy0, fx1, fy1)
            if b < 0:
                vor += strafe*_eng(a, p[a, 0], p[a, 1], hh[a], bb[a], p, hh, bb, summe)
                nach += strafe*_eng(a, neu_i, neu_j, hoch[a, neu_d], breit[a, neu_d], p, hh, bb, summe)
            for t, i, j, e in ((a, neu_i, neu_j, neu_d), (b, alt_a[0], alt_a[1], alt_a[2])):
                if t >= 0:
                    p[t, 0], p[t, 1], d[t] = i, j, e
                    for k in range(zahl[t]):
                        px[t, k], py[t, k] = j*raster+dx[t, e, k], i*raster+dy[t, e, k]
            for t in (a, b):
                if t >= 0:
                    for k in range(ta[t], ta[t+1]):
                        nach += gew[tn[k]]*_netz(tn[k], na, nt, np_, px, py, fx0, fy0, fx1, fy1)
            if nach <= vor or np.random.random() < np.exp((vor-nach)/T):
                hh[a], bb[a] = hoch[a, neu_d], breit[a, neu_d]
                if b >= 0:
                    hh[b], bb[b] = hoch[b, d[b]], breit[b, d[b]]
                continue
            for t, i, j, e in ((a, alt_a[0], alt_a[1], alt_a[2]), (b, neu_i, neu_j, neu_d)):
                if t >= 0:
                    p[t, 0], p[t, 1], d[t] = i, j, e
                    for k in range(zahl[t]):
                        px[t, k], py[t, k] = j*raster+dx[t, e, k], i*raster+dy[t, e, k]
        for q in range(len(gew)):
            W[l] += gew[q]*_netz(q, na, nt, np_, px, py, fx0, fy0, fx1, fy1)
        for t in range(n):
            U[l] += _eng(t, p[t, 0], p[t, 1], hh[t], bb[t], p, hh, bb, summe)
        P[l], D[l] = p, d
    return P, D, W, U


def ruecken(pl, platine, frei, fest, naehe=(), luft=.25, laeufe=6, schritte=4_000_000, saat=1, gewicht=lambda netz: 1., grob=(20., .5, .15, 1.), fein=(8., .05, 1.5, 30.), still=('"GND"', '"+5V"', '"+3V3"', '"DUT_V"')):
    """frei: Raster ohne die beweglichen Teile. naehe: Tripel ((ref, pin), (ref, pin), Gewicht), die beisammen liegen sollen. gewicht: wie wichtig ein kurzer Weg für ein Netz ist. Setzt platine.lage neu."""
    R = pl.R; refs = [r for r in platine.lage if r not in fest]; nr = {r: i for i, r in enumerate(refs)}; n = len(refs)
    pads = {}
    for r in platine.lage:
        f = platine.fp[platine.teile[r]['fp']][0]; s = -1 if r in platine.unten else 1
        for p in pl.kinder(f, 'pad'):
            a = pl.kinder(p, 'at')[0]; k = p[1].strip('"')
            if (r, k) in platine.netze and (r, k) not in pads:
                pads[r, k] = (float(a[1]), float(a[2])*s)
    netze = {}
    for q, name in platine.netze.items():
        if name not in still and q in pads:
            netze.setdefault(name, []).append(q)
    listen = [(q, gewicht(n.strip('"'))) for n, q in netze.items() if len(q) > 1]+[([a, b], g) for a, b, g in naehe if a in pads and b in pads]
    je = {r: [] for r in refs}; na, nt, np_, gew = [0], [], [], []
    F = np.full((4, len(listen)), 0.); F[0] = F[1] = 1e9; F[2] = F[3] = -1e9
    for i, (qs, g) in enumerate(listen):
        gew.append(g)
        for r, k in qs:
            if r in nr:
                if k not in je[r]:
                    je[r].append(k)
                nt.append(nr[r]); np_.append(je[r].index(k))
            else:
                x, y = platine.pin(r, k); x, y = x+platine.b/2, platine.t/2-y
                F[0, i], F[1, i], F[2, i], F[3, i] = min(F[0, i], x), min(F[1, i], y), max(F[2, i], x), max(F[3, i], y)
        na.append(len(nt))
    m = max(map(len, je.values())) or 1
    hoch, breit, dx, dy, ur = np.zeros((n, 4), np.int64), np.zeros((n, 4), np.int64), np.zeros((n, 4, m)), np.zeros((n, 4, m)), np.zeros((n, 4, 2))
    pos, dreh = np.zeros((n, 2), np.int64), np.zeros(n, np.int64)
    for i, r in enumerate(refs):
        for e, w in enumerate((0, 90, 180, 270)):
            k = pl.kasten(platine.kontur(r), w); l = luft/2
            hoch[i, e], breit[i, e] = int(np.ceil((k[3]-k[1]+2*l)/R-1e-6)), int(np.ceil((k[2]-k[0]+2*l)/R-1e-6))
            ur[i, e] = breit[i, e]*R/2-(k[0]+k[2])/2, hoch[i, e]*R/2-(k[1]+k[3])/2
            for q, pin in enumerate(je[r]):
                x, y = pl.dreh(*pads[r, pin], w); dx[i, e, q], dy[i, e, q] = ur[i, e, 0]+x, ur[i, e, 1]+y
        x, y, w = platine.lage[r]; dreh[i] = w//90
        pos[i] = np.clip(round((platine.t/2-y-ur[i, dreh[i], 1])/R), 0, frei.shape[0]-hoch[i, dreh[i]]), np.clip(round((x+platine.b/2-ur[i, dreh[i], 0])/R), 0, frei.shape[1]-breit[i, dreh[i]])
    ta, tn = [0], []
    for i in range(n):
        tn += sorted({q for q in range(len(listen)) for k in range(na[q], na[q+1]) if nt[k] == i}); ta.append(len(tn))
    masse = [(*hoch[i], *breit[i]) for i in range(n)]; arten = sorted(set(masse)); gruppe = np.array([arten.index(q) for q in masse])      # gleich große Teile dürfen Plätze tauschen
    A = lambda v: np.array(v, np.int64)
    fest_ = ~frei; summe = np.pad(np.cumsum(np.cumsum(fest_.astype(np.int64), 0), 1), ((1, 0), (1, 0)))
    def lauf(p0, d0, schritte, t0, t1, s0, s1, weit):
        P, D, W, U = kuehlen(np.arange(saat, saat+laeufe), int(schritte), t0, t1, summe, hoch, breit, dx, dy, A([len(je[r]) for r in refs]), p0, d0, A(na), A(nt), A(np_), np.array(gew), A(ta), A(tn), *F, R, gruppe, s0, s1, weit)
        return P, D, W, U
    P, D, W, U = lauf(pos, dreh, 1, 1e-9, 1e-9, 9., 9., 1); print(f'  vorher: Wege {W[0]/1000:.2f} m')
    P, D, W, U = lauf(pos, dreh, schritte, *grob, 160) if grob else (P, D, W, U)      # ohne grob: vorhandene Plätze nur nachbessern
    print('  grob:', ' '.join(f'{w/1000:.2f}m/{int(u)}' for w, u in zip(W, U)))
    best = None
    for b in np.argsort(W+U*.5)[:1]:                  # den besten ohne Überlappung nachsetzen, dann fein rücken
        g, p1, d1, offen = fest_.copy(), P[b].copy(), D[b].copy(), 0
        for i in sorted(range(n), key=lambda i: -hoch[i, 0]*breit[i, 0]):
            wahl = None
            sg = np.pad(np.cumsum(np.cumsum(g.astype(np.int64), 0), 1), ((1, 0), (1, 0)))
            for e in (d1[i], (d1[i]+1) % 4):
                h, c = hoch[i, e], breit[i, e]
                y, x = np.nonzero(sg[h:, c:]-sg[:-h, c:]-sg[h:, :-c]+sg[:-h, :-c] == 0)
                if len(y):
                    q = np.hypot(y-p1[i, 0], x-p1[i, 1]); k = q.argmin()
                    if wahl is None or q[k]+(e != d1[i])*4 < wahl[0]:
                        wahl = q[k]+(e != d1[i])*4, y[k], x[k], e
            if wahl is None:
                offen += 1; continue
            _, p1[i, 0], p1[i, 1], d1[i] = wahl
            g[p1[i, 0]:p1[i, 0]+hoch[i, d1[i]], p1[i, 1]:p1[i, 1]+breit[i, d1[i]]] = True
        P2, D2, W2, U2 = lauf(p1, d1, schritte, *fein, 40)
        k = int(np.argmin(W2+U2*50)); print(f'  fein: ohne Platz {offen}, ', ' '.join(f'{w/1000:.2f}m/{int(u)}' for w, u in zip(W2, U2)))
        if best is None or W2[k]+U2[k]*50 < best[0]:
            best = W2[k]+U2[k]*50, P2[k], D2[k], W2[k], U2[k]
    _, P, D, W, U = best
    for i, r in enumerate(refs):
        e = D[i]
        platine.lage[r] = (P[i, 1]*R+ur[i, e, 0]-platine.b/2, platine.t/2-P[i, 0]*R-ur[i, e, 1], int(e)*90)
    return W, U
