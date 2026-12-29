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

**Der Code braucht eine zweite Farbe**, sonst ist er für die Kamera kaum zu sehen. Ohne zweite Farbe die Vertiefungen schwarz ausmalen. Ob die Kamera ihn sicher liest, zeigt erst der Versuch. Die Bilder auf dieser Seite zeigen die Deckel noch ohne Code.

## Was hineinpasst

| Deckel klein | Bauteile |
|---|---|
| SOIC | schmale ICs mit 8, 14 und 16 Beinen |
| SOP4 | Optokoppler |
| SOT-23 | mit 3, 5 oder 6 Beinen |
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
2. Platine 54 × 44 mm, zweiseitig, **vergoldet (ENIG)**, ohne Lötpaste
3. fünf Schrauben M3 × 6 aus Stahl mit flachem Kopf, Muttern unten
4. gelber Deckel mit vier Magneten 6 × 2 mm, die an den Schraubenköpfen haften

**Verdrehschutz:** Die fünfte Schraube sitzt oben in der Mitte, nur dort hat der Deckel eine Kerbe. Verkehrt herum schließt er nicht.

![Links Hebel offen, rechts umgelegt mit Deckel](../../bilder/smdkopf-hebel.png)

**Platz für den Hebel:** Links unten ist die Platine ausgespart, damit der Verriegelungshebel des Sockels frei schwenkt. Der Deckel geht darüber. Reihenfolge: Platine einstecken, Hebel umlegen, Bauteil einlegen, Deckel aufsetzen. Die Maße gelten für den 3M 232-1285 aus der KiCad-Bibliothek. Andere Sockel vor dem Bestellen nachmessen, der Wert `HEBEL` in `smdkopf.py` ist verstellbar.

Deckel und Platine stehen hinten in der [Ablage am Gehäuse](../../gehaeuse/README.md).

## Keine Schaltung

Die Platine verbindet jede Fläche nur 1:1 mit der Leiste. Es gibt deshalb keinen Schaltplan und keinen Beleg-Bericht. Welcher Pin einer Bauform an welchem Sockelpin liegt, steht in [belegung.json](belegung.json). Die Flächen stammen aus der KiCad-Bibliothek und sind dort zusammengefasst, wo sich Bauformen überdecken.

## Geprüft, am Modell

- KiCad meldet für die Platine keine Fehler und nichts Offenes.
- Kein Bauteil hat zwei Pins auf derselben Fläche.
- Der Deckel drückt an genau zwei Stellen je Bauteil und berührt die Knie der Beinchen nicht.
- Um 180° gedreht ist er blockiert.

`python smdkopf.py` rechnet, wie oft alle Beinchen auf ihren Flächen **liegen**, je nach Spiel im Deckel:

| Platz | ±0,1 mm | ±0,2 mm | ±0,3 mm |
|---|---|---|---|
| SOIC und SOIC-W | 100 % | 96 % | 88 % |
| SOT-23 | 100 % | 98 % | 91 % |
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
| `smdkopf.py` | alle Maße, Lagerechnung, schreibt die Platine |
| `elektronik/smd.kicad_pcb` | die Platine |
| `mechanik/smd.scad` | Deckel, Ringe, Beschriftung und die Prüfungen |
