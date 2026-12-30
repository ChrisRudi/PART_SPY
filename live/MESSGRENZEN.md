# Was sich mit Wechselspannung messen lässt

**Stand:** Alle Zahlen hier stammen aus der [nachgebildeten Platine](nachbau.py), nicht von einem echten Gerät. Sie zeigen, was das Messverfahren hergibt. Die wirklichen Grenzen muss die erste Platine zeigen.

## Kleinster und größter Wert

In diesem Bereich liegt der Wert höchstens 5 % daneben, geprüft in Schritten 1 – 2,2 – 4,7 mit drei verschiedenen Rauschmustern nach dem Selbsttest. Zwei Kontakte sind dabei von Hand gewählt.

<!-- Tabelle -->
| Bauteil | Messung | von | bis |
|---|---|---|---|
| Widerstand | Gleichstrom | 1,00 Ω | 4,70 MΩ |
| Kondensator | automatisch | 100 pF | 10,0 mF * |
| Kondensator | 20 Hz | 470 pF | 10,0 mF * |
| Kondensator | 100 Hz | 100 pF | 2,20 mF |
| Kondensator | 1000 Hz | 100 pF | 220 µF |
| Kondensator | 2000 Hz | 100 pF | 220 µF |
| Spule | automatisch | 22,0 µH | 100 H * |
| Spule | 20 Hz | 4,70 mH | 100 H * |
| Spule | 100 Hz | 220 µH | 100 H * |
| Spule | 1000 Hz | 4,70 µH | 100 H * |
| Spule | 2000 Hz | 4,70 µH | 47,0 H |
<!-- Ende -->

Widerstände über etwa 1 MΩ werden am echten Gerät ungenauer sein: Die [Leckströme](../DATENBLAETTER.md) der Schalter und Schutzdioden sind nicht nachgebildet.

\* Hier endet die Prüfung, nicht unbedingt das Messverfahren.

Neu berechnen: `python messgrenzen.py`. Die Spulen haben dabei je nach Größe 0,2 bis 2000 Ω Drahtwiderstand.

**Automatische Suche:** Am Nachbau findet sie Kondensatoren ab 220 pF, Widerstände bis 1 MΩ und Spulen von 15 µH bis 330 H. Alles darüber oder darunter über „Zwei Kontakte“ messen.

## Was angezeigt wird

| Kurzzeichen | Bedeutung |
|---|---|
| **C, L** | Kapazität, Induktivität, mit der Messfrequenz |
| **ESR, RDC** | Widerstand in Reihe, bei der Spule der des Drahts |
| **D** | Verlustfaktor des Kondensators, klein ist gut |
| **Q** | Güte der Spule, hoch ist gut |
| **Z** | Wechselstromwiderstand |
| **φ** | Winkel zwischen Spannung und Strom, beim idealen Kondensator −90°, bei der idealen Spule 90° |

„< 0,0063“ oder „≈ 90°“ heißt: Kleiner kann das Gerät es nicht unterscheiden. Bei großem Messwiderstand ist diese Grenze gröber, weil ein Teil des Stroms über die Kapazität der Messleitung fließt.

## Was abgeglichen wird

| Fehler | Abhilfe |
|---|---|
| **Phase:** Die zwei Messkanäle sind nicht genau gleich schnell | Vor jeder neuen Kombination aus Bereich und Frequenz misst das Gerät an einem freien Kontakt nach und rechnet den Winkel heraus. Das geht auch mit eingelegtem Bauteil |
| **Leerer Sockel:** Zwischen zwei Kontakten liegen immer einige Pikofarad | Der Selbsttest misst sie, danach werden sie abgezogen. Ohne Selbsttest gilt unter 200 pF alles als leerer Sockel |
| **Leitungen und Kontakte** | „Messen → Leitungen“: Drahtbrücke messen, ihr Widerstand wird an diesen zwei Kontakten abgezogen, bis das Programm endet |
| **Kapazität der Messleitung** | wird nicht herausgerechnet, sondern begrenzt, was als Verlust angezeigt wird. Ein 74HC4067 ([Datenblatt](../DATENBLAETTER.md)) hat am gemeinsamen Anschluss 45 pF, je Leitung sind es zwei. Gerechnet wird mit 200 pF, weil Leiterbahnen und Leitung D dazukommen |

## Mit der ersten Platine prüfen

1. Selbsttest. „Phase“ und „Leere Kontakte“ notieren.
2. Kondensatoren mit 100 pF, 1 nF, 100 nF und 100 µF und Spulen mit 100 µH, 10 mH und 1 H messen, jeweils mit „alle vergleichen“.
3. Dieselben Teile mit einem LCR-Messgerät bei 100 Hz und 1 kHz messen und die Werte daneben schreiben.
4. Weicht der Verlust bei großem Messwiderstand stärker ab als angezeigt, den Wert `REAR` in [echt.py](echt.py) anpassen.
