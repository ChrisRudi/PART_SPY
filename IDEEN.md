# Ideenliste

Stand: 29.12.2026. Sammlung, **nichts davon ist gebaut oder getestet**. Was fest zum Gerät gehört, steht im [Projektumfang](UMFANG.md).

**Leitgedanke:** Messen zeigt, wie sich ein Bauteil verhält. Die Kamera zeigt, was es sein soll. Spannend wird es, wo beides zusammenkommt.

## Kommt auf die Platine

Diese Punkte betreffen die Hardware und müssen **vor der Bestellung** in den Schaltplan.

| Punkt | Wozu | Stand |
|---|---|---|
| Selbsttest | genauer Referenzwiderstand an Bord, das Gerät merkt, wenn es falsch misst | gewünscht, noch nicht gezeichnet |
| Schutz vor Fremdspannung | Batterie oder geladener Kondensator am Eingang | gewünscht, noch zu klären, wie viel Spannung |
| Schutz vor statischer Entladung | Sockel und Buchsen werden ständig angefasst | gewünscht, noch nicht gezeichnet |
| Piepser | Durchgang hören, während man auf die Messspitzen schaut | gewünscht, noch nicht gezeichnet |
| Hebelsockel tauschbar | er verschleißt als Erstes | schon so geplant: gesteckt, nicht gelötet |
| 30 V an Kontakt 1 bis 3 | Transistoren ohne Adapter, jeder Kontakt kann Kollektor, Basis oder Emitter sein | gewünscht, Bedingungen unten |

**Bedingungen für die 30 V an den Kontakten**

- Die Grenze von 20 mA sitzt vor den drei Kontakten, nicht erst im Rückweg.
- Erst mit kleiner Spannung prüfen: Steckt wirklich nur ein passendes Bauteil drin, sind die anderen 29 Kontakte leer?
- Danach Tastendruck. Nach einem Absturz geht die Spannung von selbst aus, nach der Messung wird schnell entladen.
- Kurze Messungen: 30 V mal 20 mA sind 0,6 W, zu viel für viele kleine Transistoren.

**Ebenfalls gewünscht**, falls Platz und Preis es zulassen:

- **Etwa 36 V statt 30 V:** Der gängige Diac DB3 zündet erst bei 28 bis 36 V. Der Wandler TPS61170 darf höchstens 38 V liefern, die Toleranz muss darunter bleiben.
- **PNP mit hoher Spannung:** Die Basis bekommt einen eigenen Stromweg.
- **Mehr Strom für Triacs:** die 5-V-Versorgung auch an Kontakt 1 und 2.
- **SMD-Transistoren an Kontakt 1 bis 3:** eigener Platz auf der [SMD-Platte](koepfe/smd/README.md), heute liegen sie an anderen Kontakten.

**Noch offen:** Können dafür die zwei 30-V-Buchsen entfallen? Die zwei Messbuchsen bleiben für Prüfspitzen nötig.

## Weitere Bauteile

| Bauteil | Was es zeigen kann |
|---|---|
| Transistor | alle vier Quadranten mit wanderndem Arbeitspunkt |
| LDR, Fotodiode, Fototransistor | Kurve über der Helligkeit, der Leuchtring dimmt selbst durch |
| NTC, PTC | Widerstand, Änderung beim Anfassen |
| Diac, Triac, Thyristor | zündet er, hält er, löscht er? **Sagt nichts über Sicherheit bei Netzspannung** |
| Optokoppler | Verhältnis von Ausgang zu Eingang |
| Spannungsregler, kleine Varistoren | Spannung, ab der sie regeln oder leiten |
| Kabel und Stecker | Unterbrechung, Kurzschluss, vertauschte Adern |

## Mit Kamera und Licht

- **Lötstellen beurteilen:** Ring und Seitenarme leuchten in verschiedenen Farben, so wird die Neigung des Zinns sichtbar. Findet Brücken, zu wenig Zinn und schiefe Teile. Kalte Lötstellen nur als Verdacht, unter Bauteilen gar nichts.
- **Sehen, dann nachmessen:** Die Kamera markiert eine verdächtige Stelle, die Messspitzen bestätigen sie.
- **Suchbild:** Foto einer guten Platine und einer fremden übereinander. Was fehlt, was ist verdreht?
- **Farbempfindlichkeit:** Fotodiode oder LDR nacheinander mit Rot, Grün und Blau beleuchten. Welche Farbe „sieht“ das Bauteil?
- **Leuchtet sie richtig?** Die Kamera vergleicht die Farbe mehrerer LEDs und findet Ausreißer.
- **Farbringe lesen:** hilft beim Lernen und bei Rot-Grün-Schwäche.
- **Zeitraffer:** Kristalle, Rost oder Pflanzen mit gleichbleibendem Licht.

## Für den Unterricht

- **Blackbox:** Ein Bauteil steckt verdeckt im Sockel. Die Klasse sieht nur die Kennlinie und tippt am Handy, was es ist. Danach löst die Kamera auf.
- **Fehler finden:** Defekte Teile aus der Restekiste werden zur Prüfungsaufgabe.
- **Vorhersage zeichnen:** Jeder malt zuerst die erwartete Kurve aufs Handy, dann kommt die echte darüber.
- **LED rückwärts:** Eine LED ist auch ein Lichtsensor. Das Gerät zeigt es live.
- **Transistor als Thermometer:** UBE sinkt um rund 2 mV je Grad, der Finger reicht zum Ausprobieren.
- **Bleistift-Widerstand:** dicke und dünne Striche auf Papier messen, danach Salzwasser und die Zitronenbatterie.
- **Hörbare Kennlinie:** Der Ton steigt mit dem Strom. Hilft auch, wenn jemand schlecht sieht.
- **Kurven-Duell:** Welche Gruppe findet in der Restekiste das Teil, das am besten zur vorgegebenen Kurve passt?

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

1. **Blackbox:** wenig Aufwand, geht schon mit der Simulation in [live](live/), und jede Klasse versteht es sofort.
2. **Lötstellen beurteilen:** nutzt Licht und Kamera, die ohnehin da sind.
3. **LDR mit Leuchtring:** misst und beleuchtet zugleich, ganz ohne Zubehör.

## Bewusst nicht

- Netzspannung und Prüfungen am Körper
- „sicher“ oder „echt“ versprechen: Das Gerät zeigt Abweichungen, es stellt keine Zeugnisse aus
- Fotos von Personen. Lötstellenfotos gehen an den KI-Anbieter, das muss vorher klar sein

## Zuerst klären

Zwei [Versuche](VERSUCH.md) entscheiden über das meiste hier: Ist ein Aufdruck aus 10 cm lesbar? Und misst das Messteil auf dem Steckbrett richtig?
