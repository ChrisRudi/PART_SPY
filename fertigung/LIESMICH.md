# Bestelldateien

Stand: 30.12.2026. Alles aus einer Tafel, 160 × 100 mm, 4 Lagen, nur oben bestückt. KiCad meldet keine Fehler und keine offenen Verbindungen. **Gebaut oder gemessen ist noch nichts.**

| Datei | Wofür |
|---|---|
| `bestellung/part_spy-gerber.zip` | Leiterplatte (Gerber und Bohrdaten) |
| `bestellung/part_spy-stueckliste.csv` | Stückliste: 419 Teile, 88 Sorten, mit JLCPCB-Nummern |
| `bestellung/part_spy-bestueckung.csv` | Lage und Drehung jedes Teils, so gezählt wie bei JLCPCB |
| `bestellung/part_spy-lage-kicad.csv` | dasselbe, so gezählt wie in KiCad |
| `bestellung/nextpcb-bom.xlsx` | dieselbe Stückliste für NextPCB, mit Herstellernummern |
| `bestellung/nextpcb-centroid.xlsx` | Lage und Drehung für NextPCB, so gezählt wie in KiCad |
| `nutzen.kicad_pcb` | die Tafel in KiCad |

Nach einer Änderung an einer Platine: `python nutzen.py` baut alles neu, danach `python nextpcb.py` die zwei Dateien für NextPCB (braucht `openpyxl`). Bei Fehlern werden keine Dateien geschrieben.

**Rechts bleibt ein leeres Reststück** mit dem Schriftzug, es hält die zwei Seitenlichter und wird weggebrochen.

## Bei JLCPCB bestellen

1. Gerber hochladen: 4 Lagen, 1,6 mm, 5 Stück. Verschiedene Entwürfe in der Tafel („Different Design“): **5** (Hauptplatine, Kopfplatine, Seitenlicht links und rechts, SMD-Platte mit USB-C).
2. Oberfläche **ENIG** (vergoldet), weil die SMD-Platte blanke Kontaktflächen hat.
3. Bestückung: oben, Art **Standard** (den ESP32 gibt es nur dort), **2 Stück** (weniger geht nicht). Stückliste und Bestückung hochladen, danach alle 88 Sorten anhaken.
4. **Die Vorschau ansehen.** KiCad und JLCPCB zählen Drehung und Mittelpunkt bei manchen Gehäusen verschieden. Ohne Korrektur wären unter anderem alle LEDs und beide Tantalkondensatoren verpolt gewesen. `nutzen.py` rechnet das jetzt um (Tabelle `KORREKTUR`). Am 30.12.2026 ist jede Gehäuseart in der Vorschau verglichen, Punkt 1 und Polung stimmen. Nach dem Bestellen zeigt JLCPCB die endgültige Lage noch einmal, dort wieder prüfen.
5. **Stecker nicht tauschen lassen.** Alle vier Sorten sind mit den Zeichnungen der Hersteller verglichen: USB-C C165948, Flachkabel C262669 und C262671, Lichtstecker C563728. Ähnliche USB-C-Buchsen sind oft nur für 5 V angegeben, diese für 20 V und 5 A.
6. **Die USB-C-Buchsen der SMD-Platte stehen 0,7 mm über den unteren Rand der Tafel.** Das ist so gewollt. JLCPCB setzt bei „Standard“ aber zwei 5 mm breite Ränder an die Tafel. **Vor dem Bestellen klären, dass der Rand nicht unter den Buchsen liegt.**

`J3`, `J8` und `J15` (Buchsenleisten), `J16` (Reserve), `J17` (Summer) und `SW1` (zwei Drähte zur Taste) fehlen mit Absicht, sie werden selbst eingelötet. Auch die Lötbrücken `KJP1` und `KJP2` bleiben offen, siehe [Kopfplatine](../kamerakopf/README.md#welche-kamera).

## Bei NextPCB bestellen

Angebot am 30.12.2026 auf der [Angebotsseite](https://www.nextpcb.com/pcb-assembly-quote) eingeholt, Preise in [KOSTEN.md](../KOSTEN.md):

- **Bei 4 bis 20 Lagen sind höchstens 4 verschiedene Entwürfe je Tafel erlaubt, wir haben 5.** Vor dem Bestellen mit dem Support klären oder die Tafel aufteilen.
- Für die Bestückung wird ein Rand zum Abbrechen empfohlen, sonst kann eine eigene Halterung Geld kosten. Unsere Tafel hat keinen.
- Einstellungen: 4 Lagen, 1,6 mm, ENIG, Leiterbahn 4/4 mil (unsere schmalste ist 0,12 mm), kleinste Bohrung 0,2 mm.
- Hochladen: `part_spy-gerber.zip`, `nextpcb-centroid.xlsx`, `nextpcb-bom.xlsx`.
- In der Stückliste steht bei jedem Teil, ob es getauscht werden darf: Widerstände und Keramikkondensatoren gleichwertig, Halbleiter und der Tantalkondensator nur nach Rückfrage, Stecker, ESP32, LED, Taster und Spule nicht.
- Punkt 5 und 6 von oben gelten auch hier. Die Drehung prüft NextPCB, vor der Freigabe trotzdem Punkt 1, LEDs und Tantalkondensatoren zeigen lassen.
- Alle 88 Sorten sind beschaffbar, 86 ab Lager. CD74HC4066 und 74HCT245 brauchen 4 bis 7 Tage.

## Flachkabel dazu, bei LCSC

| Kabel | Nummer | Stück |
|---|---|---|
| Kamerakopf: 30-polig, 0,5 mm, 25 cm, Kontakte auf Gegenseiten | C2857739 | 1 |
| Seitenlichter: 4-polig, 1,0 mm, 10 cm, Kontakte auf derselben Seite | C2857557 | 2 |

Mindestmenge ist je 5 Stück, das sind Centbeträge. JLCPCB kann sie nicht mitliefern, aber LCSC und JLCPCB bieten an, [beides zusammen zu verschicken](https://www.lcsc.com/faqs/ordering-quotation/combine-lcsc-jlcpcb-orders).

## Knappe Teile

BAT54SDW (C77323), CD74HC4066 (C111285), MCP4822 (C16040) und der Kondensator C778722 hatten am 29.12.2026 nur rund 700 bis 4000 Stück auf Lager. Vor dem Bestellen nachsehen.

## Vor dem Bestellen

- **Hebelsockel und Display zuerst kaufen und messen**, danach das Gehäuse zur Probe drucken. Beides bestimmt, ob die Platine passt.
- Eine erfahrene Person sollte 36-V-Teil, Messteil und Stromwege ansehen, siehe [probe/README.md](../probe/README.md).
- Die Antennenfläche des ESP32 war bis 29.12.2026 mit Masse gefüllt. Das ist behoben; in den Gerber-Dateien muss rechts am ESP32 alles frei sein.
