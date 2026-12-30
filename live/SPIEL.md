# Challenge: die ganze Spiellogik

Zum Durchlesen für eine Zweitmeinung. Der Code dazu steht in [`spiel.py`](spiel.py), das Messen in [`echt.py`](echt.py), die Seiten in [`pruefungen.js`](pruefungen.js).

**Stand:** läuft mit nachgerechneten Bauteilen. Auf echter Hardware und mit einer Klasse wurde es noch nicht ausprobiert.

**Neue Stufen** (Einsteiger, Fortgeschritten, Experte, Kombilogik): siehe [CHALLENGE-DISKUSSION.md](CHALLENGE-DISKUSSION.md). Was davon und aus dem [Konzept](CHALLENGE-KONZEPT.md#7-was-ist-im-code-vorhanden-und-was-fehlt) schon läuft, steht dort.

## Idee

Im Gerät steckt ein Bauteil, das die Klasse nicht sieht. Das Gerät misst es, behält das Ergebnis für sich und stellt eine Frage dazu. Die Klasse antwortet am Handy. Es gibt keine Fragensammlung: Jede Aufgabe entsteht aus der Messung.

## Zwei getrennte QR-Codes

Beim Betrieb über den Lehrer-PC das Klassennetz unter „Gerät → WLAN“ freigeben. Die Lehrkraft hält die Taste am angeschlossenen PART_SPY zehn Sekunden gedrückt und scannt den privaten Code auf dem Gerät. Am Stand-PC, auf dem PART_SPY läuft, kann sie die Adresse unter dem QR-Code direkt in die Browser-Adresszeile tippen, zum Beispiel `localhost:8088/#482719`. Die sechs Ziffern werden jedes Mal neu ausgelost. Ist „Unterricht → Challenge“ schon geöffnet, genügt die Eingabe der sechs Ziffern. Der Code gilt zwei Minuten und nur einmal. Die Klasse darf diesen Code nicht sehen. Der gewöhnliche Bediencode berechtigt nicht zur Quizleitung.

Meldet der ESP32 über USB eine neue Startkennung, verwirft der PC die Bedien- und Lehrerfreigaben. Runde und Punkte bleiben im laufenden PC-Programm erhalten. Die Lehrkraft meldet sich erneut an. Bei einer USB-Unterbrechung mit gleicher Startkennung bleibt die Freigabe bestehen. Ein Neustart des PC-Programms beendet das Spiel.

Nach dem Start zeigt die Spielleitung den zweiten QR-Code. Auch der Beamer zeigt ihn während der Teamwahl. Er öffnet nur die Mitspielseite. In der lokalen Simulation bleibt die Spielleitung am Server-PC zum Testen ohne Hardware verfügbar.

## Beamer

„Beamer öffnen ↗“ öffnet den Live-Spielstand in einem eigenen Tab. Diesen Tab auf den Beamer ziehen. Die Plätze bleiben auch bei einem Führungswechsel fest. Während der Runde sieht die Klasse die Zahl der abgegebenen Antworten pro Team, nach dem Auflösen den Punktezuwachs. Der Tab zeigt keine private Lehrerlösung und bleibt nach Spielende beim Endstand.

## Eine Runde

| Schritt | Lehrkraft | Klasse | Zustand |
|---|---|---|---|
| 1 | wählt eine Auswahl und startet | wählt am Handy ein Team | `bereit` |
| 2 | legt Bauteile verdeckt ein, drückt „Messen und fragen“ oder die Taste am Gerät | wartet | `bereit` |
| 3 | wartet | holt Hinweise, tippt auf eine Antwort, darf sie ändern | `offen` |
| 4 | drückt „Auflösen“ oder die Taste | sieht Lösung, Rechnung und Punkte | `geloest` |
| 5 | neue Frage mit denselben Bauteilen, neue Bauteile oder Ende | behält Team und Punkte | wie Schritt 2 |

Passt die Messung nicht zur Auswahl, gibt es keine Frage, sondern die Bitte um ein anderes Bauteil.

In der Simulation startet „Zufallsbauteil“ mit einem zufällig gewählten Teil. „Nächste Runde“ wählt eine neue Aufgabe, auch wenn niemand geantwortet hat. „Gleiches Bauteil“ misst das eingelegte Teil erneut. Am echten Gerät wird immer das tatsächlich eingelegte Bauteil gemessen.

**Woran die Klasse erkennt, wo sie steht:** Nach dem Tippen steht am Handy „Antwort gespeichert“, vorher „Du hast noch nicht geantwortet“. Nach dem Auflösen steht „Runde 3 ist fertig“, am Schluss „Challenge beendet“ mit dem Stand der Teams. Die Lehrkraft sieht, wenn alle geantwortet haben. Die Zahl der Runden bestimmt sie selbst.

## Drei Auswahlen

| Auswahl | Was darf hinein | Aufgaben |
|---|---|---|
| Erste Klasse: nur Widerstände | ein oder zwei Widerstände ab 10 Ω | Rechenaufgaben |
| Kondensatoren und Spulen | ein oder zwei gleiche Teile | Rechenaufgaben |
| Alle Bauteile gemischt | ein beliebiges Bauteil | „Was ist das?“. Bei Widerstand, Kondensator und Spule zur Hälfte stattdessen eine Rechenaufgabe |

**Zwei Bauteile einlegen:** jedes in zwei eigene Kontakte. Das Gerät misst beide einzeln und berechnet den Rest. Teilen sich beide einen mittleren Kontakt, misst es die Reihenschaltung zusätzlich wirklich. Parallel wird immer berechnet.

Die Aufgabe wird zufällig gewählt. Bei Rechenaufgaben mit mehreren Sorten kommt nie zweimal hintereinander dieselbe.

## Rechenaufgaben

### Ein Widerstand

| Aufgabe | Gegeben | Lösung |
|---|---|---|
| Wie groß ist der Widerstand? | gemessene Spannung und gemessener Strom | R = U / I, als nächster Normwert der Reihe E12 |
| Welche Farbringe hat er? | R als Normwert | zwei Ziffern und Zahl der Nullen, ohne Toleranzring |
| Du legst 10 V an. Wie viel Strom fließt? | gemessenes R | I = 10 V / R |
| Du legst 10 V an. Wie viel Leistung wird zu Wärme? | gemessenes R | P = (10 V)² / R |

Liegt der Messwert 6 % oder mehr neben jedem Normwert, gilt der gemessene Wert.

### Zwei gleiche Bauteile

| Aufgabe | Widerstand R, Spule L | Kondensator C |
|---|---|---|
| Reihe | X1 + X2 | C1 · C2 / (C1 + C2) |
| Parallel | X1 · X2 / (X1 + X2) | C1 + C2 |
| Spannung an R2, beide in Reihe an 10 V | 10 V · R2 / (R1 + R2), nur Widerstände | – |
| Leistung zusammen, beide in Reihe an 10 V | (10 V)² / (R1 + R2), nur Widerstände | – |

Bei Spulen gilt das nur ohne magnetische Kopplung.

### Ein Kondensator oder eine Spule

Gegeben sind Frequenz f und Wechselstromwiderstand X aus der Messung. Gesucht ist C = 1 / (2 · π · f · X) oder L = X / (2 · π · f).

### Vier Antworten

- Bei einem Bauteil sind die falschen Antworten **Kommafehler**: 10-, 100- oder 1000-mal zu groß oder zu klein.
- Bei zwei Bauteilen sind es **typische Rechenfehler**: Reihe statt parallel, Mittelwert, Differenz, nur ein Bauteil. Reichen sie nicht, kommen Vielfache der Lösung dazu.
- Die Antworten stehen der Größe nach. An welcher Stelle die richtige steht, ist Zufall, nur bei Farbringen und sehr kleinen oder großen Werten sind nicht alle Stellen möglich.
- Antworten, die sich um weniger als 8 % unterscheiden, kommen nicht gemeinsam vor. Bei Widerständen steht nie etwas unter 1 Ω.

### Hinweise

Eine oder mehrere Regeln, die Formel zuletzt. Beispiel parallel: „Parallel hat der Strom zwei Wege.“, „Es ist weniger als das kleinere der beiden.“, „R = R1 · R2 / (R1 + R2)“. Am echten Gerät kommt danach das Foto dazu.

## „Was ist das?“

Im gemischten Modus stehen zehn Antworten zur Wahl. Neben Widerstand, Kondensator, Spule, NPN, PNP, beiden MOSFET-Kanaltypen, Thyristor und Spannungsregler erscheint genau eine der Optionen Diode, LED oder Z-Diode. Die Anschlusszahl und die entscheidenden Messdaten sind kostenlos sichtbar. Die folgenden Tipps sind optional.

| Reihenfolge | Hinweis | Herkunft |
|---|---|---|
| 1 | zwei Punkte im Diagramm, einer je Richtung, mit „Ich habe … V angelegt und … mA gemessen“ | gemessen |
| 2 | vier Punkte im Diagramm | gemessen |
| 3 | „Wird eingesetzt, um …“ | fester Satz zur Bauteilart |
| 4 | ganze Kennlinie, ohne verräterische Beschriftung | gemessen |
| 5 | Foto vom Sockel, im Nachbau eine Zeichnung | Kamera |

Bei anderen Bauteilen stehen statt der Punkte zwei Sätze:

| Bauteil | Erster und zweiter Satz |
|---|---|
| Kondensator, Spule | höchste Spannung und höchster Strom bei Wechselspannung; um wie viel Grad der Strom vor oder nach der Spannung kommt |
| Transistor | von welchem Bein es leitet; wie viel Strom zwei verschiedene Basisströme fließen lassen |
| MOSFET | isoliertes Gate und Richtung der Bodydiode, dazu die Gate-Source-Spannung bei 250 µA Drainstrom |
| Thyristor | wo zuerst Strom fließt; dass er nach dem Zünden weiter leitet. Beides ohne Zahlen |
| Spannungsregler | Eigenverbrauch; ab welcher Eingangsspannung welche Ausgangsspannung anliegt |

Gibt es zu einem Bauteil keine Kennlinie oder kein Foto, entfällt dieser Hinweis.

Wenn die Messung nur die allgemeine Gruppe Diode belegt, steht nur diese Gruppe zur Wahl. Das Quiz verlangt keine Entscheidung zwischen Diode und Z-Diode. Auch in den Stufen mit vier Optionen schließen sich die drei Diodenbezeichnungen gegenseitig aus.

## Punkte

- Eine richtige Antwort bringt 1000 Punkte, eine falsche oder keine bringt 0.
- Die Hinweise kosten der Reihe nach 100, 150, 150, 200 und 250 Punkte. Mit allen fünf bleiben 150.
- Auch ein Hinweis nach dem Antworten kostet.
- Schnelligkeit bringt nichts.
- Ein Team bekommt je Runde den **Durchschnitt** aller seiner Mitglieder. Wer nicht antwortet, zählt mit 0. Ausnahme: Wer erst nach der Frage beitritt, zählt in dieser Runde nur, wenn er antwortet. Die Runden werden addiert.
- Es gibt zehn Teams und höchstens 80 Mitspieler. Die Teamwahl und der Spielstand folgen der Sitzordnung in zwei Spalten mit je fünf Plätzen.
- Eigene Punkte sieht nur, wer sie gemacht hat. Eine Einzelrangliste gibt es nicht.

## Was geheim bleibt

Während der Frage zeigt die Spielleitung die Lösung automatisch an. Vor der Projektion lässt sie sich über „Lösung für die Lehrkraft“ einklappen. Die Einstellung bleibt für weitere Runden bis zum Neuladen erhalten. Sie steht nicht am Display, nicht in den Daten für die Handys, nicht im Verlauf und nicht im Zugang für die KI. Die KI bekommt in dieser Zeit auch keine Fotos und kann nichts vorschlagen. Andere Messungen sind gesperrt, bis die Challenge beendet ist.

Hinweise schickt das Programm nur dem Handy, das sie geholt hat. Es gibt keine Namen, nur eine Zufallsnummer im Browserfenster. Nach dem Ende ist alles weg.

## Schnittstelle

| Adresse | Wer | Inhalt |
|---|---|---|
| `POST /spiel` | wer bedienen darf | `tu`: `start` mit `modus`, `weiter` wahlweise mit `zufall`, `ende` |
| `POST /spielen` | alle im WLAN | `id`, dazu `team`, `choice` oder `hint`. Zurück kommt nur der eigene Stand |
| `GET /raetselbild/ID` | wer den Hinweis geholt hat, nach dem Auflösen alle | das Bild |
| `GET /spiel/loesung` | Spielleitung | Antwort der offenen Runde |
| `GET /live` | alle | der gemeinsame Stand ohne Lösung |

## Bekannte Schwächen

1. **Raten lohnt sich.** Bei vier Antworten bringt blindes Tippen im Schnitt 250 Punkte, falsche Antworten kosten nichts.
2. **Mehrfach mitspielen:** Ein zweites Browserfenster zählt als zweiter Mitspieler.
3. **Fehlende drücken den Schnitt:** Wer das Handy weglegt, kostet sein Team in jeder Runde Punkte.
4. **Spätere Teams** haben die Punkte der früheren Runden nicht.
5. **Gemessen gegen Normwert:** Ein Widerstand mit 4,7 kΩ misst zum Beispiel 4,68 kΩ. Aufgaben mit zwei Teilen rechnen mit den Messwerten, die Farbringe mit dem Normwert.
6. **10 V sind nur gedacht.** Das Gerät misst mit höchstens etwa 4 V. Bei kleinen Widerständen wäre die berechnete Leistung für ein übliches Bauteil mit 0,25 W zu groß, das sagt das Spiel nicht dazu.
7. **Das Foto** hilft bei Bauteilen ohne lesbaren Aufdruck wenig, bei anderen verrät es alles.
8. **Unverschlüsselt:** Im WLAN kann jemand mitlesen. Eine über WLAN angemeldete Spielleitung ruft auch die Lösung über diese Verbindung ab.

## Fragen an die Zweitmeinung

1. Sind Formeln, Hinweise und falsche Antworten fachlich richtig und für die erste Klasse einer HTL verständlich?
2. Soll eine falsche Antwort Punkte kosten, oder reicht es, wenn Hinweise kosten?
3. Soll wer nicht antwortet das Team belasten?
4. Sind zehn Antworten bei „Welche Bauteilgruppe passt?“ zu viele für den Anfang?
5. Welche Aufgabe fehlt, die sich direkt aus einer Messung ergibt?
6. Kommt jemand vor dem Auflösen an die Lösung?
