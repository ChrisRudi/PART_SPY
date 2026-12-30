// PART_SPY, Version 0.1: Programm für das Kameraboard ESP32-S3 (N16R8) an der Hauptplatine.
// Der PC schickt über USB eine Zeile, das Board antwortet mit einer Zeile „PSPY {…}“, bei Fotos danach mit dem Bild.
// Gemessen und geurteilt wird in live/echt.py: am PC oder, wenn keiner da ist, mit denselben Programmen hier am Board (allein.h).
// Dieser Teil schaltet, liest und schützt: Regeln in grenzen.h.
//
//   info                                   Version, Mängel, Kamera, allein = Ladezeit der Messprogramme in ms, 0 = laufen nicht
//   aus                                    alles aus
//   stelle plus=HEX minus=HEX dig=HEX pegel=HEX volt=0|33|50 gross= a= b= c= d= bereich= hv= senke= teiler= ref= wahl=
//                                          ganze Schalterstellung; was fehlt, ist aus
//   dac <A mV> <B mV>                      B = -1 schaltet ab
//   lies <Anzahl> <wahl> …                 Messstellen lesen, in µV
//   folge <µs> <Anzahl> <Tempo> <c:wahl,…> <A:B,…>    Reihe: jeden Punkt einstellen, warten, alle Stellen lesen
//   welle <Mitte> <Hub> <Zehntelhertz> <Werte>        Sinus an Leitung A, C minus D und die gewählte Stelle mitlesen
//   zeit <Werte> <Teiler> <Schwelle µV> <warten ms> <Nummer:Ereignis,…>    aufzeichnen und dabei schalten, alle 32 µs mal Teiler. a4095 = Leitung A, m0 | m1 = Minus
//   paare <mV> <Zehntel-µA> <HEX>          zwischen welchen Kontakten fließt so viel Strom? Über 100 kΩ
//   hv <von mV> <bis mV> <Schritt mV> <mA> <mW> <flach>    hohe Spannung langsam hochfahren, dann aus
//   dig | strom | taste                    digitale Kontakte lesen | Strom und Fehler | Taste seit der letzten Frage
//   licht <0..4095> <0..255> [RRGGBB] | foto klein|gross | farben <x> <y> <x2> <y2> <n> <linien> <abstand> | piep <ms>
//   sprache de|en                          Sprache des Displays, wenn das Gerät ohne PC läuft
//   anzeige ok|Titel|Zeile|…               qr <Felder> <HEX> <Text>
//   bild F…|L…|T…                          Flächen, Linien und Text dazuzeichnen, siehe anzeige.h
// Übersetzen und Aufspielen: siehe ../README.md. Oberfläche im WLAN: siehe netz.h
#include <algorithm>
#include "platine.h"
#include "anzeige.h"
#include "kamera.h"
#include "allein.h"

SET_LOOP_TASK_STACK_SIZE(STAPEL);

#if ESP_ARDUINO_VERSION_MAJOR < 3
#error "Bitte das ESP32-Paket ab Version 3 installieren"
#endif

char zeile[900];
size_t belegt = 0;

// ---- Antworten ----
uint32_t crc32(const uint8_t *p, size_t n) {
  uint32_t c = ~0u;
  while (n--) {
    c ^= *p++;
    for (int i = 0; i < 8; i++) c = c >> 1 ^ (0xEDB88320u & -(c & 1));
  }
  return ~c;
}
void sende(const uint8_t *p, size_t n) {
  for (uint32_t t = millis(); n && millis() - t < 3000; lebenszeichen()) {
    size_t weg = Serial.write(p, n < 1024 ? n : 1024);
    if (weg) p += weg, n -= weg, t = millis();
    else delay(1);
  }
}
void antwort(const String &felder) {
  if (mitschrift) { *mitschrift = "{" + felder + "}"; return; }
  String s = "\nPSPY {" + felder + "}\n"; sende((const uint8_t *)s.c_str(), s.length());
}
void fehler(const char *text) { antwort(String("\"fehler\":\"") + text + "\""); }
template <class T, class F> String liste(const T *p, int n, F wert) {
  String s = "[";
  s.reserve(n * 9 + 2);
  for (int i = 0; i < n; i++) { if (i) s += ','; s += String((long)wert(p[i])); }
  return s + "]";
}
String liste(const int32_t *p, int n) { return liste(p, n, [](int32_t v) { return v; }); }

