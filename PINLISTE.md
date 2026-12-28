# Pinliste

Stand: 28.12.2026. Noch nicht gebaut oder getestet. Der ESP32 sitzt auf der [Kopfplatine](kamerakopf/README.md) bei der Kamera, alles andere auf der Hauptplatine.

**Ergebnis:** Es geht sich mit einem ESP32-S3 und zwei Portbausteinen aus. Die Reserve ist klein.

## ESP32-S3-WROOM-1-N16R8

| Aufgabe | GPIO | Bemerkung |
|---|---|---|
| Kamera (Datenleitungen, Takt, Steuerung) | 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18 | wie in der Vorlage ESP32-S3-EYE. Zwei davon sind I²C, daran hängt auch der INA219 |
| USB | 19, 20 | Programmieren und Anschluss an den PC |
| SPI-Bus: Takt, Daten hin, Daten zurück | 14, 21, 47 | gemeinsam für Messwandler, Spannungsgeber, Portbausteine, Schieberegister und Display |
| Auswahl Messwandler | 38 |  |
| Auswahl Spannungsgeber | 39 |  |
| Auswahl Portbausteine | 40 | beide an einer Leitung, unterschieden durch ihre Adresse |
| Auswahl Display | 41 |  |
| Übernahme Schieberegister | 42 | schaltet Plus und Minus |
| Messwandler: fertig | 1 |  |
| Licht | 48 | eine Datenleitung für alle zwölf |
| Display: Daten oder Befehl | 43 | gibt beim Start Text aus, das stört hier nicht |
| Starttaste | 44 |  |

- **Nicht benutzbar:** 35, 36 und 37, sie gehören dem internen Speicher (Datenblatt, Tabelle 3-1).
- **GPIO 46 stellt die Spannung des 30-V-Wandlers ein.** Er muss beim Start auf Aus liegen, genau das braucht auch der Wandler.
- **Frei:** 2. Den Takt für den Messwandler liefert ein eigener Taktgeber auf der Hauptplatine.
- **Bewusst frei:** 3 und 45. Sie bestimmen, wie der ESP32 startet. GPIO 0 bekommt den Taster zum Programmieren.

## Zwei Portbausteine MCP23S17, 32 Anschlüsse

| Aufgabe | Anschlüsse |
|---|---|
| Analogschalter: 4 Messleitungen, je 4 Adressen und 2 Freigaben | 24 |
| Strombegrenzer: große Stufe | 1 |
| frei (Display startet von selbst neu, Beleuchtung ist immer an) | 1 |
| Strombegrenzer: einschalten | 2 |
| Strombegrenzer: Fehlermeldung | 2 |
| Schieberegister: Ausgänge freigeben | 1 |
| 30 V für die eigene Buchse: freigeben | 1 |

Welcher Anschluss was schaltet, steht im Blatt [messweg](probe/elektronik/messweg.kicad_sch).

## Offene Punkte

- Beim Einschalten ist alles aus: im Schaltplan mit festen Widerständen gelöst.
- Gleichzeitig messen und das Display neu zeichnen geht nicht, beide hängen am selben Bus.
- Ob acht Analogschalter und vier Messleitungen für die Vierleiter-Messung reichen, entscheidet der Schaltplan.
- Die Verwendung des I²C der Kamera für weitere Bausteine ist im Versuch zu prüfen.
