# Bestelldateien

Stand: 30.12.2026. Hauptplatine und SMD-Platte aus einer Tafel, 124,5 × 100 mm, 4 Lagen, nur oben bestückt. KiCad meldet keine Fehler und keine offenen Verbindungen. **Gebaut oder gemessen ist noch nichts.**

| Datei | Wofür |
|---|---|
| `bestellung/part_spy-gerber.zip` | Leiterplatte (Gerber und Bohrdaten) |
| `bestellung/part_spy-stueckliste.csv` | Stückliste: 352 Teile, 68 Sorten, mit JLCPCB-Nummern |
| `bestellung/part_spy-bestueckung.csv` | Lage und Drehung jedes Teils, so gezählt wie bei JLCPCB |
| `bestellung/part_spy-lage-kicad.csv` | dasselbe, so gezählt wie in KiCad |
| `bestellung/nextpcb-bom.xlsx` | dieselbe Stückliste für NextPCB, mit Herstellernummern |
| `bestellung/nextpcb-centroid.xlsx` | Lage und Drehung für NextPCB, so gezählt wie in KiCad |
| `nutzen.kicad_pcb` | die Tafel in KiCad |

Nach einer Änderung an einer Platine: `python nutzen.py` baut alles neu, danach `python nextpcb.py` die zwei Dateien für NextPCB (braucht `openpyxl`). Bei Fehlern werden keine Dateien geschrieben.

