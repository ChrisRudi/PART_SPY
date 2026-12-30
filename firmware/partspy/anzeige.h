// Display Waveshare 2,8 Zoll, ST7789, quer 320 × 240. Text aus schrift.h, oben ein Balken in der Farbe des Ergebnisses.
#pragma once
#include "platine.h"
#include "schrift.h"

const SPISettings FUER_DISPLAY(20000000, MSBFIRST, SPI_MODE0);
const int BREIT = 320, HOCH = 240, ZEILEN = 8, SPALTEN = 26;
constexpr uint16_t rgb(int r, int g, int b) { return (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3; }
const uint16_t WEISS = 0xFFFF, GRUND = rgb(16, 20, 28);

void dc(bool daten) {
  bedienung = daten ? bedienung | 1 : bedienung & ~1;
  io(3, OLAT, bedienung);
}
void anDisplay(uint8_t befehl, std::initializer_list<uint8_t> daten = {}) {
  dc(false);
  bus.beginTransaction(FUER_DISPLAY), digitalWrite(P_CS_DISP, LOW);
  bus.transfer(befehl);
  digitalWrite(P_CS_DISP, HIGH), bus.endTransaction();
  if (!daten.size()) return;
  dc(true);
  bus.beginTransaction(FUER_DISPLAY), digitalWrite(P_CS_DISP, LOW);
  for (uint8_t d : daten) bus.transfer(d);
  digitalWrite(P_CS_DISP, HIGH), bus.endTransaction();
}

// Rechteck zeichnen. farbe(x, y) liefert jeden Punkt
template <class F> void male(int x, int y, int b, int h, F farbe) {
  static uint8_t reihe[BREIT * 2];
  int r = x + b - 1, u = y + h - 1;
  anDisplay(0x2A, {uint8_t(x >> 8), uint8_t(x), uint8_t(r >> 8), uint8_t(r)});
  anDisplay(0x2B, {uint8_t(y >> 8), uint8_t(y), uint8_t(u >> 8), uint8_t(u)});
  anDisplay(0x2C);
  dc(true);
  bus.beginTransaction(FUER_DISPLAY), digitalWrite(P_CS_DISP, LOW);
  for (int j = 0; j < h; j++) {
    for (int i = 0; i < b; i++) { uint16_t f = farbe(i, j); reihe[2 * i] = f >> 8, reihe[2 * i + 1] = f; }
    bus.writeBytes(reihe, b * 2);
  }
  digitalWrite(P_CS_DISP, HIGH), bus.endTransaction();
  lebenszeichen();
}
void flaeche(int x, int y, int b, int h, uint16_t f) { male(x, y, b, h, [f](int, int) { return f; }); }

int zeichen(const char *&p) {                // nächstes Zeichen aus UTF-8, als Platz in SCHRIFT
  uint32_t c = uint8_t(*p++);
  int mehr = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : c >= 0xC0 ? 1 : 0;
  if (mehr) c &= 0x3F >> mehr;
  while (mehr-- && *p) c = c << 6 | (uint8_t(*p++) & 0x3F);
  for (size_t i = 0; i < sizeof ZEICHEN / sizeof *ZEICHEN; i++) if (ZEICHEN[i] == c) return i;
  return '?' - 32;
}
void text(int x, int y, const char *p, uint16_t vorn, uint16_t hinten, int spalten) {      // füllt den Rest der Zeile mit dem Hintergrund
  int s[SPALTEN], n = 0;
  while (*p && *p != '|' && n < spalten) s[n++] = zeichen(p);
  male(x, y, spalten * BUCHSTABE_B, BUCHSTABE_H, [&](int i, int j) {
    int k = i / BUCHSTABE_B;
    return k < n && SCHRIFT[s[k]][j] >> (15 - i % BUCHSTABE_B) & 1 ? vorn : hinten;
  });
}
const char *weiter(const char *p) { p = strchr(p, '|'); return p ? p + 1 : ""; }

// "ok|Titel|Zeile|Zeile": der Balken bekommt Farbe und Zeichen, Farbe allein wäre für manche zu wenig
void zeige(const char *p) {
  const char *titel = weiter(p);
  bool ok = !strncmp(p, "ok", 2), teil = !strncmp(p, "teil", 4), defekt = !strncmp(p, "defekt", 6);
  uint16_t balken = ok ? rgb(20, 140, 70) : teil ? rgb(230, 170, 0) : defekt ? rgb(200, 40, 40) : rgb(40, 90, 170), schrift = teil ? 0 : WEISS;
  flaeche(0, 0, BREIT, 36, balken);
  text(4, 6, ok ? "✓" : teil ? "!" : defekt ? "✗" : "→", schrift, balken, 1);
  text(28, 6, titel, schrift, balken, 24);
  p = weiter(titel);
  flaeche(0, 36, BREIT, 6, GRUND);
  for (int i = 0; i < ZEILEN; i++, p = weiter(p)) text(4, 42 + i * BUCHSTABE_H, p, WEISS, GRUND, SPALTEN);
  flaeche(0, 42 + ZEILEN * BUCHSTABE_H, BREIT, HOCH - 42 - ZEILEN * BUCHSTABE_H, GRUND);
}

bool zeigeQr(int n, const char *hex, const char *unten) {      // n × n Felder, zeilenweise, vier Felder je Hexziffer
  if (n < 21 || n > 45 || int(strspn(hex, "0123456789abcdef")) < (n * n + 3) / 4) return false;
  int f = 200 / (n + 4), rand = (200 - n * f) / 2;
  male(60, 4, 200, 200, [=](int x, int y) {
    if (x < rand || y < rand || x >= rand + n * f || y >= rand + n * f) return WEISS;
    int k = (y - rand) / f * n + (x - rand) / f, z = hex[k / 4];
    return uint16_t((z > '9' ? z - 'a' + 10 : z - '0') >> (3 - k % 4) & 1 ? 0 : 0xFFFF);
  });
  flaeche(0, 0, 60, 204, GRUND), flaeche(260, 0, 60, 204, GRUND), flaeche(60, 0, 200, 4, GRUND), flaeche(0, 204, BREIT, 36, GRUND);
  text(4, 210, unten, WEISS, GRUND, SPALTEN);
  return true;
}

// Zeichnen auf dem, was schon da steht. Der PC rechnet alle Punkte aus (live/display.py), Farben sind Plätze in PALETTE:
//   F farbe x y breit hoch     Fläche
//   L farbe x y x y …          Linienzug, 2 Punkte dick
//   T farbe grund x y Text     bis zum nächsten |
const uint16_t PALETTE[] = {GRUND, WEISS, rgb(20, 140, 70), rgb(230, 170, 0), rgb(200, 40, 40), rgb(40, 90, 170), rgb(130, 140, 155), rgb(44, 52, 68), rgb(255, 140, 60), rgb(90, 200, 230)};
const int FARBEN = sizeof PALETTE / sizeof *PALETTE;

void strecke(int x, int y, int x2, int y2, uint16_t f) {      // in waagrechten oder senkrechten Stücken, einzelne Punkte wären zu langsam
  int dx = abs(x2 - x), dy = abs(y2 - y), sx = x < x2 ? 1 : -1, sy = y < y2 ? 1 : -1;
  bool flach = dx >= dy;
  int lang = flach ? dx : dy, kurz = flach ? dy : dx, rest = lang / 2, ab = 0;
  for (int i = 0; i <= lang; i++) {
    rest -= kurz;
    if (rest >= 0 && i < lang) continue;
    int n = i - ab + 1;
    if (flach) flaeche(sx > 0 ? x : x - n + 1, y, n, 2, f), x += sx * n, y += sy;
    else flaeche(x, sy > 0 ? y : y - n + 1, 2, n, f), y += sy * n, x += sx;
    rest += lang, ab = i + 1;
  }
}

bool male_liste(char *p) {
  auto zahl = [](char *&q, int &v) { char *e; v = strtol(q, &e, 10); bool da = e != q; q = e; return da; };
  for (char *naechstes; p; p = naechstes) {
    naechstes = strchr(p, '|');
    if (naechstes) *naechstes++ = 0;
    char art = *p++;
    int f, g, x, y, b, h;
    if (!zahl(p, f) || f < 0 || f >= FARBEN) return false;
    if (art == 'F') {
      if (!zahl(p, x) || !zahl(p, y) || !zahl(p, b) || !zahl(p, h) || x < 0 || y < 0 || b < 1 || h < 1 || b > BREIT - x || h > HOCH - y) return false;
      flaeche(x, y, b, h, PALETTE[f]);
    } else if (art == 'L') {
      if (!zahl(p, x) || !zahl(p, y)) return false;
      while (zahl(p, b)) {
        if (!zahl(p, h) || min(x, b) < 0 || min(y, h) < 0 || max(x, b) > BREIT - 2 || max(y, h) > HOCH - 2) return false;
        strecke(x, y, b, h, PALETTE[f]), x = b, y = h;
      }
    } else if (art == 'T') {
      if (!zahl(p, g) || g < 0 || g >= FARBEN || !zahl(p, x) || !zahl(p, y) || *p++ != ' ' || x < 0 || y < 0 || y > HOCH - BUCHSTABE_H) return false;
      int n = 0;
      for (const char *q = p; *q; q++) n += (*q & 0xC0) != 0x80;
      if (n > SPALTEN || x + n * BUCHSTABE_B > BREIT) return false;
      if (n) text(x, y, p, PALETTE[f], PALETTE[g], n);
    } else return false;
  }
  return true;
}

void displayStart() {
  anDisplay(0x01), delay(150);
  anDisplay(0x11), delay(120);
  anDisplay(0x3A, {0x55});                   // 16 Bit Farbe
  anDisplay(0x36, {0x60});                   // quer. Steht das Bild auf dem Kopf: 0xA0
  anDisplay(0x21);                           // dieses Panel zeigt Farben sonst umgekehrt
  flaeche(0, 0, BREIT, HOCH, GRUND);
  anDisplay(0x29);
}
