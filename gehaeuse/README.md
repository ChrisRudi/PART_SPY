# Gehäuse, Entwurf 4

![Ansicht von vorn](../bilder/gehaeuse-neu.png)

**Berechnetes Bild, noch nicht gedruckt.** Das Modell `part_spy.scad` ist für [OpenSCAD](https://openscad.org) und in den Maßen verstellbar.

**[Zusammenbau in 3D](zusammenbau/index.html):** Datei im Browser öffnen und Schritt für Schritt ansehen, mit den echten Platinen aus KiCad, Schnitt und durchsichtigem Gehäuse. Die Seite braucht Internet, weil sie three.js von jsdelivr lädt. Neu bauen: `py -3.12 zusammenbau/bauen.py`. Daraus entsteht mit `python zusammenbau/film.py` das [Erklärvideo](../bilder/erklaervideo.mp4).

Ab Schritt 13 läuft der **geplante Prüfablauf** als Animation: Taste, Licht einstellen, Foto, Messen, grünes Signal, Ergebnis am Display. Die Software dafür gibt es noch nicht, die gezeigten Schärfewerte sind erfunden. Belegung und Daten des Beispielchips 74HC00 stammen aus dem [Datenblatt von TI](https://www.ti.com/lit/ds/symlink/sn74hc00.pdf) (SCLS181H, Laufzeit typisch bei 4,5 V, Ausgangsstrom bei 4,5 V). Das Displaybild ist auf 320 × 240 Punkte ausgelegt wie das echte Modul.

![Von oben: spiegelgleich um den Sockel](../bilder/gehaeuse-neu-oben.png)

| Form und Farbe | Aufgabe |
|---|---|
| **Gelbes** Rechteck | Hier kommt das Bauteil hin: Platz für den Wechselkopf |
| **Blauer** Kreis | Start |
| **Rot und schwarz** | zwei Buchsen für Prüfspitzen in den Seitenwänden: links Rot, rechts Schwarz |
| Runder Kopf | Kamera, 109 mm über der Oberseite, also mindestens 100 mm über dem Bauteil (Annahme bis zum [Vorversuch](../VERSUCH.md)) |
| Leuchtring | acht einzeln schaltbare Felder: Licht zum Fotografieren und Signal. Er sitzt auf der runden [Kopfplatine](../kamerakopf/README.md) |
| Zwei schwarze Säulen mit Armen | vier Seitenlichter 37 mm über der Oberseite, innen je eine [kleine Platine](../seitenlicht/README.md) |
| Schräge vor dem Sockel | 2,8-Zoll-Display für QR-Code, danach Messwert und Ergebnis |

## Rastfedern und eine einzige Schraube

Alles rastet mit Federn aus Kunststoff ein. Die einzige Schraube im ganzen Gerät ist **M3 × 6 aus Stahl, 13 Stück**. Sie ist nötig, weil die Magnete Eisen brauchen: acht in der Ablage, fünf im [SMD-Kopf](../koepfe/smd/README.md) (dort mit Muttern).

| Verbindung | Wie |
|---|---|
| Unterteil und Oberteil | acht Federn. Öffnen: flacher Schraubendreher von unten in die Schlitze |
| Hauptplatine | liegt auf vier Zapfen, die Säulen des Oberteils halten sie von oben. Vier Stützen tragen sie, drei davon unter dem Sockel |
| Display | links zwei feste Haken, rechts zwei Federn |
| Taste | Kappe, darunter ein eingerasteter Halter mit einem üblichen Taster 6 × 6 × 5 mm |
| Summer | 12 × 9,5 mm, vier Federn hinten rechts im Oberteil |
| Gelbe Platte | vier Federn, lässt sich herausziehen |
| Kamerasäule | Zapfen 18 mm tief, rastet seitlich ein. Lösen von innen |
| Kamerakopf | Deckel auf Zapfen, Unterteil mit vier Federn. Lösen: Stift in die seitlichen Schlitze |
| Lichtsäulen | vorn fester Haken, hinten Feder |
| Ablage | vier der acht Stahlschrauben |
| Buchsen | eigene Mutter, liegt bei |

**Material: PETG.** PLA ist für die Federn zu spröde. Die Dehnung liegt rechnerisch bei höchstens etwa 2,5 %, an den Deckeln der Lichtarme am höchsten. Die Federn des Unterteils stehen beim Drucken senkrecht, dort sind sie am schwächsten: zuerst ein Eck als Probe drucken.

Den Weg jedes Teils beim Einbau prüft `einbau.scad`: Unterwegs stoßen nur die Rastnasen an.

## Ein Prüfplatz, wechselbare Köpfe

| Kopf | Für | Herkunft |
|---|---|---|
| Hebelsockel 32-polig | bedrahtete Teile, ICs, fertige Adapter | Kaufteil |
| fertige Adapter im Hebelsockel | SSOP, TSSOP, einige QFN | Kaufteil, wie bei Programmiergeräten |
| SMD-Kopf mit zwei Deckeln | von 0603 bis zu breiten SOIC mit 28 Beinen | [selbst gebaut](../koepfe/smd/README.md), im Vorversuch |
| ESP-Kopf | ESP-Boards mit 22,86 und 25,4 mm Reihenabstand | selbst gebaut, Lochraster |
| Pico-Kopf | Raspberry Pi Pico mit 17,78 mm Reihenabstand | selbst gebaut, Lochraster |

**Verfügbarkeit, Suche am 28.12.2026:** Hebelsockel 32-polig etwa 8 bis 10 € (eBay.de), SOP-Adapter einzeln oder als Satz um 27 $, SOT-23 mit Klappsockel um 11 €, jeweils plus Versand und meist aus China. Lagerbestand und Lieferung nach Österreich sind nicht bestätigt. Nicht jeder Adapter ist 1:1 verdrahtet, das Gerät braucht je Adapter eine Zuordnung. Einfache Lötadapter ohne Klappsockel sind ungeeignet.

### So erkennt das Gerät den Kopf

Festgelegt am 29.12.2026: **optisch, mit der Kamera.** Das Lesen des Codes ist [programmiert](../live/kopf.py) und liest gezeichnete Testbilder, auch solche aus den Druckdateien der vier Deckel. Mit echten Fotos ist es noch nicht erprobt.

| Aufgesteckt | Woran die Kamera es erkennt |
|---|---|
| nur der Hebelsockel | Sockel sichtbar, kein Code |
| SMD-Kopf mit Deckel | [Code auf dem Deckel](../koepfe/smd/README.md#code-für-die-kamera), Nummer 1 bis 4 |
| SMD-Kopf ohne Deckel, für den USB-Test | Platine mit goldenen Flächen, kein Code |
| ESP-Kopf, Pico-Kopf | derselbe Code als Aufkleber, vorgesehen sind Nummer 5 und 6 |
| fertige Adapter, eigene Köpfe | Aufkleber mit Nummer 7 bis 15 |

- **Unlesbar heißt unbekannt:** Stimmt das Prüffeld nicht oder widersprechen sich die zwei Codes links und rechts, meldet das Display das, und man wählt den Kopf am Handy oder PC.
- **Das Bild allein schaltet nichts ein.** Die Versorgung kommt erst, wenn auch die [Messung mit kleinem Strom](../VERSORGUNG.md#falsch-gesteckt-die-kamera-sieht-es) passt.
- **Ohne Kamera** wählt man den Kopf am Handy oder PC.

### Reichen 32 Kontakte?

Die 32 Kontakte sind mit denselben Bausteinen möglich wie vorher 24. ESP-Boards haben oft 38 oder 44 Pins. Mehrfache Masse- und Versorgungspins lassen sich zusammenlegen, ob 32 dann für jedes Board reichen, ist offen.

## Ablage für Kopf und Deckel

![Neue Ablage von hinten: links der große Deckel, rechts der SMD-Kopf mit dem kleinen Deckel](../bilder/gehaeuse-neu-hinten.png)

Hinten stehen in zwei Fächern der SMD-Kopf mit einem Deckel und der zweite Deckel, die gelbe Seite zum Gerät.

- **Einrasten:** Alle vier Magnete ziehen an vier Stahlschrauben M3. Die Magnetringe sitzen dabei 1,2 mm tief in runden Mulden, so kann nichts verrutschen.
- **Herausnehmen:** oben anfassen, 1,2 mm nach hinten ziehen, dann nach oben. Die Schrauben liegen 1,2 mm tiefer als der Muldenboden, damit der Deckel eher an seiner Platine bleibt als an der Ablage.
- **Schrauben:** acht M3 × 6. Die unteren vier halten auch die Ablage am Gehäuse, die oberen vier sitzen nur in der Ablage. Sie müssen aus **magnetischem Stahl** sein, Edelstahl hält meist nicht.
- **Rand:** Er ist so hoch, dass die Stifte des SMD-Kopfs geschützt sind.

Wie fest die Magnete halten, zeigt der Probedruck. Ändern lässt sich das im Modell mit `haftluft`.

## Die versteckte Schublade

![Schublade nach links herausgeschoben, die Köpfe sind herausgenommen](../bilder/gehaeuse-fach.png)

Unter dem Gerät sitzt ein flacher Unterbau mit einer Schublade: links der Pico-Kopf, rechts der ESP-Kopf, dazwischen Kleinteile, hinten Klemmkabel und Prüfspitzen. **Sie hat keinen Griff:** links hineindrücken, dann kommt sie rechts heraus, und umgekehrt. Wer den Pico-Kopf herausnimmt, findet darunter eine Überraschung.

- **Teile:** `unterbau` und `schublade`, gedruckt ohne Stützen. Der Schriftzug `psst` in Gelb per Farbwechsel.
- **Befestigung:** vier Rasthaken greifen durch den Boden des Geräts. Lösen: Schublade herausziehen, Haken innen nach außen drücken. Erst danach kommt man an die Schlitze zum Öffnen des Gehäuses.
- **In der 3D-Ansicht:** Schritt 19 bis 21, die Biegelehre in Schritt 22.
- **Höhe:** 23 mm mehr, mit Kamera 192 mm. Ohne Unterbau geht das Gerät genauso.
- **Angenommen:** Beide Köpfe sind 62 × 46 mm groß. Sie sind noch nicht gebaut (`boardkopf`, `stiftlang`).

## Biegelehre neben dem Sockel

![Biegelehre hinter der Hebelmulde, daneben ein Transistor im Sockel](../bilder/gehaeuse-lehre.png)

**Wozu:** Transistoren, PTCs und ähnliche Teile sind seitlich beschriftet. Stehend könnte die Kamera sie nicht lesen. Mit der Lehre liegen sie flach mit der Schrift nach oben, immer an derselben Stelle und gleich weit von der Kamera entfernt.

1. **Einlegen:** Schrift nach oben, Beinchen nach vorn in den Kamm. Er spreizt sie von 1,27 auf 2,54 mm.
2. **Biegen:** an der Kante nach unten, in die Hebelmulde hinein.
3. **Abschneiden:** bündig am Boden der Hebelmulde. Dann ragen die Beinchen rund 4,5 mm in den Sockel.
4. **Einstecken:** direkt daneben in Kontakt 1 bis 3. Der Körper liegt auf dem Sockel auf.

- **Passt für** TO-92 und TO-220 (bis 10,4 × 16 mm) sowie Scheiben mit 2,54 oder 5,08 mm Beinabstand.
- **Lange Drähte** über etwa 17 mm vorher grob kürzen, sonst stoßen sie unten an.
- **Schnittreste** fallen in eine geschlossene Tasche, 5,5 mm tief. Gerät kippen, dann fallen sie heraus.
- **Zuerst nur `lehrenprobe` drucken**, das Stück mit Hebelmulde und Kamm (23 × 38 mm).
- **Maße** stehen bei `lehrenweg`, `lehrentief` und `bett`. Sie gelten für übliche Gehäuse, die Beinchen kommen dort rund 2,4 mm über der Unterseite heraus.

## Display vor dem Bauteil

Bauteil und Anzeige liegen im selben Blick: unten das Display, direkt dahinter und mittig der Sockel. Die Oberkante des Displays ist so hoch wie der Sockel, nach vorn fällt es um 10° ab.

- **Modul:** [Waveshare 2.8inch Capacitive Touch LCD](https://www.waveshare.com/2.8inch-capacitive-touch-lcd.htm), 73,1 × 50,5 mm, Bild 57,6 × 43,2 mm, 240 × 320, ST7789, etwa 17 $. Die Berührung bleibt ungenutzt, bedient wird nur mit der einen Taste.
- **Fast Originalgröße:** Die SMD-Platte (54 × 44 mm) erscheint im Maßstab 0,98. Die Kamera liest den [Code auf dem Deckel](../koepfe/smd/README.md), das Display zeigt denselben Deckel und markiert den Platz des Bauteils. Die Software dafür gibt es noch nicht.
- **Kabel:** von `J3` nach vorn. Nur VCC, GND, MOSI, SCLK, LCD_CS, LCD_DC, LCD_RST und LCD_BL anschließen, einzeln nach Beschriftung. Die Berührung könnte an `J15` (SDA, SCL, INT und RST), sie wird nicht gebraucht.
- **Beim Foto schwarz schalten:** Das Display könnte sonst ins Kamerabild spiegeln.
- **Vor dem Druck messen:** Lage des Bilds auf dem Modul (`fensterversatz`), Dicke und Steckerhöhe. Der Hersteller nennt sie nicht im Text.

## Spiegelgleich und eben

- **Mitte ist der Sockel.** Display, Kamera, Seitenlichter, Schriftzug und Ablage liegen mittig dazu, die Buchsen links und rechts auf gleicher Höhe.
- **Oberseite eben:** Gehäuse, gelbe Platte und Sockel sind gleich hoch. Nur um den Hebel gibt es eine 8 mm tiefe Mulde. Dort liegt er umgelegt flach, daneben sind 17 mm frei, damit ein Finger ihn auch bei aufgesteckter SMD-Platte anheben kann.
- **Nicht spiegelgleich** sind die Hebelmulde, die Taste rechts, die Biegelehre links neben dem Sockel und der USB-Anschluss hinten.
- **Hinten genau zwei Fächer:** eins für den SMD-Kopf mit einem Deckel, eins für den zweiten Deckel.
- **Buchsen:** links Rot (Plus), rechts Schwarz (Minus). Drähte führen zu den Kupferringen `J9` und `J13`. Die hohe Spannung liegt nur im Sockel an Kontakt 1 bis 4, nie an den Buchsen.
- **Maßstab:** Vorn auf der gelben Platte sind 50 mm eingeteilt, damit kann die Kamera Längen messen. Die Säule trägt eine Teilung alle 10 mm.

Das Gehäuse ist 165 × 131 mm groß. Die Hauptplatine ist dafür rechts bei x = 44,5 mm abgetrennt, die Taste hängt an zwei Drähten. Die [Bestelldateien](../fertigung/LIESMICH.md) enthalten das.

## Seitenlicht an zwei Säulen

Vorn stehen keine Säulen im Weg. Die hinteren tragen je einen Arm, darin sitzen zwei LEDs. Säule und Arm sind zusammen 43,5 mm hoch. **Unter dem Arm sind knapp 31 mm frei**, zwischen den Säulen 85 mm. Neben der aufgesteckten SMD-Platte bleiben links und rechts je 13 mm.

![SMD-Kopf aufgesteckt, Hebel umgelegt in der Mulde, Kamera ausgeblendet](../bilder/gehaeuse-neu-smd.png)

Alle vier LEDs sitzen 37 mm über der Oberseite. Die Platinen stehen um 25° geneigt im Arm, die LEDs schauen also nach unten zum Bauteil (`lichtneigung`).

- **Eine Platine je Seite:** 8 × 35,2 mm mit zwei LEDs im Abstand 30 mm, nah an der Säule der Stecker, siehe [Seitenlicht](../seitenlicht/README.md).
- **Flachkabel:** 4-polig, 10 cm. Es geht in einem Schlitz gerade durch die Säule, ohne Falte. Der Weg ist rund 7,5 cm lang, der Rest liegt als Schlaufe unten im Gerät.
- **Einbau:** Flachkabel unten an der Hauptplatine anstecken und durch den Schlitz im Oberteil führen. Säule darüber schieben, vorn einhaken, hinten eindrücken. Oben die Platine anstecken, schräg an die zwei Rippen im Arm lehnen, Deckel eindrücken.

## Kamerahöhe

Autofokus-Kameras werden oft erst ab [10 cm](https://cdn-learn.adafruit.com/assets/assets/000/118/306/original/ov5640_datasheet.pdf) scharf. Im Modell gibt es dafür zwei Maße: `abstand` (Linse bis Bauteil) und `teilhoch` (so weit darf ein Bauteil über den Sockel ragen, 9 mm).

| Kamera | `abstand` | Linse bis IC im Sockel | Gerät hoch |
|---|---|---|---|
| OV5640 mit Autofokus (eingestellt) | 100 | 105 mm | 169 mm |
| OV2640, von Hand scharf gestellt | 55 | 60 mm | 124 mm |

**Nur die Säule (Teil `winkel`) ist verschieden**, alle anderen Druckteile sind gleich. Die kurze Säule entsteht mit `openscad -D abstand=55 -D 'teil="winkel"' -o winkel-kurz.stl part_spy.scad`.

Weiter weg heißt kleiner im Bild: Bei 65° Bildwinkel sieht die Kamera aus 105 mm etwa 107 mm Breite. Das sind bei der OV5640 rund 24 Bildpunkte je Millimeter, bei der OV2640 nur 15 statt 26 bei der kurzen Säule. Kleine Aufdrucke liest die OV2640 deshalb besser mit der kurzen Säule.

## Höhe von unten nach oben

| Schicht | mm |
|---|---|
| Boden | 2,4 |
| frei für Lötstellen | 4 |
| Hauptplatine | 1,6 |
| zwei gesteckte Buchsenleisten, je 8,5 | 17 |
| Hebelsockel (**angenommen**, am Kaufteil messen) | 10 |
| **Oberseite** | **35** |

Vorn ist das Gehäuse 25,5 mm hoch. Viel niedriger geht es mit diesem Sockel nicht. **USB-C** sitzt hinten, der Ausschnitt ist 16 × 8,5 mm groß, damit auch das Gehäuse des Steckers hineinpasst.

## Buchsen

- Vorlage sind die Maße der Electro-PJP 3265: Körper M12 × 0,75, berührungsgeschützt, Bolzen M4 mit 10 mm Länge und eigener Mutter. Übliche Buchsen mit M6 und Lötfahne passen nicht.
- **Drähte:** an der Buchse mit Ringöse unter die beiliegende Mutter, an der Platine direkt auf den Kupferring löten. So braucht es dort keine M4-Schraube.
- Je eine Buchse links und rechts. Doppelstecker mit 19 mm Abstand passen deshalb nicht.
- Die Buchse hat an der Wand ihre eigene Mutter. So trägt die Wand die Kraft beim Stecken.

## Dieselben Lichter zeigen das Ergebnis

![Signal grün, gelb und rot, mit Zeichen am Display](../bilder/gehaeuse-signal.png)

Berechnetes Bild aus der 3D-Ansicht, neu schreiben mit `py -3.12 zusammenbau/signalbild.py`.

| Farbe | Bedeutung | zusätzlich |
|---|---|---|
| Weiß | Foto wird gemacht | |
| Grün, kreist kurz, dann ruhig | erkannt und in Ordnung | ✓ am Schirm |
| Gelb, pulsierend | teilweise fehlerhaft | ! und betroffene Pins am Schirm |
| Rot, blinkend | defekt | ✗ am Schirm |

Farbe allein genügt nicht, weil manche Menschen Rot und Grün schlecht unterscheiden. Deshalb gibt es auch Takt und Zeichen.

Die LEDs haben einen eigenen Weißkanal. So bleiben Farben im Foto natürlicher als mit gemischtem Weiß, etwa bei den Ringen von Widerständen.

## Die Kamera regelt das Licht selbst

1. Das Gerät schaltet mehrere Richtungen und Helligkeiten durch und macht je ein Foto.
2. Es bewertet jedes Foto: Wie scharf sind die Kanten, wie viel ist überstrahlt?
3. Das beste Bild geht an die KI. Die passende Einstellung merkt es sich je Bauteilart.

Mit einer Autofokus-Kamera läuft die Schärfe im selben Durchgang mit. Zu prüfen ist, ob das Flimmern gedimmter LEDs Streifen im Bild macht.

## Geprüft, nur gerechnet

- Grundkörper 165 × 131 mm, mit Ablage 153 mm tief, mit Kamera 169 mm hoch
- Die Bauteile aller Platinen mit ihren Höhen aus KiCad stoßen nirgends an. Für die USB-C-Buchse fehlt KiCad das 3D-Modell, sie ist als Quader gerechnet
- Alle Zapfen sitzen in den Löchern der Platinen
- Jedes Teil lässt sich auf seinem Weg einbauen, unterwegs stoßen nur die Rastnasen an
- Kopf und Deckel stehen in der Ablage, ohne irgendwo anzustoßen

## Noch offen

- **Probedruck.** Spiel und Kraft der Rastfedern sind gerechnet, nicht erprobt. Das größte Teil braucht ein Druckbett von mindestens 165 × 131 mm
- **Vor dem Druck messen:** Displaymodul (Lage des Bilds, Dicke, Stecker) und Hebelsockel (Höhe, Umriss, Hebel). Beides ist teils angenommen
- Die Kamerasäule ist 134 mm hoch: Beim Probedruck prüfen, ob die Kamera beim Drücken der Taste wackelt. Das Spiel im Zapfen wirkt oben rund siebenmal so stark
- Die obere Schale liegt beim Drucken auf dem Kopf. Unter der Schräge und den Displayfedern braucht sie Stützen
- Die Buchsen kosten bei Reichelt 1,99 € je Stück (29.12.2026, Schwarz lagernd)
- Das Datenblatt nennt für die Mutter am Bolzen einmal höchstens 0,3 Nm und einmal 1,0 Nm. Bis das geklärt ist, gilt 0,3 Nm
- Der Platz für den Code auf ESP-Kopf und Pico-Kopf. Er muss sichtbar bleiben, wenn ein Board steckt
