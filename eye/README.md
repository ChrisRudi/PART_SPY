# PART_SPY Eye

Chrome-Erweiterung: zeigt das Bild eines USB-Mikroskops, macht einen Schnappschuss vom Bauteil und kopiert Bild und Frage für ChatGPT oder Claude. Aus der Antwort entsteht ein Datenblatt mit Gehäuse, Pinbelegung und Schaltzeichen.

**Stand:** funktionsfähig, aber noch nicht mit allen Bauteilarten durchgetestet. Hervorgegangen aus [AI_Mikroskop](https://github.com/ChrisRudi/AI_Mikroskop), Version 3.

## Installieren

1. In Chrome `chrome://extensions` öffnen und den Entwicklermodus einschalten.
2. „Entpackte Erweiterung laden“ und diesen Ordner auswählen.
3. Beim ersten Start die Kamera erlauben.

## Benutzen

1. Bauteil unter das Mikroskop legen, bei Bedarf mit der Maus einen Ausschnitt ziehen.
2. Auf Scan drücken, im geöffneten Chat mit Strg+V einfügen und absenden.
3. Das Datenblatt öffnet sich in einem eigenen Tab.

Die Erkennung ist eine Vermutung der KI. Ob sie stimmt, soll später der Tester messen.

Beim Absenden gehen Bild und Frage an den gewählten Chat-Anbieter. Im Unterricht deshalb nur Bauteile aufnehmen, keine Personen.

## Fremde Inhalte

Die Schaltzeichen in `assets/kicad` stammen von KiCad und stehen unter CC BY-SA 4.0, siehe [ATTRIBUTION.txt](assets/kicad/ATTRIBUTION.txt).
