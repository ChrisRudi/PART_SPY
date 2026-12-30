# PART_SPY

**Sieht, misst und erkennt Bauteile.** Ein offenes, modulares Prüfgerät für Schule und Werkstatt.

*Open, modular component tester for classrooms: a microscope recognises a part, a tester measures it, and everyone watches live on their phone. Documentation is in German for now.*

![Animation: Zusammenbau, Prüfung eines Logikchips, Schublade und geplante Funktionen](bilder/erklaervideo.webp)

Zusammenbau, Prüfung eines Logikchips, versteckte Schublade und geplante Funktionen: vier Quadranten, SPICE, Frequenzgang, Röntgenblick und Pico programmieren. Gut zwei Minuten. **[Video in Full HD herunterladen](https://github.com/ChrisRudi/PART_SPY/raw/main/bilder/erklaervideo.mp4)** (13 MB, ohne Ton). Es ist eine Animation: Das Gerät ist noch nicht gebaut, die Prüfsoftware noch nicht geschrieben, die Messwerte sind simuliert.

**Das Innenleben:** Ein [zweites Video](https://github.com/ChrisRudi/PART_SPY/raw/main/bilder/platine.mp4) zeigt die Hauptplatine mit allen 356 Bauteilen und ihren zwölf Funktionsgruppen. Als Animation steht es bei der [Hauptplatine](probe/README.md).

## Was es messen soll

- 📏 **Widerstand, Kondensator, Spule:** Art und Wert, kleine Widerstände mit Vierleiter-Messung
- 📈 **Diode, LED, Transistor:** Pins, Werte und Kennlinie
- 🎚️ **MOSFET, JFET, Darlington, Thyristor, Triac:** Schwellspannung, Einschaltwiderstand, Zündstrom
- 🧰 **Spannungsregler, Optokoppler, Gleichrichter, 7-Segment-Anzeigen, Potis, NTC, LDR, TL431:** in Ordnung oder nicht, mit Werten
- 🔲 **Logikchips (74xx, 40xx):** in Ordnung oder defekt, mit Angabe des Pins
- 🌡️ **Sensormodule (I²C):** Stromaufnahme, Adresse und vermuteter Typ
- 📡 **ESP-Module:** Stromaufnahme, Chip, Speicher und jeder Pin
- 🔺 **Operationsverstärker:** Übertragung, Verstärkung, Grenzen
- 🔌 **USB-C-Kabel und Netzteile:** jede Ader einzeln, dazu Spannungen und Leistung, die ein Netzteil anbietet
- ⚡ **Kennlinien bis rund 36 V:** für Transistoren, Zenerdioden und LED-Ketten, auf etwa 20 mA begrenzt

## Was es sonst können soll

- 🔋 **Hauptziel: funktioniert ohne PC.** Bauteil einlegen, Taste drücken, Ergebnis am Display ablesen, ein USB-Netzteil genügt. *Geprüft bisher nur mit einer nachgerechneten Platine, nicht mit echter Hardware. [Stand](firmware/README.md#ohne-pc).*
- 👁️ **Zweites Hauptziel: liest alles, was auf Bauteilen steht, und prüft es nach.** Farbringe, Kurzzeichen und Schriften aller Bauteile, verknüpft mit dem Messwert: „Aufgedruckt 4,7 kΩ, gemessen 9,1 kΩ, also defekt.“ Lesen **und** messen in einem Gerät, das macht PART_SPY besonders. *Bisher geht das mit gezeichneten Farbringen. [Plan](UMFANG.md#lesen-und-messen-verknüpfen).*
- 🔍 **Erkennt das Bauteil:** Die Messung zeigt Art, [Schaltzeichen](live/SCHALTZEICHEN.md) und Belegung, dazu liest die Kamera [Farbringe](firmware/README.md#farbringe). **Geplant:** Die Kamera liest den Aufdruck und erkennt den aufgesteckten Kopf, das Licht stellt sich selbst ein.
- ⏱️ **Macht Versuche sichtbar:** Kondensator laden, prellende Taster, Relais, warme LED, [alle Versuche](live/VERSUCHE.md). *Geprüft bisher nur mit einer nachgerechneten Platine.*
- 🚦 **Zeigt das Ergebnis sofort:** Grünes Licht heißt in Ordnung, Schaltzeichen, Werte und Belegung stehen am Display.
- 📱 **Alle sehen mit:** Kennlinien live auf jedem Handy, Beitritt per QR-Code. *Läuft am PC. Im [WLAN vom Gerät selbst](firmware/README.md#oberfläche-im-wlan) programmiert, noch nicht auf Hardware gelaufen.*
- 🛡️ **Sicher ohne Software:** Strom und Spannung begrenzt die Schaltung selbst.
- 🧩 **Zum Nachbauen:** Platinen, Gehäuse und Software sind offen, das Gehäuse rastet ein.

![Oberfläche am Lehrerrechner: Kennlinie mit vier Quadranten, darüber die Reiter](bilder/live.png)

## Stand

Das Projekt fängt gerade an. **Bisher gibt es Software, aber noch keine gebaute Hardware.** Platinen und Gehäuse sind fertig gezeichnet.

| Baustein | Aufgabe | Stand |
|---|---|---|
| **[firmware](firmware/)** | **Version 0.1:** Programm fürs Kameraboard, das die Hauptplatine schaltet und misst. Dazu das Werkzeug „Messen“ am PC | übersetzt fehlerfrei und mit einer nachgerechneten Platine getestet, **noch auf keiner Hardware gelaufen**. [Inbetriebnahme Schritt für Schritt](firmware/README.md#inbetriebnahme-der-reihe-nach) |
| **[live](live/)** | Oberfläche mit acht Werkzeugen: Prüfen, Bauteil-Decoder, USB-Tester, Module, Kamera, Unterricht, Verlauf, Gerät. Bedient wird am Rechner oder mit dem Code vom Gerät | läuft. Decoder und Unterricht sind fertig nutzbar, **Messungen und Kamerabilder sind simuliert**, außer im Werkzeug „Messen“ am [echten Gerät](firmware/README.md) |
| **[versuch](versuch/)** | Vorversuch: Kameraboard macht Fotos mit zehn Lichtern und prüft den Kontakt der Deckel, die Seite am PC wertet aus | Seite läuft mit nachgebildetem Board, Sketch übersetzt, noch nicht auf Hardware erprobt |
| **[Probe](probe/)** | misst vom Widerstand bis zum ESP-Modul, mit Kamera über dem Sockel, auf einer Platine | [Umfang festgelegt](UMFANG.md), [Platine gezeichnet](probe/README.md), noch nicht gebaut |
| **[Kamerakopf](kamerakopf/)** | runde Platine mit ESP32, Kamera und Leuchtring | gezeichnet, vorerst ersetzt durch ein gekauftes Kameraboard |
| **[Seitenlicht](seitenlicht/)** | zwei schmale Platinen für Licht von der Seite | gezeichnet, vorerst ersetzt durch LEDs vom Streifen |
| **[eye](eye/)** | erkennt Bauteile mit einem USB-Mikroskop | läuft als Chrome-Erweiterung, noch nicht mit allen Bauteilarten getestet |
| **[gehaeuse](gehaeuse/)** | zum Einrasten, für den 3D-Drucker, mit [Zusammenbau in 3D](https://chrisrudi.github.io/PART_SPY/zusammenbau/) | Entwurf 4, noch nicht gedruckt |
| **[koepfe/smd](koepfe/smd/)** | drückt SMD-Bauteile mit einem Deckel auf die Platine | Platine und Druckteile gezeichnet, noch nicht gebaut |
| **MCP** | Ein KI-Assistent liest die Messungen mit und schlägt neue vor, gestartet wird mit der Taste, und nur das, was am Display steht. Einschalten unter **Gerät → KI (MCP)**, nach jedem Start ist alles aus | läuft mit simulierten Werten, nur vom selben Rechner |

Jeder Baustein soll für sich allein nützlich sein. Ein Ordner entsteht erst, wenn etwas darin funktioniert.

## Ausprobieren

**[Demo im Browser](https://chrisrudi.github.io/PART_SPY/demo/):** die Oberfläche mit berechneten Werten, ohne etwas zu installieren. Sie startet mit der Ansicht des Geräts und auf Englisch, **Gerät | PC** und **DE** schalten um. Handys und die KI können dort nicht mitmachen, dafür braucht es das Programm am eigenen Rechner:

Nötig ist nur [Python](https://www.python.org/downloads/) ab 3.9, sonst nichts.

```
git clone https://github.com/ChrisRudi/PART_SPY
cd PART_SPY/live
python start.py --wlan
```

1. Am Rechner öffnet sich die Übersicht mit acht Werkzeugen. Unter **Prüfen** die blaue Taste drücken.
2. Unter **Unterricht** steht der QR-Code, die Klasse scannt ihn. Die Handys müssen im selben WLAN sein.
3. Bauteil wechseln: Die Kurve ändert sich auf allen Handys gleichzeitig.
4. **Unterricht → Challenge:** Das Gerät misst ein verdecktes Bauteil und stellt die Frage dazu. Die Klasse rät in Teams am Handy.

Ohne `--wlan` läuft alles nur auf dem eigenen Rechner. Freigeben geht auch später unter **Gerät → WLAN**. Windows fragt beim ersten Mal nach der Firewall: nur für **private Netzwerke** erlauben.

**English:** Oben rechts schaltet **EN** die Oberfläche um, **DE** wieder zurück. Das Display am Gerät wechselt mit.

**Klappt es im Schul-WLAN nicht?** Viele Schulnetze trennen die Geräte voneinander. Dann hilft ein eigener Router oder der Hotspot des Rechners.

Zuschauer können nichts verstellen. Wer den Code vom Gerät eingibt, bedient wie am Rechner, höchstens sechs Stunden. **Gerät → WLAN** meldet alle ab. Es gibt keine Anmeldung, keine Namen, keine Cookies, und es wird nichts gespeichert. In der Challenge gibt es nur Teams. Nur am Lehrerrechner merkt sich der Browser Sprache, Hell oder Dunkel und die Favoriten.

Unterrichtsblatt: [Kennlinien erraten](unterricht/kennlinien.md)

## Regeln für die Hardware

- **Leistbar:** etwa 115 € je Gerät bei 25 Stück, grob gerechnet. Die Platine wird fertig bestückt bestellt und nur noch ins Gehäuse eingebaut.
- **Nichts erfunden:** Jede Schaltung stützt sich auf ein Datenblatt oder eine erprobte Quelle, und die steht dabei.
- **Sicher ohne Software:** Strom und Spannung begrenzt die Schaltung selbst. Nur Kleinspannung, niemals Netzspannung.
- **Erst gebaut, dann empfohlen:** Eine Bauanleitung gilt als fertig, wenn das Gerät wirklich gebaut und gemessen wurde.
- **Ehrliche Kennzeichnung:** Simulation und Messung sind immer unterscheidbar.

![Gehäuse-Entwurf](bilder/gehaeuse-neu.png)

## Nächste Schritte

Schaltplan, Platinen und Gehäuse sind gezeichnet. Jetzt geht es zweigleisig weiter:

1. **Version 0.1** der Software ist fertig und wartet auf die [erste Platine](firmware/README.md)
2. [Vorversuch](VERSUCH.md): Kamera und SMD-Kopf ausprobieren, dazu Messteil mit fertigen Modulen
3. Den [Teil bis 36 V durchsehen lassen](probe/DURCHSICHT-36V.md)
4. Gehäuse zur Probe drucken, Platinen bestellen, ein Gerät bauen und messen

Der genaue Plan steht im [Projektumfang](UMFANG.md). Was noch kommen könnte, sammelt die [Ideenliste](IDEEN.md). Angeregt durch [component-tester-esp32](https://github.com/szmidtpiotr/component-tester-esp32) und [vi-tester](https://github.com/Vectaro/vi-tester).

## Eigene Messquelle anschließen

`live/quelle.py` ist die Vorlage. Eine Messquelle braucht nur `PARTS`, `RANGES` und `measure(part, range)`; zurück kommt eine Liste aus Spannung (V) und Strom (mA). Für das Transistor-Kennlinienfeld mit vier Quadranten kommen `TRANSISTORS` und `transistor(part)` dazu, beides darf fehlen. `KIND` ordnet jedes Bauteil einem Reiter zu, ohne Eintrag steht es nur unter „Automatisch“ und in der Live-Ansicht. Welche Art es ist, erkennt `auswertung.py` allein aus den Messpunkten. Bauteile mit eigenem Ablauf wie MOSFET, Triac oder Spannungsregler stehen in `live/bauteile.py`, jedes mit Simulation, Messung in den Grenzen der Schaltung und Urteil.

Wie die echte Platine misst, steht in [firmware/README.md](firmware/README.md). Die Firmware lässt sich [im Browser aufspielen](https://chrisrudi.github.io/PART_SPY/). Ohne Hardware ausprobieren: `python start.py`.

Die englischen Texte stehen in `live/englisch.json`. Wer einen deutschen Text ändert, trägt ihn dort nach, sonst bleibt er deutsch.

Die [Demo im Browser](https://chrisrudi.github.io/PART_SPY/demo/) baut GitHub bei jedem Hochladen auf `main` selbst aus dem Ordner `live` ([seite.yml](.github/workflows/seite.yml)). Zum Ausprobieren am eigenen Rechner: `python demo/bauen.py ORDNER` im Ordner `live`.

Tests: im Ordner `live` mit `python -m unittest`, der Decoder mit `node --test test_decoder.js`

## Mitmachen

Ideen, Fehler und Erfahrungen aus dem Unterricht bitte als [Issue](https://github.com/ChrisRudi/PART_SPY/issues). Lizenz: [GPL-3.0](LICENSE) mit einem [Zusatz für die Funk-Bibliotheken](LICENSES/GPL-Zusatz.txt), fremde Teile und ihre Lizenzen stehen in [FREMDTEILE.md](FREMDTEILE.md). Der Aufbau der Oberfläche lehnt sich an die Workbench Toolbox von [TheMakersWorkbench.com](https://themakersworkbench.com) an, der Code ist eigener.
