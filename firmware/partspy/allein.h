// Ohne PC: Dieselben Messprogramme wie am PC laufen in MicroPython auf dem Board (siehe ../python/allein.py und ../micropython.py).
// Sie schicken dieselben Befehle wie der PC und gehen durch dieselben Sperren. Sobald der PC etwas schickt, übernimmt er.
#pragma once
#include <Preferences.h>
#include <esp_system.h>
#include <partspy_python.h>
#include "netz.h"

const uint32_t PC_WEG_MS = 3000;             // so lange nichts vom PC, dann misst das Gerät allein
const uint32_t RECHNEN_MS = 8000;            // so lange darf ein Messprogramm zwischen zwei Befehlen rechnen, sonst alles aus
const size_t SPEICHER = 3 << 20, STAPEL = 48 * 1024;      // Arbeitsspeicher im PSRAM, Stapel im schnellen RAM

void fuehreAus(char *p);
String *mitschrift = nullptr;                // dorthin statt an den PC gehen Antworten auf eigene Befehle
bool pythonDa = false;
uint32_t ladezeit = 0;                       // ms, steht in info
volatile bool laedt = false, geladenFertig = false;
uint32_t pcUm = 0;
volatile bool pythonLaeuft = false;          // sonst nimmt netz.h keine Aufträge an
bool pcDa() { return pcUm && millis() - pcUm < PC_WEG_MS; }

extern "C" {
const char *partspy_befehl(const char *text) {
  static char b[900];
  static String r;
  if (strlen(text) >= sizeof b) return "{\"fehler\":\"Zeile zu lang\"}";
  strcpy(b, text);
  r = "{}", mitschrift = &r;
  fuehreAus(b);
  mitschrift = nullptr, befehlUm = millis();
  return r.c_str();
}
const char *partspy_laden(const char *name) {
  static String r;
  Preferences p;
  if (!p.begin("partspy", true)) return nullptr;
  r = p.isKey(name) ? p.getString(name) : String();
  p.end();
  return r.length() ? r.c_str() : nullptr;
}
void partspy_merken(const char *name, const char *text) {
  const char *alt = partspy_laden(name);
  if (alt && !strcmp(alt, text)) return;     // den Speicher schonen
  Preferences p;
  if (p.begin("partspy", false)) p.putString(name, text), p.end();
}
void partspy_haken() {                       // läuft ständig, während gerechnet wird
  static uint32_t um = 0;
  if (laedt || millis() - um < 5) return;
  um = millis();
  if (platineLauf() || Serial.available()) python_abbruch();
}
void partspy_warten(int ms) {
  for (uint32_t t = millis(); millis() - t < uint32_t(ms) && !Serial.available(); delay(1)) partspy_haken();
}
}

void alleinStart() {                         // das Laden dauert, solange hält eine eigene Aufgabe den Wächter bei Laune
  esp_reset_reason_t why = esp_reset_reason();      // nach einem Absturz ohne die Messprogramme starten: Mit PC geht das Gerät dann trotzdem
  if (why == ESP_RST_PANIC || why == ESP_RST_INT_WDT || why == ESP_RST_TASK_WDT || why == ESP_RST_WDT) return;
  void *platz = ps_malloc(SPEICHER);
  if (!platz) return;
  laedt = true;
  geladenFertig = false;
  xTaskCreate([](void *) {
    while (laedt) lebenszeichen(), delay(50);
    geladenFertig = true;
    vTaskDelete(nullptr);
  }, "waechter", 4096, nullptr, 2, nullptr);
  uint32_t t = millis();
  pythonDa = python_start(platz, SPEICHER, STAPEL - 6 * 1024);
  ladezeit = millis() - t;
  laedt = false;
  while (!geladenFertig) delay(5);
}
void alleinLauf() {
  static bool neu = true;
  pythonLaeuft = pythonDa && !pcDa() && !Serial.available();
  if (!pythonLaeuft) {
    auftraegeWeg(true);                      // immer, sonst liefe ein wartender Auftrag los, sobald der PC weg ist
    neu = true;
    return;
  }
  stilleMs = RECHNEN_MS;
  neu = !python_schritt(neu);
  stilleMs = STILLE_MS;
  if (neu) alles_aus();
  auftraegeWeg(false);                       // auch nach einem Fehler im Programm: Kein Auftrag darf hängen bleiben
}
