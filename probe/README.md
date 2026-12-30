# Hauptplatine

**Schaltplan und Platine für KiCad 11 sind vollständig gezeichnet: 356 Bauteile auf einer Seite, alle Leiterbahnen verlegt, KiCad meldet keine Fehler. Nichts ist gebaut oder gemessen.**

![Animation: Bauteile, vier Kupferlagen und zwölf Funktionsgruppen](../bilder/platine.webp)

**[Video in Full HD herunterladen](https://github.com/ChrisRudi/PART_SPY/raw/main/bilder/platine.mp4)**, knapp eineinhalb Minuten: alle Bauteile, die vier Kupferlagen und zwölf Funktionsgruppen. Neu schreiben: `py -3.12 film_platine.py`. Die Seitenlicht-Stecker sind darin nur Kästen, und die USB-C-Buchse ist ein ähnliches Modell.

![Tafel mit Hauptplatine und SMD-Adapter](../bilder/europlatine.png)

**Hauptplatine und SMD-Adapter (vorn links) kommen aus einer Tafel,** 124,5 × 100 mm. Kamera, ESP32 und Lichter werden fertig gekauft und über das Flachkabel angeschlossen, siehe [Bestelldateien](../fertigung/LIESMICH.md#verbindung-zum-kameraboard). Die [Kopfplatine](../kamerakopf/README.md) und die [Seitenlichter](../seitenlicht/README.md) bleiben als Entwurf erhalten. Die weißen Schlitze sind Trennfugen, an den Stegen wird gebrochen. Die Hauptplatine ist nur auf der Oberseite bestückt, das hält die Fertigung günstig.

![Leiterbahnen](../bilder/leiterbahnen.png)

Rot ist die Oberseite, orange die 5-V-Lage, blau die Unterseite. Die vierte Lage ist durchgehend Masse und hier nicht gezeigt.

## Wie die Platine entsteht

1. `python platzieren.py` setzt die Bauteile. Die Plätze stehen in `plaetze.json`. Mit `ruecken` werden sie neu gerechnet, auf kurze Wege und mit den Kondensatoren nahe an ihrem Baustein.
2. `python verlegen.py haupt 520 700` zieht die Leiterbahnen, das dauert rund 15 Minuten. Mehrere Versuche mit anderem Zufallsstart (`SAAT`) lohnen sich, nicht jeder wird fertig. Nötig ist der Ordner des KiCad-Servers MINT KiCad11, dessen Verleger die Grundlage ist.
3. KiCad prüft Abstände, Verbindungen und den Vergleich mit dem Schaltplan.

Fertige Platinen werden nicht überschrieben. Für einen Neuanfang zuerst die Datei `.kicad_pcb` löschen.

`verleger.py` kennt nur Rechenraster und Netze und ist deshalb für andere Platinen verwendbar.

**Regeln:** Bahnen ab 0,12 mm, Abstände ab 0,13 mm (die anderen Platinen 0,15 mm), Durchkontaktierungen 0,45 mm mit 0,3-mm-Bohrung. JLCPCB fertigt vier Lagen ab 0,09 mm, siehe [Fertigungsgrenzen](https://jlcpcb.com/capabilities/pcb-capabilities) (gelesen am 29.12.2026).

**Vor dem Bestellen ansehen:** Die Bahnen hat ein Programm gezogen, kein Mensch. Eine erfahrene Person sollte den 36-V-Teil, den Messteil und die Stromwege prüfen. Die 5-V-Lage teilen sich Fläche und Signale.

## Stand der Schaltpläne

| Teil | Blatt | Stand |
|---|---|---|
| 1 Strom aus USB-C, 3,3 V | [strom.kicad_sch](elektronik/strom.kicad_sch) | gezeichnet, KiCad meldet keine Fehler |
| 1b Spannung bis 36 V | [wandler30.kicad_sch](elektronik/wandler30.kicad_sch) | gezeichnet |
| 2 ESP32 und Kamera | gekauftes Kameraboard, Entwurf als eigene [Kopfplatine](../kamerakopf/README.md) | bestellt, noch nicht geprüft |
| 2b Anschlüsse für Kamerakopf, Display, Taste und Licht | [anschluss.kicad_sch](elektronik/anschluss.kicad_sch) | gezeichnet |
| 3a Hebelsockel und Schutz | [sockel.kicad_sch](elektronik/sockel.kicad_sch) | gezeichnet |
| 3b Plus an 16 Kontakte | [schalter-plus.kicad_sch](elektronik/schalter-plus.kicad_sch) | gezeichnet |
| 3c Minus an 16 Kontakte, zwei weitere (30 und 32) im Blatt 4e | [schalter-minus.kicad_sch](elektronik/schalter-minus.kicad_sch) | gezeichnet |
| 3d vier Messleitungen auf jeden Kontakt | [messweg.kicad_sch](elektronik/messweg.kicad_sch) | gezeichnet |
| 3e Versorgung des Prüflings | [pruefling.kicad_sch](elektronik/pruefling.kicad_sch) | gezeichnet |
| 4a Messteil | [messteil.kicad_sch](elektronik/messteil.kicad_sch) | gezeichnet |
| 4b Strombegrenzung bis 36 V, Entladung | [hochspannung.kicad_sch](elektronik/hochspannung.kicad_sch) | gezeichnet |
| 4c Kontakte 1 bis 4: hohe Spannung, Trennschalter, Senke für PNP | [kontakte.kicad_sch](elektronik/kontakte.kicad_sch) | gezeichnet |
| 4d digitale Kontakte, Summer, Wächter | [digital.kicad_sch](elektronik/digital.kicad_sch) | gezeichnet |
| 4e Rückkopplung für OPVs, schnelle Leitungen, Selbsttest, Temperatur | [zusatz.kicad_sch](elektronik/zusatz.kicad_sch) | gezeichnet |

**Alles zusammen:** [probe.kicad_sch](elektronik/probe.kicad_sch) verbindet alle 13 Blätter, 356 Bauteile. KiCad meldet dort keine Fehler. `python pruefen.py` prüft zusätzlich jeden der 32 Kontakte, das Messteil, die hohe Spannung und die Zusätze in der Netzliste. `python messplan.py NETZLISTE` (Aufruf steht im Kopf der Datei) zählt, welche Messung in welcher Lage im Sockel geht. Nach Änderungen an einem Blatt zuerst `python verbinden.py` starten. Einzelne Blätter melden offene Steuerleitungen, weil diese von anderen Blättern kommen.

## So wird ein Kontakt geschaltet

- **Beim Einschalten ist alles aus.** Feste Widerstände halten alle Schalter offen, bis das Programm sie freigibt.
- **Plus:** Zwei Transistoren gegeneinander je Kontakt. In jedem steckt eine Diode, einer allein würde Strom zurücklassen.
- **3,3 V oder 5 V:** Beides zugleich geht nicht. Sind 5 V an, sperrt ein Transistor die 3,3 V.
- **Strom:** Zuerst höchstens 110 bis 150 mA. Die große Stufe mit rund 0,5 A ist für Module wie den ESP32 und muss eigens eingeschaltet werden.
- **Messen:** Jede der vier Messleitungen erreicht jeden der 32 Kontakte.

Die Schieberegister bekommen 64 Bit. Bit 0 bis 15 schalten Plus (0 = ein, 1 = aus), Bit 16 bis 31 schalten Minus (1 = ein, 0 = aus). Bit 32 bis 35 wählen die Messstelle, Bit 36 bis 38 den Messbereich. Bit 0 ist der erste Ausgang des ersten Bausteins. **Beim Senden kommt deshalb Bit 63 zuerst.**

Plus:

| Kontakt | 3 | 4 | 5 | 7 | 9 | 10 | 17 | 18 | 19 | 21 | 22 | 24 | 25 | 26 | 28 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |

Minus:

| Kontakt | 2 | 3 | 6 | 7 | 8 | 9 | 10 | 16 | 20 | 21 | 22 | 23 | 26 | 27 | 28 | 29 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bit | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | 28 | 29 | 30 | 31 |

Die weiteren Bits:

| Bit | Aufgabe |
|---|---|
| 39, 55 | Minus an Kontakt 32 und 30 |
| 40 bis 43 | hohe Spannung an Kontakt 1 bis 4 |
| 44 bis 47 | Trennschalter der Kontakte 1 bis 4 |
| 48 bis 50 | Senke an Kontakt 1 bis 3, für PNP-Transistoren |
| 51 bis 53 | Verstärkung 11, 101, 1001 |
| 54 | Referenzwiderstand 1 kΩ für den Selbsttest |
| 56, 57 | Rückkopplung 1 kΩ und 100 kΩ |
| 58, 59 | schnelle Leitung 1 und 2 an Messleitung D und C |
| 60, 61 | hohe Spannung zuschalten, Teiler |
| 62 | digitale Kontakte mit 3,3 V statt 5 V |
| 63 | frei |

## So wird gemessen

| Aufgabe | Schaltung |
|---|---|
| Prüfsignal | 0 bis 4,1 V über 200 Ω, also nie mehr als 25 mA |
| Basis eines Transistors | zweite Spannung über 10 kΩ auf Messleitung D |
| Spannung am Bauteil | zwischen den Messleitungen C und D, ohne die Leitungen und Schalter mitzumessen |
| Strom | im Rückweg über 100 Ω, 3,3 kΩ oder 100 kΩ, je nach Bereich |
| Strom über etwa 4 mA | auf der Hinseite über die 200 Ω. Im Rückweg verfälscht der Analogschalter dann den Wert (Hinweis im Datenblatt) |
| Stromaufnahme eines ICs | INA219 über 0,1 Ω |
| Prüfspitzen | zwei Buchsen an den Messleitungen A und B, direkt auf die Platine geschraubt. Die Kabel werden dabei mitgemessen. Kleine Widerstände und Transistoren deshalb in den Sockel |

Messstelle für den zweiten Kanal (Bit 32 = niedrigste Stelle): 0 Rückweg B, 1 Hinweg A, 2 Leitung C, 3 Leitung D, 4 die hohe Spannung, 5 ihr Strom, 6 Versorgung des Prüflings, 7 die 3,3 V, 8 Nullpunkt, 9 Prüfsignal vor den 200 Ω, 10 zweite Prüfspannung, 11 bis 14 Spannung an Kontakt 1 bis 4, 15 Temperatur.

**Genauigkeit:** Die Widerstände brauchen einen Abgleich je Gerät. Das Verhältnis zählt, deshalb ist keine eigene Referenz nötig. Über etwa 1 MΩ wird es wegen der Leckströme ungenau.

## Belege und Bilder

Zu jedem Blatt gibt es einen Bericht mit der Herkunft jedes Bauteils im Ordner `elektronik/nachweis`. Die Datenblätter selbst liegen aus rechtlichen Gründen nicht bei, siehe [DATENBLAETTER.md](../DATENBLAETTER.md).

![Strom](../bilder/probe-strom.png)

![Wandler bis 36 V](../bilder/probe-wandler30.png)

![Anschlüsse](../bilder/probe-anschluss.png)

![Sockel](../bilder/probe-sockel.png)

![Plus](../bilder/probe-schalter-plus.png)

![Minus](../bilder/probe-schalter-minus.png)

![Messleitungen](../bilder/probe-messweg.png)

![Versorgung des Prüflings](../bilder/probe-pruefling.png)

![Messteil](../bilder/probe-messteil.png)

![Strombegrenzung bis 36 V](../bilder/probe-hochspannung.png)

![Kontakte 1 bis 4](../bilder/probe-kontakte.png)

![Digitale Kontakte und Wächter](../bilder/probe-digital.png)

![Rückkopplung, schnelle Leitungen, Selbsttest](../bilder/probe-zusatz.png)

## Was noch zu beachten ist

- **Vor dem Bestellen** den [Teil bis 36 V durchsehen lassen](DURCHSICHT-36V.md). Dort steht, was schon geändert ist und was noch offen ist.
- **Hohe Spannung:** Ein eigener Strombegrenzer schaltet dem Wandler die 5 V ganz ab. Ein Transistor regelt den Strom **vor** den Kontakten auf höchstens etwa 20 mA. Beide sind beim Einschalten aus. Nach dem Abschalten entlädt ein Widerstand den Ausgang in rund 17 ms (gerechnet).
- **Die zwei Messbuchsen** sitzen in den Seitenwänden des Gehäuses. Je ein Draht führt zum Kupferring auf der Platine und wird dort angelötet.
- **Taste:** `SW1` ist nur noch ein Anschluss für zwei Drähte, die Taste sitzt im Gehäusedeckel.
- **Buchsen:** Gezeichnet nach den Maßen der Electro-PJP 3265, berührungsgeschützt. Bei Reichelt 1,99 € je Stück (29.12.2026).
- Rechnerisch liefert der Wandler höchstens 35,6 V, mit Toleranzen bis 37,1 V. Erlaubt sind 38 V.
- **Lötbrücke `JP1`** trennt den Wandler für die erste Inbetriebnahme ab. Messpunkte: `TP1` hohe Spannung, `TP2` Hilfsspannung der Trennschalter, `TP3` Versorgung der digitalen Kontakte.
- **Reservestecker `J16` nicht einlöten:** Eine Buchsenleiste stößt um rund 0,2 mm am Gehäuse an. Bei Bedarf Drähte direkt einlöten.
- **Summer an `J17`:** ein fertiger 5-V-Summer mit zwei Drähten. Passend zum Gehäuse: 12 mm Durchmesser, 9,5 mm hoch, zum Beispiel TMB12A05. Er rastet hinten rechts im Oberteil zwischen vier Federn ein, die Drähte sind rund 10 cm lang.
- Der 3,3-V-Regler braucht am Eingang bis zu 1,3 V mehr als am Ausgang. Mit langen, dünnen USB-Kabeln kann das knapp werden: im Versuch messen.
- **Takt für den Messwandler:** kommt mit 8 MHz vom ESP32 durch das Flachkabel, im Datenblatt so vorgesehen. Im Versuch prüfen, ob er sauber ankommt. Während einer Messung das Licht nicht umschalten.
- **Display:** Die Reihenfolge der acht Anschlüsse an `J3` passt zu vielen einfachen Modulen, beim Waveshare-Modul ist sie anders. Die Drähte einzeln nach Beschriftung anschließen.
- **Startet der ESP32 mitten in einer Messung neu, bleibt die letzte Schalterstellung kurz bestehen**, mit begrenztem Strom. Das Programm muss als Erstes alles abschalten.
- **Portbausteine:** Alle vier hängen an derselben Auswahl- und Rückleitung. Das Programm muss zuerst die Adressen einschalten (IOCON.HAEN) und darf erst danach lesen. Im Plan ist die Rückleitung deshalb als abschaltbar gekennzeichnet, abweichend vom KiCad-Symbol.
- **Wechsel von 5 V auf 3,3 V:** erst abschalten und etwa eine halbe Sekunde warten, bis die Spannung abgebaut ist.
- Bei 0,5 A wird der 3,3-V-Regler mit 0,85 W warm und braucht Kupferfläche.
