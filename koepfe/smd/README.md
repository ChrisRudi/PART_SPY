# SMD-Köpfe mit Schablonen

![Kleiner und großer SMD-Kopf](../../bilder/smdkopf.png)

**Entwurf, noch nicht gebaut.** Die weiße Schablone legt das Bauteil richtig hin. Die gelbe drückt seine Beinchen direkt auf vergoldete Flächen der Platine. Durch ihre Fenster bleibt der Aufdruck für die Kamera sichtbar.

Jeder Kopf hat unten eine Stiftleiste wie ein 32-poliger IC und steckt im Hebelsockel.

![Platinen](../../bilder/smdkopf-platine.png)

## Was hineinpasst

| Kopf klein | Bauteile |
|---|---|
| SOIC | schmale ICs mit 8, 14 und 16 Beinen |
| SOT-23 | mit 3, 5 oder 6 Beinen |
| SOT-223 | Spannungsregler, Transistoren |
| SOD-123, MINI (MiniMELF), MELF | Dioden, runde Widerstände |
| 0603, 0805, 1206 | Widerstände, Kondensatoren, LEDs |

| Kopf groß | Bauteile |
|---|---|
| SOIC-W | breite ICs mit 16 bis 28 Beinen |
| DPAK (TO-252) | Leistungstransistoren, Regler |
| SOT89 | Regler, Transistoren |
| SOP4 | Optokoppler |
| SMA, SMB, SMC | Dioden, Schutzdioden |
| 5050 | LEDs wie WS2812B |
| 3528 | Tantal-Kondensator Bauform B, LEDs |
| 1210, 2512 | große Widerstände |

Kürzere ICs an ein Ende der Öffnung schieben. Es liegt immer nur **ein** Bauteil im Kopf, deshalb teilen sich Plätze dieselben Sockelpins.

## Was noch nicht geht

| Bauform | Grund |
|---|---|
| TSSOP, SSOP, MSOP-8, SOT-363 | Teilung 0,65 mm. Bei 0,1 mm Spiel treffen rechnerisch nur 82 bis 93 % |
| MSOP-10, SOT-563 | Teilung 0,5 mm, nur 72 bis 77 % |
| BGA, die meisten QFN | Kontakte unter dem Gehäuse, brauchen einen gefederten Sockel |

**ESP-Module zum Auflöten** wie ESP-12 oder ESP32-WROOM haben Kontakte am Rand und treffen rechnerisch zu 98 bis 100 %. Dafür wäre ein eigener Kopf nötig, weil sie zu groß für diesen sind.

## Drucken

Die Dateien liegen in [druck](druck/) richtig herum für den Drucker.

| Datei | Material | Hinweis |
|---|---|---|
| `…-unten.stl` | PLA oder PETG | 0,4 mm dick, zwei Schichten zu 0,2 mm, dazu der Zapfen |
| `…-oben.stl` | weiches TPU | für ICs, Dioden, Widerstände |
| `…-oben-kondensatoren.stl` | weiches TPU | Kondensatoren sind höher als Widerstände derselben Größe |
| `…-schrift.stl` | zweite Farbe, optional | sonst bleibt die Schrift vertieft |
| `magnetringe.stl` | PLA oder PETG | vier Ringe, auf den Deckel kleben, Magnete hinein |

**Erster Versuch ohne Platine:** Schablonen drucken, echte Bauteile einlegen, prüfen, ob sie passen und der Aufdruck lesbar bleibt.

## Aufbau von unten nach oben

1. zwei Stiftleisten, 16-polig, Reihenabstand 15,24 mm
2. Platine 54 × 44 mm, Kontaktflächen **vergoldet (ENIG)**, ohne Lötpaste
3. weiße Schablone
4. vier Schrauben M3 aus Stahl mit flachem Kopf, Muttern unten
5. gelbe Schablone mit vier Magneten 6 × 2 mm, die an den Schraubenköpfen haften

**Verdrehschutz:** Links in der Mitte hat die weiße Schablone einen Zapfen, der gelbe Deckel dort eine Kerbe. Verkehrt herum schließt er nicht. Die Magnete sitzen symmetrisch.

![Links Hebel offen, rechts umgelegt mit Deckel](../../bilder/smdkopf-hebel.png)

**Platz für den Hebel:** Links unten sind Platine und weiße Schablone ausgespart, damit der Verriegelungshebel des Sockels frei schwenkt. Der gelbe Deckel geht als volles Rechteck darüber. Reihenfolge: Kopf einstecken, Hebel umlegen, Bauteil einlegen, Deckel aufsetzen. Die Maße gelten für den 3M 232-1285 aus der KiCad-Bibliothek. Andere Sockel vor dem Bestellen nachmessen, der Wert `HEBEL` in `smdkopf.py` ist verstellbar. Zur Aufbewahrung stehen die Köpfe hinten in der [Ablage am Gehäuse](../../gehaeuse/README.md).

## Keine Schaltung

Die Platinen verbinden jede Fläche nur 1:1 mit der Leiste. Es gibt deshalb keinen Schaltplan und keinen Beleg-Bericht. Die Zuordnung steht in [belegung.json](belegung.json), die Flächen stammen aus der KiCad-Bibliothek.

## Gerechnet

`python smdkopf.py` prüft, ob alle Beinchen auf ihren Flächen **liegen**, wenn das Bauteil in der Schablone Spiel hat:

| Platz | Spiel ±0,1 mm | ±0,2 mm | ±0,3 mm |
|---|---|---|---|
| SOIC und SOIC-W | 100 % | 98 % | 90 % |
| SOT-23 | 100 % | 99,5 % | 95 % |
| SOP4 | 100 % | 95 % | 89 % |
| alle anderen | 100 % | 100 % | 100 % |

Die Toleranzen sind angenommen, nicht gemessen.

## Offen, das zeigt erst der Versuch

- **Druck:** Drückt die gelbe Schablone auf alle Beinchen gleich? Sonst dünnes Silikon an die Lippen kleben.
- **Magnete:** Reicht ihre Kraft, besonders bei 28 Beinchen? Zwischen Magnet und Schraubenkopf liegt gut 1 mm. Wenn nicht: stärkere Magnete oder Rändelschrauben.
- **Höhe:** Kondensatoren einer Größe sind verschieden hoch. Reicht ein zweiter Deckel?
- **Fenster bei 0603:** Es ist sehr klein, vielleicht sieht die Kamera zu wenig.
- **Hebelsockel:** Passt die Stiftleiste hinein, und bleibt der Hebel auch beim gekauften Modell frei?

## Dateien

| Datei | Inhalt |
|---|---|
| `smdkopf.py` | alle Maße, Lagerechnung, schreibt beide Platinen |
| `elektronik/klein.kicad_pcb` | alle Bahnen auf einer Seite |
| `elektronik/gross.kicad_pcb` | zweiseitig |
| `mechanik/smd.scad` | Schablonen, Ringe, Beschriftung |

Die KiCad-Prüfung meldet für beide Platinen keine Fehler und nichts Offenes.
