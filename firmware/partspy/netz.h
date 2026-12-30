// WLAN und Oberfläche ohne PC. Das eigene WLAN dient nur zum Einrichten, danach arbeitet das Gerät im vorhandenen.
//
// Viele Handys zugleich: Der Prozessor hält 16 Verbindungen. Darum bekommt jede Anfrage eine kurze Antwort und die Verbindung ist wieder frei.
// Ergebnis, Display und Seite liegen fertig im Speicher, so stört kein Zuschauer die Messung. Der Webserver läuft auf Kern 0, gemessen wird auf Kern 1.
// Zusehen darf jeder im selben WLAN. Bedienen nur, wer den Code vom Display hat (wie live/zugang.py): gilt einmal, zwei Minuten, fünf Versuche.
// Das läuft unverschlüsselt. Das Kennwort des WLANs steht im Speicher des Boards und wird nie wieder ausgegeben.
#pragma once
#include <DNSServer.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <WiFi.h>
#include <esp_eap_client.h>
#include <esp_http_server.h>
#include <esp_mac.h>
#include <lwip/sockets.h>
#include <memory>
#include <mutex>
#include <partspy_python.h>

const uint32_t CODE_GILT_MS = 120000, VERSUCH_MS = 25000, EINRICHTEN_MS = 600000, NACHLAUF_MS = 12000, SPERRE_MS = 600000;
const int CODE_VERSUCHE = 5, HOECHSTENS_BODY = 500, AUFTRAEGE = 4;
extern volatile bool pythonLaeuft;           // siehe allein.h

// ---- Texte, die fertig bereitliegen ----
struct Text {                                // im PSRAM. Wer gerade sendet, hält ihn fest, auch wenn schon ein neuer da ist
  char *p;
  size_t n;
  uint32_t nr;
  Text(const char *q, size_t k, uint32_t z) : p((char *)ps_malloc(k + 1)), n(p ? k : 0), nr(z) { if (p) memcpy(p, q, k), p[k] = 0; }
  ~Text() { free(p); }
};
typedef std::shared_ptr<Text> TextP;
std::mutex netzSperre;                       // schützt alles bis zum Ende dieses Abschnitts
TextP derStand, dieInfo, dieAnsicht, derQr, dasBild;
struct Auftrag { uint32_t id = 0; enum { FREI, WARTET, LAEUFT, FERTIG } stand = FREI; int code = 0; String was, an; TextP antwort; } auftraege[AUFTRAEGE];
uint32_t textNr = 0, auftragNr = 0, codeBis = 0;
String zugangCode, zugangSchluessel, netzListe = "[]";
int codeFalsch = 0;
String wunschName, wunschWort, wunschPerson;               // aus dem Browser, probiert wird in netzLauf()
bool wunschDa = false, suchen = false;
typedef std::lock_guard<std::mutex> Halte;

// ---- Zustand ----
enum Netz { AUS, VERBINDE, DA, WEG, EINRICHTEN };
const char *NETZ[] = {"aus", "verbinde", "da", "weg", "einrichten"};      // so heißen sie in python/allein.py und seite/einrichten.html
volatile Netz netz = AUS;
volatile bool eigenesNetz = false;
String netzName, netzWort, netzPerson, eigenName, eigenWort, netzAdresse;      // ändert nur die Hauptschleife, unter der Sperre
volatile bool mitPerson = false;             // WLAN mit Benutzername
const char *volatile netzGrund = "";
const char FALSCH[] = "Kennwort falsch?", ABGELEHNT[] = "Zugangsdaten falsch?";
uint32_t netzUm = 0, nachlaufUm = 0, gastUm = 0;
bool probe = false, suchtGerade = false;
DNSServer dns;
httpd_handle_t web = nullptr;
QueueHandle_t seitenSchlange = nullptr;
uint32_t startMarke = 0;                     // ändert sich bei jedem Start, sonst hielte ein Handy einen alten Stand für den neuen

String alsJson(const String &s) {
  String out = "\"";
  for (size_t i = 0; i < s.length(); i++) {
    uint8_t c = s[i];
    if (c == '"' || c == '\\') out += '\\', out += char(c);
    else if (c < 32) { char b[8]; snprintf(b, sizeof b, "\\u%04x", c); out += b; }
    else out += char(c);
  }
  return out + "\"";
}

