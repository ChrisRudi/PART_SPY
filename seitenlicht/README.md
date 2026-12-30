# Seitenlicht

**Wird vorerst nicht gebaut.** Seit 30.12.2026 kommen stattdessen LEDs vom gekauften SK6812-Streifen in die Lichtarme, siehe [KOSTEN.md](../KOSTEN.md#echte-angebote-vom-30122026). Der Entwurf bleibt erhalten. Die [Lichtarme](../gehaeuse/README.md#licht-aus-dem-streifen) sind auf den Streifen umgebaut, diese Platinen passen dort nicht mehr hinein.

Schmale Platine für die zwei Lichtarme neben dem Bauteil, links und rechts spiegelbildlich, je zwei LEDs. **Schaltplan und Leiterbahnen fertig, KiCad meldet keine Fehler. Nichts gebaut oder gemessen.**

![Schaltplan](../bilder/seitenlicht.png)

[Schaltplan für KiCad 11](elektronik/seitenlicht.kicad_sch): 8 × 35,2 mm, sechs Teile. Die zwei LEDs sitzen 30 mm auseinander, dazwischen, nah an der Säule, der Stecker. Das Flachkabel kommt gerade von unten. Zwei Platinen, ein Schaltplan: `seitenlicht.kicad_pcb` links, `seitenlicht_rechts.kicad_pcb` rechts. Es ist dieselbe LED wie im Leuchtring, mit eigenem Weiß. KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Ordner `elektronik/nachweis`.

- **Kabel:** Flachkabel, 4 Pole, 1 mm Raster, 10 cm, **Kontakte beider Enden auf derselben Seite** (LCSC [C2857557](https://www.lcsc.com/product-detail/C2857557.html)). Stift 1 trifft dabei auf Stift 4 der Hauptplatine, der Schaltplan ist darauf ausgelegt. Mit der anderen Kabelart lägen 5 V und Masse vertauscht. **Nicht verwechseln.**
- Die Lichter hängen hintereinander an einer Datenleitung: links (`J4`), rechts (`J5`), Leuchtring. **Fehlt eine Platine, bleibt alles dahinter dunkel.**
- Die LEDs sitzen 37 mm über der Oberseite des Geräts und des Sockels. Die Höhen im nächsten Satz zählen ab der früheren, 11 mm tieferen Oberseite, dort waren es 48 mm. Nachgerechnet mit dem Modell des SMD-Kopfs: Tiefer werfen die Deckel Schatten, bei 17 mm kam bei keiner SMD-Bauform Licht an. Jetzt erreicht es ICs, SOT-Gehäuse und die meisten Dioden ganz, MiniMELF und LEDs 3528 zu zwei Dritteln. Die Chips 0603 bis 1210 sitzen für Seitenlicht zu tief, sie bekommen ihr Licht vom Leuchtring.
- In der jetzigen [Tafel](../probe/README.md) sind sie nicht mehr enthalten.
