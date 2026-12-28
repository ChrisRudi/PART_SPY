# Seitenlicht

Kleine Platine für die vier schwarzen Zylinder neben dem Bauteil, viermal gleich. **Schaltplan fertig, Bauteile angeordnet, noch keine Leiterbahnen. Nichts gebaut oder gemessen.**

![Schaltplan](../bilder/seitenlicht.png)

[Schaltplan für KiCad 11](elektronik/seitenlicht.kicad_sch): 8 × 20 mm, vier Teile. Die LED ist dieselbe wie im Leuchtring, mit eigenem Weiß. KiCad meldet keine Fehler. Die Herkunft jedes Bauteils steht im Ordner `elektronik/nachweis`.

- Ein vierpoliges Kabel führt zur Hauptplatine, Stift 1 auf Stift 1.
- Die vier Lichter hängen hintereinander an einer Datenleitung. **Fehlt eines, bleiben alle dahinter dunkel, auch der Leuchtring.**
- Alle vier brechen aus derselben [Europlatine](../probe/README.md) heraus.
