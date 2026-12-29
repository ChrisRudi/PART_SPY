"""Verleger für beliebige Platinen mit festen Plätzen: baut auf dem Router des KiCad-11-Servers MINT KiCad11 auf.

Neu gegenüber dort: beliebiger Umriss, mehrere Netze als Fläche auf einer eigenen Innenlage, mehrere Netze zugleich gerechnet,
und eine Nacharbeit, die offene Bahnen durch Wegräumen der Nachbarn doch noch unterbringt.
Kennt weder PART_SPY noch KiCad-Dateien, damit er später unverändert in den Server übernommen werden kann."""
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

import numpy as np
from numba import njit
from route import THIN, VIA, WIDE, Router, kind_at, largest

LEER = (np.zeros(0, np.int64),)*4


@njit(cache=True, nogil=True)
def _rein(hk, hn, n, k, c):
    i = n
    while i > 0:
        o = (i-1) >> 2
        if hk[o] <= k:
            break
        hk[i], hn[i] = hk[o], hn[o]; i = o
    hk[i], hn[i] = k, c
    return n+1


@njit(cache=True, nogil=True)
def _raus(hk, hn, n):
    """Den letzten Eintrag an die Spitze setzen und einsinken lassen (Haufen mit vier Kindern)."""
    n -= 1; k, c = hk[n], hn[n]; i = 0
    while True:
        a = 4*i+1
        if a >= n:
            break
        b = a
        for q in range(a+1, min(a+4, n)):
            if hk[q] < hk[b]:
                b = q
        if hk[b] >= k:
            break
        hk[i], hn[i] = hk[b], hn[b]; i = b
    hk[i], hn[i] = k, c
    return n


