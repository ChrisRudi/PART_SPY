# Bestelldateien

Stand: 29.12.2026. Alles aus einer Tafel, 160 × 100 mm, 4 Lagen, nur oben bestückt. KiCad meldet keine Fehler und keine offenen Verbindungen. **Gebaut oder gemessen ist noch nichts.**

| Datei | Wofür |
|---|---|
| `bestellung/part_spy-gerber.zip` | Leiterplatte (Gerber und Bohrdaten) |
| `bestellung/part_spy-stueckliste.csv` | Stückliste: 293 Teile, 56 Sorten, mit JLCPCB-Nummern |
| `bestellung/part_spy-bestueckung.csv` | Lage und Drehung jedes Teils |
| `nutzen.kicad_pcb` | die Tafel in KiCad |

Nach einer Änderung an einer Platine: `python nutzen.py` baut alles neu. Bei Fehlern werden keine Dateien geschrieben.

**Rechts bleibt ein leeres Reststück** mit dem Schriftzug, es hält die zwei Seitenlichter und wird weggebrochen.

## Bei JLCPCB bestellen

1. Gerber hochladen: 4 Lagen, 1,6 mm, 5 Stück. Verschiedene Entwürfe in der Tafel („Different Design“): **4** (Hauptplatine, Kopfplatine, Seitenlicht, SMD-Adapter).
2. Oberfläche **ENIG** (vergoldet), weil der SMD-Adapter blanke Kontaktflächen hat.
3. Bestückung: oben, **2 Stück** (weniger geht nicht). Stückliste und Bestückung hochladen.
4. **Drehung jedes Bausteins in der Vorschau prüfen.** KiCad und JLCPCB zählen die Drehung bei manchen Gehäusen verschieden. Punkt 1 muss auf der Markierung der Platine liegen, bei Dioden und dem Tantalkondensator der Strich.
5. Maße der Nachbau-Stecker mit dem Footprint vergleichen: USB-C C2765186, Flachkabel C262669 und C262671, Lichtstecker C51940130.

`J3` und `J8` (Buchsenleisten) und `SW1` (zwei Drähte zur Taste) fehlen mit Absicht, sie werden selbst eingelötet. Auch die Lötbrücken `KJP1` und `KJP2` bleiben offen, siehe [Kopfplatine](../kamerakopf/README.md#welche-kamera).

## Vor dem Bestellen

- **Hebelsockel und Display zuerst kaufen und messen**, danach das Gehäuse zur Probe drucken. Beides bestimmt, ob die Platine passt.
- Eine erfahrene Person sollte 30-V-Wandler, Messteil und Stromwege ansehen, siehe [probe/README.md](../probe/README.md).
- Die Antennenfläche des ESP32 war bis 29.12.2026 mit Masse gefüllt. Das ist behoben; in den Gerber-Dateien muss rechts am ESP32 alles frei sein.
