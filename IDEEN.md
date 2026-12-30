# Ideenliste

Stand: 29.12.2026. Sammlung, **nichts davon ist gebaut oder getestet**. Was fest zum Gerät gehört, steht im [Projektumfang](UMFANG.md).

**Leitgedanke:** Messen zeigt, wie sich ein Bauteil verhält. Die Kamera zeigt, was es sein soll. Spannend wird es, wo beides zusammenkommt.

## Kommt auf die Platine

Entschieden und eingefroren, siehe [Projektumfang, Version 1](UMFANG.md#version-1-eingefroren-am-29122026). Alles hier darunter braucht nach heutigem Wissen **keine** weitere Platinenänderung.

## Weitere Bauteile

| Bauteil | Was es zeigen kann |
|---|---|
| Transistor | alle vier Quadranten mit wanderndem Arbeitspunkt |
| MOSFET | Einschaltwiderstand R_DS(on): Drain und Source mit eigenen Messleitungen, Gate wahlweise mit 10 V. Der Übergang im Sockel zählt mit, unter etwa 50 mΩ ist der Wert deshalb nur grob (Annahme) |
| LDR, Fotodiode, Fototransistor | Kurve über der Helligkeit, der Leuchtring dimmt selbst durch |
| NTC, PTC | Widerstand, Änderung beim Anfassen |
| Diac, Triac, Thyristor | zündet er, hält er, löscht er? **Sagt nichts über Sicherheit bei Netzspannung** |
| Optokoppler | Verhältnis von Ausgang zu Eingang |
| Operationsverstärker, Komparator | Übertragung, Verstärkung 1 bis 1000, Bode-Diagramm, Offset, Hysterese |
| 7-Segment-Anzeige | welches Segment an welchem Pin, die Kamera sieht, ob es leuchtet |
| Servo, Summer, kleiner Motor | dreht er, tönt er, wie viel Strom? |
| ESP-Boards, Pico, Nano, ATtiny | jeder Pin, programmieren und nachmessen |
| Spannungsregler, kleine Varistoren | Spannung, ab der sie regeln oder leiten |
| Kabel und Stecker | Unterbrechung, Kurzschluss, vertauschte Adern |

## Röntgenblick: das Livebild mit Überblendung

Wie die Bauteil-Fächer in Electronics Workbench, nur mit echten Teilen auf dem Tisch.

- **Chip wird durchsichtig:** Gatter oder Verstärker liegen über dem echten Chip, Leitungen leuchten nach dem **gemessenen** Pegel.
- **Pin im Bild antippen:** Der Eingang schaltet um, das Gatter reagiert.
- **Zeitlupe:** Zähler und Flipflops Takt für Takt.
- **Schaltschwelle suchen:** Die Spannung fährt langsam hoch, im Bild kippt das Gatter.
- **Widerstand:** jeder Farbring mit Ziffer, Sollwert und Messwert. `eye` kann Farbringe, Pinbilder und Schaltzeichen schon.
- **Boards:** Name und Funktion an jedem Pin, defekte Pins in Rot.
- **Logik-Umwandler:** unbekannter Chip → Wahrheitstabelle → Formel → Schaltbild.

## SPICE aus echten Teilen

- Modell von genau diesem Transistor oder OPV, für KiCad und LTspice. Gilt nur im gemessenen Bereich, ohne Kapazitäten von wenigen pF und ohne Schaltzeiten in ns.
- Zehn Stück messen: Die echte Streuung geht in die Simulation.
- Der Assistent misst über das eine MCP und setzt das Modell über das KiCad-MCP in den Schaltplan ein.

## Schaltungen auf der echten Kennlinie

Vermerkt am 30.12.2026. Alles liegt über dem **gemessenen** Kennlinienfeld des eingelegten Teils, das Diagramm lässt sich auf den ganzen Schirm vergrößern.

- **Transistor als Schalter:** Last und Versorgung wählen, die Arbeitsgerade erscheint. Der Basisstrom zeigt, wie weit übersteuert ist: Übersteuerungsfaktor = Basisstrom × Verstärkung / Laststrom. Dazu Sättigungsspannung, Verlustleistung und der passende Basiswiderstand.
- **Transistor als Verstärker:** Arbeitspunkt mit dem Finger auf der Arbeitsgeraden schieben und zusehen, wann das Signal oben oder unten abgeschnitten wird. Klassen A, B, AB und C zum Umschalten, mit Verzerrung und Wirkungsgrad. Klasse D gehört zum schnellen Schalten.
- **MOSFET beim schnellen Schalten:** Verlustleistung über der Frequenz, getrennt nach Leiten, Umschalten und Gate-Ansteuerung. Einschaltwiderstand und Schwelle sind gemessen. Schaltzeiten und Gate-Ladung kommen **aus dem Datenblatt**, für Nanosekunden ist das Gerät zu langsam. Das muss im Bild dabeistehen.
- **Bereich ohne Messung:** Das Gerät misst nur mit einigen Milliampere und wenigen Volt. Was darüber hinausgeht, ist gerechnet und wird anders gezeichnet.

## Basiswissen am eingelegten Bauteil

Vermerkt am 30.12.2026. Unter jedem Messergebnis ein Knopf **„Verstehen“** mit immer denselben vier Teilen:

1. **Merksatz** in einem Satz
2. **Formel** mit den gerade gemessenen Werten
3. **Ausprobieren** mit einem Schieberegler
4. **Typischer Fehler**, etwa „LED ohne Vorwiderstand“

| Bauteil | Basiswissen | Was man am echten Teil sieht |
|---|---|---|
| Widerstand | Ohmsches Gesetz, Toleranz, E12-Reihe, Leistung | Gerade durch den Nullpunkt, Farbringe gegen Messwert |
| Zwei Widerstände | Reihe, parallel, belasteter Spannungsteiler | Rechnung und Messung nebeneinander |
| Kondensator | Laden und Entladen, τ = R · C, Blindwiderstand | nach 1 τ sind es 63 %, nach 5 τ fast voll |
| Spule | Trägheit des Stroms, Güte, warum die Freilaufdiode nötig ist | der Wechselstromwiderstand steigt mit der Frequenz |
| RC-Glied | Tiefpass, Hochpass, Grenzfrequenz | Bode-Diagramm, aus den gemessenen Werten gerechnet |
| Diode | Flussspannung, Silizium, Schottky und Germanium im Vergleich | drei Kurven übereinander |
| LED | Vorwiderstand berechnen, Farbe und Flussspannung | der passende Normwert für genau diese LED |
| Gleichrichter | Einweg, Brücke, Glättung, Restwelligkeit | Kurven, aus der gemessenen Diode gerechnet |
| Z-Diode | Spannung stabilisieren, kleinster und größter Strom | Knick bei der Zenerspannung |
| Transistor | Stromverstärkung, UBE sinkt mit der Wärme | Finger drauf, der Wert wandert |
| MOSFET | Spannung statt Strom steuert, reichen 3,3 V vom ESP32? | klare Antwort für genau diesen MOSFET |
| NTC, Fotowiderstand | Sensor im Spannungsteiler, Schaltschwelle | Kurve beim Erwärmen oder Beleuchten |
| Taster, Relais | Prellen, Entprellen, Freilaufdiode | das Prellen, [gibt es schon](live/VERSUCHE.md) |
| Logikchip | Wahrheitstabelle, Pegel, offene Eingänge | Gatter schalten und zusehen |

- **Zuerst:** LED-Vorwiderstand, „Reichen 3,3 V vom ESP32?“ beim MOSFET und der belastete Spannungsteiler.
- **Gerechnetes kennzeichnen:** Was nicht gemessen, sondern aus Messwerten gerechnet ist, steht als „gerechnet“ dabei.
- **Fürs Quiz:** Aus Merksatz, Formel und typischem Fehler lassen sich neue Fragen für die Challenge bauen.

## Gleichstromtechnik

Vermerkt am 30.12.2026. Steht in der HTL Elektrotechnik im 1. Jahrgang, mit Leistung, Wirkungsgrad, Anpassung und linearen Netzwerken. Die Widerstände sind gemessen, die Kurven über der Last gerechnet und so gekennzeichnet.

| Thema | Was man am Gerät machen könnte |
|---|---|
| Belasteter Spannungsteiler | zwei Widerstände einlegen, die Last mit dem Schieberegler ändern und zusehen, wie die Spannung einbricht |
| Innenwiderstand | ein eingelegter Widerstand spielt den Innenwiderstand, aus Leerlauf und Last wird er berechnet |
| Leistungsanpassung | Leistung über dem Lastwiderstand, am größten bei Last = Innenwiderstand |
| Wirkungsgrad | dieselbe Kurve dazu: Bei Anpassung sind es nur 50 % |
| Ersatzspannungsquelle | der Spannungsteiler verhält sich wie eine Quelle mit Innenwiderstand |
| Messgerät belastet mit | warum ein Voltmeter an hochohmigen Teilen zu wenig anzeigt |
| Kennlinie und Last | Arbeitsgerade: Wo treffen sich Quelle und LED? |

**Echte Batterie:** erst, wenn geklärt ist, ob das Messteil eine fremde Spannung verträgt.

## Filter und Oszillatoren

Vermerkt am 30.12.2026. Im Lehrplan stehen Filter in der HTL Elektrotechnik im 2. und 5. Jahrgang, Filter und Oszillatoren in der HTL Elektronik im 4. Jahrgang, Kippschaltungen dort im 3. Jahrgang.

| Filter | Was man sehen könnte |
|---|---|
| RC-Tiefpass und RC-Hochpass | Bode-Diagramm mit Betrag und Phase, Grenzfrequenz f = 1 / (2π · R · C) mit den gemessenen Werten |
| RL-Glied | dasselbe mit einer Spule, ihr Drahtwiderstand verschiebt die Kurve |
| Schwingkreis | Resonanz, Güte und Bandbreite. Mit 10 mH und 1 µF liegt sie bei etwa 1,6 kHz |
| Bandpass, Bandsperre | aus zwei Gliedern zusammengesetzt |
| Aktiver Filter mit Operationsverstärker | Verstärkung und Steilheit, 1. gegen 2. Ordnung |
| Filter hören und sehen | Rechteck hinein: Was bleibt nach dem Tiefpass übrig? |

| Oszillator | Was man sehen könnte |
|---|---|
| Schmitt-Trigger mit RC-Glied | die gemessenen Schaltschwellen bestimmen die Frequenz |
| NE555 | Frequenz und Tastverhältnis, f ≈ 1,44 / ((R1 + 2 · R2) · C) |
| Astabile Kippstufe | zwei Transistoren schalten sich gegenseitig um |
| Wien-Brücke | schwingt ab dreifacher Verstärkung: darunter klingt es ab, darüber wird es verzerrt |
| Phasenschieber | drei gleiche RC-Glieder und mindestens 29-fache Verstärkung |
| LC-Oszillator | Colpitts und Hartley, nur gerechnet |

- **Mit dem Schieberegler:** Verstärkung ändern und zusehen, wann es zu schwingen beginnt.
- **Gemessen oder gerechnet:** Einzelne Bauteile misst das Gerät, die Kurve der ganzen Schaltung wird daraus gerechnet. Ob sich ein eingelegtes RC-Glied auch direkt bis 2 kHz nachmessen lässt, ist zu prüfen.
- **Grenze:** Über 2 kHz gibt es nur Rechnung. Quarze und Hochfrequenz kann das Gerät nicht messen.
- **Zuerst:** RC-Tiefpass und Schmitt-Trigger-Oszillator. Beide brauchen nur wenige Teile.

## Genau messen

Die Taste am Gerät misst schnell. Am PC und über MCP könnte es zusätzlich eine genaue Messung geben: länger, mit mehr Punkten und mit Streuung, etwa „283 ± 2“. Am meisten bringt das bei Transistorkennlinien, Transistorpaaren und beim Vergleich mit einem Gutmuster. Vorher ist ein Selbsttest nötig, denn mehr Zeit hilft nur gegen Rauschen, nicht gegen feste Fehler.

## Gepolte Kondensatoren

- **Zuerst die Kamera:** Beim Elko markiert der Streifen meist Minus, beim Tantal meist Plus. Deshalb muss auch die Bauform erkannt sein, nicht nur der Streifen.
- **Dann richtig herum messen:** Plus und Minus kommen an die passenden Kontakte. Erst damit sind Leckstrom und Laden mit höherer Spannung sinnvoll.
- **Unsicher oder kein Bild:** nachfragen und nur mit kleiner Spannung messen. Die Polung durch Ausprobieren zu suchen, belastet das Bauteil.
- **Zur Kontrolle:** Falsch herum fließt meist deutlich mehr Leckstrom. Als Hinweis brauchbar, als Beweis nicht.

## Programmieren und nachmessen

Der Assistent schreibt das Programm, das Gerät lädt es nach Tastendruck und **misst nach, ob der Pin wirklich tut, was er soll**. Vorher wird der alte Inhalt gesichert, wenn der Chip das zulässt. Fuses bleiben tabu.

## Mit Kamera und Licht

- **Lötstellen beurteilen:** Ring und Seitenarme leuchten in verschiedenen Farben, so wird die Neigung des Zinns sichtbar. Findet Brücken, zu wenig Zinn und schiefe Teile. Kalte Lötstellen nur als Verdacht, unter Bauteilen gar nichts.
- **Sehen, dann nachmessen:** Die Kamera markiert eine verdächtige Stelle, die Messspitzen bestätigen sie.
- **Suchbild:** Foto einer guten Platine und einer fremden übereinander. Was fehlt, was ist verdreht?
- **Farbempfindlichkeit:** Fotodiode oder LDR nacheinander mit Rot, Grün und Blau beleuchten. Welche Farbe „sieht“ das Bauteil?
- **Leuchtet sie richtig?** Die Kamera vergleicht die Farbe mehrerer LEDs und findet Ausreißer.
- **Farbringe lesen:** hilft beim Lernen und bei Rot-Grün-Schwäche.
- **Zeitraffer:** Kristalle, Rost oder Pflanzen mit gleichbleibendem Licht.

## Für den Unterricht

- **Fehler finden:** Defekte Teile aus der Restekiste werden zur Prüfungsaufgabe.
- **Vorhersage zeichnen:** Jeder malt zuerst die erwartete Kurve aufs Handy, dann kommt die echte darüber.
- **LED rückwärts:** Eine LED ist auch ein Lichtsensor. Das Gerät zeigt es live.
- **Transistor als Thermometer:** UBE sinkt um rund 2 mV je Grad, der Finger reicht zum Ausprobieren.
- **Bleistift-Widerstand:** dicke und dünne Striche auf Papier messen, danach Salzwasser und die Zitronenbatterie.
- **Hörbare Kennlinie:** Der Ton steigt mit dem Strom. Hilft auch, wenn jemand schlecht sieht.
- **Kurven-Duell:** Welche Gruppe findet in der Restekiste das Teil, das am besten zur vorgegebenen Kurve passt?

### Challenge: das Klassenspiel

Die erste Version läuft in [live](live/spiel.py), bisher mit der nachgerechneten Platine.  [Die ganze Spiellogik](live/SPIEL.md). Das Gerät misst ein echtes Bauteil, behält das Ergebnis für sich und stellt daraus die Frage. Die Klasse antwortet am Handy.

**Eine Runde:** Bauteil verdeckt einlegen, Taste drücken, raten lassen, Taste drücken, Auflösung. Die Lehrkraft braucht nur die eine Taste.

| Teil | Erste Version |
|---|---|
| Auswahl | Erste Klasse: nur Widerstände. Kondensatoren und Spulen. Alle Bauteile gemischt |
| Fragen | Welche Bauteilart, welcher Wert, Farbringe, Strom, Leistung. Bei zwei gleichen Teilen auch in Reihe, parallel und Spannungsteiler. Ein eingelegtes Set reicht für viele Fragen, sie kommen zufällig. Alles folgt aus der Messung, ohne Fragensammlung. Ist sie unklar, gibt es keine Frage |
| Hinweise | Die Zahl der Beine steht dabei. Weitere holt jeder selbst am Handy, jeder kostet Punkte: zwei gemessene Punkte im Diagramm, vier Punkte, „Wird eingesetzt für“, ganze Kennlinie, zuletzt das Foto. Bei Bauteilen mit drei Beinen sagt das Gerät statt der Punkte, was es gemessen hat |
| Punkte | Richtig 1000, je Hinweis weniger. Kein Bonus für Schnelligkeit, sonst wird geraten statt überlegt |
| Teams | Es zählt der Durchschnitt, damit ungleich große Teams fair sind. Eine Rangliste einzelner Schüler gibt es nicht |
| Auflösung | Messwerte, Kennlinie, Schaltzeichen, Beine und wie die Klasse geantwortet hat |

- **Die Lösung bleibt geheim:** Bis zur Auflösung darf sie weder am Display noch in `/live`, im Verlauf oder über MCP stehen.
- **Ohne Namen:** nur Team und Zufallsnummer, nach der Stunde ist alles weg.
- **Später:** Punkte bis 30 V in beide Richtungen, Beine zuordnen, defekt oder in Ordnung, „Welche Messung brauchst du?“, ein blickdichter Deckel für den Sockel.

## Was der Lehrplan noch hergibt

Vermerkt am 30.12.2026, nach einem Vergleich mit den Lehrplänen für HTL und Berufsschule. Das Gerät deckt den Teil rund um Bauteile, Kennlinien und Messen ab, **nicht den ganzen Lehrplan**.

| Lehrstoff | HTL Elektronik | HTL Elektrotechnik | Berufsschule Elektronik |
|---|---|---|---|
| Bauteile erkennen | 1. Jahrgang | 1. Jahrgang | 1. Klasse |
| Dioden, Transistoren, FET, LED | 2. und 3. Jahrgang | 3. Jahrgang | alle Klassen |
| Logikchips messen, Fehler suchen | 2. und 3. Jahrgang | 2. und 4. Jahrgang | alle Klassen |
| Kondensator laden, Schaltvorgänge | 2. Jahrgang | 3. Jahrgang | alle Klassen |
| Spannungsregler, Leistungshalbleiter | 3. und 4. Jahrgang | 3. und 4. Jahrgang | Hauptmodul Angewandte Elektronik |

Die Lehrpläne nennen oft nur Oberbegriffe wie „aktive Bauelemente“. Die Zuordnung zu einzelnen Bauteilen ist deshalb unsere. In der Berufsschule Elektrotechnik geht es mehr um Anlagen und Gebäude, dort passen vor allem Grundlagen, Relais und Leistungselektronik.

1. **Lehrplan-Filter:** Schulart und Jahrgang wählen, dann erscheinen passende Übungen und Quizfragen.
2. **Laborprotokoll:** Aufgabe, Schaltung, Messwerte, Diagramm und ein leeres Feld für die eigene Auswertung.
3. **Messfehler verstehen:** zehnmal messen, dann Mittelwert, Streuung und Toleranz zeigen. Passt zu [Genau messen](#genau-messen).
4. **Wechselstrom sichtbar machen:** Zeigerdiagramm, Blindwiderstand und Resonanz bis 2 kHz.
5. **Lautsprecher und Übertrager:** Resonanz und Übersetzungsverhältnis messen.
6. **Kühlung:** aus Verlustleistung und Wärmewiderstand laut Datenblatt den Kühlkörper berechnen. Fehlt das Datenblatt, gibt es kein Ergebnis.
7. **Logikfamilien vergleichen:** Passt der Ausgang des einen Chips zum Eingang des anderen?
8. **Abtasten:** zeigen, wie zu wenige Messpunkte ein falsches Signal vortäuschen.

- **Zuerst:** Lehrplan-Filter, Laborprotokoll und Messfehler.
- **Geht damit nicht:** Netzspannung und Installation, Motoren, SPS, Hochfrequenz, Quarze, Schaltzeiten in Nanosekunden, EMV und Netzwerke.
- **Gelesen:** [HTL Elektronik](https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40234867/NOR40234867.pdf) und [HTL Elektrotechnik](https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40234868/NOR40234868.pdf), beide in der Fassung vom 1.9.2021, dazu die steirischen Landeslehrpläne für die Berufsschule, [Elektronik](https://www.berufsschulen.steiermark.at/cms/dokumente/11089850_74835980/9c9dc147/Elektronik.pdf) und [Elektrotechnik](https://www.berufsschulen.steiermark.at/cms/dokumente/11089850_74835980/4ba657c8/Elekrotechnik.pdf) (diesen nur nach Stichworten). Ob es neuere Fassungen gibt, ist vor dem Bauen zu prüfen.

## Für Werkstatt und Reparatur

- **Unbekannter Logikchip:** ohne lesbaren Aufdruck alle bekannten Wahrheitstabellen durchprobieren und den Typ erraten. Erst, wenn Plus und Minus sicher gefunden sind.
- **Bauteile paaren:** zwei möglichst gleiche Transistoren oder LEDs finden.
- **Restekiste sortieren:** einlegen, Wert und Fach ablesen, Bestand zählt mit.
- **Steckbrief drucken:** Foto, Kennlinie und Belegung als Etikett mit QR-Code für die Schublade.
- **Bauteil-Fingerabdruck:** Messwerte speichern und später dasselbe Teil wiedererkennen. Altert es?
- **Reparaturcafé:** ausgelötete Teile prüfen und zählen, wie viele gerettet wurden.
- **Langsames Oszilloskop:** kleine Spannungen an den Messbuchsen live am Handy. Wie schnell es wird, ist zu messen.
- **Datenblatt-Abkürzung:** Das Display zeigt einen QR-Code zum Datenblatt des erkannten Typs.

## Verrückt, aber reizvoll

- **Zufall aus dem Bauteil:** Das Rauschen einer Zenerdiode würfelt.
- **Kennlinien-Sammelkarten:** Jede Klasse sammelt Bauteile mit Bild und Werten.
- **Weltkarte der Bauteile:** Schulen teilen Messungen freiwillig und ohne Namen. Wie stark streut ein BC547 wirklich?
- **Das Gerät erklärt sich selbst:** „Ich lege jetzt 0,6 V an die Basis, schau, was passiert.“

## Meine drei Favoriten

1. **Challenge:** wenig Aufwand, geht schon mit der Simulation in [live](live/), und jede Klasse versteht es sofort.
2. **Lötstellen beurteilen:** nutzt Licht und Kamera, die ohnehin da sind.
3. **LDR mit Leuchtring:** misst und beleuchtet zugleich, ganz ohne Zubehör.

## Bewusst nicht

- Netzspannung und Prüfungen am Körper
- „sicher“ oder „echt“ versprechen: Das Gerät zeigt Abweichungen, es stellt keine Zeugnisse aus
- Fotos von Personen. Lötstellenfotos gehen an den KI-Anbieter, das muss vorher klar sein

## Zuerst klären

Zwei [Versuche](VERSUCH.md) entscheiden über das meiste hier: Ist ein Aufdruck aus 10 cm lesbar? Und misst das Messteil auf dem Steckbrett richtig?