// ---- Webserver ----
bool gleich(const String &a, const String &b) {      // dauert immer gleich lang
  if (!a.length() || a.length() != b.length()) return false;
  uint8_t x = 0;
  for (size_t i = 0; i < a.length(); i++) x |= a[i] ^ b[i];
  return !x;
}
String kopf(httpd_req_t *r, const char *name) {
  char b[96];
  return httpd_req_get_hdr_value_str(r, name, b, sizeof b) == ESP_OK ? String(b) : String();
}
bool darf(httpd_req_t *r) {
  String k = kopf(r, "X-Zugang");
  Halte h(netzSperre);
  return gleich(k, zugangSchluessel);
}
bool eigeneSeite(httpd_req_t *r) {           // fremde Seiten im selben Browser dürfen nichts abschicken
  String o = kopf(r, "Origin");
  return !o.length() || o == "http://" + kopf(r, "Host");
}
esp_err_t sendeWeb(httpd_req_t *r, const char *status, const char *art, const char *p, size_t n) {
  httpd_resp_set_status(r, status), httpd_resp_set_type(r, art);
  httpd_resp_set_hdr(r, "Cache-Control", "no-store"), httpd_resp_set_hdr(r, "Connection", "close");
  httpd_resp_send(r, p, n);
  return ESP_FAIL;                           // so schließt der Server die Verbindung gleich und sie ist für das nächste Handy frei
}
esp_err_t json(httpd_req_t *r, const char *status, const String &s) { return sendeWeb(r, status, "application/json; charset=utf-8", s.c_str(), s.length()); }
esp_err_t nein(httpd_req_t *r, const char *status, const char *grund) { return json(r, status, String("{\"fehler\":\"") + grund + "\"}"); }

struct Seite { const unsigned char *p; size_t n; const char *marke; };
void sendeSeite(httpd_req_t *r, const Seite &s) {
  String marke = String('"') + s.marke + '"';
  bool alt = kopf(r, "If-None-Match") == marke;
  httpd_resp_set_status(r, alt ? "304 Not Modified" : "200 OK"), httpd_resp_set_type(r, "text/html; charset=utf-8");
  httpd_resp_set_hdr(r, "ETag", marke.c_str()), httpd_resp_set_hdr(r, "Cache-Control", "no-cache"), httpd_resp_set_hdr(r, "Connection", "close");
  if (!alt) httpd_resp_set_hdr(r, "Content-Encoding", "gzip");
  httpd_resp_send(r, alt ? nullptr : (const char *)s.p, alt ? 0 : s.n);
}
void seitenAufgabe(void *) {                 // Die große Seite schicken eigene Aufgaben: Ein Handy mit schlechtem Empfang hält so die anderen nicht auf
  for (httpd_req_t *r;;) {
    if (!xQueueReceive(seitenSchlange, &r, portMAX_DELAY)) continue;
    sendeSeite(r, {seite_haupt, seite_haupt_laenge, seite_haupt_marke});
    shutdown(httpd_req_to_sockfd(r), SHUT_WR);      // fertig gesendet. Aufräumen muss der Server selbst, die Nummer könnte sonst schon einem anderen Handy gehören
    httpd_req_async_handler_complete(r);
  }
}

int zuschauer(httpd_req_t *r) {              // wie viele verschiedene Handys haben in den letzten Sekunden gefragt? Nur der Webserver ruft das auf
  static struct { uint32_t ip, um; } alle[64];
  sockaddr_in6 a = {};
  socklen_t n = sizeof a;
  getpeername(httpd_req_to_sockfd(r), (sockaddr *)&a, &n);
  uint32_t ip = a.sin6_family == AF_INET ? ((sockaddr_in *)&a)->sin_addr.s_addr : a.sin6_addr.un.u32_addr[3], jetztMs = millis() | 1;
  int zahl = 0, platz = 0;
  bool drin = false;
  for (int i = 0; i < 64; i++) {
    if (alle[i].um && jetztMs - alle[i].um > 6000) alle[i].um = 0;
    if (alle[i].um && alle[i].ip == ip) alle[i].um = jetztMs, drin = true;
    if (!alle[i].um) platz = i;
    zahl += alle[i].um != 0;
  }
  if (!drin) alle[platz] = {ip, jetztMs}, zahl++;
  return zahl;
}
String netzJson() {                          // für die Seite zum Einrichten. Kein Kennwort
  Halte h(netzSperre);
  return String("{\"art\":\"") + NETZ[netz] + "\",\"grund\":\"" + netzGrund + "\",\"adresse\":" + alsJson(netzAdresse) + ",\"sucht\":" + (suchtGerade || suchen ? "true" : "false") + ",\"netze\":" + netzListe + "}";
}

