# Software für den Vorversuch mit der Kamera

Beantwortet die erste Frage aus [VERSUCH.md](../VERSUCH.md): Liest eine günstige Kamera die Aufdrucke und den Code der Köpfe?

**Stand:** Die Seite am PC läuft und ist mit einem nachgebildeten Board getestet. **Der Sketch fürs Board ist geschrieben, aber noch nicht übersetzt und auf keinem Board gelaufen.**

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

## Versuch machen

```
python -m pip install pyserial
cd versuch
python start.py
```

Den seriellen Monitor der Arduino IDE vorher schließen, der Anschluss geht nur einmal auf. Die Seite führt durch drei Schritte: scharfstellen, zehn ICs fotografieren, vier Deckel lesen. Unten steht, ob es nach den Regeln aus [VERSUCH.md](../VERSUCH.md#bestanden-wenn) bestanden ist, für jede Kamera getrennt.

- **Fotos und Ergebnis** liegen im Ordner `versuch/ergebnisse` und werden nicht veröffentlicht.
- **Kopf-Code, etwas strenger als der Plan:** Wird ein Deckel bei keinem Licht gelesen, gilt das auch als durchgefallen.
- **Das Bild ist gespiegelt oder steht am Kopf?** Im Sketch `MIRROR_H` und `MIRROR_V` ändern.
- **Kein WLAN:** Das Board spricht nur über das USB-Kabel, die Seite geht nur am eigenen Rechner.

Der Kontakttest für die Deckel (zweite Frage) ist noch nicht dabei.

Tests: im Ordner `versuch` mit `python -m unittest`
