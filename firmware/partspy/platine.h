// Hauptplatine: Schieberegister, Portbausteine, Messwandler ADS131M02, Spannungsgeber MCP4822, Strommesser INA219, hohe Spannung.
// Jede Stellung geht durch verboten() in grenzen.h. Meldet sich der PC nicht mehr, geht alles aus.
#pragma once
#include <SPI.h>
#include <Wire.h>
#include "grenzen.h"
#include "pruefwerte.h"

// Belegung wie in PINLISTE.md
const int P_SCK = 14, P_MOSI = 21, P_MISO = 47, P_CS_ADC = 38, P_CS_DAC = 39, P_CS_IO = 40, P_CS_DISP = 41, P_LATCH = 42;
const int P_DRDY = 1, P_ADC_TAKT = 2, P_HV = 46, P_SDA = 4, P_SCL = 5;
const uint32_t TAKT = 8000000;               // Takt des Messwandlers. Er treibt auch die Pumpe für die Trennschalter
const uint32_t STILLE_MS = 1500;             // so lange ohne Befehl, dann alles aus
const uint32_t TASTE_GILT_MS = 15000;        // so lange nach dem Drücken darf die hohe Spannung angehen
const uint32_t LANG_MS = 1000, LEHRER_MS = 10000;
bool pcDa();  // allein.h

SPIClass bus(FSPI);
Stellung jetzt;
int gebA = 0, gebB = -1;                     // Spannungsgeber in mV, B: -1 = abgeschaltet
String mangel;                               // was beim Start nicht geantwortet hat
uint32_t stilleMs = STILLE_MS;               // ohne PC länger, siehe allein.h
uint32_t befehlUm = 0, wdiUm = 0, tasteUm = 0, gedruecktSeit = 0;
bool tasteUnten = false, tasteFrisch = false, ina = false;
const char *ereignis = "";                   // "kurz", "lang" oder "lehrer", bis der PC es abholt

// ---- Portbausteine MCP23S17: 0 = U17, 1 = U18, 2 = U33 (digital), 3 = U34 (Bedienung) ----
const uint8_t IODIR = 0x00, IOCON = 0x0A, GPPU = 0x0C, GPIO_LESEN = 0x12, OLAT = 0x14;
const SPISettings FUER_IO(1000000, MSBFIRST, SPI_MODE0), FUER_REGISTER(4000000, MSBFIRST, SPI_MODE0), FUER_DAC(8000000, MSBFIRST, SPI_MODE0), FUER_ADC(8000000, MSBFIRST, SPI_MODE1);
uint16_t portWert[4], bedienung = 0x08;      // GPA3: Berührung nicht im Neustart

uint16_t io(uint8_t baustein, uint8_t reg, uint16_t wert, bool lesen = false) {      // Seite A in den unteren acht Bit
  bus.beginTransaction(FUER_IO);
  digitalWrite(P_CS_IO, LOW);
  bus.transfer(0x40 | baustein << 1 | lesen), bus.transfer(reg);
  uint8_t a = bus.transfer(wert & 0xFF), b = bus.transfer(wert >> 8);
  digitalWrite(P_CS_IO, HIGH);
  bus.endTransaction();
  return a | b << 8;
}
void ausgang(uint8_t baustein, uint16_t wert) { io(baustein, OLAT, portWert[baustein] = wert); }

// ---- Schieberegister ----
void schiebe(uint64_t w) {
  bus.beginTransaction(FUER_REGISTER);
  for (int i = 7; i >= 0; i--) bus.transfer(w >> (8 * i));      // Bit 63 zuerst
  bus.endTransaction();
  digitalWrite(P_LATCH, HIGH);
  delayMicroseconds(1);
  digitalWrite(P_LATCH, LOW);
}

// ---- Wächter: ohne dieses Lebenszeichen schaltet die Platine nach etwa einer Sekunde selbst ab ----
void lebenszeichen() {
  if (millis() - wdiUm < 200) return;
  wdiUm = millis();
  bedienung ^= 0x10;
  io(3, OLAT, bedienung);
}
void warte(uint32_t us) {
  for (; us > 2000; us -= 1000) delayMicroseconds(1000), lebenszeichen();
  delayMicroseconds(us);
}

// ---- Spannungsgeber MCP4822, 1 mV je Stufe ----
void gib(char seite, int mv) {
  bool b = seite == 'b';
  (b ? gebB : gebA) = mv;
  uint16_t w = (b ? 0x8000 : 0) | (mv < 0 ? 0 : 0x1000 | (mv > 4095 ? 4095 : mv));      // Bit 13 = 0: bis 4,096 V. Bit 12 = 0: abgeschaltet
  bus.beginTransaction(FUER_DAC);
  digitalWrite(P_CS_DAC, LOW);
  bus.transfer16(w);
  digitalWrite(P_CS_DAC, HIGH);
  bus.endTransaction();
}

