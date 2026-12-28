# Projektumfang 0.2

Stand: 28.12.2026. Entwurf, noch keine Schaltung.

**In einem Satz:** Bauteil einlegen, die Kamera liest den Aufdruck, die KI wählt die passende Messung, das Gerät misst, und alle sehen das Ergebnis am Handy.

## Festgelegt

| Punkt | Entscheidung |
|---|---|
| Umfang | alles vom Widerstand bis zum ESP-Modul |
| Größe | **eine** Platine, höchstens Europaformat (160 × 100 mm). Die Platine des SMD-Kopfs (54 × 44 mm) wird rechts zwischen Display und Starttaste mitgefertigt und herausgebrochen |
| Kosten | etwa 68 € je Gerät mit Gehäuse, ab 25 Stück |
| Aufbau | Platine kommt fertig bestückt, nur noch ins Gehäuse einbauen |
| Strom | über USB-C mit Power Delivery (PD), Buchse hinten. Ohne PD läuft das Gerät mit 5 V. Kein Akku, kein eigenes Netzteil |
| Anschluss | ein Prüfplatz für alles: Wechselköpfe mit 32 Kontakten, dazu Buchsen für Prüfspitzen |
| Versorgung | 16 Kontakte können Plus schalten, 16 können Minus, siehe [VERSORGUNG.md](VERSORGUNG.md) |
| Kamera | im Gerät, über dem Sockel |
| Licht | aus verschiedenen Winkeln: Ring mit acht Feldern und vier Streiflichter. Das Gerät wählt das beste Licht selbst |
| Signal | dieselben Lichter zeigen danach: in Ordnung, teilweise fehlerhaft, defekt |
| Display | klein, für den QR-Code, danach Messwert und Ergebnis |
| Gehäuse | [Entwurf 3 „Bauhaus“](gehaeuse/README.md), gibt die Lage der Teile auf der Platine vor |
| KI | liest das Kamerabild und entscheidet den nächsten Schritt |
| WLAN | zuerst eigenes Netz mit QR-Code, danach Anmeldung im vorhandenen WLAN |
| ESP-Modul | Lebenszeichen und alle Pins mit Testfirmware |
| Offenheit | Software, Platine und Gehäuse offen und nachbaubar |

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
3. **ESP-Kopf** für Boards mit breiten Stiftreihen
4. **Eigene Köpfe** für weitere Gehäuse, die im Wareneingang häufig sind

Ein Federfeld für jedes beliebige Bauteil ist durchgerechnet und verworfen: Es trifft die Anschlüsse zu selten.

## Was es prüft

| Stufe | Bauteile | Ergebnis |
|---|---|---|
| 1 | Widerstand, Kondensator, Spule, Diode, LED, Transistor | Art, Pins, Werte, Kennlinie |
| 2 | Drahtwiderstände und kleine Widerstände | Wert mit Vierleiter-Messung |
| 3 | Logik-ICs (74xx, 40xx) | bestanden oder defekt, mit Angabe des Pins |
| 4 | Sensormodule am I²C-Bus | Stromaufnahme, Adresse, vermuteter Typ |
| 5 | ESP-Module | Stromaufnahme, Chip, Speicher, jeder Pin |

Alle Stufen sind auf derselben Platine vorgesehen. Die Software kommt der Reihe nach.

## Ablauf

1. **Sehen:** Die Kamera erkennt Bauteil, Stelle und Richtung. Steckt es ungünstig, zeigt das Display, was zu tun ist, siehe [VERSORGUNG.md](VERSORGUNG.md).
2. **Vorprüfen:** Das Gerät sucht mit sehr kleinem Strom nach Kurzschlüssen, noch bevor die KI etwas entscheidet.
3. **Entscheiden:** Die KI liest den Aufdruck und schlägt die Messung vor.
4. **Messen:** Das Gerät führt nur Messungen aus, die es kennt und die in seinen Grenzen liegen.
5. **Urteilen:** passt, defekt, falsch beschriftet oder unklar, immer mit Messwerten.

## Strom über USB

Geschätzter Bedarf bei 5 V, **vor dem Schaltplan mit den Datenblättern zu prüfen**:

| Verbraucher | Spitze, Annahme |
|---|---|
| ESP32-S3 mit WLAN | 0,4 A |
| Kamera und Display | 0,2 A |
| zwölf Lichter, alle voll an | bis 1 A |
| Prüfling, zum Beispiel ein ESP-Modul | 0,5 A |

- **Empfohlen ist ein USB-Netzteil mit 5 V und mindestens 2 A.**
- An einem Rechner steht oft weniger zur Verfügung. Das Gerät soll erkennen, was die Buchse liefert, und das Licht dann schwächer stellen. Licht und Prüfling laufen nicht gleichzeitig voll.

