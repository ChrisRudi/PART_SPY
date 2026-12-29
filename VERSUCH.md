# Vorversuch: Kamera und SMD-Kopf

Stand: 29.12.2026. Die Platinen sind gezeichnet, aber noch nicht bestellt. Zwei Fragen vorher klären:

1. Liest eine günstige Kamera im Gerät die Aufdrucke und den [Code der Köpfe](gehaeuse/README.md#so-erkennt-das-gerät-den-kopf)?
2. Drückt ein Deckel kleine SMD-Teile zuverlässig auf die Platine?

Für beide Fragen gibt es [Software](versuch/README.md): Sie macht die Fotos, liest den Code, zählt die Kontakte und wertet aus. Der Teil fürs Board ist noch auf keinem Board gelaufen.

## Einkaufsliste

| Teil | Menge | Preis etwa | Darauf achten |
|---|---|---|---|
| ESP32-S3-Kameraboard N16R8 **mit OV2640** | 1 | 12 bis 16 $ | Objektiv drehbar (Gewinde), zwei freie Pins für I²C |
| Kameramodul **OV5640 mit Autofokus**, 24-polig, zum Vergleich | 1 | 6 bis 10 $ | muss ausdrücklich „Autofokus“ heißen, Stecker muss zum Board passen |
| Magnete 6 × 2 mm | 8 | offen | vier je Deckel |
| Schrauben M3 × 6 aus Stahl mit flachem Kopf | 13 | offen | Kopf höchstens 5,5 mm breit. Fünf für den SMD-Kopf, acht für die Ablage. Die einzige Schraube im Gerät |
| weiches Filament **TPU** | kleine Rolle | offen | für die Deckel |
| Modul **MCP23017** | 2 | 5 € je Stück | 3,3 V, Adresse einstellbar. Nur für den Versuch, auf der Platine sitzt der MCP23S17 mit SPI |
| Display 2,8 Zoll, 240 × 320, ST7789, SPI, mit CS | 1 | etwa 17 $ | Modulmaß 73,1 × 50,5 mm, Waveshare 2.8inch Capacitive Touch LCD |
| LED-Streifen oder Module **SK6812 RGBW** | 12 LEDs | offen | mit eigenem Weißkanal, für Licht und Signal |
| **Hebelsockel 32-polig**, für Reihenabstand 7,62 bis 15,24 mm | 1 | 8 bis 10 € | „universal“, nimmt auch 0,64-mm-Stiftleisten auf |
| **SOT-23-Klappsockel** auf DIP | 1 | 11 € + 5 € Versand | zum Vergleich mit dem eigenen Kopf, kein Lötadapter |
| Stiftleisten 2,54 mm, 16-polig | 2 | Restekiste | |
| Platine für den [SMD-Kopf](koepfe/smd/README.md) | 1 | offen | zuerst nur die Deckel drucken und Bauteile einlegen. Danach vergoldet (ENIG) bestellen |
| Testteile 0603, 0805, 1206, SOD-123, MiniMELF, MELF, SOT-23, SOT-223, SOIC-8 und SOIC-16 | je 5 | offen | zuerst in der Restekiste schauen |

Zusammen etwa **52 bis 66 €** ohne die Zeilen mit „offen“ und ohne den übrigen Versand. Die Preise stammen aus Suchergebnissen und sind auf den Shopseiten **nicht nachgeprüft**.

Wahrscheinlich vorhanden: Steckbrett, Kabel, USB-Kabel, 3D-Drucker, weiße LED.

## Autofokus oder nicht? Beide testen

Autofokus-Module stellen oft erst ab [8 oder 15 cm](https://wiki.camthink.ai/docs/hardware-dev-resources/camera-module-ov5640/) scharf. Das Gehäuse ist deshalb auf 10 cm ausgelegt, eine [kürzere Säule](gehaeuse/README.md#kamerahöhe) für den OV2640 lässt sich drucken. Beim OV2640 lässt sich das Objektiv von Hand auf Nähe drehen, der Kleber muss dazu gelöst werden. Dann stimmt aber nur eine Höhe. Deshalb müssen alle Wechselköpfe das Bauteil auf dieselbe Höhe bringen.

Im SMD-Kopf liegen die Bauteile fast so hoch wie ein IC im Hebelsockel. Dafür kann eine fest eingestellte Kamera reichen. Ein Autofokus hilft vor allem bei hohen Teilen wie ESP-Modulen. Ob der gekaufte OV5640 bei 10 cm scharf wird und kleine Aufdrucke lesbar sind, entscheidet der Versuch.

## Warum kein Feld für jedes Bauteil

`python federfeld.py` legt Bauteile zufällig auf 24 Federstifte im Raster 1,27 mm. So oft werden alle Anschlüsse getroffen:

| 1206 | 0805 | 0603 | Diode SOD-123 | SOT-23 |
|---|---|---|---|---|
| 23 % | 9 % | 3 % | 0 % | 0 % |

Auch Federstifte an festen Plätzen waren bei 0603 und SOT-23 zu ungenau. Stattdessen drückt ein [Deckel](koepfe/smd/README.md) die Beinchen direkt auf die Platine.

## Bestanden, wenn

- **Kamera:** 9 von 10 verschiedenen IC-Aufdrucken sind im Bild für einen Menschen lesbar. Jeder Aufdruck wird mit Licht von oben und flach von der Seite aufgenommen. Danach prüfen wir die KI mit denselben Bildern.
- **Kopf erkennen:** Die vier Deckel-Codes werden bei jeder Lichteinstellung richtig gelesen oder als unlesbar gemeldet, nie verwechselt.
- **Kontakt:** Jeder Platz hat bei 100-mal Einlegen mindestens 98-mal an allen Anschlüssen Kontakt.

Fällt etwas durch, wird es geändert, bevor die Platinen bestellt werden.
