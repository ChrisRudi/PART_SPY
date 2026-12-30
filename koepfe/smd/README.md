# SMD-Kopf: eine Platine, zwei Deckel

![Deckel klein und Deckel groß](../../bilder/smdkopf.png)

**Entwurf, noch nicht gebaut.** Bauteil auf seinen Platz legen, gelben Deckel aufsetzen. Der Deckel schiebt es mit schrägen Kanten in die Mitte und drückt seine Füße direkt auf vergoldete Flächen. Durch die Fenster bleibt der Aufdruck für die Kamera sichtbar.

Für andere Bauformen tauscht man nur den Deckel. Die Platine steckt wie ein 32-poliger IC im Hebelsockel.

![Platine, Ober- und Unterseite](../../bilder/smdkopf-platine.png)

## Code für die Kamera

Links und rechts auf jedem Deckel steht derselbe schwarze Code. Der breite Balken zeigt, wo oben ist. Darunter stehen vier Felder für die Nummer und ein Prüffeld. So weiß das Gerät, welcher Deckel liegt, wo jeder Platz ist und was das Display markieren soll.

| Nummer | Deckel |
|---|---|
| 1 | klein |
| 2 | klein, für Kondensatoren |
| 3 | groß |
| 4 | groß, für Kondensatoren |