// ---- Messwandler ADS131M02: vier Wörter zu 24 Bit je Rahmen ----
struct Wert { int32_t c, w; };               // Kanal 0: Leitung C gegen D. Kanal 1: gewählte Messstelle
uint16_t adc(uint16_t befehl, uint16_t daten = 0, Wert *out = nullptr) {      // gibt die Antwort auf den vorigen Befehl zurück
  uint8_t p[12] = {uint8_t(befehl >> 8), uint8_t(befehl), 0, uint8_t(daten >> 8), uint8_t(daten)};
  bus.beginTransaction(FUER_ADC);
  digitalWrite(P_CS_ADC, LOW);
  bus.transfer(p, 12);
  digitalWrite(P_CS_ADC, HIGH);
  bus.endTransaction();
  if (out) out->c = int32_t(p[3] << 24 | p[4] << 16 | p[5] << 8) >> 8, out->w = int32_t(p[6] << 24 | p[7] << 16 | p[8] << 8) >> 8;
  return p[0] << 8 | p[1];
}
void adcSetze(uint8_t reg, uint16_t wert) { adc(0x6000 | reg << 7, wert); }
uint16_t adcLies(uint8_t reg) { adc(0xA000 | reg << 7); return adc(0); }
int tempo = -1;
void adcTempo(int stufe) {                   // 0 = 31250, 3 = 3906 Werte je Sekunde
  if (tempo != stufe) adcSetze(0x03, 0x0302 | stufe << 2), tempo = stufe;
}
bool naechster(Wert &v) {
  uint32_t t = micros();
  while (digitalRead(P_DRDY)) if (micros() - t > 20000) return false;
  adc(0, 0, &v);
  return true;
}
// 1,2 V sind Vollausschlag, davor teilen 3,3 kΩ und 1 kΩ durch 4,3. Der Eingang des Wandlers (rund 338 kΩ) belastet den Teiler um ein halbes Prozent, das ist eingerechnet
inline int32_t mikrovoltC(int64_t roh) { return roh * 5183400 / 8388608; }
inline int32_t mikrovoltW(int64_t roh) { return roh * 5187000 / 8388608; }
bool mittel(int n, int64_t &c, int64_t &w) {      // Mittel in µV; die ersten Werte stammen noch von vorher
  Wert v;
  c = w = 0;
  for (int i = -5; i < n; i++) {
    if (!naechster(v)) return false;
    if (i >= 0) c += v.c, w += v.w;
    if (!(i & 127)) lebenszeichen();
  }
  c = mikrovoltC(c / n), w = mikrovoltW(w / n);
  return true;
}
int32_t stelleLesen(int wahl, int n = 16) {      // eine andere Messstelle ansehen, sonst nichts ändern
  Stellung s = jetzt;
  s.wahl = wahl;
  schiebe(wort(s));
  delayMicroseconds(150);
  int64_t c, w;
  bool ok = mittel(n, c, w);
  schiebe(wort(jetzt));
  return ok ? w : INT32_MIN;
}

// ---- Strom des Prüflings: INA219 über 0,1 Ω ----
float strom() {                              // mA, NAN = antwortet nicht
  if (!ina) return NAN;
  Wire.beginTransmission(0x40);
  Wire.write(0x01);
  if (Wire.endTransmission() || Wire.requestFrom(0x40, 2) != 2) return NAN;
  int hoch = Wire.read();
  return int16_t(hoch << 8 | Wire.read()) * .1f;
}

