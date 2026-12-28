# Datenblätter für den Schaltplan

Jede Schaltung stützt sich auf ein Datenblatt oder eine veröffentlichte Vorlage. Die PDFs gehören den Herstellern und liegen **nicht** in diesem Projekt. Bitte im Browser öffnen und selbst speichern.

Die Bauteile sind Kandidaten. Ob sie passen, entscheidet sich erst mit diesen Unterlagen. Bei Texas Instruments und der BAT54S führt der Link zur Produktseite, dort auf das Datenblatt klicken.

| Unterlage | Wofür | Link | Dateiname |
|---|---|---|---|
| ESP32-S3-WROOM-1 | Rechner und WLAN | [öffnen](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) | `esp32-s3-wroom-1.pdf` |
| ESP32-S3-DevKitC-1, Schaltplan | Vorlage für die Grundschaltung | [öffnen](https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-DevKitC-1_V1.1_20220413.pdf) | `esp32-s3-devkitc-1-schaltplan.pdf` |
| ESP32-S3-EYE, Schaltplan | Vorlage für die Kamera | [öffnen](https://dl.espressif.com/dl/schematics/SCH_ESP32-S3-EYE-MB_20211201_V2.2.pdf) | `esp32-s3-eye-schaltplan.pdf` |
| USBLC6-2 | Schutz der USB-Buchse | [öffnen](https://www.st.com/resource/en/datasheet/usblc6-2.pdf) | `usblc6-2.pdf` |
| MCP23S17 | Portbaustein | [öffnen](https://ww1.microchip.com/downloads/en/DeviceDoc/20001952C.pdf) | `mcp23s17.pdf` |
| MCP4822 | Spannungsgeber | [öffnen](https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf) | `mcp4822.pdf` |
| AO3400A | Schalter für Minus | [öffnen](https://www.aosmd.com/pdfs/datasheet/AO3400A.pdf) | `ao3400a.pdf` |
| AO3401A | Schalter für Plus | [öffnen](https://www.aosmd.com/pdfs/datasheet/AO3401A.pdf) | `ao3401a.pdf` |
| 74HC4067 | Analogschalter | [öffnen](https://assets.nexperia.com/documents/data-sheet/74HC_HCT4067.pdf) | `74hc4067.pdf` |
| 74HC595 | Schieberegister | [öffnen](https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf) | `74hc595.pdf` |
| 74HCT245 | Pegelwandler 3,3 V auf 5 V | [öffnen](https://assets.nexperia.com/documents/data-sheet/74HC_HCT245.pdf) | `74hct245.pdf` |
| BAT54S | Schutzdiode | [öffnen](https://www.nexperia.com/product/BAT54S) | `bat54s.pdf` |
| ADS131M02 | Messwandler | [öffnen](https://www.ti.com/product/ADS131M02) | `ads131m02.pdf` |
| TLV9062 | Verstärker | [öffnen](https://www.ti.com/product/TLV9062) | `tlv9062.pdf` |
| INA219 | Strommessung | [öffnen](https://www.ti.com/product/INA219) | `ina219.pdf` |
| TPS2553 | Strombegrenzer | [öffnen](https://www.ti.com/product/TPS2553) | `tps2553.pdf` |
| REF3025 | Referenz, im Schaltplan nicht mehr nötig | [öffnen](https://www.ti.com/product/REF3025) | `ref3025.pdf` |
| AO3422 | Transistor bis 55 V für die 30-V-Buchse | [öffnen](https://www.aosmd.com/sites/default/files/res/datasheets/AO3422.pdf) | `ao3422.pdf` |
| Electro-PJP 3265 | Maße der sechs Buchsen für Prüfspitzen | [öffnen](https://docs.rs-online.com/7b33/A700000011254765.pdf) | noch nicht abgelegt |
| SKC6812RGBW-WS | LED mit eigenem Weiß für Leuchtring und Seitenlichter | [öffnen](https://www.lcsc.com/product-detail/C5378724.html) | `skc6812rgbw.pdf` |
| TPS61170 | Aufwärtswandler bis 30 V | [öffnen](https://www.ti.com/product/TPS61170) | `tps61170.pdf` |

Die Kameraschaltung ist mit dem Schaltplan des ESP32-S3-EYE belegt. Noch offen: Unterlagen für Kamera, Kameraregler ME6211 und Display.

## Passen die Bauteile zusammen?

Geprüft am 28.12.2026 mit den Datenblättern, vor dem Zeichnen des Schaltplans:

| Punkt | Ergebnis |
|---|---|
| **Signalpegel** | Der ESP32 liefert 3,3 V. An 5 V brauchen MCP4822, 74HC4067 und 74HC595 aber mindestens 3,5 V, der MCP23S17 sogar 4 V. **Ein Pegelwandler 74HCT245** für alle Steuerleitungen löst das, die übrigen Bausteine bleiben |
| **Rückleitung zum ESP32** | Der MCP23S17 gibt 5 V aus. Vor dem ESP32 muss das Signal auf 3,3 V herunter |
| **Messwandler ADS131M02** | arbeitet mit 3,3 V, direkt am ESP32. Seine Eingänge vertragen weit weniger als 5 V, davor gehört ein Spannungsteiler |
| **Analogschalter** | haben bei 4,5 V typisch rund 95 Ω und höchstens 160 Ω bei 25 °C. Kleine Widerstände gehen deshalb nur mit der Vierleiter-Messung |
| **Große Widerstände** | Schutzdioden (bis 2 µA bei 25 V) und Analogschalter (bis 0,8 µA) lassen Leckstrom durch. Über etwa 1 MΩ wird die Messung ohne Abgleich ungenau |
| **Versorgung des Prüflings** | muss zwischen 3,3 V und 5 V wählbar sein und immer mit 3,3 V beginnen. 5 V würden ein ESP-Modul zerstören |
| **Schalter für Plus** | In jedem Transistor steckt eine Diode. Ist die Versorgung aus, kann Strom von einem Kontakt auf die anderen gelangen. Gelöst: zwei Transistoren gegeneinander je Kontakt |
