# PART_SPY Challenge im Klassenversuch

**Diskussionsstand vom 30.12.2026** · Ergänzung zu [SPIEL.md](SPIEL.md) für die PC-Ansicht unter **Unterricht → Challenge**.

## Was soll die Klasse lernen?

Eine gute Runde endet mit der Frage „Welcher Messwert hat euch überzeugt?“.
Das Team bekommt für eine richtige Antwort bis zu 1.000 Punkte. In den drei neuen Stufen
stehen die Messdaten sofort kostenlos zur Verfügung. Erst wer eine Hilfe öffnet, gibt
die am Knopf angezeigten Punkte ab. Alle dürfen ihre Antwort bis zur Auflösung ändern.
Es gibt keinen Zeitbonus. Wie bisher zählt der Mannschaftsschnitt einschließlich fehlender Antworten.

| Stufe | Beispiel im Sockel | Aufgabe |
|---|---|---|
| Einsteiger | LED oder Transistor | Eine von vier Gruppen auswählen. NPN und PNP zählen beide als Transistor. |
| Fortgeschritten | Transistor | Aus der Polarität der leitenden Übergänge NPN oder PNP ableiten. |
| Experte | Transistor mit Kennlinienfeld | Aus den Strömen desselben Arbeitspunkts die Verstärkung bestimmen. |
| Experte | Brückengleichrichter | Aus den leitenden Strecken den Pluspol zuordnen. |
| Experte | Zwei gemessene Flussspannungen | Die Differenz bestimmen. Das Halbleitermaterial bleibt offen. |
| Experte | Optokoppler | Aus gemessenem CTR und LED-Strom den Ausgangsstrom näherungsweise zurückrechnen. |

Die Auswahl hängt vom Ergebnis ab. Das Labor nutzt bei weiteren unterstützten Bauteilen
die Erkennungsfrage. Die bestehenden Modi für Widerstände, Energiespeicher und gemischte Aufgaben bleiben verfügbar.
Im klassischen gemischten Modus gelten weiterhin die früheren Hinweisregeln.

## Kombilogik zum Mitzeichnen

Auswahl **Kombilogik · Zwei Gatter verbinden**. Einen unterstützten Logik-IC mit 14 Pins einlegen.
PART_SPY prüft die Wahrheitstabellen der Gatter. Nur ein erfolgreicher Test der passenden
Gatterfunktion mit einem oder zwei Eingängen ergibt eine Aufgabe. Gefragt ist die Funktion,
keine eindeutige Typnummer. Unterstützt werden UND, ODER, NAND, NOR, EXOR und NICHT.

Auf dem Schaltbild führt X vom ersten zum zweiten Gatter. Die Klasse wählt das Paar X und Y.
Beispiel mit NAND und A = B = C = 1. Das erste Gatter ergibt X = 0. Das zweite erhält
0 und 1, damit ist Y = 1. Die Auflösung trägt beide Werte in die Zeichnung ein.
Bei NICHT gibt es nur Eingang A und zwei aufeinanderfolgende Inverter.

Die grafische Verbindung ist eine Rechenaufgabe mit der geprüften Funktion.
Die Platine verdrahtet die Ausgänge nicht automatisch. Die Beschaltung im Sockel bleibt unverändert.
Diskussionsfrage für die Klasse — bei welchem C kann sich X ändern, ohne dass Y sich ändert?

## Eine Seite je Spielphase

Auf dem Handy stehen Team, Runde, Beteiligung, Aufgabe, vier Antworten, Punkte und Speicherstatus
im selben Fenster. Daten und bereits bezahlte Tipps teilen den Platz, der Wechsel zurück ist kostenlos.
Nach der Auflösung bleiben die Teamstände sichtbar. Lösung, Messwerte, Klassenverteilung
sowie gegebenenfalls Bild und Kurve wechseln per Knopfdruck im selben Bereich.
Die Lehrkraft kann direkt auflösen, erneut messen oder beenden.

## Grenzen der Auswertung

- Das Gerät liefert die Messung. Der Nachbau ist als Simulation gekennzeichnet und dient zum Testen.
- Nur unterstützte Ergebnisse mit Status `ok` kommen für die neuen Stufen infrage. Das ist eine Softwareprüfung.
  Die Zuverlässigkeit der automatischen Erkennung muss mit echten, bekannten Prüflingen bestätigt werden.
- Ein niedriger Spannungsabfall allein belegt weder Germanium noch Schottky. Die Aufgabe bewertet ausschließlich die Differenz.
- Aus Einzelwerten errechnete Reihenschaltung und separat gemessener Gesamtwert stehen getrennt in der Auflösung.
  Die 10-V-Aufgaben der bisherigen Modi sind Gedankenexperimente.
- Die Challenge ändert keine elektrischen Grenzen oder Freigaben. Vor dem Klasseneinsatz bleiben die Prüfungen
  aus [der 36-V-Durchsicht](../probe/DURCHSICHT-36V.md) relevant.

## Vorschlag für die erste Unterrichtsprobe

1. Zwei Teams spielen mit denselben drei Prüflingen. Zuerst eine LED, dann einen NPN und einen PNP.
2. Vor dem Auflösen nennen beide Teams den ausschlaggebenden Messwert. Die Lehrkraft notiert, ob die Begründung passt.
3. Im Labor bleibt ein Transistor liegen. Die Klasse berechnet die Verstärkung. Bei einem zweiten Arbeitspunkt vergleicht sie die Ergebnisse.
4. Zum Schluss vergleichen alle die berechnete Summe zweier Widerstände mit der Messung am gemeinsamen Mittelkontakt.

## Fragen für die Diskussion

- Wird die erste Wahl nach dem Lesen der Messdaten begründet geändert oder nur geraten?
- Soll ein Team für eine richtige Begründung eigene Punkte erhalten? Vorschlag für den Versuch wären 700 für die Wahl und 300 für den Beleg.
- Wie gehen wir mit einer unterbrochenen Handyverbindung um, damit sie den Teamschnitt nicht verzerrt?
- Bleiben die Angaben auf dem kleinsten Klassenhandy bei vergrößerter Schrift lesbar? Bitte Gerät, Fenstergröße und Runde notieren.
- Welche Bauteile verwechselt die echte Hardware? Solche Fälle bis zur Klärung aus der Wertung nehmen.

## Prüfung im Repository

Im Ordner `live` mit `python -m unittest test_challenge_labor test_echt.Tasks test_echt.Server.test_challenge test_echt.Server.test_challenge_hints test_echt.Server.test_challenge_for_one_kind` testen.