// ---- Schalten ----
void digitalAn(uint32_t dig, uint32_t pegel) {
  io(2, OLAT, port33(pegel));
  io(2, IODIR, ~port33(dig));
}
void setze(const Stellung &n);
uint32_t geprueftPlus = 0, geprueftMinus = 0;      // dieses Paar hat die Vorprüfung bestanden
int geladen = 0;                             // Kontakt, an dem nach der hohen Spannung noch Ladung liegt
int kontaktMv(int k) {                       // Spannung an Kontakt 1 bis 4 über den Teiler
  int32_t t = stelleLesen(10 + k, 4);
  return t == INT32_MIN ? 99999 : int64_t(t) * 1120 / 120 / 1000;
}
void entlade() {                             // ein Kondensator im Sockel behält die hohe Spannung, sie darf nie an das Messteil
  int k = jetzt.hv;
  ledcWrite(P_HV, 0);
  Stellung s = jetzt;                        // der Rückweg bleibt verbunden
  s.hv = 0, s.teiler = 1, s.senke = k <= 3 ? k : 0;
  setze(s);
  gib('b', 4000), adcTempo(3);
  geladen = k;
  for (uint32_t t = millis(); geladen && millis() - t < 4000;) {
    warte(20000);
    if (kontaktMv(k) < 2500) geladen = 0;
  }
}
bool nochGeladen() {                         // vor jeder neuen Verbindung nachsehen
  if (!geladen) return false;
  Stellung s, vorher = jetzt;
  s.teiler = 1;
  setze(s);
  warte(20000);
  if (kontaktMv(geladen) < 2500) geladen = 0;
  setze(vorher);
  return geladen;
}
void alles_aus() {
  ledcWrite(P_HV, 0);
  Stellung leer;
  bool hoch = jetzt.hv;
  if (hoch) entlade();
  ausgang(1, port18(leer, false)), ausgang(0, port17(leer, false));      // zuerst Versorgung und Messleitungen
  gib('a', 0), gib('b', -1);
  digitalAn(0, 0);
  if (hoch) delay(30);                       // die Platine entlädt die hohe Spannung selbst, solange noch nichts anderes schaltet
  schiebe(wort(leer));
  jetzt = leer, geprueftPlus = geprueftMinus = 0;
}
bool tasteGilt() { return tasteFrisch && millis() - tasteUm < TASTE_GILT_MS; }

void setze(const Stellung &n) {              // ohne Prüfung, nur für stelle() und die Vorprüfung
  bool andere = n.volt != jetzt.volt || n.hv != jetzt.hv || n.gross != jetzt.gross;
  Stellung frei = jetzt;
  frei.a = frei.b = frei.c = frei.d = 0;
  ausgang(0, port17(frei, !andere)), ausgang(1, port18(frei, !andere));                  // erst trennen
  if (n.volt != jetzt.volt) digitalAn(0, 0);
  else if (jetzt.dig & ~n.dig || jetzt.dig & (n.plus | n.minus)) digitalAn(jetzt.dig & n.dig & ~(n.plus | n.minus), n.pegel);
  Stellung z = n;
  z.plus &= jetzt.plus, z.minus &= jetzt.minus;
  if (z.plus != n.plus || z.minus != n.minus) schiebe(wort(z)), delayMicroseconds(5);
  schiebe(wort(n));                                                                       // dann verbinden
  delayMicroseconds(5);
  ausgang(0, port17(n, true)), ausgang(1, port18(n, true));
  if (n.volt != jetzt.volt) warte(3000);     // erst die Versorgung, dann die Eingänge des Prüflings
  digitalAn(n.dig, n.pegel);
  jetzt = n;
}

const char *vorpruefung(const Stellung &n) {      // mit rund 1 mA: Kurzschluss zwischen Plus und Minus?
  int minus = n.minus ? __builtin_ctz(n.minus) + 1 : 0;
  if (!minus) return nullptr;
  for (int k = 1; k <= 32; k++) {
    if (!(n.plus & K(k))) continue;
    Stellung p;
    p.a = p.c = k, p.b = p.d = minus, p.bereich = 1, p.wahl = 0;
    setze(p);
    gib('b', -1), gib('a', 500);
    adcTempo(3);
    bool kurz = true;
    for (int versuch = 0; kurz && versuch < 20; versuch++) {      // ein Kondensator sieht zuerst wie ein Kurzschluss aus
      int64_t u, w;
      warte(5000);
      if (!mittel(8, u, w)) return "Der Messwandler antwortet nicht";
      if (w < 20000) kurz = false;                                // weniger als 0,2 mA
      else kurz = u * 100 < w * 10;                               // unter 10 Ω
    }
    gib('a', 0);
    if (kurz) return "Kurzschluss zwischen Plus und Minus, Versorgung bleibt aus";
  }
  return nullptr;
}

// Derselbe Chip bleibt versorgt, nur Eingänge ändern sich über Plus und Minus: Dann war das Paar schon geprüft
bool logikLaeuft(const Stellung &n) {
  return jetzt.volt == n.volt && geprueftPlus && (n.plus & geprueftPlus) == geprueftPlus && (n.minus & geprueftMinus) == geprueftMinus;
}

