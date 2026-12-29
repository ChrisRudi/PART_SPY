// PART_SPY, Vorversuch: Kameraboard ESP32-S3 (N16R8) mit OV2640 oder OV5640 und zwölf LEDs SK6812 RGBW.
// Der PC schickt über USB eine Zeile, das Board antwortet mit einer Zeile „PSPY {…}“ und bei Fotos danach mit dem Bild.
//   info                          Kamera und Speicher
//   licht <0..4095> <0..255>      welche LEDs, wie hell
//   foto klein|gross              Bild mit dem Licht, das gerade an ist
//   fokus                         einmal scharfstellen (nur OV5640 mit Autofokus)
//   kontakt                       welche der 28 Kontakte sind verbunden? (zwei MCP23017, für den Kontakttest der Deckel)
// Einstellungen in der Arduino IDE: siehe ../README.md. Kein WLAN, kein Passwort.

// Nur für den OV5640 mit Autofokus: Bibliothek „OV5640 Auto Focus for ESP32 Camera“ installieren, dann die zwei Striche vor #define löschen
//#define AUTOFOKUS_BIBLIOTHEK

#include "esp_camera.h"
#include "autofokus.h"
#include "kontakte.h"

#if ESP_ARDUINO_VERSION_MAJOR < 3
#error "Bitte das ESP32-Paket ab Version 3 installieren"
#endif

const int LIGHT_PIN = 21;          // Datenleitung der LEDs. 48 ist auf vielen Boards schon mit einer eigenen LED belegt
const int SDA_PIN = 41, SCL_PIN = 42;      // zwei MCP23017 für den Kontakttest
const int LEDS = 12;               // 0 bis 7 Ring, 8 bis 11 Seite, wie in live/licht.py
const int MAX_WHITE = 160;         // begrenzt den Strom, damit USB reicht
const uint32_t LIGHT_OFF_MS = 120000;      // ohne Befehl geht das Licht nach zwei Minuten aus
const bool MIRROR_H = false, MIRROR_V = false;      // beide umstellen dreht das Bild, eines allein spiegelt es

framesize_t biggest = FRAMESIZE_UXGA;
String problem;                    // leer = Kamera läuft
char line[64];
size_t used = 0;
uint32_t last = 0, changedAt = 0;     // letzter Befehl; letzte Änderung an Licht oder Bildgröße

// ---- Antworten ----
uint32_t crc32(const uint8_t *p, size_t n) {
  uint32_t c = ~0u;
  while (n--) {
    c ^= *p++;
    for (int i = 0; i < 8; i++) c = c >> 1 ^ (0xEDB88320u & -(c & 1));
  }
  return ~c;
}

void answer(const String &fields) { Serial.print("\nPSPY {" + fields + "}\n"); }
void fail(const char *text) { answer(String("\"fehler\":\"") + text + "\""); }

void sendAll(const uint8_t *p, size_t n) {
  for (uint32_t t = millis(); n && millis() - t < 3000;) {
    size_t sent = Serial.write(p, n < 1024 ? n : 1024);
    if (sent) p += sent, n -= sent, t = millis();
    else delay(1);
  }
}

// ---- Licht: SK6812 RGBW, nur der Weißkanal ----
void light(uint32_t mask, uint32_t white) {
  static rmt_data_t bits[LEDS * 32];
  static uint32_t before = ~0u;
  if (white > MAX_WHITE) white = MAX_WHITE;
  if (before != (mask << 8 | white)) before = mask << 8 | white, changedAt = millis();
  rmt_data_t *b = bits;
  for (int led = 0; led < LEDS; led++) {
    uint32_t value = mask >> led & 1 ? white : 0;      // Reihenfolge Grün, Rot, Blau, Weiß: Weiß sind die letzten 8 Bit
    for (int i = 31; i >= 0; i--, b++) {
      bool one = value >> i & 1;
      b->level0 = 1, b->duration0 = one ? 6 : 3;       // 0,1 µs je Schritt
      b->level1 = 0, b->duration1 = one ? 6 : 9;
    }
  }
  rmtWrite(LIGHT_PIN, bits, LEDS * 32, 100);
  delay(1);                                            // Pause übernimmt die Farben
}