@njit(cache=True, nogil=True)
def verbinde(near, used, past, holes, net, breit, ab, zellen, folge, druck, hart, via_preis, kosten, her, marke, zeichen, grenze, w, hk, hn, y0, x0, H, B, ziel_gewicht):
    """Wie connect() im Server, aber im Ausschnitt (y0, x0, H, B), mit eigenem Haufen und stärkerem Zug zum Ziel.
    w: Fläche des Netzes (oder leer), dann geht jedes Stück für sich zur Fläche. Gibt die Wege (je mit -1 beendet) und die Zahl der offenen Stücke zurück."""
    lagen, HH, BB = near.shape[1:]
    gross = HH*BB; flaeche = len(w) > 0; platz = len(hk)-16
    baum = [int(c) for c in zellen[ab[folge[0]]:ab[folge[0]+1]]]
    wege = [0][:0]; offen = 0
    for z in folge[1:]:
        ziel = zellen[ab[z]:ab[z+1]]
        if flaeche:
            baum = [int(c) for c in ziel]
        zeichen += 2; n = 0; fertig = -1        # marke: zeichen = besucht, zeichen+1 = Ziel und noch nicht besucht
        zx0 = zy0 = 1 << 30; zx1 = zy1 = -1
        if not flaeche:
            for c in ziel:
                marke[c] = zeichen+1; s = c % gross
                zx0, zx1, zy0, zy1 = min(zx0, s % BB), max(zx1, s % BB), min(zy0, s//BB), max(zy1, s//BB)
        for c in baum:
            if (flaeche and w[c]) or (not flaeche and marke[c] == zeichen+1):
                fertig = -2; break
            s = c % gross; dx = dy = 0
            if not flaeche:
                dx, dy = max(zx0-s % BB, s % BB-zx1, 0), max(zy0-s//BB, s//BB-zy1, 0)
            if marke[c] != zeichen and n < platz:
                marke[c], kosten[c], her[c] = zeichen, 0., -1
                n = _rein(hk, hn, n, ziel_gewicht*(max(dx, dy)+.414*min(dx, dy)), c)
        if fertig == -2:
            continue
        zaehler = 0; istziel = False
        while n:
            f, c = hk[0], hn[0]; n = _raus(hk, hn, n)
            lage, s = c//gross, c % gross; iy, ix = s//BB, s % BB
            dx = dy = 0
            if not flaeche:
                dx, dy = max(zx0-ix, ix-zx1, 0), max(zy0-iy, iy-zy1, 0)
            if f > kosten[c]+ziel_gewicht*(max(dx, dy)+.414*min(dx, dy))+1e-3:
                continue
            if her[c] < -1:
                her[c] = -her[c]-2; fertig = c; break
            zaehler += 1
            if zaehler > grenze:
                break
            vor = her[c]; vy = vx = 9
            if vor >= 0 and vor//gross == lage:
                q = vor % gross; vy, vx = iy-q//BB, ix-q % BB
            for d in range(8):
                ux, uy = (1, 1, 0, -1, -1, -1, 0, 1)[d], (0, 1, 1, 1, 0, -1, -1, -1)[d]
                v, u = iy+uy, ix+ux
                if not (y0 <= v < y0+H and x0 <= u < x0+B):
                    continue
                art = -1; a = near[THIN, lage, v, u]
                if a == 0 or a == net:
                    art = THIN
                    if breit:
                        a = near[WIDE, lage, v, u]
                        if a == 0 or a == net:
                            art = WIDE
                if art < 0:
                    continue
                enge = used[art, lage, v, u]
                if hart and enge:
                    if art == WIDE and not used[THIN, lage, v, u]:
                        art, enge = THIN, 0
                    else:
                        continue
                schritt = 1.414 if ux and uy else 1.
                if (uy == 0 and lage % 2) or (ux == 0 and lage % 2 == 0):
                    schritt *= 1.15
                if breit and art == THIN:
                    schritt *= 2
                schritt *= (1+past[lage, v, u])*(1+druck*enge)
                if vy != 9 and (vx != ux or vy != uy):
                    schritt += .6
                neu = kosten[c]+schritt; e = (lage*HH+v)*BB+u; m = marke[e]
                if m != zeichen or neu < kosten[e]-1e-6:
                    ist = m == zeichen+1 or (m == zeichen and her[e] < -1) or (flaeche and w[e])
                    marke[e], kosten[e], her[e] = zeichen, neu, -c-2 if ist else c
                    dx = dy = 0
                    if not flaeche:
                        dx, dy = max(zx0-u, u-zx1, 0), max(zy0-v, v-zy1, 0)
                    if n < platz:
                        n = _rein(hk, hn, n, neu+ziel_gewicht*(max(dx, dy)+.414*min(dx, dy)), e)
            if holes[iy, ix]:
                continue
            gut, enge = True, 0
            for l in range(lagen):
                a = near[VIA, l, iy, ix]; gut = gut and (a == 0 or a == net); enge += used[VIA, l, iy, ix]
            if not gut or hart and enge:
                continue
            for l in range(lagen):
                if l == lage:
                    continue
                a = near[THIN, l, iy, ix]
                if a != 0 and a != net:
                    continue
                e = l*gross+s; m = marke[e]; neu = kosten[c]+via_preis*(1+past[l, iy, ix])*(1+druck*enge)
                if m != zeichen or neu < kosten[e]-1e-6:
                    ist = m == zeichen+1 or (m == zeichen and her[e] < -1) or (flaeche and w[e])
                    marke[e], kosten[e], her[e] = zeichen, neu, -c-2 if ist else c
                    dx = dy = 0
                    if not flaeche:
                        dx, dy = max(zx0-ix, ix-zx1, 0), max(zy0-iy, iy-zy1, 0)
                    if n < platz:
                        n = _rein(hk, hn, n, neu+ziel_gewicht*(max(dx, dy)+.414*min(dx, dy)), e)
        if fertig < 0:
            offen += 1; continue
        for g in ziel:
            baum.append(int(g))
        c = fertig
        while c >= 0:
            wege.append(c); baum.append(c)
            if flaeche:
                w[c] = 1
            c = her[c] if her[c] >= -1 else -her[c]-2
        wege.append(-1)
    return np.array(wege, dtype=np.int64), offen, zeichen


class Verleger(Router):
    """ebenen: {Netznummer: Lage}, diese Innenlagen gehören ganz dem Netz. geteilt: Netze daraus, deren Lage auch Signale benutzen dürfen (etwas teurer). rand: Abstand jedes Rasterpunkts zum Umriss in mm."""

    def __init__(self, breite, hoehe, lagen, pads, breit, regeln, ebenen, rand=None, raster=.1, kerne=6, zug=1.3, geteilt=(), saat=3):
        super().__init__(breite, hoehe, lagen, pads, breit, regeln, raster, 0)
        r = self.rules
        if rand is not None:
            for k, halb in enumerate((r['thin']/2, r['wide']/2, r['via']/2)):
                self.near[k][:, rand < r['edge']+halb+.06] = -1
        self.wurzel, self.geteilt = {}, {n: l for n, l in ebenen.items() if n in geteilt and n in self.pins}
        for netz, lage in ebenen.items():
            if netz not in self.pins:
                continue
            w = np.zeros((lagen, self.h, self.w), np.uint8); w[lage] = np.isin(self.near[WIDE, lage], (0, netz))
            if netz in geteilt:
                self.past[lage] = .6
            else:
                for k in (THIN, WIDE):
                    m = self.near[k, lage]; m[m == 0] = netz
            self.wurzel[netz] = w.reshape(-1)
        self.kerne, self.zug, self.saat = kerne, zug, saat
        n = lagen*self.h*self.w
        self.platz = [[np.zeros(n), np.zeros(n, np.int64), np.zeros(n, np.int64), 0, np.zeros(6000000), np.zeros(6000000, np.int64)] for _ in range(kerne)]
        self.cost = self.came = self.seen = None
        self.sequence, self.laenge = {}, {}
        for netz in self.pins:
            self.sequence[netz], self.laenge[netz] = self.order(netz)
            if netz in self.wurzel:
                self.sequence[netz] = np.array([0, *range(len(self.pins[netz]))])
            self.ways[netz], self.open[netz] = LEER, len(self.pins[netz])-1

    def aeste(self, netz):
        """Die Bahnen eines Netzes ohne die strittigen: Stücke, die noch zusammenhängen, und die behaltenen Bahnen."""
        size = self.h*self.w
        bahnen = [q for q in np.split(self.ways[netz][0], np.nonzero(self.ways[netz][0] < 0)[0]+1) if len(q) > 1]
        schlecht = self.clashes(netz)
        if len(schlecht):
            orte = np.unique(schlecht % size); knoten = np.unique(schlecht); gut = []
            for q in bahnen:
                c = q[:-1]; wechsel = c[:-1][c[:-1]//size != c[1:]//size] % size
                if not (np.isin(c, knoten, kind='sort').any() or np.isin(wechsel, orte, kind='sort').any()):
                    gut.append(q)
            bahnen = gut
        return bahnen

    def gruppen(self, netz, bahnen):
        """Zusammenhängende Stücke aus Pads und Bahnen; bei einem Flächennetz nur jene, die die Fläche noch nicht erreichen."""
        teile = [set(c.tolist()) for c in self.pins[netz]]; pads = len(teile)
        teile += [set(q[:-1].tolist()) for q in bahnen]
        wo, chef = {}, list(range(len(teile)))

        def oben(i):
            while chef[i] != i:
                chef[i] = chef[chef[i]]; i = chef[i]
            return i
        for i, s in enumerate(teile):
            for c in s:
                if c in wo:
                    chef[oben(i)] = oben(wo[c])
                else:
                    wo[c] = i
        g = {}
        for i, s in enumerate(teile):
            g.setdefault(oben(i), [False, []]); g[oben(i)][0] |= i < pads; g[oben(i)][1].append(s)
        return [np.array(sorted(set().union(*s)), np.int64) for mit, s in g.values() if mit]

    def stutzen(self, netz, ways):
        """Tote Enden entfernen, die nach dem Herausnehmen von Ästen übrig bleiben."""
        fest = set(np.concatenate(self.pins[netz]).tolist()); w = self.wurzel.get(netz); nachbarn = {}
        for a, b in zip(ways[:-1].tolist(), ways[1:].tolist()):
            if a >= 0 and b >= 0 and a != b:
                nachbarn.setdefault(a, set()).add(b); nachbarn.setdefault(b, set()).add(a)
        ende = [c for c, n in nachbarn.items() if len(n) == 1 and c not in fest and not (w is not None and w[c])]; tot = False
        while ende:
            c = ende.pop(); tot = True
            for b in nachbarn.pop(c, ()):
                nachbarn[b].discard(c)
                if len(nachbarn[b]) == 1 and b not in fest and not (w is not None and w[b]):
                    ende.append(b)
        if not tot:
            return ways
        aus = []; kante = set()
        for a, b in zip(ways[:-1].tolist(), ways[1:].tolist()):
            if a >= 0 and b >= 0 and b in nachbarn.get(a, ()) and (min(a, b), max(a, b)) not in kante:
                kante.add((min(a, b), max(a, b)))
                if not aus or aus[-1] != a:
                    if aus and aus[-1] >= 0:
                        aus.append(-1)
                    aus.append(a)
                aus.append(b)
            elif aus and aus[-1] >= 0:
                aus.append(-1)
        return np.array(aus+[-1] if aus and aus[-1] >= 0 else aus, np.int64)

    def im_fenster(self, netz, pins, folge, druck, hart, platz, w, luft):
        """Suche in einem Ausschnitt rund um das Netz: weniger Speicher und kein Streunen über die ganze Platine."""
        size = self.h*self.w; c = np.concatenate(pins); s = c % size; m = int(luft/self.step)
        x0, x1, y0, y1 = max(0, int((s % self.w).min())-m), min(self.w, int((s % self.w).max())+m+1), max(0, int((s//self.w).min())-m), min(self.h, int((s//self.w).max())+m+1)
        neu, fehlt, platz[3] = verbinde(self.near, self.used, self.past, self.holes, netz, netz in self.wide, np.cumsum([0]+[len(q) for q in pins]), c, folge, float(druck), hart, 1.2/self.step,
                                        platz[0], platz[1], platz[2], platz[3], 4000000, w.copy(), platz[4], platz[5], y0, x0, y1-y0, x1-x0, self.zug)
        return neu, fehlt

    def suche(self, netz, druck, hart, platz, bahnen=()):
        """Verbindet, was von einem Netz noch lose ist. Rechnet nur, verändert die Platine nicht."""
        flaeche = netz in self.wurzel
        if len(bahnen):
            pins = self.gruppen(netz, bahnen)
            if flaeche:
                pins = [g for g in pins if not self.wurzel[netz][g].any()]
        else:
            pins = self.pins[netz]
        neu, fehlt = np.zeros(0, np.int64), 0
        if len(pins) > (0 if flaeche else 1):
            if flaeche:
                folge, w = np.array([0, *range(len(pins))]), self.wurzel[netz]
            else:
                w, mitte = self.none, []
                for g in pins:
                    k = g % (self.h*self.w); mitte.append((float((k % self.w).mean()), float((k//self.w).mean())))
                m = np.array(mitte); rest, folge = set(range(1, len(pins))), [0]; weit = np.hypot(*(m-m[0]).T)
                while rest:
                    i = min(rest, key=lambda i: weit[i]); rest.discard(i); folge.append(i); weit = np.minimum(weit, np.hypot(*(m-m[i]).T))
                folge = np.array(folge)
            for luft in (6., 30., 999.) if not flaeche else (4., 999.):
                neu, fehlt = self.im_fenster(netz, pins, folge.astype(np.int64), druck, hart, platz, w, luft)
                if not fehlt:
                    break
        ways = np.concatenate([*bahnen, neu]).astype(np.int64)
        if len(bahnen):
            ways = self.stutzen(netz, ways)
        size = self.h*self.w
        nodes = np.unique(ways[ways >= 0])
        kinds = np.array([kind_at(self.near, netz, netz in self.wide, c//size, c % size//self.w, c % size % self.w) for c in nodes], np.int64)
        if hart:
            kinds[(kinds == WIDE) & (self.used[WIDE].reshape(-1)[nodes] > 0)] = THIN
        a, b = ways[:-1], ways[1:]
        vias = np.unique(a[(a >= 0) & (b >= 0) & (a//size != b//size)] % size).astype(np.int64)
        return netz, (ways, nodes, np.maximum(kinds, 0), vias), fehlt

    def weg(self, netz):
        if len(self.ways[netz][1]):
            self.count(netz, -1)
        self.ways[netz], self.open[netz] = LEER, len(self.pins[netz])-1

    def setzen(self, netz, wege, fehlt):
        self.ways[netz], self.open[netz] = wege, fehlt
        if len(wege[1]):
            self.count(netz, 1)

    def lege(self, netz, druck=1, hart=False, bahnen=()):
        self.setzen(*self.suche(netz, druck, hart, self.platz[0], bahnen))

    def zugleich(self, netze, druck, pool, bis):
        """Netze neu suchen, immer so viele zugleich wie Kerne da sind. Was gerade gesucht wird, sieht sich gegenseitig nicht, das gleicht die nächste Runde aus."""
        warten, frei, laeuft = list(netze)[::-1], list(range(self.kerne)), {}
        while warten or laeuft:
            while warten and frei and time.time() < bis:
                n, k = warten.pop(), frei.pop()
                rest = self.aeste(n) if len(self.ways[n][1]) else []
                self.weg(n)
                laeuft[pool.submit(self.suche, n, druck, False, self.platz[k], rest)] = k
            if not laeuft:
                return
            for f in wait(laeuft, return_when=FIRST_COMPLETED)[0]:
                frei.append(laeuft.pop(f)); self.setzen(*f.result())

    def ausduennen(self, netz):
        """Nur die strittigen Äste herausnehmen."""
        b = self.aeste(netz); self.weg(netz)
        ways = np.concatenate(b) if b else np.zeros(0, np.int64)
        if len(ways):
            ways = self.stutzen(netz, ways)
        size = self.h*self.w; nodes = np.unique(ways[ways >= 0])
        kinds = np.array([kind_at(self.near, netz, netz in self.wide, c//size, c % size//self.w, c % size % self.w) for c in nodes], np.int64)
        kinds[(kinds == WIDE) & (self.used[WIDE].reshape(-1)[nodes] > 0)] = THIN
        a, e = ways[:-1], ways[1:]
        self.setzen(netz, (ways, nodes, np.maximum(kinds, 0), np.unique(a[(a >= 0) & (e >= 0) & (a//size != e//size)] % size).astype(np.int64)), 1)

    def ergaenzen(self, netz, druck=1, hart=True):
        b = [q for q in np.split(self.ways[netz][0], np.nonzero(self.ways[netz][0] < 0)[0]+1) if len(q) > 1]
        self.weg(netz); self.lege(netz, druck, hart, b)

    def flaechen_pruefen(self):
        """Geteilte Flächen sind von Signalen zerschnitten: Es zählt nur das größte zusammenhängende Stück. Was es nicht erreicht, gilt als offen."""
        for netz, lage in self.geteilt.items():
            w = self.ways[netz]; o = self.open[netz]; self.weg(netz)
            frei = np.zeros((self.layers, self.h, self.w), np.uint8)
            frei[lage] = np.isin(self.near[WIDE, lage], (0, netz)) & (self.used[WIDE, lage] == 0)
            self.wurzel[netz] = largest(frei); self.setzen(netz, w, o)
            b = [q for q in np.split(w[0], np.nonzero(w[0] < 0)[0]+1) if len(q) > 1]
            self.open[netz] = sum(not self.wurzel[netz][g].any() for g in self.gruppen(netz, b))

    def offen(self):
        return {n: k for n, k in self.open.items() if k}

    def loesen(self, sekunden, nacharbeit=60., melde=print):
        netze = sorted(self.pins, key=lambda n: (n in self.wurzel, self.laenge[n], n))
        t = time.time(); bis = t+sekunden; druck, runde = .5, 0
        with ThreadPoolExecutor(self.kerne) as pool:
            self.zugleich(netze, druck, pool, bis+60)
            zufall = np.random.default_rng(self.saat)
            while time.time() < bis:
                stoerer = {n: c for n in netze if len(c := self.clashes(n))}
                if not stoerer:
                    break
                runde += 1
                if runde % 10 == 1:
                    melde(f'  Runde {runde}: {len(stoerer)} Netze im Streit, {sum(map(len, stoerer.values()))} Punkte, {time.time()-t:.0f} s', flush=True)
                druck = min(druck*1.2, 30)
                for c in stoerer.values():
                    self.past.reshape(-1)[c] += .4
                liste = list(stoerer); zufall.shuffle(liste)
                self.zugleich(liste, druck, pool, bis)
        # Was noch streitet, muss heraus, das Schlimmste zuerst, und sucht sich dann einen freien Weg.
        raus = []
        while s := {n: len(c) for n in netze if len(c := self.clashes(n))}:
            n = max(s, key=lambda k: (s[k], k)); raus.append((n, self.ausduennen(n)))
        for n in sorted({n for n, _ in raus}, key=lambda n: (n in self.wurzel, self.laenge[n])):
            self.ergaenzen(n)
        self.flaechen_pruefen()
        erst = sum(self.offen().values())
        schritte = self.nacharbeiten(time.time()+nacharbeit) if erst else 0
        assert not any(len(self.clashes(k)) for k in netze), 'Bahnen zu nah beieinander'
        return dict(offen=sum(self.offen().values()), offene_netze=self.offen(), runden=runde, vorher=erst, schritte=schritte, vias=sum(len(w[3]) for w in self.ways.values()),
                    laenge=sum(self.length(w[0]) for w in self.ways.values())*self.step, sekunden=time.time()-t)

    def nacharbeiten(self, bis):
        """Offenes Netz quer durch die anderen legen, die Gestörten neu suchen lassen; behalten wird der beste Stand."""
        netze = list(self.pins); zufall = np.random.default_rng(self.saat); oft, schritte = {}, 0
        bester, stand = sum(self.offen().values()), (dict(self.ways), dict(self.open))

        def zurueck():
            for k in netze:
                self.weg(k)
            for k in netze:
                self.setzen(k, stand[0][k], stand[1][k])
        self.past *= .25
        while (o := self.offen()) and time.time() < bis:
            schritte += 1
            n = min(o, key=lambda k: (oft.get(k, 0), k)); oft[n] = oft.get(n, 0)+1
            self.ergaenzen(n, 2+zufall.random()*12, False)
            self.past.reshape(-1)[self.clashes(n)] += 1
            raus = [k for k in netze if k != n and len(self.ways[k][1]) and len(self.clashes(k))]
            for k in raus:
                self.ausduennen(k)
            for k in sorted(raus, key=lambda k: (len(self.pins[k]), zufall.random())):
                self.ergaenzen(k)
            self.flaechen_pruefen()
            s = sum(self.offen().values())
            if s <= bester:
                bester, stand = s, (dict(self.ways), dict(self.open))
            elif s > bester+5:
                zurueck()
        zurueck()
        return schritte