esp_err_t hole(httpd_req_t *r) {
  String pfad = r->uri;
  int frage = pfad.indexOf('?');
  String rest = frage < 0 ? "" : pfad.substring(frage + 1);
  if (frage >= 0) pfad.remove(frage);
  if (pfad == "/netz" && eigenesNetz) return json(r, "200 OK", netzJson());
  if (netz == EINRICHTEN || (netz == VERBINDE && eigenesNetz)) {      // das Handy prüft nach dem Verbinden eine fremde Adresse: umleiten, dann öffnet es die Seite von selbst
    String ich = WiFi.softAPIP().toString();
    if (kopf(r, "Host") != ich) {
      String ziel = "http://" + ich + "/";
      httpd_resp_set_hdr(r, "Location", ziel.c_str());
      return sendeWeb(r, "302 Found", "text/plain", "", 0);
    }
    sendeSeite(r, {seite_einrichten, seite_einrichten_laenge, seite_einrichten_marke});
    return ESP_FAIL;
  }
  if (pfad == "/") {
    httpd_req_t *kopie;
    if (httpd_req_async_handler_begin(r, &kopie) == ESP_OK) {
      if (xQueueSend(seitenSchlange, &kopie, 0)) return ESP_OK;
      httpd_req_async_handler_complete(kopie);
    }
    sendeSeite(r, {seite_haupt, seite_haupt_laenge, seite_haupt_marke});
    return ESP_FAIL;
  }
  if (pfad == "/stand") {
    TextP s;
    { Halte h(netzSperre); s = derStand; }
    String takt = String(max(400, zuschauer(r) * 50)), marke = String(startMarke, HEX) + "-" + String(s ? s->nr : 0);      // zusammen höchstens 20 Fragen je Sekunde
    httpd_resp_set_hdr(r, "X-Takt", takt.c_str()), httpd_resp_set_hdr(r, "X-Stand", marke.c_str());
    if (!s || rest == marke) return sendeWeb(r, "204 No Content", "application/json", "", 0);
    return sendeWeb(r, "200 OK", "application/json; charset=utf-8", s->p, s->n);
  }
  if (pfad == "/info") {
    TextP s;
    String vorn;
    bool er = darf(r);
    { Halte h(netzSperre); s = dieInfo; vorn = String("{\"teacher\":") + (er ? "true" : "false") + ",\"here\":false,\"wlan\":\"geraet\",\"address\":" + alsJson(netzAdresse) + ",\"netz\":" + alsJson(netzName) + ","; }
    if (!s || s->n < 2) return nein(r, "503 Service Unavailable", "Startet noch");
    httpd_resp_set_type(r, "application/json; charset=utf-8"), httpd_resp_set_hdr(r, "Cache-Control", "no-store"), httpd_resp_set_hdr(r, "Connection", "close");
    if (httpd_resp_send_chunk(r, vorn.c_str(), vorn.length()) == ESP_OK && httpd_resp_send_chunk(r, s->p + 1, s->n - 1) == ESP_OK) httpd_resp_send_chunk(r, nullptr, 0);
    return ESP_FAIL;
  }
  if (pfad == "/qr.svg") {
    TextP s;
    { Halte h(netzSperre); s = derQr; }
    return s && s->n ? sendeWeb(r, "200 OK", "image/svg+xml", s->p, s->n) : nein(r, "404 Not Found", "Kein WLAN");
  }
  bool ansicht = pfad == "/geraet", bild = pfad == "/bild", auftrag = pfad.startsWith("/auftrag/");
  if (!ansicht && !bild && !auftrag) return nein(r, "404 Not Found", "Gibt es nicht");
  if (!darf(r)) return nein(r, "403 Forbidden", "Zum Bedienen braucht es den Code vom Display");
  if (ansicht || bild) {
    TextP s;
    { Halte h(netzSperre); s = ansicht ? dieAnsicht : dasBild; }
    return s && s->n ? sendeWeb(r, "200 OK", ansicht ? "application/json; charset=utf-8" : "image/jpeg", s->p, s->n) : nein(r, "404 Not Found", "Noch nichts da");
  }
  uint32_t id = pfad.substring(9).toInt();
  TextP s;
  int code = 404;
  { Halte h(netzSperre); for (Auftrag &a : auftraege) if (id && a.id == id) code = a.stand == Auftrag::FERTIG ? a.code : 202, s = a.antwort; }
  if (code == 202) return json(r, "202 Accepted", "{}");
  return sendeWeb(r, code == 200 ? "200 OK" : code == 400 ? "400 Bad Request" : code == 409 ? "409 Conflict" : "404 Not Found", "application/json; charset=utf-8", s ? s->p : "{}", s ? s->n : 2);
}