const float HV_VOLL = 1.229f * (1 + 56.f / 2.f);      // V bei 100 % Tastgrad: Rückkopplung 56 kΩ und 2 kΩ
int hvTakt(int mv) { return min(1023, int(mv / 1000.f / HV_VOLL * 1023 + .5f)); }
int32_t hvMv() {                             // Spannung am Wandler über einen eigenen Teiler, 100 kΩ und 10 kΩ
  int32_t v = stelleLesen(4, 4);
  return v == INT32_MIN ? v : int64_t(v) * 11 / 1000;
}
// Der Wandler läuft kurz allein mit 8 V, alle Kontakte sind noch getrennt. Ist seine Rückkopplung defekt, darf er nicht an den Sockel
const char *hvPruefe() {
  int a = gebA, b = gebB;
  alles_aus();
  Stellung leer;
  adcTempo(3);
  ausgang(1, port18(leer, false) | 0x8000);
  ledcWrite(P_HV, hvTakt(8000));
  warte(60000);
  int32_t v = hvMv();
  ledcWrite(P_HV, 0);
  ausgang(1, port18(leer, false));
  warte(30000);
  if (v == INT32_MIN) return "Der Messwandler antwortet nicht";
  if (v < 7000 || v > 9000) return "Der 36-V-Teil regelt nicht richtig. Gerät nicht verwenden";
  gib('a', a), gib('b', b);
  return nullptr;
}

const char *stelle(const Stellung &n) {
  const char *why = verboten(n, tasteGilt() || (jetzt.hv && n.hv == jetzt.hv));
  if (!why && mangel.length()) why = "Die Hauptplatine ist nicht in Ordnung, siehe info";
  if (!why && nochGeladen()) why = "Das Bauteil ist noch mit hoher Spannung geladen. Bitte herausnehmen";
  if (!why && n.volt && n.volt != jetzt.volt) {      // Reste einer anderen Spannung abklingen lassen
    int a = gebA, b = gebB;
    if (jetzt.volt) alles_aus(), gib('a', a), gib('b', b);
    adcTempo(3);
    uint32_t t = millis();
    while (n.volt == 33 && stelleLesen(6, 4) > 3300000 && millis() - t < 800) warte(5000);
    if (millis() - t >= 800) why = "Am Bauteil liegt noch fremde Spannung";
  }
  // Vorprüfung bei jedem neuen Paar aus Plus und Minus
  if (!why && n.volt && n.plus && n.minus && !(jetzt.volt == n.volt && n.plus == jetzt.plus && n.minus == jetzt.minus) && !logikLaeuft(n)) {
    int a = gebA, b = gebB;
    alles_aus();
    why = vorpruefung(n);
    if (!why) gib('a', a), gib('b', b), geprueftPlus = n.plus, geprueftMinus = n.minus;
  }
  if (!why && n.hv && !jetzt.hv) why = hvPruefe();
  if (why) { alles_aus(); return why; }
  if (n.hv && !jetzt.hv) ledcWrite(P_HV, 0);
  setze(n);
  return nullptr;
}

// ---- Hohe Spannung: langsam hoch, bei Strom, Leistung oder gleichbleibendem Ausgang Schluss ----
struct HvPunkt { int32_t u, i, w; };                  // mV am Kontakt, µA, µV an der Messstelle
enum { HV_STUMM = -1, HV_ZU_HOCH = -2, HV_FEHLT = -3 };      // statt der Anzahl: Messung ungültig
int hvReihe(int von, int bis, int schritt, int maxMa, int maxMw, bool flach, HvPunkt *out, int most) {
  int n = 0, gleich = 0;
  adcTempo(3);
  for (int mv = von; mv <= bis && mv <= HOECHSTENS_V * 1000 && n < most; mv += schritt) {
    ledcWrite(P_HV, hvTakt(mv));
    warte(n ? 8000 : 60000);
    HvPunkt &p = out[n];
    p.w = stelleLesen(jetzt.wahl, 8);
    int32_t t = stelleLesen(10 + jetzt.hv, 8), i = stelleLesen(5, 8), v = hvMv();
    if (p.w == INT32_MIN || t == INT32_MIN || i == INT32_MIN || v == INT32_MIN) return HV_STUMM;
    if (v > mv + 3000) return HV_ZU_HOCH;
    p.u = int64_t(t) * 1120 / 120 / 1000;             // Teiler 1 MΩ und 120 kΩ
    p.i = i / 112;                                    // INA168 an 10 Ω mit 56 kΩ: 112 mV je mA
    if (p.u < 2000) return HV_FEHLT;                  // so tief misst der INA168 den Strom nicht mehr richtig
    n++;
    if (p.i >= maxMa * 1000 || int64_t(p.u) * p.i / 1000000 >= maxMw) break;
    if (v - p.u > 4000) break;                        // sonst fallen höchstens rund 2 V ab: Die Schaltung begrenzt schon den Strom
    gleich = n > 1 && abs(p.w - out[n - 2].w) < 2500 ? gleich + schritt : 0;
    if (flach && gleich >= 3000) break;
  }
  return n;
}

