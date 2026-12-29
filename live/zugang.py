"""Wer bedienen darf: Nach langem Drücken zeigt das Gerät einen Code. Wer ihn scannt oder eintippt, bedient; der vorige verliert den Zugang.

Der Code gilt einmal und kurz. Im WLAN läuft das unverschlüsselt, es schützt vor Schülerstreichen, nicht vor Profis.
"""
import hmac
import secrets
import threading
import time

VALID = 120                                          # Sekunden
TRIES = 5


class Access:
    def __init__(self, clock=time.monotonic):
        self.clock, self.lock = clock, threading.Lock()
        self.code, self.until, self.wrong, self.token = None, 0, 0, None

    def new_code(self):
        with self.lock:
            self.code, self.until, self.wrong = f'{secrets.randbelow(10**6):06d}', self.clock()+VALID, 0
            return self.code

    def close(self):
        """Display zeigt den Code nicht mehr"""
        with self.lock:
            self.code = None

    def enter(self, code):
        """Schlüssel für die Bedienung oder None"""
        with self.lock:
            if self.code is None or self.clock() > self.until or not isinstance(code, str):
                return None
            if not hmac.compare_digest(code.encode(), self.code.encode()):
                self.wrong += 1
                if self.wrong >= TRIES:
                    self.code = None
                return None
            self.code, self.token = None, secrets.token_urlsafe(24)
            return self.token

    def allows(self, token):
        with self.lock:
            return bool(self.token and token) and hmac.compare_digest(token.encode(), self.token.encode())
