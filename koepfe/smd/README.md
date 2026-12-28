# SMD-Kopf

![SMD-Kopf](../../bilder/smdkopf.png)

**Entwurf, noch nicht gebaut.** Bauteil in den passenden Platz legen, mit dem Andrücker festhalten, messen. Der Kopf hat unten eine Stiftleiste wie ein 32-poliger IC und steckt direkt im Hebelsockel.

![Platine](../../bilder/smdkopf-platine.png)

## Aufbau von unten nach oben

1. zwei Stiftleisten, 16-polig, Reihenabstand 15,24 mm
2. Platine: hier werden die Federstifte P50 verlötet
3. vier Abstandhalter, 8 mm
4. zweite, gleiche Platine: hält die Stifte gerade, wird nicht verlötet
5. gelbe Auflage aus dem 3D-Drucker mit Anschlägen, vier Schrauben M2

Für einen Kopf braucht man **zwei gleiche Platinen** und 15 Federstifte. Alle Bahnen liegen auf einer Seite.

## Keine Schaltung

Die Platine verbindet jeden Stift nur 1:1 mit der Leiste. Es gibt deshalb keinen Schaltplan und keinen Beleg-Bericht. Welcher Stift an welchem Sockelpin liegt, steht in [belegung.json](belegung.json).

## Wie sicher treffen die Stifte?

`python smdkopf.py` rechnet zufällige Fehler von Bauteil, Bohrung und Stift durch. So oft treffen beim ersten Einlegen alle Stifte:

| Platz | Anschlag auf 0,05 mm genau | auf 0,12 mm genau |
|---|---|---|
| 0805, 1206, SOT-223 | über 99 % | 96 bis 99 % |
| SOD-123 | 99 % | 91 % |
| SOT-23 | 91 % | 67 % |
| 0603 | 75 % | 55 % |

Das ist eine Rechnung mit angenommenen Toleranzen, keine Messung. Das Ziel von 98 % erreichen **0603 und SOT-23 so noch nicht**. Die Auflage lässt sich beim Zusammenbau einmal verschieben, das gleicht einen Teil der Fehler aus. Entscheiden muss der Versuch.

**SOIC-8 ist nicht dabei:** Die Rechnung ergab nur 17 bis 36 %. Dafür gibt es fertige Adapter mit Klappsockel.

## Vor dem Bestellen

- [ ] Federstifte kaufen und messen: Durchmesser (0,68 mm erwartet) und Länge. Angebote nennen 16 bis 16,55 mm
- [ ] Prüfen, ob die Stiftleiste in den gekauften Hebelsockel passt und der Hebel frei bleibt
- [ ] Papierausdruck 1:1 mit echten Bauteilen vergleichen

## Dateien

| Datei | Inhalt |
|---|---|
| `smdkopf.py` | alle Maße, Trefferrechnung, schreibt die Platine |
| `elektronik/smd.kicad_pcb` | Platine 54 × 36 mm. KiCad-Prüfung: keine Fehler, nichts offen |
| `mechanik/smd.scad` | Auflage, Abstandhalter, Andrücker |

Bohrung und Lötaugen halten die [Grenzen von JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities) ein.
