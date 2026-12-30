# Pinliste

Stand: 30.12.2026. Noch nicht gebaut oder getestet. Der ESP32 sitzt bei der Kamera im Kopf, alles andere auf der Hauptplatine. **Vorerst ist das ein gekauftes Kameraboard** statt der eigenen [Kopfplatine](kamerakopf/README.md). Dort sind 38 bis 40, 43, 44 und 48 oft schon mit Speicherkarte, USB oder LED belegt. Ob die Liste passt, zeigt sich, wenn das Board da ist.

**Ergebnis:** Es geht sich mit einem ESP32-S3 und vier Portbausteinen aus. Zwei davon schalten das Gerät, zwei hängen an den digitalen Kontakten und am Zubehör.

## ESP32-S3-WROOM-1-N16R8

| Aufgabe | GPIO | Bemerkung |
|---|---|---|
| Kamera (Datenleitungen, Takt, Steuerung) | 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18 | wie in der Vorlage ESP32-S3-EYE. Zwei davon sind I²C, daran hängen auch der INA219, die Berührung des Displays (`J15`) und der Reservestecker (`J16`) |
| USB | 19, 20 | Programmieren und Anschluss an den PC |
| SPI-Bus: Takt, Daten hin, Daten zurück | 14, 21, 47 | gemeinsam für Messwandler, Spannungsgeber, Portbausteine, Schieberegister und Display |
| Auswahl Messwandler | 38 |  |
| Auswahl Spannungsgeber | 39 |  |
| Auswahl Portbausteine | 40 | alle vier an einer Leitung, unterschieden durch ihre Adresse |
| Auswahl Display | 41 |  |
| Übernahme Schieberegister | 42 | schaltet Plus und Minus |
| Messwandler: fertig | 1 |  |
| Messwandler: Takt | 2 | 8 MHz durch das Flachkabel |
| Licht | 48 | eine Datenleitung für alle zwölf |
| zwei schnelle Leitungen zum Sockel | 43, 44 | Programmieren, Frequenz messen, I²C zum USB-C-Baustein. 43 gibt beim Start Text aus |

- **Nicht benutzbar:** 35, 36 und 37, sie gehören dem internen Speicher (Datenblatt, Tabelle 3-1).
- **GPIO 46 stellt die Spannung des 36-V-Wandlers ein.** Er muss beim Start auf Aus liegen, genau das braucht auch der Wandler.
- **Bewusst frei:** 3 und 45. Sie bestimmen, wie der ESP32 startet. GPIO 0 bekommt den Taster zum Programmieren.

## Portbausteine MCP23S17

Adresse 2 (`U33`) bedient die zwölf digitalen Kontakte. Adresse 3 (`U34`) bedient Display (Daten oder Befehl), Starttaste, Berührung, Wächter, Summer und zwei freie Leitungen am Reservestecker. Die ersten zwei, Adresse 0 und 1 (`U17`, `U18`):

| Aufgabe | Anschlüsse |
|---|---|
| Analogschalter: 4 Messleitungen, je 4 Adressen und 2 Freigaben | 24 |
| Strombegrenzer: große Stufe | 1 |
| 36-V-Wandler: Fehlermeldung | 1 |
| Strombegrenzer: einschalten | 2 |
| Strombegrenzer: Fehlermeldung | 2 |
| Schieberegister: Ausgänge freigeben | 1 |
| hohe Spannung an Kontakt 1 bis 4: freigeben | 1 |

Welcher Anschluss was schaltet, steht im Blatt [messweg](probe/elektronik/messweg.kicad_sch).

## Offene Punkte

- Beim Einschalten ist alles aus: im Schaltplan mit festen Widerständen gelöst.
- Gleichzeitig messen und das Display neu zeichnen geht nicht, beide hängen am selben Bus.
- Die acht Analogschalter reichen für die Vierleiter-Messung. Ein neunter wählt die Messstelle für den zweiten Kanal.
- Die Verwendung des I²C der Kamera für weitere Bausteine ist im Versuch zu prüfen.
