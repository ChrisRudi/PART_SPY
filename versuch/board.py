"""Spricht über USB mit dem Kameraboard. `Nachbau` antwortet wie das Board, damit sich alles ohne Hardware ausprobieren lässt."""
import json
import random
import threading
import time
import zlib

import kontakt
import kopf

VENDORS = {0x303A: 'Espressif', 0x1A86: 'WCH (CH343)', 0x10C4: 'Silicon Labs (CP210x)'}      # nur diese Anschlüsse werden angefasst
MARK, BAUD, BIGGEST = b'PSPY ', 921600, 4_000_000


class Trouble(Exception):
    """Verständliche Meldung für die Seite"""


def find():
    """Anschluss des Boards. Andere Geräte werden nie geöffnet"""
    try:
        from serial.tools import list_ports
    except ImportError:
        raise Trouble('Es fehlt das Paket pyserial. Einmal eingeben: python -m pip install pyserial') from None
    ports = [p.device for p in list_ports.comports() if p.vid in VENDORS]
    if len(ports) != 1:
        raise Trouble('Kein Kameraboard gefunden. Steckt es am USB, und kann das Kabel auch Daten?' if not ports else f"Mehrere Boards gefunden ({', '.join(ports)}). Bitte mit --anschluss eines wählen")
    return ports[0]


def usb(name=None):
    import serial
    port = serial.Serial(baudrate=BAUD, timeout=.2, write_timeout=2)
    port.port, port.dtr, port.rts = name or find(), False, False      # sonst startet das Board beim Verbinden neu
    port.open()
    return port


class Board:
    def __init__(self, open_port):
        self.open_port, self.port, self.info, self.lock = open_port, None, None, threading.Lock()

    def _ask(self, text, wait):
        """(Antwort, Bild oder None). Startmeldungen des ESP32 davor werden übersprungen"""
        self.port.reset_input_buffer()
        self.port.write(text.encode()+b'\n')
        end, buffer = time.monotonic()+wait, b''
        while True:
            if time.monotonic() > end:
                raise Trouble('Das Board antwortet nicht. Ist der Sketch aufgespielt?')
            buffer += self.port.read(max(1, self.port.in_waiting))
            at = buffer.find(b'\n'+MARK)
            stop = buffer.find(b'\n', at+1) if at >= 0 else -1
            if stop > 0:
                break
            if at < 0:
                buffer = buffer[-8:]
        try:
            head = json.loads(buffer[at+1+len(MARK):stop])
        except ValueError:
            raise Trouble('Antwort des Boards ist beschädigt') from None
        if 'fehler' in head:
            raise Trouble(head['fehler'])
        if 'bytes' not in head:
            return head, None
        size, parts, have = head['bytes'], [buffer[stop+1:]], len(buffer)-stop-1
        if not 0 < size <= BIGGEST:
            raise Trouble('Antwort des Boards ist beschädigt')
        end = time.monotonic()+20
        while have < size:
            if time.monotonic() > end:
                raise Trouble('Das Bild kam nicht ganz an')
            parts.append(self.port.read(max(1, min(size-have, self.port.in_waiting))))
            have += len(parts[-1])
        image = b''.join(parts)[:size]
        if zlib.crc32(image) != head['crc']:
            raise Trouble('Das Bild ist beschädigt angekommen, bitte nochmal')
        return head, image

    def _connect(self):
        if self.port:
            return
        self.port = self.open_port()
        for last in (False, False, True):            # nach dem Einstecken braucht das Board einen Moment
            try:
                self.info = self._ask('info', 2.5)[0]
                break
            except Trouble:
                if last:
                    raise

    def do(self, *commands, wait=8):
        """Befehle am Stück, damit kein anderer dazwischen das Licht ändert. Gibt die letzte Antwort zurück"""
        with self.lock:
            try:
                self._connect()
                for c in commands:
                    if c == 'kontakt' and self.info.get('board') == 'partspy':      # mit der Hauptplatine: dieselbe Frage über deren Messleitungen
                        rows = [int(x, 16) for x in self._ask('paare 2000 185 ffffffff', wait)[0]['zeilen']]
                        r = dict(zeilen=[f'{sum(1 << i for i, k in enumerate(kontakt.CONTACTS) if k == a or rows[a-1] >> k-1 & 1):x}' for a in kontakt.CONTACTS]), None
                        continue
                    r = self._ask(c, wait)
                return r
            except (OSError, Trouble) as e:          # SerialException ist ein OSError
                if not (isinstance(e, Trouble) and self.info):
                    self.close()
                if isinstance(e, Trouble):
                    raise
                raise Trouble(f'Verbindung zum Board verloren oder Anschluss belegt ({e})') from None

    def close(self):
        if self.port:
            try:
                self.port.close()
            except OSError:
                pass
        self.port = self.info = None


class Nachbau:
    """Tut wie der USB-Anschluss mit einem Board daran. Gezeichneter Deckel statt Foto; mit Seitenlicht liegt Schatten auf dem Bild"""
    def __init__(self, number=1):
        self.number, self.out, self.mask, self.joined, self.dice = number, b'', 0, [], random.Random(1)

    def insert(self, place):
        """Bauteil einlegen, None = herausnehmen. Jedes zwanzigste Mal hat ein Beinchen keinen Kontakt"""
        pins = sorted(kontakt.PLACES[place].values())[:kontakt.LEGS.get(place, 99)] if place else []
        if pins and self.dice.random() < .05:
            pins.pop(self.dice.randrange(len(pins)))
        self.joined = pins

    def reset_input_buffer(self):
        self.out = b''

    def close(self):
        pass

    @property
    def in_waiting(self):
        return min(len(self.out), 4096)

    def read(self, n):
        part, self.out = self.out[:n], self.out[n:]
        return part

    def write(self, data):
        words, image = data.decode().split(), b''
        if words == ['info']:
            head = dict(board='kameraboard', version=1, kamera='Nachbau', problem='')
        elif words[0] == 'licht' and len(words) == 3 and int(words[1]) < 4096 and int(words[2]) < 256:
            self.mask = int(words[1])
            head = dict(licht=self.mask)
        elif words[0] == 'foto' and words[1:] in (['klein'], ['gross']):
            grey = kopf.picture(self.number, 'dunkel' if not self.mask else 'schatten' if self.mask >> 8 else 'gut')
            image = kopf.png(grey, *kopf.SIZE)
            head = dict(bytes=len(image), crc=zlib.crc32(image), breite=kopf.SIZE[0], hoehe=kopf.SIZE[1])
        elif words == ['kontakt']:
            at = lambda c: 1 << kontakt.CONTACTS.index(c)
            head = dict(zeilen=[f'{sum(map(at, self.joined)) if c in self.joined else at(c):x}' for c in kontakt.CONTACTS])
        else:
            head = dict(fehler='Kein Autofokus: Das nachgebildete Board hat keinen' if words == ['fokus'] else 'Befehl unbekannt')
        self.out += b'ESP-ROM:esp32s3\r\n\n'+MARK+json.dumps(head).encode()+b'\n'+image
