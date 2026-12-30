# Firmware, Version 0.1

Das Programm für das [Kameraboard](../VERSUCH.md#bestellung) an der [Hauptplatine](../probe/README.md). Es schaltet, liest und schützt. Gemessen und geurteilt wird am PC, siehe [live/echt.py](../live/echt.py).

**Stand 30.12.2026:** übersetzt fehlerfrei mit dem ESP32-Paket 4.0.0. **Noch auf keinem Board gelaufen.** Der Messteil am PC ist mit einem [Nachbau](../live/nachbau.py) getestet, der die Schaltung durchrechnet. Eine zweite Durchsicht gegen Schaltplan und Datenblätter fand elf Fehler, sie sind behoben.

## Ohne Hardware ansehen

```
cd live
python start.py
```

**Gerät | PC** oben rechts zeigt genau das, was am Display des Geräts steht. Was Gerät und Oberfläche können, steht im [Abgleich](ABGLEICH.md).

Im Werkzeug **Messen** legt man ein Bauteil in den nachgerechneten Sockel und drückt „Messen“.

## Was Version 0.1 kann

| Geht | Geht noch nicht |
|---|---|
| Widerstand, Kondensator, Spule, Widerstandsnetzwerk | Triac, unempfindliche Thyristoren |
| Diode, Schottky- und Germaniumdiode, Doppeldiode, LED, zweifarbige und RGB-LED, 7-Segment-Anzeige, Z-Diode | USB-Tester, Module |
| Transistor NPN und PNP mit vier Quadranten, Darlington, Digitaltransistor, Germaniumtransistor | Aufdruck und Kopf mit der Kamera lesen |
| MOSFET, IGBT, JFET N und P, empfindliche Thyristoren, Gleichrichter auch mit defekter Diode, Potentiometer | Berührung des Displays |
| Logikchips aus der [Liste](../live/logik.py) | |
| Spannungsreferenz, auch einstellbar wie TL431 | |
| Mit dem Licht des Rings: Fotowiderstand, Fotodiode, Fototransistor. Optokoppler auch ohne | |
| [Farbringe](#farbringe) mit dem Messwert vergleichen | |
| [Oberfläche im WLAN](#oberfläche-im-wlan) für Handy und PC, vom Gerät selbst | |
| Z-Diode, Diac und Spannungsregler bis 36 V, nur mit der Taste | |
| Verbindungen, Selbsttest mit Abgleich, Foto, Licht, Display, Taste, QR-Code | |

Beine findet das Gerät selbst. Ein isoliertes Gate sucht es bis zu drei Kontakte neben den anderen Beinen.

**Alles in der Tabelle ist nur an nachgerechneten Bauteilen geprüft**, noch nicht an echten. Die Grenzwerte kommen aus Datenblättern, zum Beispiel [BAT85](https://www.vishay.com/docs/85513/bat85s.pdf), [TIP120](https://www.onsemi.com/pdf/datasheet/tip120-d.pdf) und [TL431](https://www.ti.com/lit/ds/symlink/tl431.pdf).

### Was die Messung nicht entscheiden kann

| Bauteil | Warum |
|---|---|
| Triac, unempfindliche Thyristoren | Sie brauchen oft mehr Zünd- und Haltestrom, als die Messleitungen liefern (etwa 9 mA) |
| NTC und PTC | Kalt sehen sie aus wie ein Widerstand. Es braucht Wärme oder die Farbringe |
| Einstellbarer Regler wie LM317 | Er regelt erst mit zwei Widerständen und einer Last |
| Weiße und manche blaue LED | Über 3 V Flussspannung sieht die Suche den Sockel leer |
| Grüne und blaue LED unterscheiden | fast dieselbe Flussspannung |
| Schottky- und Germaniumdiode | Bei manchen Typen überschneiden sich die Werte, dann stehen beide da |
| IGBT ohne Diode oder mit über 4 V Schwellspannung | Die Messleitungen reichen bis 4 V |
| Verluste von Spulen und Kondensatoren | nur bis 2 kHz und so fein, wie es die [Messgrenzen](../live/MESSGRENZEN.md) erlauben |

### Farbringe

Findet die Messung einen Widerstand oder eine Spule, macht die Kamera ein Foto und das Gerät liest die Ringe entlang des Bauteils. Am Display stehen Nennwert und Abweichung.

- **Passt der Messwert nicht,** steht ein Hinweis dabei: überlastet, defekt, falsch gelesen oder bei drei Ringen vielleicht ein NTC. [NTCs von Vishay](https://www.vishay.com/docs/29049/ntcle100.pdf) tragen drei Ringe wie ein Widerstand.
- **Unsicher heißt keine Aussage.** Dann gilt die Messung allein, ebenso ohne Kamera.
- **PTC:** Die Vishay-Reihen [PTCSL03](https://www.vishay.com/docs/29160/ptcsl03.pdf) und PTCSL20 tragen keinen Widerstandswert, nur eine Kennzeichnung der Temperatur. Das Gerät liest sie nicht.
- **Eng gesteckt** (unter 7 mm) sucht es quer zur Kontaktreihe, weil das Teil dann [umgebogen auf dem Sockel](../gehaeuse/README.md#biegelehre-neben-dem-sockel) liegt.
- **Bisher nur mit gezeichneten Farben geprüft:** kein Wert falsch gelesen, etwa jeder elfte ohne Aussage. Farben und Maßstab echter Fotos muss der Vorversuch zeigen.

## Ohne PC

**Ziel:** Das Gerät misst, rechnet und zeichnet selbst, der PC ist Zugabe.

**So geht es:** Auf dem Board laufen dieselben Python-Dateien wie am PC (`echt.py`, `bauteile.py`, `beine.py`, `logik.py`, `display.py` …), ausgeführt von [MicroPython](https://github.com/micropython/micropython/tree/master/ports/embed) innerhalb dieser Firmware. So steht jede Messregel nur einmal im Projekt. Schalten, Lesen und alle Sperren bleiben in C++.

- **Kein PC** (3 Sekunden kein Befehl): Taste kurz misst. Taste lang verbindet mit Handy oder PC, noch einmal lang startet den Selbsttest. Das Display spricht die Sprache, die der PC zuletzt eingestellt hat, am Anfang Englisch.
- **PC meldet sich:** Er übernimmt sofort, eine laufende Messung am Gerät bricht ab.
- **Stürzt das Board ab,** startet es danach ohne die Messprogramme und braucht den PC, bis es einmal ohne Strom war.
- **Rechnet ein Programm zu lange** (8 Sekunden ohne Befehl), schaltet die Firmware alles aus.

| Schritt | Stand |
|---|---|
| Taste am Gerät: Der PC springt zum Ergebnis | fertig, mit dem Nachbau getestet |
| Messprogramme laufen in MicroPython, gleiche Befehle und gleiche Displayseiten wie am PC | fertig, [`test_programm.py`](test_programm.py) prüft alle Bauteile des Nachbaus in beiden Sprachen |
| MicroPython in die Firmware einbauen | übersetzt, **noch auf keinem Board gelaufen** |
| Speicher und Tempo prüfen: Start, Wechselstrommessung, Stapel | offen, braucht das Board |
| Logikchips mit 14 Beinen: Lage und Typ finden, dann prüfen | fertig, mit dem Nachbau getestet |
| Sperrspannung, Z-Diode und Spannungsregler im normalen Ablauf bis 36 V | fertig, mit dem Nachbau getestet |
| Oberfläche kommt über WLAN vom Gerät selbst | Messprogramme und Seite mit nachgemachter Platine und nachgemachtem WLAN getestet ([`test_geraet.py`](test_geraet.py)). Der Teil für Funk und Webserver ([`netz.h`](partspy/netz.h)) ist übersetzt, **aber noch nie gelaufen** |
| Aufdruck lesen | offen, braucht zuerst echte Fotos |

| Datei | Aufgabe |
|---|---|
| [`programm.py`](programm.py) | schreibt die Dateien aus `live/` für MicroPython um |
| [`python/`](python) | kleine Ersatzbibliotheken und `allein.py`, der Ablauf ohne PC |
| [`micropython.py`](micropython.py), [`micropython/`](micropython) | baut daraus die Bibliothek für den Übersetzer |
| [`partspy/allein.h`](partspy/allein.h) | Verbindung zu Schaltern, Taste und Speicher |
| [`partspy/netz.h`](partspy/netz.h) | WLAN, Zugang und Webserver |
| [`seite.py`](seite.py), [`seite/`](seite) | packt die Oberfläche aus `live/` in eine Datei, dazu die Seite zum Einrichten |

## Quiz mit Lehrer-PC

Bei laufendem PC-Programm mit USB-Verbindung erzeugen zehn Sekunden Tastendruck das Ereignis `lehrer`. Ein kürzerer langer Druck meldet beim Loslassen weiterhin `lang`. Ohne PC bleibt das bisherige Verhalten erhalten. Die Antwort auf `taste` enthält zusätzlich die Startkennung des ESP32. Details zum Anmelden stehen in [SPIEL.md](../live/SPIEL.md). Diese Änderung erfordert eine neu übersetzte und aufgespielte Firmware.

## Oberfläche im WLAN

Das eigene WLAN des Geräts dient nur zum Einrichten, wie bei Smart-Home-Geräten. Danach arbeitet es im vorhandenen.

1. **Taste lang drücken.** Am Display steht ein QR-Code, daneben das Kennwort (jedes Mal neu).
2. **Mit dem Handy scannen.** Es verbindet sich mit dem Gerät, die Seite geht von selbst auf. Sonst `http://192.168.4.1` öffnen.
3. **WLAN wählen, Kennwort eingeben,** bei manchen auch einen Benutzernamen. Das Gerät merkt sich das WLAN erst, wenn es wirklich verbunden ist.
4. **Handy zurück ins gewohnte WLAN,** neuen QR-Code am Display scannen: Dieses Handy bedient jetzt.

Zusehen dürfen alle im selben WLAN, der QR-Code dafür steht unter **Unterricht** und **Gerät → WLAN**. Dort lässt sich auch ein anderes WLAN wählen oder der Funk abschalten.

- **Viele zugleich:** Der Prozessor hält 16 Verbindungen. Darum lädt jedes Handy die Seite einmal (rund 70 kB) und fragt dann nur kurz nach Neuem, bei 30 Handys alle 1,5 Sekunden. **Ob 30 wirklich gehen, zeigt erst das echte Board.**
- **Was es am Gerät gibt:** Messen, Bauteil-Decoder, Unterricht (Live-Ansicht), Verlauf, Gerät. Simulationen, Challenge und der Zugang für die KI brauchen das Programm am PC.
- **WLAN mit Benutzername (WPA-Enterprise):** geht mit PEAP oder TTLS. Nur ein eigenes Konto für Geräte verwenden, nie ein persönliches: Es steht lesbar im Speicher, und das Gerät prüft das Zertifikat des Servers nicht. Ein nachgemachtes WLAN mit demselben Namen könnte die Anmeldung also abfangen. Lehnt der Server die Zugangsdaten ab, wartet das Gerät zehn Minuten, damit das Konto nicht gesperrt wird.
- **Geht nicht:** Zertifikate statt Kennwort (EAP-TLS), Anmeldeseiten im Browser und Netze, die Geräte voneinander trennen.
- **Sicherheit:** Bedienen darf nur, wer den Code vom Display hat. Er gilt einmal und zwei Minuten, der vorige Bediener verliert den Zugang. Die Seite läuft unverschlüsselt. Das Kennwort des WLANs steht lesbar im Speicher des Boards: „WLAN ausschalten“ vergisst es, Reste können aber bleiben. **Vor dem Weitergeben den Speicher beim Aufspielen ganz löschen.**
- Das Gerät schickt nichts ins Internet.

**Platz:** Die Oberfläche hat gepackt rund 70 kB, die Messprogramme 130 kB, die ganze Firmware 1,7 MB. Der Speicher am Board fasst 16 MB, eine SD-Karte ist dafür nicht nötig.

**SD-Karte nicht einplanen:** Auf Kameraboards dieser Art hängt der Steckplatz [an GPIO 38 bis 40](https://basic-starter-kit-for-esp32-s3-wroom.readthedocs.io/en/latest/preparation/Notes_For_GPIO.html). Dieselben Leitungen wählen hier Messwandler, Spannungsgeber und Portbausteine aus. Ob das bestellte Board einen Steckplatz hat, ist offen. Wenn ja, muss er leer bleiben.

**Stärkerer Prozessor:** Der ESP32-P4 kann [Texte lesen](https://github.com/espressif/esp-dl/tree/master/models/pp_ocr_v6), braucht aber eine Kamera mit MIPI-Anschluss statt der OV2640, für WLAN einen zweiten Chip und ein anderes Board im Kopf. Er kommt erst infrage, wenn der ESP32-S3 am Aufdruck scheitert.

## Aufspielen

**Das Kameraboard dabei nicht mit der Hauptplatine verbinden.**

**Am einfachsten im Browser:** [chrisrudi.github.io/PART_SPY](https://chrisrudi.github.io/PART_SPY/) in Chrome oder Edge öffnen, Buchse wählen, „Aufspielen“. Es muss nichts installiert werden. Mit einem echten Board ist das noch nicht ausprobiert.

**Oder selbst übersetzen:**

1. Arduino IDE und das Paket **esp32** installieren, wie beim [Vorversuch](../versuch/README.md#aufspielen).
2. `firmware/partspy/partspy.ino` öffnen. Einstellungen: Board **ESP32S3 Dev Module**, PSRAM **OPI PSRAM**, Flash Size **16MB**, Partition Scheme **16M Flash (3MB APP/9.9MB FATFS)**, USB CDC On Boot **Enabled**.
3. [MicroPython 1.29.0](https://micropython.org/download/) als Quelltext entpacken und die Bibliothek bauen: `python firmware/micropython.py QUELLE ZIEL COMPILER`. Der Compiler `xtensa-esp32s3-elf-gcc` kam mit dem Paket esp32. `ZIEL` ist in der Arduino IDE ein neuer Ordner in `Arduino/libraries`. Nach jeder Änderung in `live/` wiederholen.
4. Hochladen.

**Enabled** gilt für den USB-Anschluss der Hauptplatine und die Buchse „USB“ am Kameraboard. An der Buchse „UART“ oder „COM“ braucht es **Disabled**.

**Neue Fassung auf die Seite legen:** beide Varianten mit arduino-cli und `--library ZIEL` übersetzen, dann `python veroeffentlichen.py ORDNER_USB ORDNER_UART`. Das Programm bricht ab, wenn der Compiler einen persönlichen Pfad hineingeschrieben hat oder die Lizenz einer Bibliothek nicht geklärt ist ([`lizenzen.py`](lizenzen.py), [fremde Teile](../FREMDTEILE.md)).

## Verdrahten

Das Flachkabel von `J2` endet am Adapter, von dort gehen Drähte zum Kameraboard. Beides hat im [Gehäuse](../gehaeuse/README.md) seinen Platz: der Adapter im Fuß der Säule, das Board im Kopf. Drähte direkt anlöten, mit Stiftleisten passt das Board nicht hinein. **Zuerst Schritt 1 der Inbetriebnahme, dann verdrahten:** Je nach Kabel ist die Zählung am Adapter gespiegelt.

| Stift von `J2` | Leitung | Kameraboard |
|---|---|---|
| 1 und 2 | +5 V | 5V |
| 4 und 24 | Masse | GND |
| 5 | USB D+ | GPIO 20 |
| 6 | USB D− | GPIO 19 |
| 8 | SPI Takt | GPIO 14 |
| 10 | SPI Daten hin | GPIO 21 |
| 11 | SPI Daten zurück | GPIO 47 |
| 12 | Auswahl Messwandler | GPIO 38 |
| 13 | Auswahl Spannungsgeber | GPIO 39 |
| 14 | Auswahl Portbausteine | GPIO 40 |
| 15 | Auswahl Display | GPIO 41 |
| 16 | Übernahme Schieberegister | GPIO 42 |
| 17 | Messwandler fertig | GPIO 1 |
| 20 | Licht | GPIO 48 |
| 21 | I²C SDA | GPIO 4 |
| 22 | I²C SCL | GPIO 5 |
| 23 | Regelung hohe Spannung | GPIO 46 |
| 25 | Licht mit 5-V-Pegel, kommt aus den Seitenlichtern | DIN am Ring aus LED-Streifen |
| 26 | Messwandler Takt | GPIO 2 |
| 27 | Masse | GND, neben den Takt legen |

- **Stift 18 und 19 bleiben frei:** Die schnellen Leitungen braucht Version 0.1 nicht.
- **Das Licht läuft in einer Kette:** `J4`, linke Säule, `J5`, rechte Säule, `J2` Stift 25, Ring. **Ohne Seitenlichter** an den leeren Plätzen `J4` und `J5` jeweils Fläche 2 mit 3 verbinden, sonst bleibt der Ring dunkel. Leuchtet die falsche LED, in `kamera.h` die Liste `REIHE` umstellen.
- **Drähte kurz halten, höchstens 10 cm.** Über Stift 26 laufen 8 MHz.
- **Immer nur ein USB-Kabel.** Im Betrieb steckt es an der Hauptplatine. Stecken beide, können sich zwei 5-V-Quellen gegenseitig speisen.
- Liegen GPIO 19 und 20 nicht auf den Stiften, bleibt das USB-Kabel am Kameraboard. Ob dessen 5-V-Stift die Hauptplatine dann versorgen darf, vorher im Schaltplan des Boards nachsehen.

## Inbetriebnahme, der Reihe nach

Geht ein Schritt schief: ausstecken und nicht weitermachen.

1. **Ohne Kameraboard, ohne Strom:** Adapter anstecken, mit dem Durchgangsprüfer von `J2` zum Adapter messen. Welcher Stift ist 1? Kein Durchgang zwischen +5 V und Masse?
2. **Die Lötbrücke `JP1` bleibt offen.** So gibt es keine hohe Spannung.
3. **Hauptplatine allein an USB, am besten an einem Netzteil mit Strombegrenzung bei 200 mA:** 5 V und 3,3 V messen. Nichts darf warm werden.
4. **Ausstecken, Kameraboard verdrahten, wieder einstecken.** Am Display steht „PART_SPY 0.1“. Steht das Bild auf dem Kopf: in `anzeige.h` bei `0x36` den Wert `0x60` auf `0xA0` ändern.
5. **Am PC:**

   ```
   python -m pip install pyserial
   cd live
   python start.py --geraet
   ```

6. **Messen → Selbsttest mit leerem Sockel.** Er prüft 3,3 V, den Nullpunkt, den eingebauten 1-kΩ-Widerstand, die Messbereiche, alle 32 Kontakte und alle Schalter. Steht dort „Gerät nicht verwenden“, sagt die rote Zeile, wo man sucht.
7. **Bekannte Teile messen:** 1 kΩ, 100 kΩ, 100 nF, Diode, LED, Transistor. Mit einem Multimeter vergleichen.
8. **Alten Logikchip prüfen**, zum Beispiel 74HC00.
9. **Zuletzt die hohe Spannung:** Erst wenn alles andere stimmt und eine erfahrene Person dabei ist, `JP1` schließen. Dann mit leerem Sockel **Bis 36 V** starten und an Kontakt 1 messen. Danach eine Z-Diode mit 12 V.

## Schutz

- **Jede Schalterstellung wird geprüft,** bevor sie gilt. Die Regeln stehen in [grenzen.h](partspy/grenzen.h): kein Plus und Minus am selben Kontakt, hohe Spannung nur an Kontakt 1 bis 4, nur nach einem Tastendruck und nie zugleich mit der Versorgung.
- **Vor dem Einschalten** sucht das Board mit wenigen Milliampere nach einem Kurzschluss zwischen Plus und Minus. Ausnahme: Läuft ein Chip schon und legt der Logiktest nur weitere Eingänge auf Plus oder Minus, wird nicht neu gesucht. Dann schützt die Strombegrenzung.
- **Vor der hohen Spannung** läuft der Wandler kurz allein mit 8 V, alle Kontakte sind noch getrennt. Regelt er falsch, bleibt der Sockel aus. Beim Hochfahren vergleicht das Programm bei jedem Schritt die Spannung mit dem Sollwert.
- **Nach der hohen Spannung** entlädt das Board das Bauteil und misst nach. Bleibt es geladen, etwa ein Kondensator, verbindet es nichts und bittet, das Bauteil herauszunehmen.
- **Kommt 1,5 Sekunden kein Befehl,** schaltet das Board alles aus.
- **Hängt das Programm,** setzt der Wächter auf der Platine die Portbausteine zurück. Dann ist alles aus.
- **Gegen den Schaltplan geprüft:** `erzeugen.py` liest die Netzliste und schreibt 152 Schalterstellungen in `pruefwerte.h`. Stimmt eine nicht mit `grenzen.h` überein, lässt sich das Programm nicht übersetzen.

## Zum ersten Mal am echten Gerät zu prüfen

- Sind am gekauften Board alle Stifte aus der Tabelle frei und herausgeführt?
- Läuft der Messwandler mit 8 MHz über Flachkabel und Drähte sauber? Sonst zuerst Drähte kürzen.
- Vertragen sich Kamera und Strommesser am selben I²C?
- Wie viel Reststrom haben die Schutzdioden? Die Suche nach Kontakten rechnet ab 3 µA.
- Stimmen Farben und Drehung am Display?
- Stört der Funk die kleinen Messwerte? Dieselben Teile mit und ohne WLAN messen.
- Wie viele Handys hält das Gerät aus, und reicht der Arbeitsspeicher neben Kamera und Messprogrammen?
- Entlädt sich ein Kondensator nach der hohen Spannung wirklich? Mit 1 µF an Kontakt 1 und 6 nachmessen, bevor man es glaubt.

## Dateien

| Datei | Inhalt |
|---|---|
| `partspy/partspy.ino` | Befehle vom PC, alle oben in der Datei erklärt |
| `partspy/grenzen.h` | was erlaubt ist und welche Bits dazugehören |
| `partspy/platine.h` | Bausteine der Hauptplatine, Messen, Taste, Wächter |
| `partspy/anzeige.h`, `kamera.h` | Display, Kamera und Licht |
| `partspy/pruefwerte.h`, `schrift.h` | von `erzeugen.py` geschrieben |
| `../live/display.py`, `geraeteansicht.js` | Seiten fürs Display, dieselbe Anzeige im Browser |
| `../live/messgrenzen.py` | rechnet aus, [was sich messen lässt](../live/MESSGRENZEN.md). Läuft nur am PC |
| `../live/schaltzeichen.py`, `kennwerte.py` | [Schaltzeichen und Schreibweise der Werte](../live/SCHALTZEICHEN.md), für Display und Oberfläche |
| `../live/echt.py` | Messreihen und Urteile |
| `../live/arten.py`, `farbringe.py` | weitere Bauteilarten, Farbringe lesen |
| `../live/messplatz.py` | Taste, Display, Reihenfolge |
| `../live/stand.py` | was gerade gemessen ist und was alle sehen |
| `../live/nachbau.py`, `test_echt.py` | nachgerechnete Platine und Tests |