// ---- Start ----
void bausteineStart() {
  io(0, IOCON, 0x0808);                                // Adressen einschalten. Davor hören alle vier auf Adresse 0
  Stellung leer;
  io(0, OLAT, port17(leer, false) | 0x4000), io(1, OLAT, port18(leer, false));      // Bit 14 von U17 sperrt die Registerausgänge
  io(0, IODIR, 0x0040), io(1, IODIR, 0x4040);          // Eingänge sind nur die Fehlermeldungen
  io(2, IODIR, 0xFFFF);
  io(3, OLAT, bedienung), io(3, GPPU, 0x00C2), io(3, IODIR, 0x00C6);
  schiebe(wort(leer));
  ausgang(0, port17(leer, false)), ausgang(1, port18(leer, false));      // jetzt dürfen die Register schalten
  jetzt = leer;
}
bool bausteineDa() { return io(0, IODIR, 0, true) == 0x0040 && io(1, IODIR, 0, true) == 0x4040 && io(3, IODIR, 0, true) == 0x00C6; }

void platineStart() {
  for (int p : {P_CS_ADC, P_CS_DAC, P_CS_IO, P_CS_DISP}) pinMode(p, OUTPUT), digitalWrite(p, HIGH);      // in dieser Reihenfolge, vorher wirkt digitalWrite nicht
  pinMode(P_LATCH, OUTPUT), digitalWrite(P_LATCH, LOW), pinMode(P_DRDY, INPUT);
  ledcSetClockSource(LEDC_USE_APB_CLK);               // 80 MHz lassen sich glatt durch 8 MHz teilen, die üblichen 40 MHz nicht: Der Takt würde zittern
  ledcAttachChannel(P_ADC_TAKT, TAKT, 1, 2), ledcWrite(P_ADC_TAKT, 1);
  ledcAttachChannel(P_HV, 25000, 10, 4), ledcWrite(P_HV, 0);
  bus.begin(P_SCK, P_MISO, P_MOSI);
  delay(250);                                          // der Wächter hält die Bausteine beim Einschalten kurz im Neustart
  bausteineStart();
  if (!bausteineDa()) mangel += "Portbausteine antworten nicht. ";
  gib('a', 0), gib('b', -1);
  adc(0x0011), delay(2);
  uint16_t id = adcLies(0x00);
  if (id >> 8 != 0x22) mangel += "Messwandler antwortet nicht. ";
  adcTempo(3);
  Wert v;
  if (!naechster(v)) mangel += "Messwandler hat keinen Takt. ";
  Wire.beginTransmission(0x40);
  ina = Wire.endTransmission() == 0;
  if (!ina) mangel += "Strommesser INA219 antwortet nicht. ";
}

// ---- In jeder Schleife ----
bool platineLauf() {                         // true: Es kam zu lange kein Befehl, alles ist aus
  static uint32_t taste = 0, probe = 0;
  lebenszeichen();
  bool still = millis() - befehlUm > stilleMs && (jetzt.volt || jetzt.hv || gebA || gebB >= 0 || jetzt.dig);
  if (still) alles_aus();
  if (millis() - probe > 500) {                        // hat der Wächter die Bausteine neu gestartet?
    probe = millis();
    if (!mangel.length() && !bausteineDa()) bausteineStart(), gib('a', 0), gib('b', -1);
  }
  if (millis() - taste < 10) return still;
  taste = millis();
  bool unten = !mangel.length() && !(io(3, GPIO_LESEN, 0, true) & 0x02);
  if (unten && !tasteUnten) gedruecktSeit = millis();
  if (tasteUnten && gedruecktSeit) {
    const uint32_t dauer = millis() - gedruecktSeit;
    if (dauer >= LEHRER_MS && pcDa()) {
      ereignis = "lehrer";
      gedruecktSeit = 0;
    } else if (dauer >= LANG_MS && (!unten || !pcDa())) {
      ereignis = "lang";
      gedruecktSeit = 0;
    } else if (!unten && dauer > 25) {
      ereignis = "kurz";
      tasteUm = millis();
      tasteFrisch = true;
    }
  }
  tasteUnten = unten;
  return still;
}
void piep(int ms) {
  bedienung |= 0x20, io(3, OLAT, bedienung);
  warte(ms * 1000);
  bedienung &= ~0x20, io(3, OLAT, bedienung);
}