// ---- Befehle ----
bool lesen(char *p, Stellung &s) {           // plus=8 a=3 …
  for (char *t = strtok(p, " "); t; t = strtok(nullptr, " ")) {
    char *w = strchr(t, '=');
    if (!w) return false;
    *w++ = 0;
    if (!*w) return false;
    char *ende;
    bool hex = !strcmp(t, "plus") || !strcmp(t, "minus") || !strcmp(t, "dig") || !strcmp(t, "pegel");
    uint32_t v = strtoul(w, &ende, hex ? 16 : 10);
    if (*ende) return false;
    struct { const char *name; int *wo; } zahl[] = {{"volt", &s.volt}, {"gross", &s.gross}, {"a", &s.a}, {"b", &s.b}, {"c", &s.c}, {"d", &s.d}, {"bereich", &s.bereich},
      {"hv", &s.hv}, {"senke", &s.senke}, {"teiler", &s.teiler}, {"ref", &s.ref}, {"wahl", &s.wahl}};
    bool da = hex;
    if (hex) (!strcmp(t, "plus") ? s.plus : !strcmp(t, "minus") ? s.minus : !strcmp(t, "dig") ? s.dig : s.pegel) = v;
    for (auto &z : zahl) if (!strcmp(t, z.name)) *z.wo = v, da = true;
    if (!da) return false;
  }
  return true;
}

void folge(char *p) {
  static int32_t werte[64 * 6];
  unsigned us, anzahl, stufe;
  int ab = 0, kontakt[6], ort[6], orte = 0, n = 0;
  if (sscanf(p, "%u %u %u %n", &us, &anzahl, &stufe, &ab) != 3 || !ab || us > 100000 || !anzahl || anzahl > 256 || stufe > 7) return fehler("folge: Angaben falsch");
  char *stellen = strtok(p + ab, " "), *punkte = strtok(nullptr, " ");
  if (!stellen || !punkte) return fehler("folge: Angaben fehlen");
  for (char *t = strtok(stellen, ","); t; t = strtok(nullptr, ","), orte++)
    if (orte == 6 || sscanf(t, "%d:%d", &kontakt[orte], &ort[orte]) != 2 || kontakt[orte] < 0 || kontakt[orte] > 32 || ort[orte] < 0 || ort[orte] > 15) return fehler("folge: Messstelle falsch");
  // Kontakte 1 bis 4 dürfen mit Leitung C nur gelesen werden, wenn dort keine hohe Spannung liegt
  if (jetzt.hv) return fehler("Nicht mit hoher Spannung");
  if (uint64_t(us) * orte * 64 > 20000000) return fehler("folge: dauert zu lange");
  Stellung vorher = jetzt, s = jetzt;
  adcTempo(stufe);
  for (char *t = strtok(punkte, ","); t; t = strtok(nullptr, ","), n++) {
    int a, b;
    if (n == 64 || sscanf(t, "%d:%d", &a, &b) != 2) { alles_aus(); return fehler("folge: Punkt falsch"); }
    gib('a', a), gib('b', b);
    warte(us);
    for (int k = 0; k < orte; k++) {
      s.c = kontakt[k] ? kontakt[k] : vorher.c, s.wahl = ort[k];
      if (s.c != jetzt.c) ausgang(1, port18(s, true));
      schiebe(wort(s)), jetzt = s;
      warte(150);
      int64_t c, w;
      if (!mittel(anzahl, c, w)) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
      werte[n * orte + k] = w;
      lebenszeichen();
    }
  }
  setze(vorher);
  antwort("\"w\":" + liste(werte, n * orte));
}

