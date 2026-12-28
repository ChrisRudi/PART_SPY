# Vorversuch: Kamera und SMD-Kopf

Stand: 28.12.2026. Zwei Fragen klären, bevor ein Schaltplan entsteht.

1. Liest eine günstige Kamera im Gerät die Aufdrucke?
2. Kontaktieren Federstifte kleine SMD-Teile zuverlässig?

## Einkaufsliste

| Teil | Menge | Preis etwa | Darauf achten |
|---|---|---|---|
| ESP32-S3-Kameraboard N16R8 **mit OV2640** | 1 | 12 bis 16 $ | Objektiv drehbar (Gewinde), zwei freie Pins für I²C |
| Kameramodul **OV5640 mit Autofokus**, 24-polig, zum Vergleich | 1 | 6 bis 10 $ | muss ausdrücklich „Autofokus“ heißen, Stecker muss zum Board passen |
| Federstifte **P50-B1**, 100 Stück | 1 | 6 € | Durchmesser 0,68 mm, Länge etwa 16 mm |
| Modul **MCP23017** | 2 | 5 € je Stück | 3,3 V, Adresse einstellbar |
| Display 1,54 Zoll, 240 × 240, ST7789, SPI | 1 | 3 bis 9 $ | Modulmaß etwa 44 × 32 mm |
| LED-Streifen oder Module **SK6812 RGBW** | 12 LEDs | offen | mit eigenem Weißkanal, für Licht und Signal |
| **Hebelsockel 32-polig**, für Reihenabstand 7,62 bis 15,24 mm | 1 | 8 bis 10 € | „universal“, nimmt auch 0,64-mm-Stiftleisten auf |
| **SOT-23-Klappsockel** auf DIP | 1 | 11 € + 5 € Versand | zum Vergleich mit dem eigenen Kopf, kein Lötadapter |
| Stiftleisten 2,54 mm, 16-polig | 2 | Restekiste | |
| Platine für den [SMD-Kopf](koepfe/smd/README.md) | 2 | offen | gezeichnet, **erst nach dem Messen der Federstifte bestellen** oder selbst fräsen |
| Testteile 0603, 0805, 1206, SOD-123, SOT-23, SOT-223 | je 5 | offen | zuerst in der Restekiste schauen |

Zusammen etwa **58 bis 72 €** ohne Platine, LEDs, Testteile und Versand. Die Preise stammen aus Suchergebnissen und sind auf den Shopseiten **nicht nachgeprüft**.

Wahrscheinlich vorhanden: Steckbrett, Kabel, USB-Kabel, 3D-Drucker, weiße LED.

## Autofokus oder nicht? Beide testen

Autofokus-Module stellen oft erst ab [8 oder 15 cm](https://wiki.camthink.ai/docs/hardware-dev-resources/camera-module-ov5640/) scharf. Das Gerät würde zu hoch. Beim OV2640 lässt sich das Objektiv von Hand auf Nähe drehen, der Kleber muss dazu gelöst werden. Dann stimmt aber nur eine Höhe. Deshalb müssen alle Wechselköpfe das Bauteil auf dieselbe Höhe bringen.

Ein Autofokus gleicht verschiedene Höhen aus, etwa zwischen SMD-Teil und ESP-Modul. Seine Nahgrenze hängt vom Modul ab. Im Gerät sind nur etwa 6 bis 7 cm Platz. Ob ein OV5640 dort scharf wird, entscheidet der Versuch.

## Warum kein Feld für jedes Bauteil

`python federfeld.py` legt Bauteile zufällig auf 24 Federstifte im Raster 1,27 mm. So oft werden alle Anschlüsse getroffen:

| 1206 | 0805 | 0603 | Diode SOD-123 | SOT-23 |
|---|---|---|---|---|
| 23 % | 9 % | 3 % | 0 % | 0 % |

Stattdessen sitzen die Stifte genau dort, wo die Anschlüsse liegen, mit einem Anschlag für das Bauteil. Ein Kopf hat mehrere Plätze:

| Platz | 0603 | 0805 | 1206 | SOD-123 | SOT-23 | SOT-223 | Summe |
|---|---|---|---|---|---|---|---|
| Stifte | 2 | 2 | 2 | 2 | 3 | 4 | **15 von 32** |

## Bestanden, wenn

- **Kamera:** 9 von 10 verschiedenen IC-Aufdrucken sind im Bild für einen Menschen lesbar. Jeder Aufdruck wird mit Licht von oben und flach von der Seite aufgenommen. Danach prüfen wir die KI mit denselben Bildern.
- **Kontakt:** Jeder Platz hat bei 100-mal Einlegen mindestens 98-mal an allen Stiften Kontakt. Bei 0603 und SOT-23 rechnen wir mit weniger, siehe [SMD-Kopf](koepfe/smd/README.md).

Fällt etwas durch, wird es geändert, bevor die große Platine gezeichnet wird.
