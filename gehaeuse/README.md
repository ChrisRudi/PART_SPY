# Gehäuse, Entwurf 2 „Laborgerät“

![Entwurf von vorne](../bilder/gehaeuse.png)

**Berechnetes Bild, noch nicht gedruckt.** Das Modell `part_spy.scad` ist für [OpenSCAD](https://openscad.org) und in den Maßen verstellbar.

| Teil | Aufgabe |
|---|---|
| Säule und Kamerakopf | Kamera 75 mm über der Oberseite (Annahme bis zum [Vorversuch](../VERSUCH.md)) |
| Leuchtring | acht einzeln schaltbare Felder: Licht zum Fotografieren und Signal |
| Vier Leuchten am Sockel | Streiflicht knapp über dem Bauteil |
| Mitte | steckbarer Wechselkopf, hier mit Hebelsockel |
| Schirm | 1,54-Zoll-Display für QR-Code, danach Messwert und Ergebnis |
| Schacht rechts | ESP- und Sensormodule |
| Rote und schwarze Buchsen | Prüfspitzen, vier Stück für die Vierleiter-Messung |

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

- Grundkörper 186 × 126 mm, mit Kamera etwa 130 mm hoch
- Eine Europlatine mit 8 mm hohen Bauteilen stößt am Gehäuse nirgends an
- Alle Teile sind geschlossene Körper
- Der Beispiel-QR-Code lässt sich im berechneten Bild lesen

## Noch offen

- Verschraubung der Schalen, Halterung von Kamera, Display und Lichtern, Kabelwege
- Probedruck. Das größte Teil braucht ein Druckbett von mindestens 186 × 126 mm
- Displaymodul nachmessen, die Maße stammen aus einem Angebot
- Die Positionen von Sockel, Schacht, Buchsen und Taste sind die Vorgabe für die Platine