void welle(int mitte, int hub, int zehntel, int n) {
  static int32_t c[2048], w[2048];
  const float rate = 15625;                  // Stufe 1, ein Wert alle 64 µs
  if (n < 16 || n > 2048 || zehntel < 10 || zehntel > 20000 || hub < 0 || mitte - hub < 0 || mitte + hub > 4095) return fehler("welle: Angaben falsch");
  int vor = max(256, int(3 * rate * 10 / zehntel));      // drei Perioden einschwingen
  float schritt = 2 * PI * zehntel / 10 / rate;
  adcTempo(1);
  if (vor > 48000) return fehler("welle: dauert zu lange");
  gib('a', mitte), warte(20000);
  Wert v;
  float winkel = 0;
  uint32_t anfang = 0;
  for (int i = -vor; i < n; i++) {
    if (!naechster(v)) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
    if (!i) anfang = micros();
    gib('a', mitte + int(lroundf(hub * sinf(winkel))));
    winkel += schritt;
    if (winkel > 2 * PI) winkel -= 2 * PI;
    if (i >= 0) c[i] = mikrovoltC(v.c), w[i] = mikrovoltW(v.w);
    if (!(i & 1023)) lebenszeichen();
  }
  uint32_t dauer = micros() - anfang, soll = (n - 1) * 64;
  gib('a', 0);
  if (n > 200 && (dauer > soll + soll / 100 || dauer < soll - soll / 100)) return fehler("Der Takt der Messung stimmt nicht");      // Werte ausgelassen: Die Frequenz wäre falsch
  antwort("\"rate\":15625,\"c\":" + liste(c, n) + ",\"w\":" + liste(w, n));
}

// Aufzeichnen und dabei schalten. ereignisse: „Nummer:a4095“ setzt Leitung A, „Nummer:m0“ und „Nummer:m1“ trennen und verbinden Minus.
// schwelle in µV: erst ab einer Änderung am zweiten Kanal aufzeichnen, dazu ein Achtel davor. Nach höchstens warten ms ohne Änderung „nichts“
void zeitlauf(int n, int teil, int schwelle, int warten, char *ereignisse) {
  static int32_t c[2048], w[2048];
  struct { int wann; char was; int wert; } plan[8];
  int plaene = 0, vor = schwelle ? n / 8 : 0;
  if (n < 16 || n > 2048 || teil < 1 || teil > 20000 || schwelle < 0 || warten < 0 || warten > 3000 || int64_t(n) * teil * 32 > 20000000) return fehler("zeit: Angaben falsch");
  for (char *t = strtok(ereignisse, ","); t; t = strtok(nullptr, ","), plaene++) {
    auto &e = plan[plaene];
    if (plaene == 8 || sscanf(t, "%d:%c%d", &e.wann, &e.was, &e.wert) != 3 || e.wann < 0 || e.wann >= n || (plaene && e.wann < plan[plaene - 1].wann)) return fehler("zeit: Ereignis falsch");
    if (e.was == 'a' ? e.wert < 0 || e.wert > 4095 : e.was != 'm' || e.wert < 0 || e.wert > 1) return fehler("zeit: Ereignis falsch");
    // Eine Spule darf nur dort abgeschaltet werden, wo die Schutzdioden ihren Strom übernehmen: Kontakt 5 bis 32
    if (e.was == 'm' && (!jetzt.volt || !jetzt.plus || !jetzt.minus || jetzt.gross || ((jetzt.plus | jetzt.minus) & 0xF))) return fehler("zeit: Minus hier nicht schaltbar");
  }
  bool geschaltet = false;
  adcTempo(0);
  Wert v;
  for (int i = 0; i < 4; i++) if (!naechster(v)) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
  int k = 0, naechstes = 0, gesehen = 0;
  bool los = !schwelle;
  int64_t ruhe = 0;
  uint32_t beginn = millis(), anfang = micros();
  while (k < n) {
    while (los && naechstes < plaene && plan[naechstes].wann <= k) {
      auto &e = plan[naechstes++];
      if (e.was == 'a') gib('a', e.wert);
      else { Stellung s = jetzt; if (!e.wert) s.minus = 0; schiebe(wort(s)), geschaltet = true; }
    }
    int64_t sc = 0, sw = 0;
    for (int j = 0; j < teil; j++) {
      if (!naechster(v)) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
      sc += v.c, sw += v.w;
      if (!(j & 255)) lebenszeichen();
    }
    int32_t uc = mikrovoltC(sc / teil), uw = mikrovoltW(sw / teil);
    if (!los) {                              // Ring mit den letzten Werten, bis sich etwas ändert
      if (gesehen < 8) ruhe += uw;
      c[gesehen % vor] = uc, w[gesehen % vor] = uw;
      gesehen++;
      if (gesehen > vor && abs(uw - ruhe / 8) > schwelle) {
        int dreh = gesehen % vor;
        std::rotate(c, c + dreh, c + vor), std::rotate(w, w + dreh, w + vor);
        los = true, k = vor, anfang = micros();
      } else if (millis() - beginn > uint32_t(warten)) return antwort("\"nichts\":1");
      continue;
    }
    c[k] = uc, w[k++] = uw;
  }
  uint32_t dauer = micros() - anfang, soll = uint32_t(n - vor) * teil * 32;
  if (geschaltet) alles_aus();
  if (dauer > soll + soll / 50 + 200) return fehler("Der Takt der Messung stimmt nicht");
  antwort("\"us\":" + String(teil * 32) + ",\"vor\":" + String(vor) + ",\"c\":" + liste(c, n) + ",\"w\":" + liste(w, n));
}

