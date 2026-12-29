# Seitenlicht

Kleine Platine für die vier schwarzen Säulen neben dem Bauteil, viermal gleich. **Schaltplan und Leiterbahnen fertig, KiCad meldet keine Fehler. Nichts gebaut oder gemessen.**

![Schaltplan](../bilder/seitenlicht.png)

[Schaltplan für KiCad 11](elektronik/seitenlicht.kicad_sch): 8 × 20 mm, vier Teile. Die LED ist dieselbe wie im Leuchtring, mit eigenem Weiß. KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Ordner `elektronik/nachweis`.

- Ein vierpoliges Kabel führt zur Hauptplatine, Stift 1 auf Stift 1.
- Die vier Lichter hängen hintereinander an einer Datenleitung. **Fehlt eines, bleiben alle dahinter dunkel, auch der Leuchtring.**
- Die LED sitzt 48 mm über der Oberseite des Geräts. Nachgerechnet mit dem Modell des SMD-Kopfs: Tiefer werfen die Deckel Schatten, bei 17 mm kam bei keiner SMD-Bauform Licht an. Jetzt erreicht es ICs, SOT-Gehäuse und die meisten Dioden ganz, MiniMELF und LEDs 3528 zu zwei Dritteln. Die Chips 0603 bis 1210 sitzen für Seitenlicht zu tief, sie bekommen ihr Licht vom Leuchtring.
- Alle vier brechen aus derselben [Europlatine](../probe/README.md) heraus.
