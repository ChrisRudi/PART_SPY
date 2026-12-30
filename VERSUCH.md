# Vorversuch: Kamera und SMD-Kopf

Stand: 29.12.2026. Die Platinen sind gezeichnet, aber noch nicht bestellt. Zwei Fragen vorher klären:

1. Liest eine günstige Kamera im Gerät die Aufdrucke und den [Code der Köpfe](gehaeuse/README.md#so-erkennt-das-gerät-den-kopf)?
2. Drückt ein Deckel kleine SMD-Teile zuverlässig auf die Platine?

Für beide Fragen gibt es [Software](versuch/README.md): Sie macht die Fotos, liest den Code, zählt die Kontakte und wertet aus. Der Teil fürs Board ist noch auf keinem Board gelaufen.

## Bestellung

Stand 29.12.2026, Warenkorb bei AliExpress vor dem Bezahlen: 58,04 € und 10,36 € Versand, dazu Einfuhrabgaben.

| Teil | Variante | Preis |
|---|---|---|
| [Kameraboard](https://de.aliexpress.com/item/1005012751443516.html) ESP32-S3 N16R8 | Module OV2640 | 15,06 € |
| [Display](https://de.aliexpress.com/item/1005013226136623.html) Waveshare 2,8 Zoll | mit Touch | 22,72 € |
| [LED-Streifen](https://de.aliexpress.com/item/1005009607361396.html) SK6812 | RGBNW, 5 V, 1 m mit 30 LEDs | 6,67 € |
| [Hebelsockel](https://de.aliexpress.com/item/32830565047.html) RTLECS | 32-Pin 15,24mm Gold | 5,82 € |
| [Schrauben](https://de.aliexpress.com/item/1005012747909436.html) ISO 7380, Stahl 10.9 | M3 × 6, 50 Stück | 3,87 € |
| [Muttern](https://de.aliexpress.com/item/1005002856385340.html) DIN 934 | M3, 25 Stück | 1,66 € |
| [Magnete](https://de.aliexpress.com/item/1005010074908229.html) N35 | 6 × 2 mm, 10 Stück | 2,24 € |

**Mit Absicht nicht dabei:** OV5640 und SOT-23-Klappsockel (nur zum Vergleich) und die MCP23017-Module. Auf der bestückten Hauptplatine sitzen schon MCP23S17. Der Kontakttest kommt deshalb erst mit dem fertigen Gerät, die Software dafür ist noch umzuschreiben.

**Noch nötig, falls nicht vorhanden:** eine Diode 1N4001 oder 1N4007 für den LED-Streifen, weiches TPU für die Deckel, PETG fürs Gehäuse.

**Später, zur bestückten Platine:** Stiftleisten, Buchsenleisten 2,54 mm, Taster 6 × 6 × 5 mm, Summer 5 V (12 × 9,5 mm), zwei Buchsen Electro-PJP 3265 das [Flachkabel](fertigung/LIESMICH.md#flachkabel-dazu-bei-lcsc) und ein [Adapter „FPC-30P 0,5 mm“ mit fertig gelöteter Stiftleiste](https://de.aliexpress.com/item/1005011913042939.html), Ausführung **30P**, 3,05 € und 5,03 € Versand (30.12.2026). Kameraboard und LED-Streifen aus dieser Bestellung kommen ins erste Gerät. Ein zweites Gerät braucht noch einmal Kameraboard, Display und Hebelsockel.

**Wenn die Teile da sind, zuerst prüfen:**

- Kameraboard: Sind GPIO 21, 38, 39, 40, 43, 44 und 48 frei und herausgeführt? Umriss, Dicke, Lage des Kamerasteckers und Länge des Kamerakabels messen und [im Gehäusemodell eintragen](gehaeuse/README.md#wenn-das-board-anders-ist), erst dann den Schlitten drucken. Die Stiftleisten nicht einlöten. Stimmen die Kamerapins mit dem ESP32-S3-EYE überein? Der Händler zeigt die Belegung nicht.
- LED-Streifen: Breite (angenommen 10 mm). Lässt er sich zwischen zwei LEDs zu einem Bogen biegen?
- Adapter: Umriss (angenommen 42 × 27 mm) und Abstand der Stifte zur Kante
- Hebelsockel: Höhe (angenommen 10 mm), Umriss und Lage des Hebels
- Display: Umriss, Dicke und Lage des Bilds
- Schraubenköpfe: geplant höchstens 5,5 mm, bei ISO 7380 sind bis 5,7 mm möglich
- Magnete: Halten sie an den Schrauben?

## Einkaufsliste, ursprünglicher Plan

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

Autofokus-Module stellen oft erst ab [8 oder 15 cm](https://wiki.camthink.ai/docs/hardware-dev-resources/camera-module-ov5640/) scharf. Das Gehäuse hat jetzt die kurze Säule für den OV2640, für Autofokus lässt sich eine [längere](gehaeuse/README.md#kamerahöhe) mit 10 cm Abstand drucken. Beim OV2640 lässt sich das Objektiv von Hand auf Nähe drehen, der Kleber muss dazu gelöst werden. Dann stimmt aber nur eine Höhe. Deshalb müssen alle Wechselköpfe das Bauteil auf dieselbe Höhe bringen.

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

Fällt bei der Kamera oder beim Erkennen der Köpfe etwas durch, wird es geändert, bevor die Platinen bestellt werden. Der Kontakt lässt sich ohne die MCP23017-Module erst danach prüfen: Schlechte Deckel druckt man neu, liegt es an der SMD-Platte, muss sie nachbestellt werden.
