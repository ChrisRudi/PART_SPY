# Hauptplatine

Schaltplan für KiCad 11, in Arbeit. **Noch keine Platine, nichts gebaut oder gemessen.**

| Teil | Blatt | Stand |
|---|---|---|
| 1 Strom aus USB-C, 3,3 V | [strom.kicad_sch](elektronik/strom.kicad_sch) | gezeichnet, KiCad meldet keine Fehler |
| 1b Spannung bis 30 V | [wandler30.kicad_sch](elektronik/wandler30.kicad_sch) | gezeichnet. Eine Meldung bleibt, bis Teil 2 das Steuersignal liefert |
| 2 ESP32 und Kamera | [Kopfplatine](../kamerakopf/README.md) | gezeichnet, KiCad meldet keine Fehler |
| 2b Anschlüsse für Kamerakopf, Display, Taste und Licht | [anschluss.kicad_sch](elektronik/anschluss.kicad_sch) | gezeichnet, keine Fehler. Hinweise auf offene Signale bleiben, bis alle Blätter verbunden sind |
| 3a Hebelsockel und Schutz | [sockel.kicad_sch](elektronik/sockel.kicad_sch) | gezeichnet |
| 3b Plus an 16 Kontakte | [schalter-plus.kicad_sch](elektronik/schalter-plus.kicad_sch) | gezeichnet |
| 3c Minus an 16 Kontakte | [schalter-minus.kicad_sch](elektronik/schalter-minus.kicad_sch) | gezeichnet |
| 3d vier Messleitungen auf jeden Kontakt | [messweg.kicad_sch](elektronik/messweg.kicad_sch) | gezeichnet |
| 3e Versorgung des Prüflings | [pruefling.kicad_sch](elektronik/pruefling.kicad_sch) | gezeichnet |
| 4 Messteil | | offen |

**Alles zusammen:** [probe.kicad_sch](elektronik/probe.kicad_sch) verbindet alle Blätter, bisher 183 Bauteile. KiCad meldet dort keine Fehler. `python pruefen.py` prüft zusätzlich jeden der 32 Kontakte in der Netzliste. Nach Änderungen an einem Blatt zuerst `python verbinden.py` starten. Einzelne Blätter melden offene Steuerleitungen, weil diese von anderen Blättern kommen.

## So wird ein Kontakt geschaltet

- **Beim Einschalten ist alles aus.** Feste Widerstände halten alle Schalter offen, bis das Programm sie freigibt.
- **Plus:** Zwei Transistoren gegeneinander je Kontakt. In jedem steckt eine Diode, einer allein würde Strom zurücklassen.
- **3,3 V oder 5 V:** Beides zugleich geht nicht. Sind 5 V an, sperrt ein Transistor die 3,3 V.
- **Strom:** Zuerst höchstens 110 bis 150 mA. Die große Stufe mit rund 0,5 A ist für Module wie den ESP32 und muss eigens eingeschaltet werden.
- **Messen:** Jede der vier Messleitungen erreicht jeden der 32 Kontakte.

Die Schieberegister bekommen 32 Bit. Bit 0 bis 15 schalten Plus (0 = ein, 1 = aus), Bit 16 bis 31 schalten Minus (1 = ein, 0 = aus). Bit 0 ist der erste Ausgang des ersten Bausteins. **Beim Senden kommt deshalb Bit 31 zuerst.**

Plus:

| Kontakt | 3 | 4 | 5 | 7 | 9 | 10 | 17 | 18 | 19 | 21 | 22 | 24 | 25 | 26 | 28 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |

Minus:

| Kontakt | 2 | 3 | 6 | 7 | 8 | 9 | 10 | 16 | 20 | 21 | 22 | 23 | 26 | 27 | 28 | 29 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bit | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 |

## Belege und Bilder

Zu jedem Blatt gibt es einen Bericht mit der Herkunft jedes Bauteils im Ordner `elektronik/nachweis`. Die Datenblätter selbst liegen aus rechtlichen Gründen nicht bei, siehe [DATENBLAETTER.md](../DATENBLAETTER.md).

![Strom](../bilder/probe-strom.png)

![30-V-Wandler](../bilder/probe-wandler30.png)

![Anschlüsse](../bilder/probe-anschluss.png)

![Sockel](../bilder/probe-sockel.png)

![Plus](../bilder/probe-schalter-plus.png)

![Minus](../bilder/probe-schalter-minus.png)

![Messleitungen](../bilder/probe-messweg.png)

![Versorgung des Prüflings](../bilder/probe-pruefling.png)

## Was noch zu beachten ist

- **30-V-Wandler abgeschaltet heißt nicht spannungslos:** Am Ausgang liegen dann noch knapp 5 V aus dem USB an. Der Ausgang darf deshalb nie direkt an die Buchse. Strombegrenzung und Abschaltung kommen in Teil 4.
- Rechnerisch liefert der Wandler höchstens 29,7 V, mit Toleranzen 28,6 bis 30,9 V.
- Der 3,3-V-Regler braucht am Eingang bis zu 1,3 V mehr als am Ausgang. Mit langen, dünnen USB-Kabeln kann das knapp werden: im Versuch messen.
- **Takt für den Messwandler:** kommt nicht vom ESP32, sondern von einem eigenen Taktgeber auf dieser Platine (Teil 4). Ein schneller Takt gehört nicht in das lange Kabel.
- **Display:** Die Reihenfolge der acht Anschlüsse ist eine Annahme und muss zum gekauften Modul passen.
- **Startet der ESP32 mitten in einer Messung neu, bleibt die letzte Schalterstellung kurz bestehen**, mit begrenztem Strom. Das Programm muss als Erstes alles abschalten.
- **Portbausteine:** Beide hängen an derselben Auswahl- und Rückleitung. Das Programm muss zuerst die Adressen einschalten (IOCON.HAEN) und darf erst danach lesen. Im Plan ist die Rückleitung deshalb als abschaltbar gekennzeichnet, abweichend vom KiCad-Symbol.
- **Wechsel von 5 V auf 3,3 V:** erst abschalten und etwa eine halbe Sekunde warten, bis die Spannung abgebaut ist.
- **Strommessung:** `DUT_ROH` und `DUT_V` sind noch nicht verbunden. Dazwischen kommt in Teil 4 der Messwiderstand.
- Bei 0,5 A wird der 3,3-V-Regler mit 0,85 W warm und braucht Kupferfläche.