esp_err_t nimm(httpd_req_t *r) {
  char b[HOECHSTENS_BODY + 1];
  size_t n = 0;
  if (r->content_len > HOECHSTENS_BODY) return nein(r, "413 Content Too Large", "Zu lang");
  for (int k, leer = 0; n < r->content_len;) {
    k = httpd_req_recv(r, b + n, r->content_len - n);
    if (k == HTTPD_SOCK_ERR_TIMEOUT && !leer++) continue;
    if (k <= 0) return ESP_FAIL;
    n += k;
  }
  b[n] = 0;
  String pfad = r->uri;
  if (!eigeneSeite(r)) return nein(r, "403 Forbidden", "Fremde Seite");
  if (netz == EINRICHTEN) {
    if (pfad == "/suchen") { Halte h(netzSperre); suchen = true; }
    else if (pfad == "/verbinden") {
      char *wort = strchr(b, '\n');
      if (!wort) return nein(r, "400 Bad Request", "Angaben fehlen");
      *wort++ = 0;
      char *person = strchr(wort, '\n');       // nur bei WLANs mit Benutzername
      if (person) *person++ = 0;
      size_t a = strlen(b), w = strlen(wort), p = person ? strlen(person) : 0;
      if (!a || a > 32 || p > 64 || (p ? !w || w > 64 : (w && w < 8) || w > 63)) return nein(r, "400 Bad Request", "Angaben falsch");
      Halte h(netzSperre);
      wunschName = b, wunschWort = wort, wunschPerson = p ? person : "", wunschDa = true;
    }
    return json(r, "200 OK", "{}");
  }
  if (pfad == "/anmelden") {
    String schluessel;
    {
      Halte h(netzSperre);
      if (zugangCode.length() && int32_t(codeBis - millis()) > 0) {
        if (gleich(String(b), zugangCode)) {
          uint8_t z[24];
          esp_fill_random(z, sizeof z);      // bei laufendem WLAN echter Zufall
          for (uint8_t x : z) schluessel += String(x >> 4, HEX) + String(x & 15, HEX);
          zugangSchluessel = schluessel, zugangCode = "";
        } else if (++codeFalsch >= CODE_VERSUCHE) zugangCode = "";
      }
    }
    return schluessel.length() ? json(r, "200 OK", "{\"token\":\"" + schluessel + "\"}") : json(r, "403 Forbidden", "{}");
  }
  if (!pfad.startsWith("/auftrag/")) return nein(r, "404 Not Found", "Gibt es nicht");
  if (!darf(r)) return nein(r, "403 Forbidden", "Zum Bedienen braucht es den Code vom Display");
  if (!pythonLaeuft) return nein(r, "409 Conflict", "Das Gerät misst gerade am PC");
  String was = pfad.substring(9);
  uint32_t id = 0;
  {
    Halte h(netzSperre);                     // nie beim Senden halten, sonst wartet die Messung mit
    Auftrag *frei = nullptr;
    for (Auftrag &a : auftraege) if ((a.stand == Auftrag::FREI || a.stand == Auftrag::FERTIG) && (!frei || a.id < frei->id)) frei = &a;
    if (frei) id = frei->id = ++auftragNr, frei->was = was, frei->an = b, frei->antwort = nullptr, frei->stand = Auftrag::WARTET;
  }
  return id ? json(r, "202 Accepted", "{\"id\":" + String(id) + "}") : nein(r, "409 Conflict", "Das Gerät ist gerade beschäftigt");
}

