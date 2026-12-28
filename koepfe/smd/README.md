# SMD-Kopf mit Schablonen

![SMD-Kopf, links abgehoben, rechts geschlossen](../../bilder/smdkopf.png)

**Entwurf, noch nicht gebaut.** Die weiße Schablone legt das Bauteil richtig hin. Die gelbe drückt seine Beinchen direkt auf vergoldete Flächen der Platine. Durch ihre Fenster bleibt der Aufdruck für die Kamera sichtbar. Federstifte braucht es nicht.

Der Kopf hat unten eine Stiftleiste wie ein 32-poliger IC und steckt im Hebelsockel.

![Platine](../../bilder/smdkopf-platine.png)

## Was hineinpasst

| Platz | Bauteile |
|---|---|
| SOIC | SOIC-8, -14 und -16, schmale Bauform. Kürzere ICs an ein Ende schieben |
| SOT-23 | mit 3, 5 oder 6 Beinen |
| SOT-223 | Spannungsregler, Transistoren |
| SOD-123, MINI (MiniMELF), MELF | Dioden, runde Widerstände |
| 0603, 0805, 1206 | Widerstände, Kondensatoren, LEDs |

Es liegt immer nur **ein** Bauteil im Kopf, deshalb teilen sich Plätze dieselben Sockelpins. BGA und die meisten QFN gehen so nicht, weil ihre Kontakte unter dem Gehäuse liegen.

## Aufbau von unten nach oben

1. zwei Stiftleisten, 16-polig, Reihenabstand 15,24 mm
2. Platine 54 × 40 mm, Kontaktflächen **vergoldet (ENIG)**, ohne Lötpaste
3. weiße Schablone, 0,4 mm dick
4. vier Schrauben M3 aus Stahl mit flachem Kopf, Muttern unten
5. gelbe Schablone mit vier Magneten 6 × 2 mm, die an den Schraubenköpfen haften

Eine Schraube sitzt versetzt, der Deckel passt deshalb nur richtig herum.

## Keine Schaltung

Die Platine verbindet jede Fläche nur 1:1 mit der Leiste. Es gibt deshalb keinen Schaltplan und keinen Beleg-Bericht. Die Zuordnung steht in [belegung.json](belegung.json), die Flächen stammen aus der KiCad-Bibliothek.

## Gerechnet

`python smdkopf.py` prüft, ob alle Beinchen auf ihren Flächen **liegen**, wenn das Bauteil in der Schablone Spiel hat:

| Platz | Spiel ±0,1 mm | ±0,2 mm | ±0,3 mm |
|---|---|---|---|
| SOIC | 99,8 % | 97 % | 91 % |
| SOT-23 | 100 % | 99,5 % | 95 % |
| alle anderen | 100 % | 100 % | 100 % |

Die Toleranzen sind angenommen, nicht gemessen.

## Offen, das zeigt erst der Versuch

- **Druck:** Drückt die gelbe Schablone auf alle Beinchen gleich? Zuerst aus weichem TPU drucken, sonst dünnes Silikon an die Lippen kleben.
- **Magnete:** Reicht ihre Kraft für 16 Beinchen? Zwischen Magnet und Schraubenkopf liegt gut 1 mm. Wenn nicht: stärkere Magnete oder Rändelschrauben.
- **Fenster bei 0603:** Es ist sehr klein, vielleicht sieht die Kamera zu wenig.
- **Hebelsockel:** Passt die Stiftleiste hinein, und bleibt der Hebel frei?

## Dateien

| Datei | Inhalt |
|---|---|
| `smdkopf.py` | alle Maße, Lagerechnung, schreibt die Platine |
| `elektronik/smd.kicad_pcb` | Platine, alle Bahnen auf einer Seite. KiCad-Prüfung: keine Fehler, nichts offen |
| `mechanik/smd.scad` | beide Schablonen und die Beschriftung |