// ---- Kamera: Belegung wie ESP32-S3-EYE ----
void startCamera() {
  if (!psramFound()) { problem = "Kein PSRAM. In der Arduino IDE bei PSRAM bitte OPI PSRAM wählen"; return; }
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0, c.ledc_timer = LEDC_TIMER_0;
  c.pin_pwdn = -1, c.pin_reset = -1, c.pin_xclk = 15, c.pin_sccb_sda = 4, c.pin_sccb_scl = 5;
  c.pin_d0 = 11, c.pin_d1 = 9, c.pin_d2 = 8, c.pin_d3 = 10, c.pin_d4 = 12, c.pin_d5 = 18, c.pin_d6 = 17, c.pin_d7 = 16;
  c.pin_vsync = 6, c.pin_href = 7, c.pin_pclk = 13;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG, c.jpeg_quality = 10;
  c.frame_size = FRAMESIZE_QSXGA;                      // der Treiber kürzt selbst auf das, was die Kamera kann
  c.fb_count = 2, c.fb_location = CAMERA_FB_IN_PSRAM, c.grab_mode = CAMERA_GRAB_LATEST;
  esp_err_t e = esp_camera_init(&c);
  if (e != ESP_OK) { problem = String("Kamera antwortet nicht (") + esp_err_to_name(e) + "). Flachkabel prüfen"; return; }
  sensor_t *s = esp_camera_sensor_get();
  camera_sensor_info_t *info = esp_camera_sensor_get_info(&s->id);
  if (info) biggest = info->max_size < FRAMESIZE_QSXGA ? info->max_size : FRAMESIZE_QSXGA;
  s->set_hmirror(s, MIRROR_H), s->set_vflip(s, MIRROR_V);
}

void photo(bool big) {
  sensor_t *s = esp_camera_sensor_get();
  framesize_t want = big ? biggest : FRAMESIZE_VGA;
  if (s->status.framesize != want) {
    if (s->set_framesize(s, want)) return fail("Bildgröße geht nicht");
    changedAt = millis();
  }
  // Alte Bilder verwerfen, bis Belichtung und Bildgröße zum neuen Licht passen
  camera_fb_t *fb = esp_camera_fb_get();
  do {
    if (fb) esp_camera_fb_return(fb);
    fb = esp_camera_fb_get();
  } while (fb && millis() - changedAt < 900);
  if (!fb) return fail("Die Kamera liefert kein Bild");
  answer("\"bytes\":" + String(fb->len) + ",\"crc\":" + String(crc32(fb->buf, fb->len)) + ",\"breite\":" + String(fb->width) + ",\"hoehe\":" + String(fb->height));
  sendAll(fb->buf, fb->len);
  esp_camera_fb_return(fb);
}

void run(const char *text) {
  unsigned mask, white;
  char size[8];
  if (!strcmp(text, "info")) {
    sensor_t *s = problem.length() ? nullptr : esp_camera_sensor_get();
    camera_sensor_info_t *info = s ? esp_camera_sensor_get_info(&s->id) : nullptr;
    answer(String("\"board\":\"kameraboard\",\"version\":1,\"kamera\":\"") + (info ? info->name : "") + "\",\"problem\":\"" + problem + "\"");
  } else if (sscanf(text, "licht %u %u", &mask, &white) == 2 && mask < 1u << LEDS && white < 256) {
    light(mask, white);
    answer("\"licht\":" + String(mask));
  } else if (!strcmp(text, "kontakt")) {
    uint32_t rows[CHANNELS];
    const char *why = readContacts(rows);
    if (*why) return fail(why);
    String list;
    for (uint32_t r : rows) list += (list.length() ? ",\"" : "\"") + String(r, HEX) + "\"";
    answer("\"zeilen\":[" + list + "]");
  } else if (problem.length()) {
    fail(problem.c_str());
  } else if (sscanf(text, "foto %7s", size) == 1 && (!strcmp(size, "klein") || !strcmp(size, "gross"))) {
    photo(size[0] == 'g');
  } else if (!strcmp(text, "fokus")) {
    const char *why = autofocus(esp_camera_sensor_get(), 0);
    if (*why) fail(why);
    else answer("\"scharf\":true");
  } else {
    fail("Befehl unbekannt");
  }
}

void setup() {
  Serial.setTxBufferSize(4096);
  Wire.begin(SDA_PIN, SCL_PIN, 100000);
  Serial.begin(921600);                                // zählt nur an der Buchse „UART“ oder „COM“
#if ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(200);
#endif
  if (!rmtInit(LIGHT_PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 10000000)) problem = "Lichtausgang startet nicht";
  else light(0, 0);
  if (!problem.length()) startCamera();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      line[used] = 0;
      if (used) run(line), last = millis();
      used = 0;
    } else if (used < sizeof line - 1) {
      line[used++] = c;
    }
  }
  if (last && millis() - last > LIGHT_OFF_MS) light(0, 0), last = 0;
  delay(2);
}