void webStart() {
  if (web) return;
  seitenSchlange = xQueueCreate(6, sizeof(httpd_req_t *));
  if (!seitenSchlange) return;
  for (int i = 0; i < 3; i++) xTaskCreatePinnedToCore(seitenAufgabe, "seite", 4096, nullptr, 4, nullptr, 0);
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  c.core_id = 0, c.stack_size = 8192, c.max_req_hdr_len = 2048;
  c.max_open_sockets = CONFIG_LWIP_MAX_SOCKETS - 3, c.backlog_conn = 16, c.lru_purge_enable = true;      // drei braucht der Server selbst
  c.recv_wait_timeout = c.send_wait_timeout = 3;
  c.uri_match_fn = httpd_uri_match_wildcard;
  if (httpd_start(&web, &c) != ESP_OK) { web = nullptr; return; }
  static const httpd_uri_t lesen = {"/*", HTTP_GET, hole, nullptr}, schreiben = {"/*", HTTP_POST, nimm, nullptr};
  httpd_register_uri_handler(web, &lesen), httpd_register_uri_handler(web, &schreiben);
}

// ---- WLAN. Alles ab hier läuft in der Hauptschleife ----
String gemerkt(const char *name) {
  Preferences p;
  if (!p.begin("partspy", true)) return "";
  String s = p.isKey(name) ? p.getString(name) : String();
  p.end();
  return s;
}
void merke(const String &name, const String &wort, const String &person) {
  Preferences p;
  if (!p.begin("partspy", false)) return;
  p.putString("wlan", name), p.putString("wlanwort", wort), p.putString("wlanperson", person);
  p.end();
}
void wechsle(Netz n, const char *grund = "") {
  Halte h(netzSperre);
  netz = n;
  netzGrund = grund;
  netzUm = millis();
  netzAdresse = n == DA ? "http://" + WiFi.localIP().toString() + "/" : String();
}
void eigenesAus() {
  if (!eigenesNetz) return;
  dns.stop(), WiFi.softAPdisconnect(true);
  eigenesNetz = false;
}
void verbinde(const String &name, const String &wort, const String &person) {
  { Halte h(netzSperre); netzName = name; netzWort = wort; netzPerson = person; }
  WiFi.disconnect();
  if (mitPerson) esp_wifi_sta_enterprise_disable();      // vergisst auch den alten Benutzer
  mitPerson = person.length();
  WiFi.setAutoReconnect(!probe && !mitPerson);      // beim Einrichten nicht heimlich weiterprobieren, und zu viele falsche Versuche könnten ein Konto sperren
  if (mitPerson) WiFi.begin(name.c_str(), WPA2_AUTH_PEAP, person.c_str(), person.c_str(), wort.c_str());      // PEAP oder TTLS, das wählt der Server. Sein Zertifikat wird nicht geprüft
  else WiFi.begin(name.c_str(), wort.length() ? wort.c_str() : nullptr);
  wechsle(VERBINDE);
}
void ausgangslage() {                        // zurück zum gemerkten WLAN, ohne gemerktes bleibt der Funk aus
  probe = false;
  eigenesAus();
  String name = gemerkt("wlan");
  if (name.length()) return WiFi.mode(WIFI_STA), verbinde(name, gemerkt("wlanwort"), gemerkt("wlanperson"));
  WiFi.disconnect(), WiFi.mode(WIFI_OFF);
  { Halte h(netzSperre); netzName = netzWort = netzPerson = ""; }
  wechsle(AUS);
}
void einrichten() {
  if (netz == EINRICHTEN) return;
  MDNS.end();
  WiFi.setAutoReconnect(false);              // sonst sucht der Funk nebenher weiter das alte WLAN
  WiFi.disconnect();
  WiFi.mode(WIFI_AP_STA);
  char wort[9];
  snprintf(wort, sizeof wort, "%08lu", (unsigned long)(esp_random() % 100000000));      // jedes Mal neu, steht nur am Display
  { Halte h(netzSperre); eigenWort = wort; netzListe = "[]"; suchen = true; wunschDa = false; wunschWort = wunschPerson = ""; zugangCode = ""; }
  WiFi.scanDelete();
  suchtGerade = probe = false;
  eigenesNetz = WiFi.softAP(eigenName.c_str(), wort, 1, 0, 4);
  if (!eigenesNetz) return ausgangslage();
  dns.start(53, "*", WiFi.softAPIP());
  webStart();
  gastUm = millis();
  wechsle(EINRICHTEN);
}
void sammleNetze(int n) {                    // stärkstes zuerst, jeder Name einmal
  String s = "[", namen = "\n";
  for (int i = 0, k = 0; i < n && k < 25; i++) {
    String name = WiFi.SSID(i);
    if (!name.length() || namen.indexOf("\n" + name + "\n") >= 0) continue;
    namen += name + "\n";
    wifi_auth_mode_t a = WiFi.encryptionType(i);
    bool person = a == WIFI_AUTH_WPA2_ENTERPRISE || a == WIFI_AUTH_WPA3_ENTERPRISE || a == WIFI_AUTH_WPA2_WPA3_ENTERPRISE || a == WIFI_AUTH_WPA3_ENT_192 || a == WIFI_AUTH_WPA_ENTERPRISE;
    s += String(k++ ? "," : "") + "{\"name\":" + alsJson(name) + ",\"art\":\"" + (a == WIFI_AUTH_OPEN ? "offen" : person ? "benutzer" : "kennwort") + "\"}";
  }
  WiFi.scanDelete();
  Halte h(netzSperre);
  netzListe = s + "]";
}

