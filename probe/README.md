# Hauptplatine

Schaltplan für KiCad 11, in Arbeit. **Noch keine Platine, nichts gebaut oder gemessen.**

| Teil | Blatt | Stand |
|---|---|---|
| 1 Strom aus USB-C, 3,3 V | [strom.kicad_sch](elektronik/strom.kicad_sch) | gezeichnet, KiCad meldet keine Fehler |
| 1b Spannung bis 30 V | [wandler30.kicad_sch](elektronik/wandler30.kicad_sch) | gezeichnet. Eine Meldung bleibt, bis Teil 2 das Steuersignal liefert |
| 2 ESP32 und Kamera | [Kopfplatine](../kamerakopf/README.md) | gezeichnet, KiCad meldet keine Fehler |
| 2b Anschlüsse für Kamerakopf, Display, Taste und Licht | [anschluss.kicad_sch](elektronik/anschluss.kicad_sch) | gezeichnet, keine Fehler. Hinweise auf offene Signale bleiben, bis alle Blätter verbunden sind |
| 3 Schalter für die 32 Kontakte | | offen |
| 4 Messteil | | offen |

Zu jedem Blatt gibt es einen Bericht mit der Herkunft jedes Bauteils im Ordner `elektronik/nachweis`. Die Datenblätter selbst liegen aus rechtlichen Gründen nicht bei, siehe [DATENBLAETTER.md](../DATENBLAETTER.md).

![Strom](../bilder/probe-strom.png)

![30-V-Wandler](../bilder/probe-wandler30.png)

![Anschlüsse](../bilder/probe-anschluss.png)

## Was noch zu beachten ist

- **30-V-Wandler abgeschaltet heißt nicht spannungslos:** Am Ausgang liegen dann noch knapp 5 V aus dem USB an. Der Ausgang darf deshalb nie direkt an die Buchse. Strombegrenzung und Abschaltung kommen in Teil 4.
- Rechnerisch liefert der Wandler höchstens 29,7 V, mit Toleranzen 28,6 bis 30,9 V.
- Der 3,3-V-Regler braucht am Eingang bis zu 1,3 V mehr als am Ausgang. Mit langen, dünnen USB-Kabeln kann das knapp werden: im Versuch messen.
- **Takt für den Messwandler:** kommt nicht vom ESP32, sondern von einem eigenen Taktgeber auf dieser Platine (Teil 4). Ein schneller Takt gehört nicht in das lange Kabel.
- **Display:** Die Reihenfolge der acht Anschlüsse ist eine Annahme und muss zum gekauften Modul passen.
- Bei 0,5 A wird der 3,3-V-Regler mit 0,85 W warm und braucht Kupferfläche.
