// Was darf geschaltet werden, und welche Bits gehören dazu? Reine Rechnung ohne Hardware.
// Der Übersetzer rechnet die Beispiele in pruefwerte.h nach. Passt etwas nicht zum Schaltplan, lässt sich der Sketch nicht übersetzen.
#pragma once
#include <stdint.h>

constexpr uint32_t K(int k) { return 1u << (k - 1); }      // Kontakt 1 bis 32 als Bit
constexpr int PLUS_AN[16] = {3, 4, 5, 7, 9, 10, 17, 18, 19, 21, 22, 24, 25, 26, 28, 30};        // Bit 0 bis 15, 0 = ein
constexpr int MINUS_AN[16] = {2, 3, 6, 7, 8, 9, 10, 16, 20, 21, 22, 23, 26, 27, 28, 29};        // Bit 16 bis 31, 1 = ein; dazu 32 (Bit 39) und 30 (Bit 55)
constexpr int DIGITAL_AN[12] = {1, 2, 4, 5, 6, 8, 11, 12, 15, 27, 29, 31};                      // U33: GPA0 bis GPA7, GPB0 bis GPB3
constexpr int HOECHSTENS_MA = 20, HOECHSTENS_MW = 500, HOECHSTENS_V = 36;

template <int N> constexpr uint32_t menge(const int (&liste)[N]) { uint32_t m = 0; for (int k : liste) m |= K(k); return m; }
constexpr uint32_t PLUS = menge(PLUS_AN), MINUS = menge(MINUS_AN) | K(30) | K(32), DIGITAL = menge(DIGITAL_AN);

struct Stellung {                    // alles aus, wenn nichts angegeben ist
  uint32_t plus = 0, minus = 0;      // Kontakte an der Versorgung
  uint32_t dig = 0, pegel = 0;       // digitale Kontakte als Ausgang, und welche davon auf 1
  int volt = 0;                      // Versorgung: 0, 33 oder 50 (Zehntelvolt)
  int gross = 0;                     // 1 = rund 0,5 A statt 0,11 A
  int a = 0, b = 0, c = 0, d = 0;    // Messleitungen: Kontakt oder 0
  int bereich = 0;                   // Rückweg: 0 offen, 1 = 100 Ω, 2 = 3,3 kΩ, 3 = 100 kΩ
  int hv = 0;                        // Kontakt mit hoher Spannung, 1 bis 4
  int senke = 0;                     // Kontakt mit Stromsenke, 1 bis 3
  int teiler = 0, ref = 0;           // Teiler an Kontakt 1 bis 4; Referenz 1 kΩ an Leitung A
  int wahl = 8;                      // Messstelle für den zweiten Kanal, 8 = Nullpunkt
};

// Kontakte 1 bis 4, die mit dem Messteil verbunden sein müssen. Die anderen bleiben getrennt
constexpr uint32_t verbunden(const Stellung &s) {
  uint32_t m = s.plus | s.minus | s.dig;
  for (int k : {s.a, s.b, s.c, s.d}) if (k) m |= K(k);
  return m & 0xF;
}

constexpr const char *verboten(const Stellung &s, bool taste) {       // nullptr = erlaubt
  for (int k : {s.a, s.b, s.c, s.d}) if (k < 0 || k > 32) return "Kontakt gibt es nicht";
  if (s.wahl < 0 || s.wahl > 15 || s.bereich < 0 || s.bereich > 3) return "Messstelle oder Bereich gibt es nicht";
  if (s.volt != 0 && s.volt != 33 && s.volt != 50) return "Es gibt nur 3,3 V oder 5 V";
  if (s.plus & ~PLUS) return "Dieser Kontakt kann kein Plus";
  if (s.minus & ~MINUS) return "Dieser Kontakt kann kein Minus";
  if (s.dig & ~DIGITAL) return "Dieser Kontakt ist nicht digital";
  if (s.pegel & ~s.dig) return "Pegel ohne Ausgang";
  if (s.plus & s.minus) return "Plus und Minus am selben Kontakt";
  if ((s.plus | s.minus) & s.dig) return "Kontakt ist schon versorgt";
  if (s.plus && !s.volt) return "Plus ohne Spannung";
  if (s.gross && !s.volt) return "Großer Strom ohne Versorgung";
  if (s.senke < 0 || s.senke > 3) return "Senke nur an Kontakt 1 bis 3";
  if (s.hv < 0 || s.hv > 4) return "Hohe Spannung nur an Kontakt 1 bis 4";
  if (s.hv) {
    if (!taste) return "Für die hohe Spannung bitte die Taste am Gerät drücken";
    if (s.volt) return "Zuerst die normale Versorgung ausschalten";
    if (verbunden(s) & K(s.hv)) return "Kontakt mit hoher Spannung muss vom Messteil getrennt sein";
    if (s.senke == s.hv) return "Senke und hohe Spannung am selben Kontakt";
  }
  return nullptr;
}

// Die 64 Bit der Schieberegister. Achtung, umgekehrt wirken: Plus (0 = ein), Trennschalter (1 = getrennt), Senke (0 = ein)
constexpr uint64_t wort(const Stellung &s) {
  uint64_t w = 0;
  for (int i = 0; i < 16; i++) {
    if (!(s.plus & K(PLUS_AN[i]))) w |= 1ull << i;
    if (s.minus & K(MINUS_AN[i])) w |= 1ull << (16 + i);
  }
  w |= (uint64_t)s.wahl << 32;
  if (s.bereich) w |= 1ull << (35 + s.bereich);
  if (s.minus & K(32)) w |= 1ull << 39;
  if (s.minus & K(30)) w |= 1ull << 55;
  if (s.hv) w |= 1ull << (39 + s.hv);
  for (int k = 1; k <= 4; k++) if (!(verbunden(s) & K(k))) w |= 1ull << (43 + k);
  for (int k = 1; k <= 3; k++) if (s.senke != k) w |= 1ull << (47 + k);
  if (s.ref) w |= 1ull << 54;
  if (s.hv) w |= 1ull << 60;
  if (s.teiler || s.hv) w |= 1ull << 61;
  if (s.volt == 33) w |= 1ull << 62;
  return w;
}

constexpr uint8_t weg(int k) { return !k ? 0x30 : (k - 1) % 16 | (k <= 16 ? 0x20 : 0x10); }      // Adresse und zwei Freigaben (0 = ein)
// Portbausteine U17 und U18, Seite A in den unteren acht Bit. Registerausgänge frei (Bit 14 von U17 = 0)
constexpr uint16_t port17(const Stellung &s, bool ein) { return weg(s.a) | (ein && s.volt == 50 ? 0x80 : 0) | weg(s.b) << 8 | (s.gross ? 0x8000 : 0); }
constexpr uint16_t port18(const Stellung &s, bool ein) { return weg(s.c) | (ein && s.volt == 33 ? 0x80 : 0) | weg(s.d) << 8 | (ein && s.hv ? 0x8000 : 0); }
constexpr uint16_t port33(uint32_t kontakte) { uint16_t p = 0; for (int i = 0; i < 12; i++) if (kontakte & K(DIGITAL_AN[i])) p |= 1 << i; return p; }
constexpr uint32_t kontakte33(uint16_t p) { uint32_t m = 0; for (int i = 0; i < 12; i++) if (p >> i & 1) m |= K(DIGITAL_AN[i]); return m; }