void netzStart() {
  uint8_t m[6] = {};
  esp_read_mac(m, ESP_MAC_WIFI_STA);
  char name[24];
  snprintf(name, sizeof name, "PART_SPY %02X%02X", m[4], m[5]), eigenName = name;
  snprintf(name, sizeof name, "part-spy-%02x%02x", m[4], m[5]);
  startMarke = esp_random();
  WiFi.persistent(false), WiFi.setHostname(name);
  WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN);      // in der Schule gibt es viele Sender mit demselben Namen: den stärksten nehmen
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t i) {      // läuft in einer anderen Aufgabe
    uint8_t w = i.wifi_sta_disconnected.reason;
    if (netz != VERBINDE || w == WIFI_REASON_ASSOC_LEAVE) return;      // selbst getrennt
    bool wort = w == WIFI_REASON_AUTH_FAIL || w == WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT || w == WIFI_REASON_HANDSHAKE_TIMEOUT || w == WIFI_REASON_MIC_FAILURE || w == WIFI_REASON_802_1X_AUTH_FAILED;
    if (!wort && w != WIFI_REASON_NO_AP_FOUND && netzGrund[0]) return;      // der genauere Grund bleibt
    netzGrund = w == WIFI_REASON_NO_AP_FOUND ? "WLAN nicht gefunden" : wort ? (mitPerson ? ABGELEHNT : FALSCH) : "Nicht verbunden";
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  ausgangslage();
}

void netzLauf() {
  static uint32_t um = 0;
  if (millis() - um < 50) return;
  um = millis();
  bool da = WiFi.status() == WL_CONNECTED && uint32_t(WiFi.localIP());
  if (eigenesNetz && !probe && netz != EINRICHTEN && millis() - nachlaufUm > NACHLAUF_MS) eigenesAus(), WiFi.mode(WIFI_STA);      // so lange sieht das Handy noch, dass es geklappt hat
  if (netz == EINRICHTEN) {
    String name, wort, person;
    bool los = false, such = false;
    {
      Halte h(netzSperre);
      if (wunschDa) los = true, name = wunschName, wort = wunschWort, person = wunschPerson, wunschWort = wunschPerson = "", wunschDa = false;
      else if (suchen && !suchtGerade) such = suchtGerade = true, suchen = false;
    }
    if (los) { WiFi.scanDelete(); suchtGerade = false; probe = true; return verbinde(name, wort, person); }
    if (such) WiFi.scanNetworks(true);
    if (suchtGerade) {
      int n = WiFi.scanComplete();
      if (n >= 0) sammleNetze(n);
      if (n != WIFI_SCAN_RUNNING) suchtGerade = false;
    }
    if (WiFi.softAPgetStationNum()) gastUm = millis();
    if (millis() - gastUm > EINRICHTEN_MS) ausgangslage();
  } else if (netz == VERBINDE || netz == WEG) {
    if (da) {
      if (probe) merke(netzName, netzWort, netzPerson), nachlaufUm = millis();      // erst speichern, wenn es wirklich geht
      probe = false;
      WiFi.setAutoReconnect(!mitPerson);
      WiFi.setSleep(false);                  // ohne Schlafpausen antwortet das Gerät schneller
      wechsle(DA);
      webStart();
      if (MDNS.begin(WiFi.getHostname())) MDNS.addService("http", "tcp", 80);
    } else if (netz == VERBINDE && millis() - netzUm > VERSUCH_MS) {
      const char *grund = netzGrund[0] ? netzGrund : "Keine Adresse bekommen";
      if (!probe) return wechsle(WEG, grund);
      probe = false;
      WiFi.disconnect();
      gastUm = millis();
      wechsle(EINRICHTEN, grund);
    }
    else if (netz == WEG && millis() - netzUm > (netzGrund == ABGELEHNT ? SPERRE_MS : VERSUCH_MS)) verbinde(String(netzName), String(netzWort), String(netzPerson));      // immer wieder versuchen
  } else if (netz == DA) {
    if (!da) {
      MDNS.end();
      if (mitPerson) verbinde(String(netzName), String(netzWort), String(netzPerson));
      else wechsle(VERBINDE);
    }
    else if (netzAdresse != "http://" + WiFi.localIP().toString() + "/") wechsle(DA);
  }
}

