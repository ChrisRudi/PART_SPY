# Kopfplatine

Kleine Platine im Kamerakopf mit ESP32-S3 und Kamera. **Schaltplan fertig, Bauteile angeordnet, noch keine Leiterbahnen. Nichts gebaut oder gemessen.**

![Kopfplatine](../bilder/kopfplatine-3d.png)

![Schaltplan](../bilder/kamerakopf.png)

[Schaltplan für KiCad 11](elektronik/kamerakopf.kicad_sch), 36 Teile, KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Bericht im Ordner `elektronik/nachweis`.

## Warum sitzt der ESP32 oben?

Die Kamera überträgt schnelle Signale. Von der Hauptplatine wären es 18 bis 20 cm Kabel, empfohlen sind [höchstens 10 cm](https://blog.mickeyzzc.top/en/posts/iot/embedded-camera-modules-reference/). Im Kopf bleiben 2 bis 3 cm. Durch die Säule laufen nur noch 5 V, USB und einfachere Signale. Die schnellsten sind die Datenleitung zu den Bausteinen und der 8-MHz-Takt des Messwandlers.

## Herkunft

Kamera, Kameraversorgung und Taster folgen dem Schaltplan des ESP32-S3-EYE von Espressif. Neu sind das Kabel zur Hauptplatine und der eigene 3,3-V-Regler.

## Platz

Die Platine soll aus derselben Europlatine kommen wie Hauptplatine und SMD-Adapter. Sie misst 50 × 32 mm. Alle 36 Teile passen auf eine Seite, es ist aber eng. Die Diagonale misst 59,4 mm, der Kopf ist innen 61,2 mm weit.

## Vor dem Bestellen zu prüfen

- **Kamerastecker:** Kontaktseite und Zählrichtung mit der gekauften Kamera vergleichen.
- **Flachkabel:** Es gibt zwei Arten. Stift 1 muss auf Stift 1 treffen. Verkehrt herum liegen 5 V und Masse trotzdem richtig, die Signale aber nicht.
- **USB durch das Flachkabel** und den Strom für die Lichter im Versuch messen.
- **Wärme:** Der Regler sitzt mit dem ESP32 im geschlossenen Kopf.
