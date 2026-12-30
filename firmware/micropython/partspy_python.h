// Verbindung zwischen der Firmware und den Messprogrammen in MicroPython
#pragma once
#include <stdbool.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
bool python_start(void *speicher, size_t groesse, size_t stapel);      // Programme laden, dauert. Aus der Aufgabe aufrufen, die auch python_schritt aufruft
bool python_schritt(bool neu);               // ein Durchgang: Taste, Messen, Display. neu: von vorn mit „Bauteil einlegen“
void python_abbruch(void);                   // aus partspy_haken(): der laufende Durchgang endet so bald wie möglich

// Die Oberfläche, gepackt von firmware/seite.py
extern const unsigned char seite_haupt[], seite_einrichten[];
extern const size_t seite_haupt_laenge, seite_einrichten_laenge;
extern const char seite_haupt_marke[], seite_einrichten_marke[];

// Das stellt die Firmware bereit
const char *partspy_befehl(const char *text);                          // -> Antwort als JSON
const char *partspy_laden(const char *name);                           // -> gemerkter Text oder NULL
void partspy_merken(const char *name, const char *text);
const char *partspy_netz(const char *text);                             // -> Zustand als JSON oder ""
void partspy_zeige(const char *name, const char *text, size_t laenge);  // liegt danach für die Browser bereit
void partspy_warten(int ms);
void partspy_haken(void);
#ifdef __cplusplus
}
#endif