// Aufträge, die nicht mehr fertig werden: Der PC hat übernommen oder das Messprogramm wurde abgebrochen
void auftraegeWeg(bool alle) {
  static const char text[] = "{\"fehler\":\"Die Messung wurde abgebrochen\"}";
  Halte h(netzSperre);
  for (Auftrag &a : auftraege) if (a.stand == Auftrag::LAEUFT || (alle && a.stand == Auftrag::WARTET)) a.stand = Auftrag::FERTIG, a.code = 409, a.antwort = std::make_shared<Text>(text, sizeof text - 1, 0);
}
void bildFertig(const uint8_t *p, size_t n) {
  TextP neu = std::make_shared<Text>((const char *)p, n, 0);
  Halte h(netzSperre);
  dasBild = neu;
}

extern "C" {
// stand | code = neuer Code | zu = Code ungültig, Einrichten beenden | einrichten | vergessen = WLAN aus | auftrag = nächster Auftrag aus dem Browser
const char *partspy_netz(const char *text) {
  static String s;
  auto ist = [&](const char *name) { return !strcmp(text, name); };
  if (ist("auftrag")) {
    Halte h(netzSperre);
    Auftrag *n = nullptr;
    for (Auftrag &a : auftraege) if (a.stand == Auftrag::WARTET && (!n || a.id < n->id)) n = &a;
    if (!n) return "";
    n->stand = Auftrag::LAEUFT;
    s = "{\"id\":" + String(n->id) + ",\"was\":" + alsJson(n->was) + ",\"an\":" + alsJson(n->an) + "}";
    return s.c_str();
  }
  if (ist("code")) {
    char c[7];
    snprintf(c, sizeof c, "%06lu", (unsigned long)(esp_random() % 1000000));
    Halte h(netzSperre);
    zugangCode = c, codeBis = millis() + CODE_GILT_MS, codeFalsch = 0;
  }
  if (ist("zu")) {
    { Halte h(netzSperre); zugangCode = ""; }
    if (netz == EINRICHTEN || probe) ausgangslage();
  }
  if (ist("einrichten")) einrichten();
  if (ist("vergessen")) merke("", "", ""), ausgangslage();
  Halte h(netzSperre);
  if (zugangCode.length() && int32_t(codeBis - millis()) <= 0) zugangCode = "";
  s = String("{\"art\":\"") + NETZ[netz] + "\",\"grund\":\"" + (netz == EINRICHTEN || netz == WEG ? netzGrund : "") + "\",\"name\":" + alsJson(netzName) + ",\"adresse\":" + alsJson(netzAdresse) + ",\"code\":\"" + zugangCode + "\",\"eigen\":\"" + eigenName + "\",\"kennwort\":\"" + (eigenesNetz ? eigenWort : String()) + "\"}";
  return s.c_str();
}
void partspy_zeige(const char *name, const char *text, size_t n) {
  if (!strcmp(name, "fertig")) {             // „Nummer Code Antwort“
    int id = 0, code = 0, ab = 0;
    if (sscanf(text, "%d %d %n", &id, &code, &ab) != 2) return;
    TextP t = std::make_shared<Text>(text + ab, n - ab, 0);
    Halte h(netzSperre);
    for (Auftrag &a : auftraege) if (a.id == uint32_t(id) && a.stand == Auftrag::LAEUFT) a.code = code, a.antwort = t, a.stand = Auftrag::FERTIG;
    return;
  }
  TextP t = std::make_shared<Text>(text, n, ++textNr);
  Halte h(netzSperre);
  (!strcmp(name, "stand") ? derStand : !strcmp(name, "info") ? dieInfo : !strcmp(name, "geraet") ? dieAnsicht : derQr) = t;
}
}
