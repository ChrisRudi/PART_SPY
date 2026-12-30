# Projektumfang 1.0

Stand: 29.12.2026. Funktionen eingefroren und im [Schaltplan](probe/README.md) gezeichnet.

**In einem Satz:** Bauteil einlegen, die Kamera liest den Aufdruck, die KI wählt die passende Messung, das Gerät misst, und alle sehen das Ergebnis am Handy.

**Hauptziel: Das funktioniert ohne PC.** Messen, Erkennen und Anzeigen laufen im Gerät, ein USB-Netzteil genügt. PC und Handy sind Zugabe: große Ansicht, Unterricht, Verlauf, Datenblätter, KI. Auch den Aufdruck soll das Gerät selbst lesen. Ob das mit dieser Kamera und diesem Prozessor gelingt, zeigen erst echte Fotos. Bis dahin liest ihn eine KI oder ein Mensch.

## Version 1, eingefroren am 29.12.2026

**Regel:** Die Hardware ist breit angelegt, damit später nur noch Software dazukommt. Die Software fängt schmal an. Neue Wünsche kommen in die [Ideenliste](IDEEN.md). Die Hardware ändert sich nur noch, wenn ein Datenblatt, der Platz oder der Preis dazu zwingt.

### Hardware

| Neu | Wofür |
|---|---|
| hohe Spannung bis rund 36 V an Kontakt 1 bis 4, Minus auch an Kontakt 32 | Transistoren (NPN und PNP), Zenerdioden, Diacs, Operationsverstärker. Damit sind 146 von 154 OPVs aus der KiCad-Bibliothek (DIP) versorgbar |
| Stromgrenze 20 mA **vor** diesen Kontakten, schnelle Entladung, Abschalten bei Absturz | schützt Bauteil und Gerät |
| digitaler Ein- und Ausgang an 12 Kontakten: 1, 2, 4, 5, 6, 8, 11, 12, 15, 27, 29, 31, mit 3,3 V oder 5 V | Logikchips. Zusammen mit den vorhandenen Schaltern sind bei allen 292 gezählten Typen alle Eingänge zugleich steuerbar, bisher bei 59 |
| Minus auch an Kontakt 30 | Arduino Nano direkt im Sockel, sonst hat er keine Masse |
| zwei schnelle Leitungen vom Sockel zum ESP32, eine davon auch als Frequenzeingang | ESP-Module, Programmieren, NE555 |
| umschaltbare Rückkopplung: 1, 10, 100, 1000 | Operationsverstärker |
| Berührung am Display anschließen | Reserve, wird nicht gebraucht: Bedient wird nur mit der einen Taste |
| Temperaturfühler am Sockel, genauer Referenzwiderstand | Selbsttest, SPICE-Modelle |
| Piepser | Durchgang hören |
| Schutz vor Fremdspannung und statischer Entladung | Batterie, geladener Kondensator, Schülerhände |
| Reservestecker mit Strom, I²C und zwei freien Leitungen | Versicherung gegen eine spätere Änderung |
| Lötbrücken und Messpunkte je Schaltungsteil, erreichbarer Boot-Taster | schrittweise in Betrieb nehmen, Firmware retten |
| Transistorplatz „36V“ [auf der SMD-Platte](koepfe/smd/README.md#was-hineinpasst) an Kontakt 1 bis 3 | SOT-23-Transistoren mit hoher Spannung |
| zwei USB-C-Buchsen und FUSB302B [auf der SMD-Platte](koepfe/smd/README.md#usb-c-kabel-und-netzteile-prüfen) | USB-C-Kabel und Netzteile bis 20 V prüfen |
| ESP-Kopf und Pico-Kopf, der Pico-Kopf mit Steckstelle für das Debug-Kabel | ESP-Boards und Raspberry Pi Pico |

- **Es entfallen die zwei 30-V-Buchsen.** Zwei Messbuchsen bleiben für die Prüfspitzen, eine links und eine rechts.
- **Die Kamera ist steckbar.** Das Gerät misst auch ohne sie, den aufgesteckten Kopf wählt man dann am Handy oder PC.
- **Der große Raspberry Pi wird nicht angeschlossen.**

### Welche Teile man einspannen kann

Der Hebelsockel hat 2,54 mm Raster und nimmt Reihen von 7,62 bis 15,24 mm. Ein [Marken-Hebelsockel von Aries](https://www.batronix.com/files/Aries/aries_zif.pdf) nimmt Beinchen von 0,38 bis 1,14 mm Breite und 2,8 bis 7,1 mm Länge. **Wir kaufen einen guten Sockel.**

| Bauteil | Einspannen |
|---|---|
| DIP-ICs, TO-220, LEDs, 7-Segment-Anzeigen | direkt |
| Widerstände, kleine Dioden, Kondensatoren | direkt, Drähte biegen |
| TO-126 | direkt, minimal spreizen |
| TO-92, PTC und andere seitlich beschriftete Teile | mit der [Biegelehre](gehaeuse/README.md#biegelehre-neben-dem-sockel) neben dem Sockel. Sie liegen dann flach, die Kamera liest die Schrift |
| Potis, Relais, Quarze, Taster | je nach Modell |
| TO-247, TO-218, TO-3, dicke Dioden | mit drei kurzen Klemmkabeln: Klemme am Bauteil, Stift in Kontakt 1, 2, 3 |
| ESP-Boards, Pico | mit ESP-Kopf oder Pico-Kopf |

**ESP-Kopf und Pico-Kopf sind zwei Platinen**, weil die Masse an verschiedenen Stellen liegt. Beim Pico werden die acht Masse-Pins zusammengelegt und VBUS weggelassen, dann reichen 32 Kontakte. Bei ESP-Boards mit 38 Pins fallen einige weg. Beide passen nicht mehr auf die Europlatine und werden auf Lochraster selbst gelötet. Sie liegen in der [versteckten Schublade](gehaeuse/README.md#die-versteckte-schublade).

### Gewählte Kompromisse

Gerechnet mit [messplan.py](probe/messplan.py) gegen die Netzliste. Geprüft ist nur, ob Leitungen und Schalter reichen, nicht die Genauigkeit.

| Statt | Jetzt | Was man verliert |
|---|---|---|
| digital an 32 Kontakten und Trennschalter | digital an 12, keine Trennschalter | Bei Boards werden die übrigen Pins nacheinander geprüft |
| genau messen überall | sehr kleine Ströme nur an Kontakten ohne Portbaustein, etwa 16 bis 22 | Für solche Messungen steckt man das Teil dort ein |
| 5 V mit vollem Strom an Kontakt 1 und 2 | Triacs an 9, 10, 11 (MT1, MT2, Gate) oder 7, 8, 9 (MT1, Gate, MT2) | Ein Triac, der an Kontakt 1 erkannt wird, muss umgesteckt werden |
| PNP mit hoher Spannung in jeder Lage | in jeder Beinfolge an 1, 2, 3 | An 2, 3, 4 fehlen zwei Beinfolgen |
| OPV-Ausgänge überall bis 36 V | nur Ausgänge an Kontakt 1 bis 4 | Die übrigen Verstärker im Chip werden nur bis etwa 4 V geprüft |

### Software

| Version 1 | danach, jedes für sich |
|---|---|
| Grundbauteile, Dioden, LEDs | Operationsverstärker, LDR mit Leuchtring, Diac und Triac |
| Transistoren mit vier Quadranten. MOSFET, IGBT, JFET, Darlington, Thyristor, Regler, Optokoppler und [weitere](firmware/README.md#was-version-01-kann) erkennt die Firmware an nachgerechneten Bauteilen. Der Triac läuft nur [in der Simulation](live/bauteile.py) | Sensor- und ESP-Module, Programmieren |
| einfache Logikchips | Röntgenblick im Livebild, Lötstellen |
| Durchgang mit Piepser, Selbsttest | SPICE-Modelle aus gemessenen Teilen |
| Eine Taste am Gerät, Ergebnis am Display, Live-Ansicht am Handy | Kabeltester, [Challenge](live/spiel.py), Bauteile paaren, Protokoll |
| MCP: `status`, `foto`, `erkennen`, `messen`, `kennlinie`, `chip_pruefen`, `vergleichen`, `anzeigen`, `verlauf`, `geraet`, `vorschlag_loeschen`. Alle laufen [mit simulierten Werten](live/ki.py), `messen` und `chip_pruefen` startet nur die Taste. Bilder, Messwerte und Vorschläge gibt man einzeln frei | MCP: `livebild`, `ueberblenden`, `pegel`, `pin_setzen`, `takt`, `wahrheitstabelle`, `schwelle`, `spice_modell`, `sichern`, `programmieren`, `serielle_ausgabe` |

### Mit Datenblättern belegt

Kein Versuchsaufbau, die vier heiklen Punkte sind gerechnet. Die hohe Spannung ist zusätzlich simuliert. Gemessen ist noch nichts.

| Punkt | Ergebnis |
|---|---|
| hohe Spannung an Kontakt 1 bis 4 | Der Wandler gibt höchstens 37,1 V ab, erlaubt sind 38 V. Die Trennschalter AO3422 halten 55 V aus, die übrigen Transistoren im Weg 60 bis 150 V. Bei Kurzschluss fließen in der Simulation 20 mA |
| digitale Leitung mit 3,3 V oder 5 V | Der MCP23S17 arbeitet von 1,8 bis 5,5 V. Der SN74LV4T125 davor erkennt 3,3 V auch bei 5 V sicher als „ein“ |
| schnelle Leitung zum Arduino Nano | Der Nano hat 1 kΩ in Reihe. Es bleiben höchstens 1,32 V, bis 1,5 V gilt „aus“ |
| Schwingt ein OPV an den Messleitungen? | Der LM358 bleibt laut Datenblatt stabil, wenn sein Ausgang etwas Strom liefert. Deshalb schaltet das Programm immer den Rückweg über 3,3 kΩ dazu. Andere Typen können empfindlicher sein |

## Festgelegt

| Punkt | Entscheidung |
|---|---|
| Umfang | alles vom Widerstand bis zum ESP-Modul |
| Größe | **eine** Platine, höchstens Europaformat (160 × 100 mm). Die Platine des SMD-Kopfs (54 × 44 mm) wird mitgefertigt und herausgebrochen. Kamera, ESP32 und Lichter werden fertig gekauft |
| Kosten | etwa 115 € je Gerät mit Gehäuse, bei 25 Stück |
| Aufbau | Platine kommt fertig bestückt, nur noch ins Gehäuse einbauen |
| Strom | über USB-C mit 5 V, Buchse hinten. Kein USB-PD, kein Akku, kein eigenes Netzteil |
| Anschluss | ein Prüfplatz für alles: Wechselköpfe mit 32 Kontakten, dazu Buchsen für Prüfspitzen |
| Versorgung | 16 Kontakte können Plus schalten, 16 können Minus. Neu dazu: Minus an 30 und 32. Siehe [VERSORGUNG.md](VERSORGUNG.md) |
| Kamera | im Gerät, über dem Sockel, steckbar und verzichtbar |
| Köpfe erkennen | **optisch**, mit der Kamera, siehe [So erkennt das Gerät den Kopf](gehaeuse/README.md#so-erkennt-das-gerät-den-kopf). Keine Leitung und kein Bauteil dafür nötig |
| Licht | aus verschiedenen Winkeln: Ring mit acht Feldern und vier LEDs von der Seite. Das Gerät wählt das beste Licht selbst |
| Signal | dieselben Lichter zeigen danach: in Ordnung, teilweise fehlerhaft, defekt |
| Bedienung | **nur eine Taste.** Kurz drücken prüft, lang drücken (1 Sekunde) zeigt QR-Code, Adresse und Code zum Bedienen, er gilt einmal und zwei Minuten. Noch einmal lang startet den Selbsttest. Alles andere geht am Handy oder PC |
| Display | 2,8 Zoll, zeigt nur an: Messwert, Ergebnis, QR-Code fürs Handy und Adresse für den PC |
| Oberfläche | Karten, darin Reiter und runde Untermenüs: Prüfen, Bauteil-Decoder, USB-Tester, Module, Kamera, Unterricht, Verlauf, Gerät. Am Rechner [begonnen](live/), das Display am Gerät zeigt kein Menü |
| Gehäuse | [Entwurf 4](gehaeuse/README.md), gibt die Lage der Teile auf der Platine vor |
| KI | liest das Kamerabild und entscheidet den nächsten Schritt |
| WLAN | eigenes Netz mit QR-Code **nur zum Einrichten**, gearbeitet wird im vorhandenen WLAN |
| ESP-Modul | Lebenszeichen und alle Pins mit Testfirmware |
| Offenheit | Software, Platine und Gehäuse offen und nachbaubar |

## Lesen und messen verknüpfen

**Ziel vom 30.12.2026, das Besondere an diesem Projekt:** Das Gerät liest alle Farben, Kurzzeichen und Schriften auf allen Bauteilen und vergleicht sie mit seiner Messung.

| Was auf dem Bauteil steht | Verknüpft mit | Stand |
|---|---|---|
| Farbringe auf Widerstand, Spule, NTC | Messwert, Abweichung, Hinweis auf Defekt | [programmiert](firmware/README.md#farbringe), nur mit gezeichneten Farben geprüft |
| Aufdruck auf Logikchips und gängigen ICs | Typ, Belegung, Prüfung jedes Gatters | Das Zuordnen geht. Das Foto liest noch eine KI oder ein Mensch |
| Zahlencode auf SMD-Widerständen („472“, „4R7“, EIA-96 wie „01C“) | gemessener Widerstand | offen |
| Kurzcode auf SMD-Transistoren und -Dioden („1AM“) | Art und Beine aus der Messung. Sie wählt aus, wenn ein Code mehrere Typen meint | offen |
| Zahlencode auf Kondensatoren („104“) und SMD-Spulen | gemessene Kapazität oder Induktivität | offen |
| Typ auf Transistor, Diode, Regler („BC547B“, „1N4148“, „7805“) | Kennlinie und Grenzen aus dem Datenblatt: passt die Verstärkung zur Gruppe B? | offen |
| Ring oder Strich an Diode, Kerbe und Punkt am IC | gemessene Polung und Lage | offen |

- **Die Messung entscheidet.** Was gelesen wird, schaltet nichts ein, und Unsicheres wird nicht angezeigt.
- **Ohne PC:** Lesen und Vergleichen sollen im Gerät laufen. Eine KI am PC darf helfen, nötig sein soll sie nicht.
- **Ohne Aufdruck** gilt die Messung allein. SMD-Keramikkondensatoren sind meist unbeschriftet.
- **Zuerst der [Vorversuch](VERSUCH.md):** Er zeigt, wie kleine Schrift die Kamera scharf sieht. Für sehr kleine bleibt das USB-Mikroskop aus `eye`.

## Zwei Einsatzgebiete, ein Gerät

| | Unterricht | Wareneingang |
|---|---|---|
| Frage | Was ist das, und wie verhält es sich? | Ist die Lieferung das, was bestellt wurde? |
| Ablauf | einzelnes Bauteil, Kennlinie live für alle | Stichprobe gegen ein **Gutmuster**, Ampel gut / schlecht / unklar |
| Ergebnis | Kurve und Erklärung | Protokoll mit Artikel, Charge, Datum, Messwerten und Foto |

Das Gerät und die Messungen sind gleich, nur die Oberfläche unterscheidet sich.

Der Vergleich mit dem Gutmuster zeigt Abweichungen. Er beweist nicht, dass ein Bauteil echt ist, und ersetzt keine Prüfung nach Norm.

## Wechselköpfe

Das Bauteil liegt auf einem steckbaren Kopf mit 32 Kontakten. Das Grundgerät bleibt gleich:

1. **Hebelsockel** für bedrahtete Teile und ICs, nimmt auch fertige Adapter von Programmiergeräten auf
2. **[SMD-Kopf](koepfe/smd/README.md)** mit einer Platine und zwei tauschbaren Deckeln, die das Bauteil andrücken: von 0603 über SOT, MELF und Dioden bis zu breiten SOIC mit 28 Beinen. Zuerst als [Vorversuch](VERSUCH.md)
3. **ESP-Kopf** und **Pico-Kopf** für Boards mit breiten Stiftreihen
4. **Eigene Köpfe** für weitere Gehäuse, die im Wareneingang häufig sind

Ein Federfeld für jedes beliebige Bauteil ist durchgerechnet und verworfen: Es trifft die Anschlüsse zu selten.

## Was es prüft

| Stufe | Bauteile | Ergebnis |
|---|---|---|
| 1 | Widerstand, Kondensator, Spule, Diode, LED, Transistor | Art, Pins, Werte, Kennlinie, bei Spule und Kondensator auch [Güte, Verlust und Verhalten von 20 Hz bis 2 kHz](live/MESSGRENZEN.md) |
| 2 | Drahtwiderstände und kleine Widerstände | Wert mit Vierleiter-Messung |
| 3 | Logik-ICs (74xx, 40xx) | bestanden oder defekt, mit Angabe des Pins |
| 4 | Sensormodule am I²C-Bus | Stromaufnahme, Adresse, vermuteter Typ |
| 5 | ESP-Module | Stromaufnahme, Chip, Speicher, jeder Pin |

Alle Stufen sind auf derselben Platine vorgesehen. Die Software kommt der Reihe nach.

## Ablauf

1. **Sehen:** Die Kamera erkennt den aufgesteckten Kopf, dann Bauteil, Stelle und Richtung. Steckt es ungünstig, zeigt das Display, was zu tun ist, siehe [VERSORGUNG.md](VERSORGUNG.md).
2. **Vorprüfen:** Das Gerät sucht mit sehr kleinem Strom nach Kurzschlüssen, noch bevor die KI etwas entscheidet.
3. **Entscheiden:** Ohne PC wählt das Gerät die Messung selbst nach dem, was die Vorprüfung findet. Mit PC kann die KI den Aufdruck lesen und eine Messung vorschlagen.
4. **Messen:** Das Gerät führt nur Messungen aus, die es kennt und die in seinen Grenzen liegen.
5. **Urteilen:** passt, defekt, falsch beschriftet oder unklar, immer mit Messwerten.

## Strom über USB

Geschätzter Bedarf bei 5 V, **am ersten Gerät nachzumessen**:

| Verbraucher | Spitze, Annahme |
|---|---|
| ESP32-S3 mit WLAN | 0,4 A |
| Kamera und Display | 0,2 A |
| zwölf Lichter, alle voll an | 0,5 A (Datenblatt: 40 mA je LED) |
| Prüfling, zum Beispiel ein ESP-Modul | 0,5 A |

- **Empfohlen ist ein USB-Netzteil mit 5 V und mindestens 2 A.**
- An einem Rechner steht oft weniger zur Verfügung. Das Gerät soll erkennen, was die Buchse liefert, und das Licht dann schwächer stellen. Licht und Prüfling laufen nicht gleichzeitig voll.

## Kennlinien bis rund 36 V

Für Zenerdioden, LED-Ketten und Spannungsregler soll das Gerät die Spannung langsam hochfahren können. Der Wandler beginnt bei knapp 5 V, darunter misst der normale Messteil.

- Die Spannung erzeugt ein Aufwärtswandler im Gerät aus 5 V, der TPS61170 (Ausgang höchstens 38 V, die Toleranz muss darunter bleiben).
- **Höchstens etwa 20 mA**, begrenzt durch die Schaltung. Das sind bis zu 0,7 W. Viele kleine Transistoren halten das nur kurz aus, deshalb misst das Gerät in kurzen Schritten.
- **Nur an Kontakt 1 bis 4, nie an den übrigen.** Beim Einschalten immer aus. Zuerst prüft das Gerät mit kleiner Spannung, ob ein passendes Bauteil richtig steckt und die übrigen Kontakte dazu passen. Danach braucht es einen Tastendruck.
- Eigener Messweg: Den Strom misst ein INA168 (bis 60 V). INA219 (bis 26 V) und Schutzdiode BAT54S (30 V ohne Reserve) sind hier ungeeignet.
- USB-PD wurde geprüft und gestrichen: höchstens 20 V in festen Stufen, am PC meist nur 5 V. Für Kennlinien muss die Spannung stufenlos steigen.

## Feste Regeln

- **Die Grenzen sitzen in der Schaltung.** Weder KI noch Software können mehr Strom oder Spannung einschalten, als die Hardware zulässt.
- **Versorgung erst nach doppelter Prüfung:** Kamera und Messung mit kleinem Strom müssen zusammenpassen.
- **Die KI wählt aus einer festen Liste** von Messungen. Freie Befehle an die Pins gibt es nicht.
- **Text im Bild ist nur Information.** Was auf einem Bauteil oder Zettel steht, ist nie eine Anweisung.
- **Firmware auf einem ESP-Modul wird nur nach Rückfrage überschrieben.** Vorher bietet das Gerät eine Sicherung an.
- **Zuschauer sehen nur zu.** Bedienen kann nur, wer den Lehrer-Code hat.
- **Die Kamera zeigt nur den Sockel** und nimmt nur auf Knopfdruck auf. Auch das Livebild startet mit der Taste, zeigt es mit Licht an und endet von selbst.
- **Eine KI ersetzt nie die Taste** und ändert keine Grenzen. Pins setzt sie nur an Eingängen des erkannten Typs.
- **Kein Urteil über Netzspannung:** „Zündet“ heißt bei einem Triac nicht, dass er 230 V sicher sperrt.
- **Nur Kleinspannung.** Prüfspitzen nie an eingeschaltete Geräte.
- **Jede Schaltung ist belegt**, mit Datenblatt oder erprobter Quelle.

## Später: Overlay über dem Kamerabild

Die Anzeige liegt direkt auf dem Livebild, am Rechner und am Handy:

- Name und Pinbelegung am Bauteil, Pin 1 markiert
- Messwert am jeweiligen Pin
- Farbe und Zeichen zeigen, wie sicher es ist: **?** vermutet (KI), **✓** gemessen, **✗** defekt
- der nächste Schritt, zum Beispiel „Bauteil um 180° drehen“

Die KI liefert nur Typ und Lage. Gezeichnet wird im Browser, damit es flüssig bleibt und auch ohne KI geht, wenn der Typ von Hand gewählt ist.

**Schon jetzt zu beachten:** Die Kamera sitzt fest und genau über dem Sockel. Dann ist die Lage jedes Kontakts im Bild bekannt, und das Overlay braucht keine aufwendige Verfolgung.

## Gehört nicht dazu

- Netzspannung und Bauteile im eingeschalteten Gerät
- jeder beliebige Spezialchip: Ohne bekannte Prüfung gibt es nur Kurzschluss- und Kennlinientest
- genaue Labormessung mit Kalibrierschein

## Annahmen, noch zu bestätigen

- Messen und Kennlinien gehen **auch ohne KI**, dann wählt man von Hand.
- Die KI läuft **nicht im Gerät**. Das Gerät liefert Bild und Messwerte über MCP an einen PC, dort arbeitet zum Beispiel Claude.
- Sehr kleine Aufdrucke liest das USB-Mikroskop aus `eye` besser. Es bleibt als Ergänzung möglich.

## Größte Risiken

| Risiko | Wie wir es klären |
|---|---|
| Die ursprüngliche Grenze von 65 € wird überschritten | ja: rund 115 € bei 25 Stück, mit den gezeichneten Schaltplänen gerechnet und einseitig bestückt. Günstigere Teile könnten weitere 5 € bringen, siehe [KOSTEN.md](KOSTEN.md) |
| SMD-Kopf kontaktiert nicht sicher | [Vorversuch](VERSUCH.md) mit 100-mal Einlegen |
| Die Gerätekamera liest IC-Aufdrucke oder den Code der Köpfe nicht | Versuch mit fertigem Kameramodul, bevor die Platinen bestellt werden |
| 32 frei schaltbare Pins vertragen sich schlecht mit genauer Messung | eigener Messweg für kleine Widerstände, Versuchsaufbau |
| Der Webserver im Gerät schafft keine ganze Klasse | mit echten Handys testen, sonst Programm am PC |

## Reihenfolge

1. ~~Kosten und Fläche grob rechnen~~ erledigt: [KOSTEN.md](KOSTEN.md)
2. ~~Gehäuse festlegen, Schaltplan mit Belegen und Platine zeichnen~~ erledigt, noch nicht gebaut
3. Prüfsoftware: läuft [mit simulierten Messwerten](live/). Das Programm für die echte Hauptplatine gibt es als [Version 0.1](firmware/README.md), auf Hardware gelaufen ist es noch nicht
4. [Vorversuch](VERSUCH.md) mit Kamera und SMD-Kopf, danach Messteil mit fertigen Modulen. **Erst danach die Platinen bestellen**
5. Ein Gerät bauen, messen, im Unterricht testen
6. Erst dann als Bauanleitung empfehlen

## Fertig ist Version 1, wenn

- 20 bekannte Bauteile aus den Stufen 1 bis 3 richtig erkannt werden
- je ein absichtlich defektes Logik-IC und ESP-Modul auffällt
- eine Klasse die Kennlinie live am Handy sieht
- jemand anderes das Gerät nur mit der Anleitung nachgebaut hat
