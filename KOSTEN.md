# Kosten und Platz, grobe Rechnung

Stand: 28.12.2026. Nachrechnen mit `python kosten.py`. Die Bauteile sind Kandidaten für die Rechnung, **keine Schaltung**.

## Ergebnis

- **Platz:** Eine Platine reicht. 160 × 100 mm ist zu etwa 53 % belegt, 100 × 100 mm zu etwa 85 % und damit noch eng.
- **Kosten:** Mit der festgelegten Versorgung etwa 71 € bei 25 Stück. Das liegt 6 € über der ursprünglichen Grenze von 65 €. Davon kommen rund 2 € aus dem Schaltplan: Jeder Plus-Kontakt braucht zwei Transistoren. Dafür lassen sich fast alle üblichen ICs versorgen.

| Je Gerät, mit 20 % Umsatzsteuer | 5 Stück | 10 Stück | 25 Stück | 50 Stück |
|---|---|---|---|---|
| voll ausgestattet, alte Rechnung mit einem Transistor je Kontakt | 91 € | 78 € | 70 € | 68 € |
| **Vorgabe** laut Schaltplan | 92 € | 79 € | 71 € | 69 € |

Beide mit Kamera OV2640, zwölf LEDs für Licht und Signal und 1,54-Zoll-Display.

„Vorgabe“ heißt: 16 der 32 Pins können Plus schalten, 16 können Minus schalten, statt je 24. Welche ICs damit gehen, steht in [VERSORGUNG.md](VERSORGUNG.md).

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

**Noch nicht eingerechnet:** Aufwärtswandler für 30 V mit Zubehör, geschätzt etwa 2 € je Gerät bei 25 Stück. Die Platine des SMD-Kopfs kommt aus derselben Europlatine. Dafür muss sie ganz vergoldet werden, und manche Hersteller verlangen für zwei Platinen in einer einen Aufpreis. Auch die [Kopfplatine](kamerakopf/README.md) kommt daraus. Weil der ESP32 samt Antennenfreiraum dorthin wandert, wäre die Hauptplatine nach den Flächen der 239 Bauteile zu etwa 49 % belegt. Ob das Layout aufgeht, ist noch nicht gezeigt.
