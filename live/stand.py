"""Was gerade gemessen ist und was alle sehen. Gemeinsam für den PC (start.py) und das Gerät selbst (firmware/python/allein.py)"""
import threading

import auswertung
import echt
import geraet
import kennwerte
import logik
import quelle
import schaltzeichen

OUTSIDE = 'head', 'note', 'wish', 'spiel', 'messung', 'gelesen'      # steht neben der Messung, siehe extra


def facts(sample=None):
    """Was die Oberfläche über das Gerät wissen muss. sample: Teile des Nachbaus, falls keine Hardware da ist"""
    return dict(kennwerte=kennwerte.NAMES, geraet=dict(nachbau=sample, hoch=sorted(geraet.HIGH), minus=sorted(geraet.MINUS)),
                chips={k: f'{k}, {len(g)} × {r}' for k, (r, g, _) in logik.TYPES.items()},
                places={k: [p for p in logik.PLACES if logik.fits(k, p)] for k in logik.TYPES})


class Stand:
    def __init__(self):
        self.news, self.number, self.runs = threading.Condition(), 0, 0
        self.extra = {}                              # head, gelesen (Aufdruck), note (Text der KI), wish (Vorschlag der KI), spiel (Challenge), messung
        self.game = None                             # die laufende Challenge, siehe spiel.py. Gibt es nur am PC
        self.point = [15, 2.]                        # Arbeitspunkt: Basisstrom in µA, UCE in V
        self.state = {}

    # ---- unterscheidet PC und Gerät ----
    def clock(self):
        raise NotImplementedError

    def changed(self):
        """self.state ist neu, alle sollen es sehen"""

    def remember(self, state):
        """Eine Messung ist fertig"""

    # ---- gemeinsam ----
    def publish(self, base=None, keep=False):
        with self.news:
            self.number += 1
            old = {k: v for k, v in self.state.items() if k not in OUTSIDE} if base is None else dict(dict(simulated=True), **base, time=self.clock(), messung_nr=self.number)
            self.state = dict(old, nr=self.number, **self.extra)
            if keep:
                self.remember(self.state)
            self.changed()

    def tell(self, **news):
        """Etwas neben der Messung ändern; None löscht"""
        with self.news:
            self.extra = {k: v for k, v in {**self.extra, **news}.items() if v is not None}
        self.publish()

    def measured(self, r):
        """Ergebnis vom echten Gerät an alle, auch ein misslungenes. Ohne eigene Kurve bleibt sie leer, die vorige gehört zu einem anderen Bauteil"""
        points, field = r.pop('points', None), r.pop('field', None)
        seen = r.pop('result', None) or dict(kind='bauteil', title=r['title'], fields=[[a, c] for a, _, c in r['rows']])
        with self.news:
            self.extra = {k: v for k, v in self.extra.items() if k not in ('note', 'gelesen', 'wish')}      # ein Vorschlag galt für das vorige Bauteil
            self.runs += 1
            self.extra['messung'] = dict(schaltzeichen.give(r), kurve=bool(points or field), lauf=self.runs)
        base = dict(part='gemessen', name=r['title'], simulated=r['simulated'], result=seen)
        if field:
            shown = r['shown']
            self.point = [self.point[0] if self.point[0] in shown else shown[len(shown)//2], self.point[1]]
            return self.publish(dict(base, range='', points=[], field=field, shown=shown, point=self.point), keep=True)
        if points:
            return self.publish(dict(base, range=auswertung.number(echt.OHM[r['area']], 'Ω'), freq=r['freq'], points=points), keep=True)
        self.publish(dict(base, range='', points=[]), keep=True)

    def move(self, point):
        """Arbeitspunkt in einem gemessenen Feld"""
        if not self.state.get('field') or point is None or point[0] not in self.state['shown'] or not 0 <= point[1] <= quelle.DRIVE:
            raise ValueError('Arbeitspunkt')
        self.point = [point[0], float(point[1])]
        with self.news:
            self.state = dict(self.state, point=self.point)
        self.publish()
