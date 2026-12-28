# Kosten und Platz, grobe Rechnung

Stand: 28.12.2026. Nachrechnen mit `python kosten.py`. Die Bauteile sind Kandidaten für die Rechnung, **keine Schaltung**.

## Ergebnis

- **Platz:** Eine Platine reicht. 160 × 100 mm ist zu etwa 58 % belegt, 100 × 100 mm zu etwa 93 % und damit zu eng.
- **Kosten:** 50 € werden knapp verfehlt. Festgelegt sind deshalb höchstens 65 € ab 25 Stück.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| voll ausgestattet, Autofokus-Kamera | 85 € | 72 € | 64 € | 62 € |
| sparsam, einfache Kamera | 77 € | 64 € | 57 € | 54 € |
| sparsam, ohne Kamera | 72 € | 59 € | 52 € | 49 € |

„Sparsam“ heißt: Die Versorgung lässt sich nur an 8 statt an 24 Pins schalten. Welche ICs dann noch gehen, ist zu prüfen.

## Was belegt ist und was nicht

| Posten | Grundlage |
|---|---|
| Bauteilpreise | JLCPCB-Katalog, Einzelpreise am 28.12.2026 |
| Platine, 4 Lagen, 10 Stück | JLCPCB-Rechner: 41,81 € (160 × 100 mm), 13,07 € (100 × 100 mm). Andere Stückzahlen hochgerechnet |
| Bestückung | [JLCPCB-Preisbeispiel](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) und [FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs) |
| Dollarkurs | EZB, 28.12.2026: 1,0677 |
| Flächen | KiCad-Bibliothek, ESP32 mit Freiraum für die Antenne |
| Hebelsockel 4 €, Buchsen, Licht, Gehäuse, Kamera, Versand 25 € | **Annahme** |

Nicht enthalten: Zoll, Ausschuss, Arbeitszeit und mögliche Zulassung. Ein Marken-Hebelsockel kostet etwa 13 £ statt der angenommenen 4 €.