void paare(int mv, int schwelle, uint32_t maske) {
  uint32_t reihen[32] = {};
  alles_aus();
  if (nochGeladen()) return fehler("Das Bauteil ist noch mit hoher Spannung geladen. Bitte herausnehmen");
  gib('a', mv), adcTempo(0);
  for (int a = 1; a <= 32; a++) for (int b = 1; b <= 32; b++) {
    if (a == b || !(maske & K(a)) || !(maske & K(b))) continue;
    Stellung s;
    s.a = a, s.b = b, s.bereich = 3, s.wahl = 0;
    setze(s);
    delayMicroseconds(150);
    int64_t c, w;
    if (!mittel(3, c, w)) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
    if (w >= schwelle * 10000) reihen[a - 1] |= K(b);      // 0,1 µA an 100 kΩ sind 10 mV
    lebenszeichen();
  }
  alles_aus();
  String s;
  for (uint32_t r : reihen) s += (s.length() ? ",\"" : "\"") + String(r, HEX) + "\"";
  antwort("\"zeilen\":[" + s + "]");
}

void hvBefehl(int von, int bis, int schritt, int ma, int mw, int flach) {
  static HvPunkt p[200];
  if (!jetzt.hv) return fehler("Zuerst einen Kontakt für die hohe Spannung wählen");
  if (von < 0 || bis > HOECHSTENS_V * 1000 || schritt < 50 || ma < 1 || ma > HOECHSTENS_MA || mw < 1 || mw > HOECHSTENS_MW) return fehler("hv: Angaben falsch");
  int n = hvReihe(von, bis, schritt, ma, mw, flach, p, 200);
  alles_aus();
  if (n == HV_ZU_HOCH) return fehler("Die hohe Spannung ist höher als eingestellt. Gerät nicht verwenden");
  if (n == HV_FEHLT) return fehler("Am Kontakt kommt keine hohe Spannung an: Kurzschluss im Bauteil, oder die Lötbrücke JP1 ist offen");
  if (n <= 0) return fehler("Der Messwandler antwortet nicht");
  antwort("\"u\":" + liste(p, n, [](const HvPunkt &q) { return q.u; }) + ",\"i\":" + liste(p, n, [](const HvPunkt &q) { return q.i; }) + ",\"w\":" + liste(p, n, [](const HvPunkt &q) { return q.w; }));
}

