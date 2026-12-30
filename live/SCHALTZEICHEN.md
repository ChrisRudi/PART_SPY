# Schaltzeichen und Kennwerte

Jedes erkannte Bauteil steht mit Schaltzeichen und Tabelle da, am Display und in der Oberfläche. Beides kommt aus denselben zwei Dateien: [`schaltzeichen.py`](schaltzeichen.py) und [`kennwerte.py`](kennwerte.py).

## Zwei Zeichensätze

Deutsch zeigt die Zeichen nach DIN EN 60617, Englisch die nach ANSI/IEEE 315 und bei Gattern die Umrissform. Die Umschaltung folgt der Sprache.

| Bauteil | Deutsch | Englisch |
| --- | --- | --- |
| Widerstand, Potentiometer, Netzwerk | Rechteck | Zickzack |
| Heißleiter, Kaltleiter | Rechteck, Strich mit ϑ und zwei Pfeilen | Zickzack, Strich mit −t° oder +t° |
| Varistor, Fotowiderstand | Rechteck | Zickzack |
| Diode, LED, Schottky-Diode, Thyristor | Linie geht durch das Dreieck | Dreieck leer |
| Z-Diode | Strich mit einem Haken | Strich mit zwei schrägen Enden |
| Gatter | Rechteck mit &, ≥1, =1, 1 | Umrissform |
| Kondensator, Spule, Transistoren, MOSFET, IGBT, JFET, Triac, Diac, Optokoppler, Fotodiode, Fototransistor, Doppeldiode, Brückengleichrichter, 7-Segment-Anzeige | gleich | gleich |

Die Spule hat vier Bögen, weil das ausgefüllte Rechteck laut der deutschen Liste nicht mehr zur Norm gehört. Transistoren stehen ohne Kreis, er ist in beiden Sprachen freiwillig.

**Quellen:** [Liste der Schaltzeichen](https://de.wikipedia.org/wiki/Liste_der_Schaltzeichen_(Elektrik/Elektronik)) mit den Nummern aus EN 60617, [Electronic symbol](https://en.wikipedia.org/wiki/Electronic_symbol), [Logic gate](https://en.wikipedia.org/wiki/Logic_gate#Symbols) und die KiCad-Bibliothek `Device` mit ihren `_US`-Varianten. Die Normen selbst kosten Geld und lagen nicht vor. IEEE 315 ist seit 2019 zurückgezogen, wird aber weiter verwendet.

## Eine Schreibweise

Eine Angabe besteht immer aus Kurzzeichen, Wert und Bedingung, wie im Datenblatt: `hFE` · `283` · `IC 4,25 mA`. Englisch steht V statt U, also `VBE` und `VGS(th)`.

- Neue Kennwerte zuerst in `kennwerte.py` eintragen. Ein Test lehnt andere Schreibweisen ab.
- Lange Hinweise heißen `Hinweis` und stehen am Display nur, wenn etwas nicht stimmt.
- Neue Bauteile brauchen eine Zeile in `KINDS` und eine Zeichnung in `shape()`. Ein Test verlangt für jedes erkannte Teil ein Zeichen in beiden Sprachen.

So machen es auch andere Tester: Zeichen mit den Nummern der Kontakte, daneben wenige kurze Werte, zum Beispiel der [LCR-T4](https://uelectronics.com/wp-content/uploads/2020/10/AR1642-LCR-T4-Probador-de-Componentes-Datasheet.pdf).

## Aufdruck und Datenblatt

Den Aufdruck liest noch kein Programm von selbst. Eine KI schaut über MCP auf das Foto und schickt den Text mit `erkennen`, oder ein Mensch tippt ihn unter „Aufdruck“ ein. Danach steht er am Display und beim nächsten Ergebnis. Er schaltet nichts ein.

Der Link zum Datenblatt führt bei geprüften Typen zum PDF von Texas Instruments, sonst zur Suche bei datasheetarchive.com. Übertragen wird nur der Typ, und erst beim Anklicken.
