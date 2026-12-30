# Software für den Vorversuch mit der Kamera

Beantwortet die zwei Fragen aus [VERSUCH.md](../VERSUCH.md): Liest eine günstige Kamera die Aufdrucke und den Code der Köpfe? Und drückt der Deckel kleine Bauteile zuverlässig auf die Platine?

**Stand:** Die Seite am PC läuft und ist mit einem nachgebildeten Board getestet. **Der Sketch fürs Board lässt sich mit dem ESP32-Paket 4.0.0 fehlerfrei übersetzen, ist aber noch auf keinem Board gelaufen.**

## Ohne Hardware ansehen

```
cd versuch
python start.py --probe
```

## Verdrahten

Gedacht für ein ESP32-S3-Kameraboard N16R8, dessen Kamera wie beim ESP32-S3-EYE belegt ist. Das vor dem Kauf im Schaltplan des Boards prüfen.

| LED-Streifen SK6812 RGBW, 12 LEDs | Board |
|---|---|
| DIN | GPIO 21 |
| GND | GND |
| 5 V | 5 V, über eine Diode 1N4001 (Ring zum Streifen) |

- **Warum die Diode?** Der ESP32 liefert nur 3,3 V Signal, bei vollen 5 V an den LEDs ist das knapp. Die Diode senkt die Versorgung etwas.
- **Reihenfolge am Streifen:** zuerst acht LEDs als Ring um die Kamera, rechts beginnend gegen den Uhrzeigersinn. Dann vier flach von der Seite: hinten rechts, hinten links, vorne links, vorne rechts.
- **Kamera nur ohne Strom** an- und abstecken.

### Für den Kontakttest: zwei MCP23017

