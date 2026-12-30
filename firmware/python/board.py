# Der Weg zur Hauptplatine. Am PC geht er über USB (versuch/board.py), hier direkt in die Firmware: dieselben Befehle, dieselben Antworten, dieselben Sperren
import json
import partspy


class Trouble(Exception):
    pass


def do(text):
    r = json.loads(partspy.do(text))
    if 'fehler' in r:
        raise Trouble(r['fehler'])
    return r, None


load, save = partspy.load, partspy.save
