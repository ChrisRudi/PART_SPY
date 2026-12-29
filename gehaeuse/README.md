# Gehäuse, Entwurf 3 „Bauhaus“

![Entwurf von vorne](../bilder/gehaeuse.png)

**Berechnetes Bild, noch nicht gedruckt.** Das Modell `part_spy.scad` ist für [OpenSCAD](https://openscad.org) und in den Maßen verstellbar.

Stand 29.12.2026 sitzt die Kamera 45 mm höher, damit eine Autofokus-Kamera scharf stellen kann. Dieses Bild zeigt die neue Höhe, **die übrigen Bilder noch die alte:**

![Neue Kamerahöhe](../bilder/gehaeuse-10cm.png)

Kreis, Quadrat, Dreieck, und jede Farbe hat eine Aufgabe:

| Form und Farbe | Aufgabe |
|---|---|
| **Gelbes** Rechteck | Hier kommt das Bauteil hin: Platz für den Wechselkopf |
| **Blauer** Kreis | Start |
| **Rot und schwarz** | vier Buchsen für Prüfspitzen: links zwei zum Messen, rechts zwei für Kennlinien bis 30 V |
| Weißer Zylinder | Kamera, 120 mm über der Oberseite, also mindestens 100 mm über dem Bauteil (Annahme bis zum [Vorversuch](../VERSUCH.md)) |
| Leuchtring | acht einzeln schaltbare Felder: Licht zum Fotografieren und Signal. Er sitzt auf der runden [Kopfplatine](../kamerakopf/README.md) |
| Vier schwarze Säulen | Seitenlicht 48 mm über der Oberseite, innen je eine [kleine Platine](../seitenlicht/README.md) |
| Weißes Dreieck | 1,54-Zoll-Display für QR-Code, danach Messwert und Ergebnis |

## Ein Prüfplatz, wechselbare Köpfe

| Kopf | Für | Herkunft |
|---|---|---|
| Hebelsockel 32-polig | bedrahtete Teile, ICs, fertige Adapter | Kaufteil |
| fertige Adapter im Hebelsockel | SSOP, TSSOP, einige QFN | Kaufteil, wie bei Programmiergeräten |
| SMD-Kopf mit zwei Deckeln | von 0603 bis zu breiten SOIC mit 28 Beinen | [selbst gebaut](../koepfe/smd/README.md), im Vorversuch |
| ESP-Kopf | ESP-Boards mit 22,86 und 25,4 mm Reihenabstand | selbst gebaut |

**Verfügbarkeit, Suche am 28.12.2026:** Hebelsockel 32-polig etwa 8 bis 10 € (eBay.de), SOP-Adapter einzeln oder als Satz um 27 $, SOT-23 mit Klappsockel um 11 €, jeweils plus Versand und meist aus China. Lagerbestand und Lieferung nach Österreich sind nicht bestätigt. Nicht jeder Adapter ist 1:1 verdrahtet, das Gerät braucht je Adapter eine Zuordnung. Einfache Lötadapter ohne Klappsockel sind ungeeignet.

Die 32 Kontakte sind mit denselben Bausteinen möglich wie vorher 24. ESP-Boards haben oft 38 oder 44 Pins. Mehrfache Masse- und Versorgungspins lassen sich zusammenlegen, ob 32 dann für jedes Board reichen, ist offen.

## Ablage für Kopf und Deckel

![Ablage hinten am Gerät, von vorne und von hinten](../bilder/gehaeuse-ablage.png)

Hinten stehen in drei Fächern der SMD-Kopf mit dem kleinen Deckel und der große Deckel, die gelbe Seite nach vorn. Das dritte Fach ist frei. Sechs Stahlschrauben M3 halten die Ablage am Gehäuse. An denselben Schraubenköpfen haften die Magnete der Deckel. Ein Rand schützt die Stifte. Auf dem Bild stehen sie zum Teil hinter Säule und Display, die Hand greift sie von oben.

## Kamerahöhe

Autofokus-Kameras werden oft erst ab [10 cm](https://cdn-learn.adafruit.com/assets/assets/000/118/306/original/ov5640_datasheet.pdf) scharf. Im Modell gibt es dafür zwei Maße: `abstand` (Linse bis Bauteil) und `teilhoch` (Platz für Sockel und Bauteil, 20 mm).

| Kamera | `abstand` | Linse bis IC im Sockel | Gerät hoch |
|---|---|---|---|
| OV5640 mit Autofokus (eingestellt) | 100 | 105 mm | 180 mm |
| OV2640, von Hand scharf gestellt | 55 | 60 mm | 135 mm |

**Nur die Säule (Teil `winkel`) ist verschieden**, alle anderen Druckteile sind gleich. Die kurze Säule entsteht mit `openscad -D abstand=55 -D 'teil="winkel"' -o winkel-kurz.stl part_spy.scad`.

Weiter weg heißt kleiner im Bild: Bei 65° Bildwinkel sieht die Kamera aus 105 mm etwa 107 mm Breite. Das sind bei der OV5640 rund 24 Bildpunkte je Millimeter, bei der OV2640 nur 15 statt 26 bei der kurzen Säule. Kleine Aufdrucke liest die OV2640 deshalb besser mit der kurzen Säule.

## Buchsen, Platine und Schrauben

- Die Buchsen haben hinten einen Gewindebolzen M4. Er geht durch einen Kupferring der Platine und wird von unten verschraubt. Das spart Kabel und Stecker.
- Vorlage sind die Maße der Electro-PJP 3265: Körper M12 × 0,75, berührungsgeschützt, Bolzen 10 mm lang. Zwischen Körper und Platine kommen 1,2 mm Beilagscheiben. Übliche Buchsen mit M6 und Lötfahne passen nicht.
- Der Abstand beträgt 19 mm wie bei Laborgeräten. So passen auch Doppelstecker, und um jede Mutter ist Platz für den Schlüssel. Die Löcher in der Platine sind 4,5 mm groß, damit kleine Druckfehler im Deckel nicht stören.
- Die Buchse hat am Deckel ihre eigene Mutter. So trägt der Deckel die Kraft beim Stecken.
- Fünf Schrauben M3 kommen von unten durch Boden und Platine in Säulen des Oberteils. Sie halten Platine und beide Schalen zusammen.

Reihenfolge: Buchsen in den Deckel, Beilagscheiben auf die Bolzen, Platine von unten anschrauben, Boden aufsetzen, fünf Schrauben hinein.

## Dieselben Lichter zeigen das Ergebnis

![Signal grün, gelb, rot](../bilder/gehaeuse-signal.png)

| Farbe | Bedeutung | zusätzlich |
|---|---|---|
| Weiß | Foto wird gemacht | |
| Grün, ruhig | in Ordnung | ✓ am Schirm |
| Gelb, pulsierend | teilweise fehlerhaft | betroffene Pins am Schirm |
| Rot, blinkend | defekt | ✗ am Schirm |

Farbe allein genügt nicht, weil manche Menschen Rot und Grün schlecht unterscheiden. Deshalb gibt es auch Takt und Zeichen.

Die LEDs haben einen eigenen Weißkanal. So bleiben Farben im Foto natürlicher als mit gemischtem Weiß, etwa bei den Ringen von Widerständen.

## Die Kamera regelt das Licht selbst

1. Das Gerät schaltet mehrere Richtungen und Helligkeiten durch und macht je ein Foto.
2. Es bewertet jedes Foto: Wie scharf sind die Kanten, wie viel ist überstrahlt?
3. Das beste Bild geht an die KI. Die passende Einstellung merkt es sich je Bauteilart.

Mit einer Autofokus-Kamera läuft die Schärfe im selben Durchgang mit. Zu prüfen ist, ob das Flimmern gedimmter LEDs Streifen im Bild macht.

## Geprüft

- Grundkörper 186 × 126 mm, mit Ablage 148 mm tief, mit Kamera 180 mm hoch
- Kamerakopf 72 mm Durchmesser für die runde Platine, Seitenlichter 13 mm
- Eine Europlatine mit Bauteilen, oben 8 mm und unten 3,5 mm hoch, stößt am Gehäuse nirgends an
- Kopf und Deckel stehen in der Ablage, ohne irgendwo anzustoßen
- Alle Teile sind geschlossene Körper
- Der Beispiel-QR-Code lässt sich im berechneten Bild lesen

## Noch offen

- Halterung von Kamera, Display und Lichtern, Kabelwege
- Der USB-Ausschnitt ist 13 × 6,8 mm groß. Dickere Stecker passen nicht: mit echtem Kabel prüfen
- Die Buchsen kosten bei Reichelt 1,99 € je Stück (29.12.2026, Schwarz lagernd). Zum Boden bleiben unter dem Bolzen nur 0,4 mm
- Das Datenblatt nennt für die Mutter am Bolzen einmal höchstens 0,3 Nm und einmal 1,0 Nm. Bis das geklärt ist, gilt 0,3 Nm
- Die Säule ist jetzt 142 mm hoch: Beim Probedruck prüfen, ob die Kamera beim Drücken der Taste wackelt
- Probedruck. Das größte Teil braucht ein Druckbett von mindestens 186 × 126 mm
- Displaymodul nachmessen, die Maße stammen aus einem Angebot
- Wie die Köpfe einrasten und wie das Gerät sie erkennt
- Die Positionen von Sockel, Buchsen und Taste sind die Vorgabe für die Platine