**Vorerst zurückgestellt:** Die Module werden nicht gekauft, der Test kommt mit der bestückten Hauptplatine: Mit der [Firmware 0.1](../firmware/README.md) misst sie selbst, die Seite hier funktioniert dann ohne Änderung, siehe [Bestellung](../VERSUCH.md#bestellung).

Ohne diese Bausteine gehen die drei Kamera-Schritte trotzdem. Beide bekommen 3,3 V (**nicht 5 V**) und GND, `SDA` an GPIO 41, `SCL` an GPIO 42. Ein Baustein bleibt auf Adresse 0x20 (A0, A1, A2 an GND), beim zweiten kommt A0 an 3,3 V, das ergibt 0x21. `RESET` an 3,3 V, falls das Modul das nicht selbst macht.

Der SMD-Kopf steckt im Hebelsockel, dessen Kontakte so an die Bausteine kommen:

| Baustein, Pins | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| 0x20, GPA0 bis GPA6 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| 0x20, GPB0 bis GPB6 | 8 | 9 | 10 | 11 | 13 | 15 | 17 |
| 0x21, GPA0 bis GPA6 | 18 | 19 | 20 | 21 | 22 | 23 | 24 |
| 0x21, GPB0 bis GPB6 | 25 | 26 | 27 | 28 | 29 | 30 | 31 |

- **GPA7 und GPB7 bleiben frei:** Sie sind laut [Datenblatt](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-Data-Sheet-DS20001952.pdf) nur Ausgänge.
- **Kontakt 12, 14, 16 und 32 bleiben frei.** Deshalb geht der Platz SOIC-W hier nicht, alle anderen schon.
- **Kontakt 32 nie anschließen:** Er ist die Masse der USB-Teile auf dem Kopf und würde die Messung stören.

## Aufspielen

1. [Arduino IDE](https://www.arduino.cc/en/software) installieren. Unter **Werkzeuge → Board → Boardverwalter** das Paket **esp32** von Espressif installieren, ab Version 3.
2. `versuch/kameraboard/kameraboard.ino` öffnen und unter **Werkzeuge** einstellen:

| Einstellung | Wert |
|---|---|
| Board | ESP32S3 Dev Module |
| PSRAM | OPI PSRAM |
| Flash Size | 16MB |
| USB CDC On Boot | **Enabled** an der Buchse „USB“, **Disabled** an der Buchse „UART“ oder „COM“ |

3. Hochladen. Klappt es nicht: `BOOT` halten, kurz `RST` drücken, `BOOT` loslassen, nochmal hochladen.

Die Buchse „USB“ ist schneller, ein großes Foto braucht an der anderen ein paar Sekunden.

### Autofokus einschalten

Nur für den **OV5640 mit Autofokus**, mit dem OV2640 überspringen.

1. In der Arduino IDE unter **Werkzeuge → Bibliotheken verwalten** nach `OV5640` suchen und [OV5640 Auto Focus for ESP32 Camera](https://github.com/0015/ESP32-OV5640-AF) von Eric Nam installieren.
2. Oben in `kameraboard.ino` die zwei Striche vor `#define AUTOFOKUS_BIBLIOTHEK` löschen und neu hochladen.
3. Auf der Seite **Autofokus** drücken. Beim ersten Mal dauert es ein paar Sekunden, weil die Kamera ihr Fokusprogramm bekommt.

Er stellt einmal scharf und bleibt dann so, damit alle zehn Fotos gleich scharf sind. Nach einem Wechsel auf ein höheres oder flacheres Bauteil neu drücken. **Übersetzt, aber noch mit keiner Kamera erprobt.**

## Versuch machen

```
python -m pip install pyserial
cd versuch
python start.py
```

Den seriellen Monitor der Arduino IDE vorher schließen, der Anschluss geht nur einmal auf. Die Seite führt durch vier Schritte: scharfstellen, zehn ICs fotografieren, vier Deckel lesen, Kontakt prüfen. Unten steht, ob es nach den Regeln aus [VERSUCH.md](../VERSUCH.md#bestanden-wenn) bestanden ist, für jede Kamera getrennt.

- **Fotos und Ergebnis** liegen im Ordner `versuch/ergebnisse` und werden nicht veröffentlicht.
- **Kopf-Code, etwas strenger als der Plan:** Wird ein Deckel bei keinem Licht gelesen, gilt das auch als durchgefallen.
- **Das Bild ist gespiegelt oder steht am Kopf?** Im Sketch `MIRROR_H` und `MIRROR_V` ändern.
- **Kein WLAN:** Das Board spricht nur über das USB-Kabel, die Seite geht nur am eigenen Rechner.

- **Autofokus:** Nur mit dem OV5640, siehe [Autofokus einschalten](#autofokus-einschalten). Den OV2640 stellt man von Hand scharf.

### Kontakt der Deckel prüfen

1. SMD-Kopf ohne Bauteil einstecken, **Platine leer messen**.
2. Platz wählen, ein Bauteil sorgfältig einlegen, Deckel auf, **Gutes Bauteil lernen**. Die Seite sagt, ob sie alle Anschlüsse sieht.
3. 100-mal: herausnehmen, einlegen, Deckel auf, **Prüfen** oder Leertaste. Die Seite nennt den Kontakt, der fehlt. Unterbrechen geht, der Zählerstand bleibt.

| Platz | Geeignetes Bauteil |
|---|---|
| 0603, 0805, 1206, MELF, MINI | Widerstand bis 10 kΩ. Kondensatoren und LEDs gehen nicht |
| SOD-123, MINI | normale Diode |
| SOT-23, 36V | NPN- oder PNP-Transistor, bei MOSFETs sieht man das Gate nicht |
| SOT-223, SOIC | ausprobieren: Beim Lernen müssen alle Anschlüsse gefunden werden. SOIC-8: Anschlüsse auf 8 stellen |

- **So wird gemessen:** Immer ein Kontakt liegt auf Masse, die anderen über 100 kΩ an 3,3 V. Es fließt höchstens rund 1 mA.
- **Bestanden:** mindestens 98 von 100 je Platz. Für den Optokoppler-Platz SOP4 steht kein Testteil auf der Einkaufsliste.
- **Nicht zweimal prüfen, ohne neu einzulegen:** Bei gutem Kontakt verhindert das die Seite. Fehlt jeder Kontakt, kann sie es nicht erkennen.

Tests: im Ordner `versuch` mit `python -m unittest`
