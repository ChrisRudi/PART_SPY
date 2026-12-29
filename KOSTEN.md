# Kosten und Platz, grobe Rechnung

Stand: 30.12.2026. Nachrechnen mit `python kosten.py`. Gezählt sind die Teile der gezeichneten Schaltpläne.

## Ergebnis

- **Platz:** Alles kommt aus **einer** Europlatine: Hauptplatine, SMD-Platte mit USB-C, runde Kopfplatine und zwei Seitenlichter. Bauteile und Leiterbahnen sind gezeichnet, KiCad meldet keine Fehler.
- **Erste Bestellung, wirklich angeboten:** zwei bestückte und drei leere Tafeln kosten bei JLCPCB rund **633 €** mit Versand und Steuer, siehe [unten](#echte-angebote-vom-30122026).
- **Kosten in Serie, geschätzt:** etwa **107 € bei 25 Stück**, einseitig bestückt. Beidseitig wären es 117 €. Die ursprüngliche Grenze war 65 €.

**Diese Tabelle ist vermutlich zu niedrig.** Sie rechnet mit der günstigen Fertigungsart „Economic“. Das echte Angebot verlangt „Standard“, weil JLCPCB den ESP32 nur dort bestückt, und die leere Tafel kostet mehr als angenommen.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| **einseitig bestückt** (jetziger Entwurf) | 143 € | 120 € | 107 € | 103 € |
| beidseitig bestückt | 194 € | 146 € | 117 € | 108 € |

Eingerechnet sind alle Zusätze der [Umfangsliste](UMFANG.md): hohe Spannung im Sockel, digitale Kontakte, OPV-Messung, USB-C-Prüfung. Sie machen bei 25 Stück rund 12 € je Gerät aus.

**Warum einseitig?** Beidseitig kostet mehr. JLCPCB bietet es nur in der Fertigungsart „Standard“ an. Dort sind Grundgebühr, Schablonen und der Aufschlag für jede weitere Platine in der Tafel höher. Das sind einmalige Beträge je Bestellung, deshalb trifft es kleine Mengen am stärksten.

**Warum mehr als die früheren 71 €?** Die alte Zahl war eine Schätzung vor dem Zeichnen. Es fehlten der 36-V-Teil, der Pegelwandler, die Regler für die Kamera und mehrere Ladegebühren.

## Echte Angebote vom 30.12.2026

Dateien bei beiden hochgeladen, nichts bestellt. 5 Leiterplatten, 2 davon bestückt, 4 Lagen, vergoldet, alle 88 Sorten:

| Posten | JLCPCB | NextPCB |
|---|---|---|
| 5 Leiterplatten | 160,83 $ | 191,23 $ |
| Bauteile | 97,74 $ | 114,04 $ |
| Bestückung und Gebühren | 283,02 $ | 308,44 $ (508,44 $ minus 200 $ Aktion) |
| **Summe ohne Versand und Steuer** | **541,59 $ = 507 €** | **613,71 $ = 575 €** |
| Versand | 21,84 $ (Schätzung von JLCPCB) | noch offen |
| **mit 20 % Umsatzsteuer** | **rund 633 € mit Versand** | **rund 690 € ohne Versand** |
| Fertigung | 3 Tage Platine, 3 bis 4 Tage Bestückung | 12 bis 16 Werktage |

- Gutscheine sind bei JLCPCB nicht abgezogen. Zoll ist nicht enthalten.
- NextPCB erlaubt im Formular nur 4 Entwürfe je Tafel, wir haben 5. Der Preis dort kann sich noch ändern.
- **Warum mehr als die Schätzung von 342 €?** „Standard“ statt „Economic“: 103 $ für die 5 Entwürfe, 132 $ Ladegebühr für alle 88 Sorten. Dazu kostet die leere Tafel 161 $ statt 30 €: 66 $ für die 5 Entwürfe, 25 $ Einrichtung, 19 $ für 0,2-mm-Bohrungen, 18 $ für die Messung dazu.
- **Sparen könnte man** mit 0,3-mm-Bohrungen (rund 36 $), wenn sie in das Layout passen. Das ist noch nicht geprüft.

## Ein, zwei oder drei Geräte: alle Anbieter

**Schätzungen vom 29.12.2026, keine Angebote.** Bei JLCPCB war die Schätzung fast um die Hälfte zu niedrig, siehe oben. Die anderen Zahlen taugen nur zum groben Vergleich. Preis der ganzen Bestellung mit 20 % Umsatzsteuer und angenommenem Versand:

| Anbieter | 1 Gerät | 2 Geräte | 3 Geräte | Mindestmenge | Verlässlichkeit |
|---|---|---|---|---|---|
| **JLCPCB** | **342 €** | **342 €** | **398 €** | 5 Leiterplatten, 2 bestückt | gut, aktuelle [Preisliste](https://jlcpcb.com/help/article/pcb-assembly-price) |
| PCBWay | 540–1.050 € | 540–1.050 € | 540–1.050 € | 5 bestückt | schwach, [Erfahrungsbericht von 2019](https://forum.contextualelectronics.com/t/pcbway-assembly-service-my-experience/2541) |
| AISLER | 1.020–1.170 € | 1.140–1.340 € | 1.270–1.520 € | 3 Leiterplatten, 1 bestückt | mittel, Bestückungspreise [von 2022](https://community.aisler.net/t/amazing-assembly-gets-radical-price-cuts/905) |
| Eurocircuits | 1.130–2.000 € | 1.300–2.250 € | 1.470–2.490 € | 1 bestückt | sehr schwach, kein Bestückungspreis veröffentlicht |

Dazu kommen je Gerät 40 bis 60 € Zukauf (Hebelsockel, Kamera, Display, Buchsen, Gehäuse) und möglicher Zoll. Fünf bestückte Tafeln kosten bei JLCPCB rund 510 €.

**Warum kosten ein und zwei Geräte bei JLCPCB gleich viel?** Weniger als zwei bestückte Tafeln nimmt JLCPCB nicht an. Bei PCBWay gilt dasselbe für fünf.

**Warum ist AISLER teurer?** Jede der 88 Bauteilsorten kostet dort 7,50 €, zusammen 660 €. JLCPCB verlangt nur für 33 Sorten eine Gebühr, je 3,07 $. Grund- und Vorzugsteile sind frei, deshalb sind möglichst viele Werte darauf gelegt.

So war der Preis bei JLCPCB geschätzt:

| Posten | Betrag |
|---|---|
| Feste Gebühren: Einrichtung, Schablone, 33 Teilesorten, 5 Entwürfe | 135 € |
| Bauteile und Löten für 2 Tafeln | 94 € |
| 5 Leiterplatten, vergoldet, hochgerechnet | 30 € |
| Versand, Annahme | 25 € |
| **Summe mit 20 % Umsatzsteuer** | **rund 342 €** |

Annahmen für die anderen:

- **Leiterplatten:** aus einem [Vergleich vom Oktober 2026](https://deltaproto.com/pcb-assembly-netherlands-compared) (4 Lagen, 100 × 80 mm, vergoldet) auf unsere Größe hochgerechnet, AISLER nach der eigenen [Preisformel](https://community.aisler.net/t/our-simple-pricing/102).
- **Bauteile:** AISLER und Eurocircuits das Zwei- bis Dreifache des JLCPCB-Preises, PCBWay das Ein- bis Zweifache.
- **AISLER:** bis zu zehn Sorten müssen beigestellt werden, für je 15 €.
- **PCBWay, Arbeit:** 142 $ bis 262 $ für 5 Tafeln, nach dem Bericht von 2019 und unserer Teilezahl.
- **Eurocircuits, Bestückung:** das Ein- bis Zweifache von AISLER, frei angenommen.
- **Fünf Entwürfe in einer Tafel:** Der Aufpreis ist nur bei JLCPCB und nur für die Bestückung enthalten.

### Nur die leere Tafel

Mit 20 % Umsatzsteuer, ohne Versand, hochgerechnet wie oben:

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
| Platine, 4 Lagen, 10 Stück | JLCPCB-Rechner: 41,81 € (160 × 100 mm), 13,07 € (100 × 100 mm). Andere Stückzahlen hochgerechnet |
| Bestückung | [JLCPCB-Preisbeispiel](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) und [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Dollarkurs | EZB, 28.12.2026: 1,0677 |
| Zwei Buchsen | [Reichelt](https://www.reichelt.com/de/en/shop/product/safety_banana_socket_4_mm_m4_black-346986), 1,99 € je Stück am 29.12.2026 |
| Hebelsockel 4 €, Buchsenleisten, Summer, Flachkabel, Gehäuse, Kamera, Display, Lichthalter, Versand 25 € | **Annahme** |

Enthalten ist nur der Kopf mit Hebelsockel. Nicht enthalten: weitere Köpfe und Adapter, Zoll, Ausschuss, Arbeitszeit und mögliche Zulassung. Ein Marken-Hebelsockel kostet etwa 13 £ statt der angenommenen 4 €.

**In der Tabelle für 5 bis 50 Stück noch nicht eingerechnet:** Aufpreis, wenn die ganze Platine für den SMD-Adapter vergoldet wird, und ein möglicher Aufpreis für mehrere verschiedene Platinen in einer Tafel. Für die Bestückung ist er enthalten: je weiterem Entwurf und Bestellung 8,18 $ einseitig oder 51,12 $ beidseitig ([Preisliste](https://jlcpcb.com/help/article/pcb-assembly-price), gelesen am 29.12.2026). Die Art „Standard“ braucht außerdem Ränder an der Tafel.