**Kopfplatine und Seitenlichter sind nicht mehr dabei.** Stattdessen kommen ein gekauftes Kameraboard und LEDs vom Streifen in den Kopf, das halbiert den Preis, siehe [KOSTEN.md](../KOSTEN.md#echte-angebote-vom-30122026).

## Bei JLCPCB bestellen

1. Gerber hochladen: 4 Lagen, 1,6 mm, 5 Stück. Verschiedene Entwürfe in der Tafel („Different Design“): **2** (Hauptplatine und SMD-Platte mit USB-C). Kleinste Bohrung: **0,3 mm/(0,4/0,45 mm)**. Bleibt das Hochladen bei 96 % stehen, auf „Stop Waiting“ klicken.
2. Oberfläche **ENIG** (vergoldet), weil die SMD-Platte blanke Kontaktflächen hat.
3. Bestückung: oben, Art **Economic**, **2 Stück** (weniger geht nicht). Stückliste und Bestückung hochladen, danach alle 68 Sorten anhaken. Bei vier Zeilen warnt JLCPCB vor mehreren Bauteilarten. Das ist harmlos, dort stehen nur Teile beider Platinen zusammen.
4. **Die Vorschau ansehen.** KiCad und JLCPCB zählen Drehung und Mittelpunkt bei manchen Gehäusen verschieden. Ohne Korrektur wären unter anderem alle LEDs und beide Tantalkondensatoren verpolt gewesen. `nutzen.py` rechnet das jetzt um (Tabelle `KORREKTUR`). Am 30.12.2026 ist jede Gehäuseart in der Vorschau der alten, größeren Tafel verglichen, Punkt 1 und Polung stimmten. In der neuen Tafel sitzen die Teile in der Vorschau auf ihren Flächen, Punkt 1 ist dort noch nicht einzeln nachgesehen. Nach dem Bestellen zeigt JLCPCB die endgültige Lage noch einmal, dort wieder prüfen.
5. **Stecker nicht tauschen lassen.** Beide Sorten sind mit den Zeichnungen der Hersteller verglichen: USB-C C165948 und Flachkabel C262671. Ähnliche USB-C-Buchsen sind oft nur für 5 V angegeben, diese für 20 V und 5 A.
6. **Die USB-C-Buchsen der SMD-Platte stehen 0,7 mm über den unteren Rand der Tafel.** Das ist so gewollt. JLCPCB setzt bei „Standard“ zwei 5 mm breite Ränder an die Tafel, bei „Economic“ ist das nicht geklärt. **Vor dem Bestellen fragen, dass kein Rand unter den Buchsen liegt.**

`J3`, `J8` und `J15` (Buchsenleisten), `J16` (Reserve), `J17` (Summer) und `SW1` (zwei Drähte zur Taste) fehlen mit Absicht, sie werden selbst eingelötet. `J4` und `J5` (frühere Seitenlichter) bleiben leer.

## Bei NextPCB bestellen

Angebot am 30.12.2026 auf der [Angebotsseite](https://www.nextpcb.com/pcb-assembly-quote) eingeholt, Preise in [KOSTEN.md](../KOSTEN.md):

- Bei 4 bis 20 Lagen sind höchstens 4 verschiedene Entwürfe je Tafel erlaubt, wir haben 2.
- Für die Bestückung wird ein Rand zum Abbrechen empfohlen, sonst kann eine eigene Halterung Geld kosten. Unsere Tafel hat keinen.
- Einstellungen: 4 Lagen, 1,6 mm, ENIG, Leiterbahn 4/4 mil (unsere schmalste ist 0,12 mm), kleinste Bohrung 0,3 mm.
- Hochladen: `part_spy-gerber.zip`, `nextpcb-centroid.xlsx`, `nextpcb-bom.xlsx`.
- In der Stückliste steht bei jedem Teil, ob es getauscht werden darf: Widerstände und Keramikkondensatoren gleichwertig, Halbleiter und der Tantalkondensator nur nach Rückfrage, Stecker und Spule nicht.
- Punkt 5 und 6 von oben gelten auch hier. Die Drehung prüft NextPCB, vor der Freigabe trotzdem Punkt 1, Dioden und den Tantalkondensator zeigen lassen.
- Alle Sorten waren am 30.12.2026 beschaffbar, bis auf zwei ab Lager: CD74HC4066 und 74HCT245 brauchen 4 bis 7 Tage.

## Verbindung zum Kameraboard

`J2` führt alle Leitungen zum Kopf. Dort sitzt statt der eigenen Platine ein Adapter „Flachkabel 30-polig, 0,5 mm, auf Stiftleiste“, von ihm gehen Drähte zum Kameraboard und zu den LEDs. So passt jedes Board, egal wie seine Stifte liegen.

**Ausgesucht, noch nicht gekauft (30.12.2026):** [AliExpress, Ausführung 30P](https://de.aliexpress.com/item/1005011913042939.html), Stecker und Stiftleiste sind schon gelötet, 3,05 € und 5,03 € Versand, Lieferung um den 2. bis 9. Februar. Schneller, aber Stiftleiste selbst einlöten: [dieser, 30Pin](https://de.aliexpress.com/item/33023708509.html), 3,87 €, Lieferung um den 12. bis 18. Jänner. Auf welcher Seite die Kontakte im Stecker liegen, geben beide nicht an.

| Stift von `J2` | Leitung |
|---|---|
| 1, 2, 3, 28, 29, 30 | +5 V |
| 4, 7, 9, 24, 27 | Masse |
| 5, 6 | USB D+ und D− |
| 8, 10, 11 | SPI: Takt, Daten hin, Daten zurück |
| 12, 13, 14, 15, 16 | Auswahl Messwandler, Spannungsgeber, Portbausteine, Display; Übernahme der Schieberegister |
| 17, 26 | Messwandler: fertig, Takt |
| 18, 19 | schnelle Leitungen |
| 20 | Daten für die LEDs, vom ESP32 zur Hauptplatine |
| 21, 22 | I²C: SDA und SCL |
| 23 | Regelung der hohen Spannung |
| 25 | Daten für den Leuchtring mit 5-V-Pegel. Sie kommen über `J4` und `J5` aus den Seitenlichtern |

**Vor dem Einschalten mit dem Messgerät prüfen, wo am Adapter 5 V und Masse ankommen.** Je nach Kabel und Adapter ist die Zählung gespiegelt: Stift 1 liegt dann auf 30. 5 V und Masse träfen sich meist trotzdem richtig, die Signale nicht. Welcher GPIO wohin geht, steht in der [Pinliste](../PINLISTE.md), offen sind noch die Stifte 38 bis 40, 43, 44 und 48.

## Flachkabel dazu, bei LCSC

| Kabel | Nummer | Stück |
|---|---|---|
| Kamerakopf: 30-polig, 0,5 mm, 25 cm, Kontakte auf Gegenseiten. Für den Adapter im Säulenfuß genügen 10 cm, das lange passt auch | C2857739 | 1 |

Mindestmenge ist 5 Stück, das sind Centbeträge. JLCPCB kann es nicht mitliefern, aber LCSC und JLCPCB bieten an, [beides zusammen zu verschicken](https://www.lcsc.com/faqs/ordering-quotation/combine-lcsc-jlcpcb-orders).

## Knappe Teile

BAT54SDW (C77323), CD74HC4066 (C111285), MCP4822 (C16040) und der Kondensator C778722 hatten am 29.12.2026 nur rund 700 bis 4000 Stück auf Lager. Vor dem Bestellen nachsehen.

## Vor dem Bestellen

- **Hebelsockel und Display zuerst kaufen und messen**, danach das Gehäuse zur Probe drucken. Beides bestimmt, ob die Platine passt.
- Eine erfahrene Person sollte 36-V-Teil, Messteil und Stromwege ansehen, siehe [probe/README.md](../probe/README.md).
