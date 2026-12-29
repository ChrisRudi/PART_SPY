// Kontakttest: zwei MCP23017 (Adresse 0x20 und 0x21) an 28 Kontakten des Hebelsockels.
// Je Baustein GPA0 bis GPA6 und GPB0 bis GPB6. GPA7 und GPB7 sind laut Datenblatt nur Ausgänge und bleiben frei.
// Immer nur ein Kontakt liegt auf Masse, alle anderen hängen über 100 kΩ im Baustein an 3,3 V. Mehr als etwa 1 mA fließt dabei nie.
#pragma once
#include <Wire.h>

const int CHANNELS = 28, SCANS = 4;
const uint8_t CHIPS[] = {0x20, 0x21}, IODIR = 0x00, GPPU = 0x0C, GPIO_REG = 0x12, OLAT = 0x14;

bool put(uint8_t chip, uint8_t reg, uint8_t a, uint8_t b) {      // Seite A und B auf einmal
  Wire.beginTransmission(chip);
  Wire.write(reg), Wire.write(a), Wire.write(b);
  return Wire.endTransmission() == 0;
}

// Bit k in rows[i]: Kontakt k geht mit, wenn Kontakt i auf Masse liegt. Zählt nur, was in allen Durchgängen da war
const char *readContacts(uint32_t *rows) {
  for (uint8_t chip : CHIPS)
    if (!put(chip, IODIR, 0x7F, 0x7F) || !put(chip, OLAT, 0, 0) || !put(chip, GPPU, 0x7F, 0x7F))
      return chip == 0x20 ? "MCP23017 mit Adresse 0x20 antwortet nicht" : "MCP23017 mit Adresse 0x21 antwortet nicht";
  const char *why = "";
  for (int i = 0; i < CHANNELS; i++) rows[i] = (1u << CHANNELS) - 1;
  for (int scan = 0; scan < SCANS && !*why; scan++)
    for (int i = 0; i < CHANNELS && !*why; i++) {
      uint8_t low = 0x7F & ~(1 << i % 7);
      bool ok = put(CHIPS[i / 14], IODIR, i / 7 % 2 ? 0x7F : low, i / 7 % 2 ? low : 0x7F);
      delayMicroseconds(300);
      uint32_t seen = 0;
      for (int c = 0; c < 2; c++) {
        Wire.beginTransmission(CHIPS[c]);
        Wire.write(GPIO_REG);
        ok = ok && Wire.endTransmission() == 0 && Wire.requestFrom(CHIPS[c], (size_t)2) == 2;
        if (!ok) break;
        uint32_t a = Wire.read(), b = Wire.read();
        seen |= ((~a & 0x7F) | (~b & 0x7F) << 7) << 14 * c;
      }
      rows[i] &= seen;
      if (!ok) why = "Verbindung zu den MCP23017 gestört, Kabel prüfen";
      else if (!(seen >> i & 1)) why = "Ein Kontakt lässt sich nicht auf Masse ziehen. Liegt dort fremde Spannung?";
      put(CHIPS[i / 14], IODIR, 0x7F, 0x7F);
      delayMicroseconds(300);
    }
  return why;
}
