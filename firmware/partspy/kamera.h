// Kamera OV2640 am gekauften Board und die zwölf LEDs SK6812 RGBW.
#pragma once
#include "esp_camera.h"
#include "img_converters.h"
#include "platine.h"

const int P_LICHT = 48, LEDS = 12;           // 0 bis 7 Ring, 8 bis 11 Seite, wie in live/licht.py
// Das Signal läuft über J4 durch die linke Säule, über J5 durch die rechte und dann in den Ring, je Säule zuerst die hintere LED.
// Leuchtet die falsche LED, hier umstellen. Ohne Seitenlichter: 0 bis 7 nach vorn
const int REIHE[LEDS] = {9, 10, 8, 11, 0, 1, 2, 3, 4, 5, 6, 7};
const int HELL_MAX = 160;                    // begrenzt den Strom, damit USB reicht
const uint32_t LICHT_AUS_MS = 120000;
const bool SPIEGEL_H = false, SPIEGEL_V = false;      // beide umstellen dreht das Bild, eines allein spiegelt es
framesize_t groesste = FRAMESIZE_UXGA;
String kameraMangel;
uint32_t geaendert = 0, lichtUm = 0, lichtJetzt = 0;

void licht(uint32_t maske, uint32_t weiss, uint32_t farbe = 0) {      // farbe = 0xRRGGBB
  static rmt_data_t bits[LEDS * 32];
  auto kurz = [](uint32_t v) { return v > HELL_MAX ? HELL_MAX : v; };
  weiss = kurz(weiss);
  uint32_t wert = kurz(farbe >> 8 & 255) << 24 | kurz(farbe >> 16 & 255) << 16 | kurz(farbe & 255) << 8 | weiss;      // Grün, Rot, Blau, Weiß
  rmt_data_t *b = bits;
  for (int led = 0; led < LEDS; led++)
    for (int i = 31; i >= 0; i--, b++) {
      bool eins = (maske >> REIHE[led] & 1 ? wert : 0) >> i & 1;
      b->level0 = 1, b->duration0 = eins ? 6 : 3;      // 0,1 µs je Schritt
      b->level1 = 0, b->duration1 = eins ? 6 : 9;
    }
  rmtWrite(P_LICHT, bits, LEDS * 32, 100);
  delay(1);
  geaendert = lichtUm = millis(), lichtJetzt = maske;
}

void kameraStart() {
  if (!psramFound()) { kameraMangel = "Kein PSRAM. In der Arduino IDE bei PSRAM bitte OPI PSRAM wählen"; return; }
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_7, c.ledc_timer = LEDC_TIMER_3;      // nicht die vom Messwandler
  c.pin_pwdn = -1, c.pin_reset = -1, c.pin_xclk = 15;
  c.pin_sccb_sda = -1, c.pin_sccb_scl = -1, c.sccb_i2c_port = 0;      // Leitung 4 und 5 teilt sich die Kamera mit dem Strommesser
  c.pin_d0 = 11, c.pin_d1 = 9, c.pin_d2 = 8, c.pin_d3 = 10, c.pin_d4 = 12, c.pin_d5 = 18, c.pin_d6 = 17, c.pin_d7 = 16;
  c.pin_vsync = 6, c.pin_href = 7, c.pin_pclk = 13;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG, c.jpeg_quality = 10, c.frame_size = FRAMESIZE_QSXGA;      // der Treiber kürzt selbst
  c.fb_count = 2, c.fb_location = CAMERA_FB_IN_PSRAM, c.grab_mode = CAMERA_GRAB_LATEST;
  esp_err_t e = esp_camera_init(&c);
  if (e != ESP_OK) { kameraMangel = String("Kamera antwortet nicht (") + esp_err_to_name(e) + "). Flachkabel prüfen"; return; }
  sensor_t *s = esp_camera_sensor_get();
  camera_sensor_info_t *info = esp_camera_sensor_get_info(&s->id);
  if (info) groesste = info->max_size < FRAMESIZE_QSXGA ? info->max_size : FRAMESIZE_QSXGA;
  s->set_hmirror(s, SPIEGEL_H), s->set_vflip(s, SPIEGEL_V);
}

camera_fb_t *foto(bool gross) {              // nullptr = kein Bild
  sensor_t *s = esp_camera_sensor_get();
  framesize_t soll = gross ? groesste : FRAMESIZE_VGA;
  if (s->status.framesize != soll) {
    if (s->set_framesize(s, soll)) return nullptr;
    geaendert = millis();
  }
  camera_fb_t *fb = esp_camera_fb_get();     // alte Bilder verwerfen, bis Belichtung und Größe zum neuen Licht passen
  do {
    if (fb) esp_camera_fb_return(fb);
    fb = esp_camera_fb_get();
    lebenszeichen();
  } while (fb && millis() - geaendert < 900);
  return fb;
}

// n Farben von (x, y) bis (x2, y2) im kleinen Foto, dazu Linien daneben im Abstand „weit“, als RRGGBB. Jede Farbe ist das Mittel aus 3 x 3 Bildpunkten
String farben(int x, int y, int x2, int y2, int n, int linien, int weit) {
  camera_fb_t *fb = foto(false);
  if (!fb) return "";
  const int breit = fb->width, hoch = fb->height;
  uint8_t *rgb = (uint8_t *)ps_malloc(breit * hoch * 3);
  bool gut = rgb && fmt2rgb888_bounded(fb->buf, fb->len, fb->format, rgb, breit * hoch * 3);      // Reihenfolge Rot, Grün, Blau: elm-chan.org/fsw/tjpgd/en/output.html
  esp_camera_fb_return(fb);
  String s;
  s.reserve(n * linien * 6 + 1);
  float lang = max(1.f, hypotf(x2 - x, y2 - y));
  for (int l = 0; gut && l < linien; l++) for (int i = 0; i < n; i++) {
    float t = i / float(n - 1), neben = (l - (linien - 1) / 2.f) * weit / lang;
    int px = constrain(int(lroundf(x + t * (x2 - x) - neben * (y2 - y))), 1, breit - 2), py = constrain(int(lroundf(y + t * (y2 - y) + neben * (x2 - x))), 1, hoch - 2);
    for (int f = 0; f < 3; f++) {
      int summe = 0;
      for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) summe += rgb[((py + dy) * breit + px + dx) * 3 + f];
      char z[3];
      snprintf(z, sizeof z, "%02x", summe / 9);
      s += z;
    }
  }
  free(rgb);
  return s;
}
