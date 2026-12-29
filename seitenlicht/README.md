# Seitenlicht

Schmale Platine für die zwei Lichtarme neben dem Bauteil, zweimal gleich, je zwei LEDs. **Schaltplan und Leiterbahnen fertig, KiCad meldet keine Fehler. Nichts gebaut oder gemessen.**

![Schaltplan](../bilder/seitenlicht.png)

[Schaltplan für KiCad 11](elektronik/seitenlicht.kicad_sch): 8 × 35,2 mm, sechs Teile. Die zwei LEDs sitzen 30 mm auseinander, dazwischen der Stecker. Es ist dieselbe LED wie im Leuchtring, mit eigenem Weiß. KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Ordner `elektronik/nachweis`.

- Ein vierpoliges Kabel führt zur Hauptplatine, Stift 1 auf Stift 1.
- Die Lichter hängen hintereinander an einer Datenleitung: links (`J4`), rechts (`J5`), Leuchtring. **Fehlt eine Platine, bleibt alles dahinter dunkel.**
- Die LEDs sitzen 37 mm über der Oberseite des Geräts und des Sockels. Die Höhen im nächsten Satz zählen ab der früheren, 11 mm tieferen Oberseite, dort waren es 48 mm. Nachgerechnet mit dem Modell des SMD-Kopfs: Tiefer werfen die Deckel Schatten, bei 17 mm kam bei keiner SMD-Bauform Licht an. Jetzt erreicht es ICs, SOT-Gehäuse und die meisten Dioden ganz, MiniMELF und LEDs 3528 zu zwei Dritteln. Die Chips 0603 bis 1210 sitzen für Seitenlicht zu tief, sie bekommen ihr Licht vom Leuchtring.
- Beide brechen aus derselben [Europlatine](../probe/README.md) heraus.