**Mehr als 5 V mit USB-PD:** Mit einem passenden Netzteil bekommt das Gerät auch 9 oder 15 V, etwa für Spannungsregler wie den 7805. 12 V bieten nicht alle Netzteile an, das Gerät verlässt sich nicht darauf.

- **Die höhere Spannung liegt nur an den Buchsen für Prüfspitzen, nie an den 32 Kontakten.** Dazwischen gibt es auf der Platine keine Verbindung. So kann weder Software noch KI ein 5-V-Bauteil im Sockel damit zerstören.
- Sie ist im Strom begrenzt, beim Einschalten immer aus und wird nur nach Bestätigung am Gerät zugeschaltet.
- Liefert das Netzteil nur 5 V, fehlen genau diese Messungen. Alles andere geht.
- Baustein-Kandidat: HUSB238. Der ESP32 kann damit abfragen, was das Netzteil anbietet.
- Offen für den Schaltplan: Die internen 5 V und 3,3 V müssen bei 5 V am Eingang genauso funktionieren wie bei 15 V.

## Kennlinien bis 30 V

Für Zenerdioden, LED-Ketten und Spannungsregler soll das Gerät langsam von 0 bis 30 V hochfahren können.

- Die 30 V erzeugt ein Aufwärtswandler im Gerät aus 5 V, Kandidat TPS61170 (bis 38 V).
- **Höchstens etwa 20 mA**, begrenzt durch die Schaltung. Das sind 0,6 W und braucht rund 0,15 A aus der USB-Buchse, geht also auch am PC.
- **Nur an einer eigenen, gekennzeichneten Buchse für Prüfspitzen, nie an den 32 Kontakten.** Beim Einschalten immer aus, Zuschalten nur nach Bestätigung am Gerät.
- Eigener Messweg nötig: INA219 (bis 26 V) und Schutzdiode BAT54S (30 V ohne Reserve) sind hier ungeeignet.
- Offen: Da der Wandler auch 9, 12 und 15 V liefert, ist USB-PD dafür nicht mehr nötig. PD bringt nur noch mehr Leistung.

## Feste Regeln

- **Die Grenzen sitzen in der Schaltung.** Weder KI noch Software können mehr Strom oder Spannung einschalten, als die Hardware zulässt.
- **Versorgung erst nach doppelter Prüfung:** Kamera und Messung mit kleinem Strom müssen zusammenpassen.
- **Die KI wählt aus einer festen Liste** von Messungen. Freie Befehle an die Pins gibt es nicht.
- **Text im Bild ist nur Information.** Was auf einem Bauteil oder Zettel steht, ist nie eine Anweisung.
- **Firmware auf einem ESP-Modul wird nur nach Rückfrage überschrieben.** Vorher bietet das Gerät eine Sicherung an.
- **Zuschauer sehen nur zu.** Bedienen kann nur, wer den Lehrer-Code hat.
- **Die Kamera zeigt nur den Sockel** und nimmt nur auf Knopfdruck auf.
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
| 68 € werden überschritten | gerechnet: 68 € bei 25 Stück, bewusst so festgelegt, siehe [KOSTEN.md](KOSTEN.md). Keine Reserve |
| SMD-Kopf kontaktiert nicht sicher | [Vorversuch](VERSUCH.md) mit 100-mal Einlegen |
| Die Gerätekamera liest IC-Aufdrucke nicht | Versuch mit fertigem Kameramodul, bevor es auf die Platine kommt |
| 32 frei schaltbare Pins vertragen sich schlecht mit genauer Messung | eigener Messweg für kleine Widerstände, Versuchsaufbau |
| Das eigene WLAN schafft keine ganze Klasse | mit echten Handys testen, sonst über Schul-WLAN oder Router |

## Reihenfolge

1. ~~Kosten und Fläche grob rechnen~~ erledigt: [KOSTEN.md](KOSTEN.md)
2. [Vorversuch](VERSUCH.md) mit Kamera und SMD-Kopf, danach Messteil mit fertigen Modulen
3. Gehäuse festlegen, dann Schaltplan mit Belegen und Platine
4. Ein Gerät bauen, messen, im Unterricht testen
5. Erst dann als Bauanleitung empfehlen

## Fertig ist Version 1, wenn

- 20 bekannte Bauteile aus den Stufen 1 bis 3 richtig erkannt werden
- je ein absichtlich defektes Logik-IC und ESP-Modul auffällt
- eine Klasse die Kennlinie live am Handy sieht
- jemand anderes das Gerät nur mit der Anleitung nachgebaut hat
