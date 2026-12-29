// Autofokus des OV5640 über den Kameratreiber. Im ESP32-Paket 4.0.0 ist er abgeschaltet (CONFIG_CAMERA_AF_SUPPORT), dann kommt nur die Meldung.
// Ältere Treiber kennen die Befehle gar nicht. Der Übersetzer wählt selbst, was es gibt.
#pragma once
#include "esp_camera.h"

template <class T> auto autofocus(T *s, int) -> decltype(s->af_init(s, 2000), (const char *)0) {
  static bool ready = false;
  if (!s->af_is_supported || !s->af_is_supported(s)) return "Kein Autofokus: Entweder hat ihn die Kamera nicht, oder das ESP32-Paket ist ohne ihn gebaut";
  if (!ready && (s->af_init(s, 2000) || s->af_set_mode(s, 0))) return "Autofokus startet nicht";
  ready = true;
  if (s->af_trigger(s)) return "Autofokus nimmt den Befehl nicht an";
  for (uint32_t start = millis(); millis() - start < 3000; delay(50)) {
    uint8_t raw = 0;
    bool sharp = false, busy = true;
    if (!s->af_get_status(s, &raw, &sharp, &busy) && sharp && !busy) return "";
  }
  return "Autofokus findet nichts Scharfes";
}
template <class T> const char *autofocus(T *, long) { return "Dieser Kameratreiber kann keinen Autofokus, bitte das ESP32-Paket erneuern"; }