void fuehreAus(char *p) {
  int a, b, c, d, e, f, n = 0;
  unsigned u, v, farbe = 0;
  char wort1[12] = "";
  sscanf(p, "%11s%n", wort1, &n);
  char *rest = p + n + (p[n] == ' ');
  auto ist = [&](const char *name) { return !strcmp(wort1, name); };
  if (ist("info")) {
    sensor_t *s = kameraMangel.length() ? nullptr : esp_camera_sensor_get();
    camera_sensor_info_t *i = s ? esp_camera_sensor_get_info(&s->id) : nullptr;
    return antwort(String("\"board\":\"partspy\",\"version\":\"0.1\",\"kamera\":\"") + (i ? i->name : "") + "\",\"problem\":\"" + kameraMangel + "\",\"mangel\":\"" + mangel + "\",\"allein\":" + String(pythonDa ? ladezeit : 0));
  }
  if (ist("licht") && sscanf(rest, "%u %u %x", &u, &v, &farbe) >= 2 && u < 1u << LEDS && v < 256) return licht(u, v, farbe), antwort("\"licht\":" + String(u));
  if (ist("foto") && (!strcmp(rest, "klein") || !strcmp(rest, "gross"))) {
    if (kameraMangel.length()) return fehler(kameraMangel.c_str());
    alles_aus();
    camera_fb_t *fb = foto(rest[0] == 'g');
    if (!fb) return fehler("Die Kamera liefert kein Bild");
    antwort("\"bytes\":" + String(fb->len) + ",\"crc\":" + String(crc32(fb->buf, fb->len)) + ",\"breite\":" + String(fb->width) + ",\"hoehe\":" + String(fb->height));
    if (mitschrift) bildFertig(fb->buf, fb->len);      // holt der Browser über das WLAN
    else sende(fb->buf, fb->len);
    return esp_camera_fb_return(fb);
  }
  if (ist("farben") && sscanf(rest, "%d %d %d %d %d %d %d", &a, &b, &c, &d, &e, &f, &n) == 7 && e > 1 && f > 0 && e <= 1024 && f <= 1024 && e * f <= 1024) {
    if (kameraMangel.length()) return fehler(kameraMangel.c_str());
    alles_aus();
    String s = farben(a, b, c, d, e, f, n);
    return s.length() ? antwort("\"farben\":\"" + s + "\"") : fehler("Die Kamera liefert kein Bild");
  }
  if (ist("taste")) {
    antwort(String("\"taste\":\"") + ereignis + "\",\"start\":\"" + String(startMarke, HEX) + "\"");
    ereignis = "";
    return;
  }
  if (ist("sprache") && (!strcmp(rest, "de") || !strcmp(rest, "en"))) return partspy_merken("sprache", rest), antwort("\"ok\":1");
  if (ist("aus")) return alles_aus(), antwort("\"ok\":1");
  if (mangel.length()) return fehler(("Hauptplatine: " + mangel).c_str());      // ab hier braucht es die Platine
  if (ist("stelle")) {
    Stellung s;
    if (!lesen(rest, s)) { alles_aus(); return fehler("stelle: Angaben falsch"); }
    const char *why = stelle(s);
    return why ? fehler(why) : antwort("\"ok\":1");
  }
  if (ist("dac") && sscanf(rest, "%d %d", &a, &b) == 2 && a >= 0 && a < 4096 && b >= -1 && b < 4096) return gib('a', a), gib('b', b), antwort("\"ok\":1");
  if (ist("lies") && sscanf(rest, "%d%n", &a, &n) == 1 && a > 0 && a <= 1000) {
    int32_t w[16];
    int k = 0;
    adcTempo(3);
    for (char *t = strtok(rest + n, " "); t && k < 16; t = strtok(nullptr, " "), k++) {
      int ort = atoi(t);
      if (ort < 0 || ort > 15) return fehler("lies: Messstelle falsch");
      if ((w[k] = stelleLesen(ort, a)) == INT32_MIN) { alles_aus(); return fehler("Der Messwandler antwortet nicht"); }
    }
    return antwort("\"w\":" + liste(w, k));
  }
  if (ist("folge")) return folge(rest);
  if (ist("welle") && sscanf(rest, "%d %d %d %d", &a, &b, &c, &d) == 4) return jetzt.hv ? fehler("Nicht mit hoher Spannung") : welle(a, b, c, d);
  if (ist("zeit") && sscanf(rest, "%d %d %d %d %n", &a, &b, &c, &d, &n) == 4) return jetzt.hv ? fehler("Nicht mit hoher Spannung") : zeitlauf(a, b, c, d, rest + n);
  if (ist("paare") && sscanf(rest, "%d %d %x", &a, &b, &u) == 3 && a > 0 && a < 4096 && b > 0) return paare(a, b, u);
  if (ist("hv") && sscanf(rest, "%d %d %d %d %d %d", &a, &b, &c, &d, &e, &f) == 6) return hvBefehl(a, b, c, d, e, f);
  if (ist("dig")) return antwort("\"pegel\":\"" + String(kontakte33(io(2, GPIO_LESEN, 0, true)), HEX) + "\"");
  if (ist("strom")) {
    uint16_t u17 = io(0, GPIO_LESEN, 0, true), u18 = io(1, GPIO_LESEN, 0, true);
    return antwort("\"ma\":" + String(strom(), 1) + ",\"ueberlast\":" + String(!(u17 & 0x40) || !(u18 & 0x40) ? 1 : 0) + ",\"hv_ueberlast\":" + String(u18 & 0x4000 ? 0 : 1));
  }
  if (ist("piep") && sscanf(rest, "%d", &a) == 1 && a > 0 && a <= 1000) return piep(a), antwort("\"ok\":1");
  if (ist("anzeige")) return zeige(rest), antwort("\"ok\":1");
  if (ist("bild")) return male_liste(rest) ? antwort("\"ok\":1") : fehler("bild: Angaben falsch");
  if (ist("qr") && sscanf(rest, "%d %n", &a, &n) == 1) {
    char *text = strchr(rest + n, ' ');
    if (text) *text++ = 0;
    return zeigeQr(a, rest + n, text ? text : "") ? antwort("\"ok\":1") : fehler("qr: Angaben falsch");
  }
  fehler("Befehl unbekannt");
}

