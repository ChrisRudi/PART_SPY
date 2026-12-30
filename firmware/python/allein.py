"""Das Gerät ohne PC: Taste, Messen, Erkennen und Display. Derselbe Ablauf wie am PC, siehe messplatz.py in live/"""
import board
import display
import echt
import englisch
import messplatz

place = None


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


def start(_=True):
    global place
    place = messplatz.Platz(board.do, Live(), echt.STORE)
    return place


def schritt(new):
    """Ein Durchgang: Taste ansehen, messen, umblättern. new: Der PC war dran oder es wurde abgebrochen, also von vorn"""
    try:
        if new:
            englisch.an = board.load('sprache') != 'de'      # stellt der PC mit um
            place.show_ready()
        place.once()
    except Exception as e:                           # nicht KeyboardInterrupt: So holt sich der PC das Gerät
        why = type(e).__name__+': '+str(e)
        place.quiet('aus')
        place.show('fehler', lambda: [display.text_page('defekt', 'Programmfehler', why)])
