# Abgleich: Software und Gerät

Was die Oberfläche zeigt, soll das Gerät auch können. Und das Display soll so viel zeigen, wie darauf Platz hat. Verglichen am 30.12.2026, Firmware 0.1 gegen `live/`. **Am echten Display ist noch nichts davon ausprobiert.**

## Das Ziel

**Bauteil einlegen, Taste drücken, Ergebnis ablesen.** Handy und PC sind für alles, was mehr Platz oder mehr Tasten braucht. **Hauptziel ist das Gerät ohne PC.** Es rechnet selbst, [siehe Stand](README.md#ohne-pc). Lang drücken verbindet mit Handy oder PC, noch einmal lang startet den Selbsttest. Ohne PC liefert das Gerät die Oberfläche [selbst im WLAN](README.md#oberfläche-im-wlan).

## Display

| Inhalt | Vorher | Jetzt |
|---|---|---|
| Ergebnis | Sätze untereinander | [Schaltzeichen](../live/SCHALTZEICHEN.md) mit Kontaktnummern, daneben eine Tabelle wie im Datenblatt: Kurzzeichen, Wert, Bedingung |
| **Welches Bein ist was?** | **fehlte**, stand nur am PC | am Schaltzeichen und im Bild vom Sockel |
| Lange Ergebnisse | nach acht Zeilen ohne Hinweis abgeschnitten | mehrere Seiten, sie wechseln alle fünf Sekunden |
| Kennlinien und andere Diagramme | nur am PC | eigene Seite je Diagramm |
| Hohe Spannung | nur Text | die beteiligten Kontakte sind im Sockelbild rot |
| Fehlerhafter Logikchip | nur Text | fehlerhafte Kontakte rot |
| QR-Code | mit Zahlencode, ohne Adresse für den PC | Adresse und Zahlencode |
| Vorschlag und Nachricht der KI | nur am PC | am Display |
| Abgelesener Aufdruck | nur am PC, ohne Bezug zur Messung | eigene Seite und beim nächsten Ergebnis. Lange Hinweise und der Link zum Datenblatt bleiben am PC |
| Selbsttest | nur am PC | der Startbildschirm sagt, ob er gemacht ist |
| Englisch | nur mit `--englisch` | folgt dem Knopf **EN** in der Oberfläche |
| Livebild der Kamera | nur am PC | weiter nur am PC, Fotos sind für die Leitung zum Display zu langsam |

## Taste

| Bedienung | Vorher | Jetzt |
|---|---|---|
| Kurz | misst, am PC nur unter „Messen“ zu sehen | misst, der PC springt von jeder Seite zum Ergebnis. Beim QR-Code: zurück |
| Lang | QR-Code, blieb stehen | QR-Code, verschwindet, sobald der Code nicht mehr gilt. Ohne PC und ohne WLAN: zuerst das WLAN einrichten |
| Kurz, während einer Challenge | löste sofort auf | löst auf. Fehlen noch Antworten, steht das am Display, und erst der zweite Druck löst auf |
| Noch einmal lang | nichts | Selbsttest, mit und ohne PC |

## Messen mit der Taste

| Im Sockel | Vorher | Jetzt |
|---|---|---|
| Logikchip | Der Nachbau hatte keine Schutzdioden, das Gerät meldete „Transistor“ oder „LED“ | findet Lage und Typ und prüft jedes Gatter |
| Schottky-, Germanium-, Foto- und Doppeldiode, mehrfarbige LED, Anzeige, Netzwerk, Darlington, Digitaltransistor, P-JFET, IGBT, TL431, Optokoppler, Fototransistor | „Diode“, „Transistor“ oder „Art nicht erkannt“ | eigene Art mit Schaltzeichen, [Liste und Grenzen](README.md#was-version-01-kann) |
| Kondensator, Spule | nur C und ESR oder L und RDC | dazu Verlustfaktor oder Güte, Wechselstromwiderstand und Phasenwinkel. Frequenz wählen, alle vergleichen und Leitungen abziehen geht am PC, siehe [Messgrenzen](../live/MESSGRENZEN.md) |
| Widerstand, Spule mit Farbringen | nur der Messwert | [Nennwert laut Farbringen](README.md#farbringe) und Abweichung |

## Oberfläche

| Stelle | Vorher | Jetzt |
|---|---|---|
| Display am Bildschirm | eigene Zeichnung mit anderem Text als am Gerät | zeichnet genau die Befehle, die das Gerät bekommt, mit derselben Schrift. Die alte Zeichnung ist gelöscht |
| Umschalter oben rechts | gab es nicht | **Gerät \| PC** |

## Was mit einer Taste allein nicht geht

| Funktion | Warum | Wo |
|---|---|---|
| Logikchip gegen einen bestimmten Typ prüfen | das Gerät findet den Typ am Verhalten, es weiß aber nicht, was aufgedruckt ist | Handy oder PC, auch ohne Programm am PC, oder die KI schlägt ihn vor |
| Diac, Varistor bis 36 V | bei 3 V leiten sie nicht, die Suche sieht den Sockel leer | PC oder Handy, Kontakte wählen |
| [Versuche](../live/VERSUCHE.md) wie Relais, Taster, Kondensator laden | eine Taste reicht für keine Auswahl | PC oder Handy, das Ergebnis steht auch am Display |
| Zwei Kontakte, Verbindungen | eine Taste reicht für keine Auswahl | PC oder Handy |

## Was die Oberfläche nur simuliert

Mit der Firmware 0.1 geht das noch nicht. Es gibt diese Seiten nur im Programm am PC, oben steht dann **Simulation**.

- USB-Tester und Module
- Triac
- Aufdruck selbst lesen (bis dahin liest ihn eine KI oder ein Mensch vom Foto), Kopf erkennen, Licht automatisch einstellen

Decoder, Unterricht und Verlauf brauchen kein Gerät. Kommt die Oberfläche vom Gerät, fehlen im Unterricht Challenge und Vergleichen, im Verlauf das Protokoll.