void setup() {
  Serial.setTxBufferSize(4096), Serial.setRxBufferSize(2048);
  Serial.begin(921600);                      // zählt nur an der Buchse „UART“ oder „COM“
#if ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(200);
#endif
  Wire.begin(P_SDA, P_SCL, 100000);
  platineStart();                            // zuerst die Platine, damit alles sicher aus ist
  if (!mangel.length()) displayStart(), zeige("normal|PART_SPY 0.1|Startet / starting …");
  if (rmtInit(P_LICHT, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000)) licht(0, 0);
  kameraStart();
  if (!mangel.length() && kameraMangel.length()) zeige(("teil|Kamera fehlt|" + kameraMangel).c_str()), delay(3000);
  if (!mangel.length()) { alleinStart(); if (pythonDa) netzStart(); }
  if (!startMarke) startMarke = esp_random();  // Auch im reinen USB-Betrieb Neustarts melden.
  if (!mangel.length() && !pythonDa) zeige("teil|PART_SPY 0.1|Nur mit PC / PC only:||python start.py --geraet");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      zeile[belegt] = 0;
      if (belegt == sizeof zeile - 1) fehler("Zeile zu lang");
      else if (belegt) fuehreAus(zeile), befehlUm = pcUm = millis();
      belegt = 0;
    } else if (belegt < sizeof zeile - 1) {
      zeile[belegt++] = c;
    }
  }
  platineLauf();
  if (lichtJetzt && millis() - lichtUm > LICHT_AUS_MS) licht(0, 0);
  alleinLauf();
  netzLauf();
  delay(1);
}
