# Kopfplatine

**Wird vorerst nicht gebaut.** Seit 30.12.2026 kommt stattdessen ein gekauftes ESP32-S3-Kameraboard in den Kopf, das halbiert den Preis der Platinen, siehe [KOSTEN.md](../KOSTEN.md#echte-angebote-vom-30122026). Der Entwurf bleibt für eine größere Stückzahl erhalten. Das [Gehäuse](../gehaeuse/README.md#kopf-mit-gekauftem-kameraboard) ist auf das gekaufte Board umgebaut, diese Platine passt dort nicht mehr hinein.

Kleine Platine im Kamerakopf mit ESP32-S3, Kamera und Leuchtring. **Schaltplan und Leiterbahnen fertig, KiCad meldet keine Fehler. Nichts gebaut oder gemessen.**

![Kopfplatine, daneben die zwei Seitenlichter](../bilder/kopfplatine-3d.png)

![Schaltplan](../bilder/kamerakopf.png)

[Schaltplan für KiCad 11](elektronik/kamerakopf.kicad_sch), 53 Teile und zwei Lötbrücken, KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Bericht im Ordner `elektronik/nachweis`.

## Warum sitzt der ESP32 oben?

Die Kamera überträgt schnelle Signale. Von der Hauptplatine wären es etwa 23 bis 25 cm Kabel, empfohlen sind [höchstens 10 cm](https://blog.mickeyzzc.top/en/posts/iot/embedded-camera-modules-reference/). Im Kopf bleiben 2 bis 3 cm. Durch die Säule laufen nur noch 5 V, USB und einfachere Signale. Die schnellsten sind die Datenleitung zu den Bausteinen und der 8-MHz-Takt des Messwandlers.

## Herkunft

Kamera, Kameraversorgung und Taster folgen dem Schaltplan des ESP32-S3-EYE von Espressif. Neu sind das Kabel zur Hauptplatine, der eigene 3,3-V-Regler und der Leuchtring nach dem Datenblatt der LED.

## Welche Kamera?

Die Platine passt für zwei 24-polige Kameras:

| Kamera | Schärfe | Lötbrücken JP1 und JP2 |
|---|---|---|
| OV2640 | einmal von Hand am Objektiv | **beide offen lassen**, so wird geliefert |
| OV5640 mit Autofokus | Motor im Modul | nach dem Datenblatt des Moduls schließen |

Der Fokusmotor braucht eigenen Strom über Kontakt 23 und 24. Die Module sind aber nicht gleich belegt. Deshalb lässt sich jeder der beiden Kontakte mit einem Tropfen Lötzinn auf 2,8 V oder auf Masse legen. **Erst das Datenblatt des gekauften Moduls lesen, dann löten.** Falsch herum kann es einen Kurzschluss geben.

| Belegung laut Datenblatt | JP1 (Kontakt 23) | JP2 (Kontakt 24) |
|---|---|---|
| 23 = AF-VCC, 24 = AF-GND, zum Beispiel [Leopard Imaging, Seite 5](https://cdn-learn.adafruit.com/assets/assets/000/118/306/original/ov5640_datasheet.pdf) | 2V8 | GND |
| 23 = AF-GND, 24 = AF-VCC | GND | 2V8 |
| 23 = AF-GND, 24 = STROBE | GND | offen |
| 23 und 24 = NC | offen | offen |

Das Modul muss außerdem parallel angeschlossen sein („DVP“, nicht „MIPI“), und die Kontakte 1 bis 22 müssen wie im Schaltplan liegen. Gemessen ist noch nichts. Das [Gehäuse](../gehaeuse/README.md#kamerahöhe) hält mit der langen Säule 10 cm Abstand zum Bauteil. Ob das gekaufte Modul dort scharf wird, zeigt erst der [Versuch](../VERSUCH.md).

## Form und Licht

Die Platine ist rund mit 66 mm Durchmesser und passt so in den runden Kopf. In der Mitte ist ein Loch von 10 × 10 mm für die Kamera, rundherum sitzen acht einzeln schaltbare LEDs mit eigenem Weiß. Sie sind der Leuchtring für Fotos und Signal. Alle Teile sitzen auf der Unterseite, also auf einer Seite. Das hält die Bestückung günstig.

In der jetzigen [Tafel](../probe/README.md) ist sie nicht mehr enthalten.

## Vor dem Bestellen zu prüfen

- **Kamerastecker:** Kontaktseite und Zählrichtung mit der gekauften Kamera vergleichen.
- **Flachkabel:** 30 Pole, 0,5 mm Raster, 25 cm, **Kontakte an den Enden auf gegenüberliegenden Seiten** (LCSC „Reverse“ oder „Opposite“, [C2857739](https://www.lcsc.com/product-detail/C2857739.html)). Auf beiden Platinen sitzt derselbe Stecker mit gleicher Belegung, nur so trifft Stift 1 auf Stift 1. Mit der anderen Art liegen 5 V und Masse trotzdem richtig, die Signale aber nicht.
- **USB durch das Flachkabel** und den Strom für die Lichter im Versuch messen.
- **Wärme:** Der Regler sitzt mit dem ESP32 im geschlossenen Kopf.
- **WLAN:** Zwei LEDs sitzen in der Nähe der Antenne. Reichweite im Versuch messen.
- **Leiterbahnen:** automatisch verlegt, vier Lagen, die zweite ist Masse. Die schnellen Kameraleitungen sind nicht auf gleiche Länge gebracht, das zeigt erst der Versuch.
- **Bohrungen unter dem ESP32:** 0,3 mm statt 0,2 mm wie in der KiCad-Bibliothek, das ist leichter zu fertigen. Beim Löten kann etwas mehr Zinn hineinfließen.
