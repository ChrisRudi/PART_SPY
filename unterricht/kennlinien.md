# Kennlinien erraten

**Dauer:** etwa 20 Minuten · **Nötig:** ein Rechner mit Beamer, Handys im selben WLAN · **Vorwissen:** Spannung, Strom, Widerstand

## Vorbereitung

1. Im Ordner `live` starten: `python start.py --wlan`
2. **Unterricht → Live-Ansicht** öffnen. Die Klasse scannt den QR-Code.

**Zum Raten und Rechnen:** **Unterricht → Challenge** öffnen, eine Auswahl treffen und starten. Bauteile verdeckt einlegen und „Messen und fragen“ drücken, ohne Gerät „Zufallsbauteil einlegen und fragen“. Zwei gleiche Bauteile kommen in je zwei eigene Kontakte. „Auflösen“ zeigt Lösung, Rechnung, Messwerte und Teams, ohne Namen.

## Was zeigt das Bild?

Nach rechts: Spannung am Bauteil. Nach oben: Strom durch das Bauteil. Das Gerät ändert die Spannung ständig zwischen Plus und Minus und zeichnet mit.

## Aufgaben

1. **Widerstand:** Welche Form hat die Kurve? Lies bei 1 V den Strom ab und berechne den Widerstand.
2. **Kurzschluss und offen:** Warum ist die eine Kurve senkrecht und die andere waagrecht?
3. **Diode:** Ab welcher Spannung fließt merklich Strom? Was passiert in Gegenrichtung?
4. **LEDs:** Merke dir die rote LED mit dem Knopf „Kurve zum Vergleich merken“ und wechsle zur blauen. Was ist anders?
5. **Kondensator:** Warum entsteht eine Schleife statt einer Linie?

## Lösungen

1. Eine Gerade durch den Nullpunkt. Bei 1 V fließt 1 mA, also 1 V / 0,001 A = 1000 Ω.
2. Beim Kurzschluss bleibt die Spannung null, egal wie viel Strom fließt. Offen fließt kein Strom, egal wie hoch die Spannung ist.
3. Bei etwa 0,5 bis 0,6 V. In Gegenrichtung fließt fast nichts.
4. Die blaue LED leitet erst bei höherer Spannung. Blaues Licht hat mehr Energie als rotes.
5. Er speichert Ladung. Der Strom ist am größten, wenn sich die Spannung am schnellsten ändert, nicht wenn sie am höchsten ist.

Die Kurven sind derzeit **simuliert**, mit typischen Werten. Echte Bauteile weichen davon ab.
