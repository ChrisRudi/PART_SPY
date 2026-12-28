# Welche ICs lassen sich versorgen?

Stand: 28.12.2026. Nachrechnen mit `python versorgung.py`.

Ein IC braucht Plus und Minus an ganz bestimmten Pins. Nicht jeder der 32 Kontakte kann beides schalten, weil jeder Schalter Geld kostet. Ausgewertet sind die Pinbelegungen von 2860 ICs aus den KiCad-Bibliotheken in den Bauformen, die in den Hebelsockel oder auf den SMD-Kopf passen.

| Schaltbar Plus + Minus | alle ICs | typische ICs | je Gerät bei 25 Stück |
|---|---|---|---|
| 8 + 8, dieselben Kontakte (bisher „sparsam“) | 58 % | 35 von 62 | 65,9 € |
| 8 + 8, verschiedene Kontakte | 65 % | 42 von 62 | 65,9 € |
| 10 + 10, verschiedene | 74 % | 47 von 62 | 66,5 € |
| 12 + 12, verschiedene | 79 % | 51 von 62 | 66,9 € |
| **16 + 16, verschiedene** | 89 % | 58 von 62 | 68,0 € |
| 20 + 20, verschiedene | 96 % | 60 von 62 | 69,1 € |
| 24 + 24, dieselben („voll“) | 99 % | 60 von 62 | 70,1 € |

**Ergebnis:** Plus und Minus an verschiedene Kontakte zu legen kostet nichts und bringt mehr. Mit 16 + 16 geht fast alles Übliche.

## Was fehlt

- **8 + 8, verschiedene Kontakte:** LM386, 74HC4051, ATmega328-P, ATmega8A-P, PIC16F84A, PIC16F628A, PIC18F2550, MCP23008, MCP3008, MCP4725, L293D, MCP2551, MCP2515, SN65HVD230, TJA1051T, DS3231M, AMS1117-3.3, MCP1700, L78L05_SO8, L78L05_SOT89
- **16 + 16:** ATmega8A-P, MCP4725, L293D, MCP1700. Der L293D hat vier Masse-Pins und zwei Versorgungen. Ob weniger Masse-Pins für eine Prüfung reichen, ist offen.

Widerstände, Kondensatoren, Dioden, LEDs und Transistoren brauchen keine Versorgung und sind nicht betroffen.

## So wurde gerechnet

- Ein IC zählt nur, wenn **alle** seine Versorgungspins erreichbar sind.
- Bedrahtete ICs dürfen an jeder Stelle im Hebelsockel stecken, das Gerät zeigt die Stelle an. SMD-ICs liegen links oder rechts im Fenster.
- Eingänge für Referenzspannungen zählen nicht als Versorgung, sie laufen über den Messweg.
- Die Kontakte sucht ein Tauschverfahren. Es findet gute, aber nicht sicher die besten.
- „Alle ICs“ zählt jede Variante in der Bibliothek, das ist nicht dasselbe wie die Häufigkeit in der Praxis.
- Nicht geprüft: Spannung und Strom, die das Gerät je IC liefern kann.
- Die Preise sind die grobe Rechnung aus [KOSTEN.md](KOSTEN.md).
