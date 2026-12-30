# Kosten und Platz, grobe Rechnung

Stand: 30.12.2026. Nachrechnen mit `python kosten.py`. Gezählt sind die Teile der gezeichneten Schaltpläne.

## Ergebnis

- **Platz:** Hauptplatine und SMD-Platte mit USB-C kommen aus **einer** Tafel, 124,5 × 100 mm. KiCad meldet keine Fehler. Kamera, ESP32 und Lichter werden fertig gekauft.
- **Erste Bestellung, wirklich angeboten:** zwei bestückte und drei leere Tafeln kosten bei JLCPCB rund **310 €** mit Versand und Steuer, siehe [unten](#echte-angebote-vom-30122026). Vor dem Vereinfachen waren es 633 €.
- **Kosten in Serie, geschätzt:** etwa **115 € je Gerät bei 25 Stück**, einseitig bestückt, mit allen gekauften Teilen. Die ursprüngliche Grenze war 65 €.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| **einseitig bestückt** (jetziger Entwurf) | 150 € | 128 € | 115 € | 111 € |
| beidseitig bestückt | 173 € | 140 € | 120 € | 113 € |

Für zwei Geräte rechnet das Modell 312 €, das echte Angebot ergibt 310 €. Die Zahlen für 5 bis 50 Stück sind hochgerechnet und nicht angefragt.

Eingerechnet sind alle Zusätze der [Umfangsliste](UMFANG.md): hohe Spannung im Sockel, digitale Kontakte, OPV-Messung, USB-C-Prüfung.

**Warum einseitig?** Beidseitig kostet mehr. JLCPCB bietet es nur in der Fertigungsart „Standard“ an. Dort sind Grundgebühr, Schablonen und der Aufschlag für jede weitere Platine in der Tafel höher. Das sind einmalige Beträge je Bestellung, deshalb trifft es kleine Mengen am stärksten.

**Warum mehr als die früheren 71 €?** Die alte Zahl war eine Schätzung vor dem Zeichnen. Es fehlten der 36-V-Teil, der Pegelwandler und mehrere Ladegebühren.

## Echte Angebote vom 30.12.2026

Dateien hochgeladen, nichts bestellt. 5 Leiterplatten, 2 davon bestückt, 4 Lagen, vergoldet:

| Posten | JLCPCB, **jetzt** | NextPCB, **jetzt** | JLCPCB, vorher | NextPCB, vorher |
|---|---|---|---|---|
| Entwürfe, Sorten, Teile je Tafel | 2, 68, 352 | 2, 68, 352 | 5, 88, 419 | 5, 88, 419 |
| 5 Leiterplatten | 67,24 $ | 106,58 $ | 160,83 $ | 191,23 $ |
| Bauteile | 75,10 $ | 88,45 $ | 97,74 $ | 114,04 $ |
| Bestückung und Gebühren | 111,86 $ | 242,86 $ (442,86 $ minus 200 $ Aktion) | 283,02 $ | 308,44 $ (508,44 $ minus 200 $ Aktion) |
| **Summe ohne Versand und Steuer** | **254,20 $ = 238 €** | **437,89 $ = 410 €** | 541,59 $ = 507 € | 613,71 $ = 575 € |
| **mit 20 % Umsatzsteuer** | **rund 310 € mit Versand** | **rund 492 € ohne Versand** | rund 633 € mit Versand | rund 690 € ohne Versand |
| Fertigung | 3 Tage Platine, 3 bis 4 Tage Bestückung | 12 bis 16 Werktage | wie jetzt | 12 bis 16 Werktage |

- Der Versand (21,84 $) ist eine Schätzung von JLCPCB. Gutscheine sind nicht abgezogen, Zoll ist nicht enthalten. Beide Angebote liegen im jeweiligen Warenkorb. Beide Stücklisten enthalten die drei am 30.12.2026 getauschten Teile (D1, C6, R55). NextPCB prüft die geänderte Liste noch, der Bauteilpreis dort ist vorläufig.
- **NextPCB bietet acht Teile von anderen Herstellern an,** ohne wie verlangt zu fragen: AO3400A, AO3401A, BCP53-16, MMBT5401, BAT54S, 1N4148W, SMAJ5.0A, SMAJ40A. Vor einer Bestellung klären, vor allem die Transistoren und die SMAJ40A im 36-V-Teil.
- **Größter Rest:** 86,52 $ Ladegebühr für die 36 Sorten, die bei JLCPCB nicht zum Grundbestand gehören.

**Was die Ersparnis gebracht hat:**

1. **Kameraboard und LED-Streifen kaufen** statt Kopfplatine und Seitenlichter mitzufertigen. Damit fallen drei Entwürfe und der ESP32 weg, und die günstige Art „Economic“ ist möglich. Das ist der größte Teil. Dafür braucht jedes Gerät ein Kameraboard (rund 15 €), LEDs vom Streifen und einen Adapter fürs Flachkabel.
2. **Sorten zusammenlegen:** 13 Sorten sind mit der Kopfplatine weggefallen, 7 durch gleiche Werte. Weitere Werte zu ändern würde Messbereiche oder Stromgrenzen verschieben.
3. **Bohrungen 0,3 mm statt 0,2 mm:** Damit entfallen die Aufpreise für kleine Bohrungen und für die Messung dazu.

## Ein, zwei oder drei Geräte: alle Anbieter

**Schätzungen, keine Angebote,** neu gerechnet am 30.12.2026 für die kleinere Tafel. Nur bei JLCPCB sind sie am echten Angebot geprüft, die anderen taugen nur zum groben Vergleich. Preis der ganzen Bestellung mit 20 % Umsatzsteuer und angenommenem Versand:

| Anbieter | 1 Gerät | 2 Geräte | 3 Geräte | Mindestmenge | Verlässlichkeit |
|---|---|---|---|---|---|
| **JLCPCB** | **312 €** | **312 €** | **359 €** | 5 Leiterplatten, 2 bestückt | gut, aktuelle [Preisliste](https://jlcpcb.com/help/article/pcb-assembly-price) |
| PCBWay | 480–880 € | 480–880 € | 480–880 € | 5 bestückt | schwach, [Erfahrungsbericht von 2019](https://forum.contextualelectronics.com/t/pcbway-assembly-service-my-experience/2541) |
| AISLER | 800–940 € | 900–1.080 € | 1.000–1.230 € | 3 Leiterplatten, 1 bestückt | mittel, Bestückungspreise [von 2022](https://community.aisler.net/t/amazing-assembly-gets-radical-price-cuts/905) |
| Eurocircuits | 920–1.600 € | 1.060–1.790 € | 1.200–1.990 € | 1 bestückt | sehr schwach, kein Bestückungspreis veröffentlicht |

Dazu kommen je Gerät 50 bis 70 € Zukauf (Hebelsockel, Kameraboard, LEDs, Display, Buchsen, Gehäuse) und möglicher Zoll. Fünf bestückte Tafeln kosten bei JLCPCB rund 450 €.

**Warum kosten ein und zwei Geräte bei JLCPCB gleich viel?** Weniger als zwei bestückte Tafeln nimmt JLCPCB nicht an. Bei PCBWay gilt dasselbe für fünf.

**Warum ist AISLER teurer?** Jede der 68 Bauteilsorten kostet dort 7,50 €, zusammen 510 €. JLCPCB verlangt nur für 36 Sorten eine Gebühr, zusammen 86,52 $. Grund- und Vorzugsteile sind frei, deshalb sind möglichst viele Werte darauf gelegt.

Annahmen für die anderen:

- **Leiterplatten:** aus einem [Vergleich vom Oktober 2026](https://deltaproto.com/pcb-assembly-netherlands-compared) (4 Lagen, 100 × 80 mm, vergoldet) auf unsere Größe hochgerechnet, AISLER nach der eigenen [Preisformel](https://community.aisler.net/t/our-simple-pricing/102).
- **Bauteile:** AISLER und Eurocircuits das Zwei- bis Dreifache des JLCPCB-Preises, PCBWay das Ein- bis Zweifache.
- **AISLER:** bis zu zehn Sorten müssen beigestellt werden, für je 15 €.
- **PCBWay, Arbeit:** 142 $ bis 262 $ für 5 Tafeln, nach dem Bericht von 2019 und unserer Teilezahl.
- **Eurocircuits, Bestückung:** das Ein- bis Zweifache von AISLER, frei angenommen.
- **Zwei Entwürfe in einer Tafel:** Der Aufpreis ist nur bei JLCPCB und nur für die Bestückung enthalten.

### Nur die leere Tafel

Stand 29.12.2026 für die alte Tafel mit 160 × 100 mm. Mit 20 % Umsatzsteuer, ohne Versand, hochgerechnet wie oben. Bei JLCPCB war die Zahl zu niedrig, das Angebot für die neue Tafel ergibt 76 €:

| Anbieter | Menge | Preis |
|---|---|---|
| JLCPCB | 5 | 36 € |
| PCBWay | 5 | 91 € |
| AISLER | 3 | 92 € |
| Multi-CB (nur Firmen) | 2 | 159 € |
| WEdirekt (nur Firmen) | 2 | 176 € |
| Eurocircuits | 2 | 249 € |
| Beta Layout | 2 | 266 € |

## Günstigere Teile

| Teil | Ersatz | Ersparnis bei 25 Stück | Vorher prüfen |
|---|---|---|---|
| Transistoren AO3400A und AO3401A | gleicher Name, anderer Hersteller (C347475, C347476) | 3,70 € | Datenblatt des anderen Herstellers |
| Strombegrenzer TPS2553 | TPS2553D (C521201) | 1,20 € | Formel für den Widerstand und Anschlüsse im Datenblatt |
| Kabelstecker, LEDs, Kamerastecker | schon die günstigen gewählt | eingerechnet | Maße der Nachbauten |

## Was belegt ist und was nicht

| Posten | Grundlage |
|---|---|
| Bauteilpreise | JLCPCB-Katalog, Einzelpreise am 28. und 29.12.2026; Kleinteile geschätzt |
| Platine, 4 Lagen | JLCPCB-Angebot vom 30.12.2026: 67,24 $ für 5 Stück. Andere Stückzahlen hochgerechnet |
| Bestückung | [JLCPCB-Preisbeispiel](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) und [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Dollarkurs | EZB, 28.12.2026: 1,0677 |
| Zwei Buchsen | [Reichelt](https://www.reichelt.com/de/en/shop/product/safety_banana_socket_4_mm_m4_black-346986), 1,99 € je Stück am 29.12.2026 |
| Kameraboard 15,06 €, LED-Streifen 6,67 € für 30 LEDs | AliExpress-Warenkorb vom 29.12.2026, ohne Einfuhrabgaben |
| Hebelsockel 4 €, Buchsenleisten, Summer, Flachkabel mit Adapter, Gehäuse, Display, Lichthalter, Versand 25 € | **Annahme** |

Enthalten ist nur der Kopf mit Hebelsockel. Nicht enthalten: weitere Köpfe und Adapter, Zoll, Ausschuss, Arbeitszeit und mögliche Zulassung. Ein Marken-Hebelsockel kostet etwa 13 £ statt der angenommenen 4 €.

**In der Tabelle für 5 bis 50 Stück eingerechnet:** Vergoldung, zwei Entwürfe je Tafel und deren Aufschlag bei der Bestückung, 8,18 $ einseitig oder 51,12 $ beidseitig ([Preisliste](https://jlcpcb.com/help/article/pcb-assembly-price), gelesen am 29.12.2026). Die Art „Standard“ braucht außerdem Ränder an der Tafel.
