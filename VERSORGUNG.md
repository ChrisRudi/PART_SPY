# Welche ICs lassen sich versorgen?

Stand: 28.12.2026. Nachrechnen mit `python versorgung.py`.

## Vorgabe: 16 Kontakte für Plus, 16 für Minus

| | Sockelkontakte |
|---|---|
| Plus schaltbar | 3, 4, 5, 7, 9, 10, 17, 18, 19, 21, 22, 24, 25, 26, 28, 30 |
| Minus schaltbar | 2, 3, 6, 7, 8, 9, 10, 16, 20, 21, 22, 23, 26, 27, 28, 29 |

Auf der Platine kommt Minus an 30 und 32 dazu, für den Arduino Nano, die hohe Spannung und die USB-C-Prüfung. Die Rechnung hier zählt sie nicht mit.

Damit lassen sich **alle 62 typischen ICs** unserer Liste richtig herum versorgen, bedrahtet und als SMD. Über alle 2860 ICs der KiCad-Bibliotheken, jede passende Bauform einzeln gezählt, sind es 94 %, mit umgedrehtem Einstecken 96 %.

| Bauform | richtig herum versorgbar |
|---|---|
| DIP | 97 % |
| SOIC schmal | 91 % |
| SOIC breit | 84 % |
| SOT-23 | 96 % |
| SOT-89, DPAK | 100 % |
| SOT-223 | 97 % |

Für die kleinen Regler sind die Anschlüsse am [SMD-Kopf](koepfe/smd/README.md) passend zu den schaltbaren Kontakten gelegt (`FEST` in `smdkopf.py`).

Widerstände, Kondensatoren, Dioden, LEDs und Transistoren brauchen keine Versorgung.

## Falsch gesteckt? Die Kamera sieht es

Viele ICs lassen sich nur an ein oder zwei Stellen im Sockel versorgen, ein 74HC00 zum Beispiel an 2 von 20. Der Benutzer muss das nicht wissen:

1. Er steckt den IC irgendwo ein.
2. Die Kamera erkennt Stelle, Richtung und Aufdruck.
3. Passt es, misst das Gerät. Auch umgedreht, wenn die Kontakte es erlauben.
4. Passt es nicht, zeigt das Display ein Bild und einen kurzen Satz, zum Beispiel „2 Löcher nach rechts“ oder „umdrehen“.

**Die Versorgung kommt erst, wenn Kamera und Messung übereinstimmen.** Vorher prüft das Gerät mit sehr kleinem Strom, ob Plus und Minus wirklich dort liegen, wo die Kamera sie vermutet. Ein falsch gelesener Aufdruck darf keinen IC zerstören.

## Vergleich der Varianten

Hier sind die Kontakte nur nach der Gesamtzahl aller ICs gesucht, noch ohne Vorrang für die typischen. Deshalb steht bei 16 + 16 nur 60 von 62. Nachrechnen mit `python versorgung.py vergleich`.

| Schaltbar Plus + Minus | alle ICs | typische ICs | je Gerät bei 25 Stück |
|---|---|---|---|
| 8 + 8, dieselben Kontakte (bisher „sparsam“) | 64 % | 45 von 62 | 65,9 € |
| 8 + 8, verschiedene Kontakte | 73 % | 49 von 62 | 65,9 € |
| 10 + 10, verschiedene | 74 % | 52 von 62 | 66,5 € |
| 12 + 12, verschiedene | 85 % | 56 von 62 | 66,9 € |
| 16 + 16, verschiedene | 94 % | 60 von 62 | 68,0 € |
| 20 + 20, verschiedene | 98 % | 61 von 62 | 69,1 € |
| 24 + 24, dieselben („voll“) | 99 % | 61 von 62 | 70,1 € |

Plus und Minus an verschiedene Kontakte zu legen kostet nichts und bringt mehr.

## So wurde gerechnet

- Ein IC zählt nur, wenn **alle** seine Versorgungspins erreichbar sind.
- Bedrahtete ICs dürfen an jeder Stelle im Hebelsockel stecken, SMD-ICs links oder rechts im Fenster.
- Eingänge für Referenzspannungen zählen nicht als Versorgung, sie laufen über den Messweg.
- Die Kontakte sucht ein Tauschverfahren. Es findet gute, aber nicht sicher die besten.
- Nicht geprüft: Spannung und Strom, die das Gerät je IC liefern kann.
- Die Preise sind die grobe Rechnung mit einem Transistor je Kontakt. Der Schaltplan braucht für Plus zwei, bei 16 + 16 kommen rund 2 € dazu. Stand: [KOSTEN.md](KOSTEN.md).
