# Kopfplatine

Kleine Platine im Kamerakopf mit ESP32-S3, Kamera und Leuchtring. **Schaltplan und Leiterbahnen fertig, KiCad meldet keine Fehler. Nichts gebaut oder gemessen.**

![Kopfplatine](../bilder/kopfplatine-3d.png)

![Schaltplan](../bilder/kamerakopf.png)

[Schaltplan für KiCad 11](elektronik/kamerakopf.kicad_sch), 52 Teile, KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Bericht im Ordner `elektronik/nachweis`.

## Warum sitzt der ESP32 oben?

Die Kamera überträgt schnelle Signale. Von der Hauptplatine wären es 18 bis 20 cm Kabel, empfohlen sind [höchstens 10 cm](https://blog.mickeyzzc.top/en/posts/iot/embedded-camera-modules-reference/). Im Kopf bleiben 2 bis 3 cm. Durch die Säule laufen nur noch 5 V, USB und einfachere Signale. Die schnellsten sind die Datenleitung zu den Bausteinen und der 8-MHz-Takt des Messwandlers.

## Herkunft

Kamera, Kameraversorgung und Taster folgen dem Schaltplan des ESP32-S3-EYE von Espressif. Neu sind das Kabel zur Hauptplatine, der eigene 3,3-V-Regler und der Leuchtring nach dem Datenblatt der LED.

## Form und Licht

Die Platine ist rund mit 66 mm Durchmesser und passt so in den runden Kopf. In der Mitte ist ein Loch von 10 × 10 mm für die Kamera, rundherum sitzen acht einzeln schaltbare LEDs mit eigenem Weiß. Sie sind der Leuchtring für Fotos und Signal. Alle Teile sitzen auf der Unterseite, also auf einer Seite. Das hält die Bestückung günstig.

Die Platine kommt aus derselben [Europlatine](../probe/README.md) wie alles andere.

## Vor dem Bestellen zu prüfen

- **Kamerastecker:** Kontaktseite und Zählrichtung mit der gekauften Kamera vergleichen.
- **Flachkabel:** Es gibt zwei Arten. Stift 1 muss auf Stift 1 treffen. Verkehrt herum liegen 5 V und Masse trotzdem richtig, die Signale aber nicht.
- **USB durch das Flachkabel** und den Strom für die Lichter im Versuch messen.
- **Wärme:** Der Regler sitzt mit dem ESP32 im geschlossenen Kopf.
- **WLAN:** Zwei LEDs sitzen in der Nähe der Antenne. Reichweite im Versuch messen.
- **Leiterbahnen:** automatisch verlegt, vier Lagen, die zweite ist Masse. Die schnellen Kameraleitungen sind nicht auf gleiche Länge gebracht, das zeigt erst der Versuch.
- **Bohrungen unter dem ESP32:** 0,3 mm statt 0,2 mm wie in der KiCad-Bibliothek, das ist leichter zu fertigen. Beim Löten kann etwas mehr Zinn hineinfließen.
