# Kosten und Platz, grobe Rechnung

Stand: 28.12.2026. Nachrechnen mit `python kosten.py`. Die Bauteile sind Kandidaten für die Rechnung, **keine Schaltung**.

## Ergebnis

- **Platz:** Eine Platine reicht. 160 × 100 mm ist zu etwa 53 % belegt, 100 × 100 mm zu etwa 85 % und damit noch eng.
- **Kosten:** 50 € werden knapp verfehlt. Festgelegt sind deshalb höchstens 65 € ab 25 Stück. Mit Licht, Signal und Display liegt auch die sparsame Variante bei 25 Stück mit 66 € knapp darüber.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| voll ausgestattet | 91 € | 78 € | 70 € | 68 € |
| sparsam | 87 € | 74 € | 66 € | 63 € |

Beide mit Kamera OV2640, zwölf LEDs für Licht und Signal und 1,54-Zoll-Display.

„Sparsam“ heißt: Die Versorgung lässt sich nur an 8 statt an 24 der 32 Pins schalten. Welche ICs dann noch gehen, steht in [VERSORGUNG.md](VERSORGUNG.md).

## Was belegt ist und was nicht

| Posten | Grundlage |
|---|---|
| Bauteilpreise | JLCPCB-Katalog, Einzelpreise am 28.12.2026 |
| Platine, 4 Lagen, 10 Stück | JLCPCB-Rechner: 41,81 € (160 × 100 mm), 13,07 € (100 × 100 mm). Andere Stückzahlen hochgerechnet |
| Bestückung | [JLCPCB-Preisbeispiel](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) und [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Dollarkurs | EZB, 28.12.2026: 1,0677 |
| Flächen | KiCad-Bibliothek, ESP32 mit Freiraum für die Antenne |
| Hebelsockel 4 €, Buchsen, Licht, Gehäuse, Kamera, Display, Lichthalter, Versand 25 € | **Annahme** |

Enthalten ist nur der Kopf mit Hebelsockel. Nicht enthalten: weitere Köpfe und Adapter, Zoll, Ausschuss, Arbeitszeit und mögliche Zulassung. Ein Marken-Hebelsockel kostet etwa 13 £ statt der angenommenen 4 €.
