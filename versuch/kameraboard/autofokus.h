// Autofokus des OV5640. Neuere Kameratreiber bringen ihn mit, ältere nicht. Der Übersetzer wählt selbst, was es gibt.
#pragma once
#include "esp_camera.h"

template <class T> auto autofocus(T *s, int) -> decltype(s->af_init(s, 2000), (const char *)0) {
  static bool ready = false;
  if (!s->af_is_supported || !s->af_is_supported(s)) return "Diese Kamera hat keinen Autofokus";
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
