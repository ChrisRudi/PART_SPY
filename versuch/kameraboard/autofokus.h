// Autofokus des OV5640. autofocus() stellt einmal scharf und gibt "" zurück, sonst den Grund als Text.
//
// Mit AUTOFOKUS_BIBLIOTHEK lädt die Bibliothek von Eric Nam das Fokusprogramm in die Kamera, danach löst dieser Code selbst einmal aus.
// Ihr eigener Dauer-Autofokus würde zwischen den Fotos nachstellen.
// Ohne sie wird der Kameratreiber gefragt. Im ESP32-Paket 4.0.0 ist sein Autofokus abgeschaltet (CONFIG_CAMERA_AF_SUPPORT).
#pragma once
#include "esp_camera.h"

#ifdef AUTOFOKUS_BIBLIOTHEK
#include <ESP32_OV5640_AF.h>

const char *autofocus(sensor_t *s, int) {
  static OV5640 lens;
  static bool ready = false;
  if (!ready) {
    if (!lens.start(s)) return "Autofokus gibt es nur mit der Kamera OV5640";
    if (lens.focusInit() != 0) return "Das Fokusprogramm startet nicht. Hat das Modul Autofokus, und ist es dafür verdrahtet?";
    ready = true;
  }
  if (s->set_reg(s, OV5640_CMD_ACK, 0xff, 1) < 0 || s->set_reg(s, OV5640_CMD_MAIN, 0xff, AF_TRIG_SINGLE_AUTO_FOCUS) < 0) return "Autofokus nimmt den Befehl nicht an";
  for (uint32_t start = millis(); millis() - start < 4000; delay(20))
    if (s->get_reg(s, OV5640_CMD_ACK, 0xff) == 0)      // fertig, aber auch scharf?
      return s->get_reg(s, OV5640_CMD_FW_STATUS, 0xff) == FW_STATUS_S_FOCUSED ? "" : "Autofokus findet nichts Scharfes. Mehr Licht, oder zu nah?";
  ready = false;                                       // nächstes Mal neu laden
  return "Autofokus wird nicht fertig";
}

#else
// Ältere Treiber kennen die Befehle gar nicht, deshalb wählt der Übersetzer, was es gibt
template <class T> auto autofocus(T *s, int) -> decltype(s->af_init(s, 2000), (const char *)0) {
  static bool ready = false;
  if (!s->af_is_supported || !s->af_is_supported(s)) return "Autofokus ist im Sketch nicht eingeschaltet, oder die Kamera hat keinen. Siehe versuch/README.md";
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
template <class T> const char *autofocus(T *, long) { return "Autofokus ist im Sketch nicht eingeschaltet. Siehe versuch/README.md"; }
#endif
