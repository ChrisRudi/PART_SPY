# Kosten und Platz, grobe Rechnung

Stand: 29.12.2026. Nachrechnen mit `python kosten.py`. Gezählt sind die Teile der drei Schaltpläne.

## Ergebnis

- **Platz:** Alles kommt aus **einer** Europlatine: Hauptplatine, SMD-Adapter, runde Kopfplatine und vier Seitenlichter. Die Bauteile sind angeordnet, die Leiterbahnen fehlen noch.
- **Kosten:** etwa **90 € bei 25 Stück**, wenn beide Seiten bestückt werden. Einseitig wären es 82 €. Die ursprüngliche Grenze war 65 €.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| **beidseitig bestückt** (jetziger Entwurf) | 153 € | 114 € | 90 € | 82 € |
| einseitig bestückt | 112 € | 93 € | 82 € | 78 € |
| beidseitig, mit günstigeren Teilen, noch zu prüfen | 148 € | 109 € | 85 € | 77 € |

**Warum kostet beidseitig mehr?** JLCPCB bietet es nur in der Fertigungsart „Standard“ an. Dort sind Grundgebühr, Schablonen und der Aufschlag für jede weitere Platine in der Tafel höher. Das sind einmalige Beträge je Bestellung, deshalb trifft es kleine Mengen am stärksten.

**Warum mehr als die früheren 71 €?** Die alte Zahl war eine Schätzung vor dem Zeichnen. Es fehlten der 30-V-Teil, der Pegelwandler, die Regler für die Kamera und mehrere Ladegebühren. Die vier Buchsen kosten zusammen 8 €.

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
| Vier Buchsen | [Reichelt](https://www.reichelt.com/de/en/shop/product/safety_banana_socket_4_mm_m4_black-346986), 1,99 € je Stück am 29.12.2026 |
| Hebelsockel 4 €, Buchsenleisten, Gehäuse, Kamera, Display, Lichthalter, Versand 25 € | **Annahme** |

Enthalten ist nur der Kopf mit Hebelsockel. Nicht enthalten: weitere Köpfe und Adapter, Zoll, Ausschuss, Arbeitszeit und mögliche Zulassung. Ein Marken-Hebelsockel kostet etwa 13 £ statt der angenommenen 4 €.

**Noch nicht eingerechnet:** Aufpreis, wenn die ganze Platine für den SMD-Adapter vergoldet wird, und ein möglicher Aufpreis für mehrere verschiedene Platinen in einer Tafel. Für die Bestückung ist er enthalten: je weiterem Entwurf und Bestellung 8,18 $ einseitig oder 51,12 $ beidseitig ([Preisliste](https://jlcpcb.com/help/article/pcb-assembly-price), gelesen am 29.12.2026). Die Art „Standard“ braucht außerdem Ränder an der Tafel.
