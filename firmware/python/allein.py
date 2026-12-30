"""Das Gerät ohne PC: Taste, Messen, Erkennen und Display. Derselbe Ablauf wie am PC, siehe messplatz.py in live/"""
import board
import echt
import englisch
import messplatz


class Live:
    """Was am PC der Webserver ist. Ohne PC gibt es keine Zuschauer, nur das Display"""
    access = None

    def __init__(self):
        self.extra, self.last = {}, None

    def tell(self, **news):
        for k, v in news.items():
            self.extra[k] = v

    def measured(self, r):
        self.last = r


def start():
    englisch.an = board.load('sprache') != 'de'
    return messplatz.Platz(board.do, Live(), echt.STORE)