Die Nummern ab 5 sind für [andere Köpfe](../../gehaeuse/README.md#so-erkennt-das-gerät-den-kopf) vorgesehen.

**Der Code braucht eine zweite Farbe**, sonst ist er für die Kamera kaum zu sehen. Ohne zweite Farbe die Vertiefungen schwarz ausmalen. Ob die Kamera ihn sicher liest, zeigt erst der Versuch.

## Was hineinpasst

| Deckel klein | Bauteile |
|---|---|
| SOIC | schmale ICs mit 8, 14 und 16 Beinen |
| SOP4 | Optokoppler |
| SOT-23 | mit 3, 5 oder 6 Beinen |
| 36V | SOT-23 mit 3 Beinen an Kontakt 1 bis 3, für Transistoren bis rund 36 V. Bis 5 V geht jeder SOT-23-Platz |
| SOT-223 | Spannungsregler, Transistoren |
| SOD-123, MINI (MiniMELF), MELF | Dioden, runde Widerstände |
| 0603, 0805, 1206 | Widerstände, Kondensatoren, LEDs |

| Deckel groß | Bauteile |
|---|---|
| SOIC-W | breite ICs mit 16 bis 28 Beinen |
| DPAK (TO-252) | Leistungstransistoren, Regler |
| SOT89 | Regler, Transistoren |
| SMA, SMB, SMC | Dioden, Schutzdioden |
| 5050 | LEDs wie WS2812B |
| 3528 | Tantal-Kondensator Bauform B, LEDs |
| 1210, 2512 | große Widerstände |

Kürzere ICs an ein Ende des Fensters schieben. Es liegt immer nur **ein** Bauteil im Kopf. Deshalb teilen sich mehrere Bauformen dieselben Flächen und Sockelpins.

## Was noch nicht geht

| Bauform | Grund |
|---|---|
| TSSOP, SSOP, MSOP, SOT-363 | Teilung 0,65 mm oder feiner, trifft rechnerisch zu selten |
| BGA, die meisten QFN | Kontakte unter dem Gehäuse, brauchen einen gefederten Sockel |
| ESP-Module zum Auflöten | zu groß, ginge mit einem eigenen Kopf |

## Drucken

Die Dateien liegen in [druck](druck/) richtig herum für den Drucker, ohne Stützen.

| Datei | Material | Hinweis |
|---|---|---|
| `deckel-klein.stl`, `deckel-gross.stl` | weiches TPU | feine Schichten, 0,1 mm |
| `deckel-…-kondensatoren.stl` | weiches TPU | Kondensatoren sind höher als Widerstände derselben Größe |
| `deckel-…-schrift.stl` | zweite Farbe | Schrift und Code, sonst nur vertieft |
| `magnetringe.stl` | PLA oder PETG | vier Ringe je Deckel, aufkleben, Magnete hinein |

**Erster Versuch ohne Platine:** Deckel drucken, umdrehen, echte Bauteile in die Taschen legen. Passen sie, und ist der Aufdruck lesbar?

## Aufbau von unten nach oben

1. zwei Stiftleisten, 16-polig, Reihenabstand 15,24 mm
2. Platine 54 × 44 mm, vier Lagen, **vergoldet (ENIG)**. Die Bauteilplätze bekommen keine Lötpaste, nur die USB-C-Teile vorn
3. fünf Schrauben M3 × 6 aus Stahl mit flachem Kopf, Muttern unten
4. gelber Deckel mit vier Magneten 6 × 2 mm, die an den Schraubenköpfen haften

**Verdrehschutz:** Die fünfte Schraube sitzt oben in der Mitte, nur dort hat der Deckel eine Kerbe. Verkehrt herum schließt er nicht.

![Links Hebel offen, rechts umgelegt mit Deckel](../../bilder/smdkopf-hebel.png)

**Platz für den Hebel:** Links unten ist die Platine ausgespart, damit der Verriegelungshebel des Sockels frei schwenkt. Der Deckel geht darüber. Reihenfolge: Platine einstecken, Hebel umlegen, Bauteil einlegen, Deckel aufsetzen. Die Maße gelten für den 3M 232-1285 aus der KiCad-Bibliothek. Andere Sockel vor dem Bestellen nachmessen, der Wert `HEBEL` in `smdkopf.py` ist verstellbar.

Deckel und Platine stehen hinten in der [Ablage am Gehäuse](../../gehaeuse/README.md).

## USB-C-Kabel und Netzteile prüfen

An der Vorderkante sitzen zwei USB-C-Buchsen, dazwischen der Baustein FUSB302B. Der gelbe Deckel hat dort Ausschnitte und wird zum USB-Test abgenommen.

**Kraft beim Stecken:** Ein USB-C-Stecker braucht laut Herstellerangaben bis zu 20 N. Die fünf Schrauben stehen unten vor und greifen in Löcher der gelben Platte am Gehäuse. Sie nehmen die Kraft auf, bevor sie an den Kontakten im Sockel zieht: Die Löcher haben 0,25 mm Spiel, der Sockel 0,35 mm. Gerechnet, noch nicht erprobt. Deshalb **M3 × 6** nehmen, kürzere greifen kaum ein.

| Prüfung | Buchse |
|---|---|
| Kabel: fehlende oder vertauschte Adern, Kurzschluss, Widerstand von Plus und Masse | beide Enden einstecken |
| Kabel: Chip im Stecker auslesen (3 A oder 5 A) | rechts (USB 1) |
| Netzteil: angebotene Stufen, Spannung bis 20 V | rechts (USB 1) |

**Nicht prüfbar:** die schnellen Adern für 10 oder 40 Gbit/s (die Buchse hat nur 16 Kontakte) und ein Netzteil unter Last.

**Regeln für die Software**, denn die Kontakte sind mit den SMD-Plätzen geteilt:

1. Erst erkennen: Haben Kontakt 32 und 31 Verbindung, steckt ein Kabel in beiden Buchsen. Liegt an Kontakt 1 Spannung, steckt ein Netzteil.
2. Die Kamera bestätigt: Kabel da, kein SMD-Bauteil auf der Platte.
3. Kontakt 32 auf Masse, dann 3,3 V an Kontakt 30. Vorher nie, sonst misst man den Baustein mit.
4. **Vor jeder Stufe über 5 V** die Trennschalter von Kontakt 1 und 2 öffnen. Die Spannung liest das Gerät über den Teiler dieser Kontakte.
5. Höchstens 20 V anfordern.
6. Bei SMD-Bauteilen bleibt Kontakt 32 offen. Zwischen Kontakt 30, 14 und 16 liegen dann noch die zwei 4,7-kΩ-Widerstände, das betrifft nur breite ICs.

Der Baustein spricht I²C bei 100 kHz über die schnellen Leitungen. Mit 5,1 kΩ und geschätzten 200 pF steigt das Signal in knapp 0,9 µs, erlaubt ist 1 µs.

## Keine weitere Schaltung

Die übrige Platine verbindet jede Fläche nur 1:1 mit der Leiste. Es gibt deshalb keinen Schaltplan. Die Leitungen für USB-C stehen als Tabelle in `smdkopf.py` (`USB_TEILE`), die Werte stammen aus dem [Datenblatt des FUSB302B](https://www.onsemi.com/download/data-sheet/pdf/fusb302b-d.pdf), S. 13 und 30. Welcher Pin einer Bauform an welchem Sockelpin liegt, steht in [belegung.json](belegung.json). Die Flächen stammen aus der KiCad-Bibliothek und sind dort zusammengefasst, wo sich Bauformen überdecken.

## Geprüft, am Modell

- KiCad meldet für die Platine keine Fehler und nichts Offenes.
- Kein Bauteil hat zwei Pins auf derselben Fläche.
- Der Deckel drückt an genau zwei Stellen je Bauteil und berührt die Knie der Beinchen nicht.
- Um 180° gedreht ist er blockiert.

`python smdkopf.py` rechnet, wie oft alle Beinchen auf ihren Flächen **liegen**, je nach Spiel im Deckel:

| Platz | ±0,1 mm | ±0,2 mm | ±0,3 mm |
|---|---|---|---|
| SOIC und SOIC-W | 100 % | 96 % | 88 % |
| SOT-23, auch der Platz 36V | 100 % | 98 % | 91 % |
| SOP4 | 99,7 % | 93 % | 86 % |
| alle anderen | 100 % | 100 % | 100 % |

Die Toleranzen sind angenommen, nicht gemessen. Verkantet sich ein Bauteil beim Aufsetzen, zeigt die Rechnung das nicht.

## Offen, das zeigt erst der Versuch

- **Zentrieren:** Rutschen 0603, 0805 und SOT-23 von selbst in ihre Tasche? Wenn nicht, kommt eine dünne Einlegeschablone darunter.
- **Druck:** Drückt der Deckel auf alle Beinchen gleich?
- **Magnete:** Reicht ihre Kraft bei 28 Beinchen? Sonst stärkere Magnete oder Rändelschrauben.
- **Höhe:** Kondensatoren einer Größe sind verschieden hoch. Reicht ein eigener Deckel?
- **Fenster bei 0603:** Es ist sehr klein, vielleicht sieht die Kamera zu wenig.
- **Hebelsockel:** Passt die Stiftleiste hinein, und bleibt der Hebel auch beim gekauften Modell frei?

## Dateien

| Datei | Inhalt |
|---|---|
| `smdkopf.py` | alle Maße, Lagerechnung, schreibt die Platine; danach `python probe/verlegen.py smd` für die Leiterbahnen |
| `elektronik/smd.kicad_pcb` | die Platine |
| `mechanik/smd.scad` | Deckel, Ringe, Beschriftung und die Prüfungen |
