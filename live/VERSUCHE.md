# Versuche mit Zeit

Unter **Messen → Versuche**, am PC und am Handy. Das Gerät rechnet selbst, das Ergebnis steht auch am Display.

**Stand:** programmiert und an der [nachgebildeten Platine](nachbau.py) geprüft, noch nicht mit echten Bauteilen.

| Versuch | Was man sieht | Grenzen |
|---|---|---|
| **Kondensator laden** | Spannung und Strom beim Laden und Entladen, Zeitkonstante τ gemessen und als R · C gerechnet | etwa 22 nF bis 3000 µF, höchstens 4,1 V |
| **Taster prellt** | drei Signale übereinander: Finger, Kontakt, entprellt. Dazu Prelldauer und Zahl der Flanken | Unterbrechungen unter 0,1 ms sieht das Gerät nicht. Ein Bild dauert 65 ms |
| **Relais** | Spule, Öffner, Schließer und COM findet es selbst. Anzieh- und Abfallzeit, Prellen, 20 Schaltspiele auf Aussetzer | 5-V-Relais mit Öffner und einer Spule ab 50 Ω |
| **LED erwärmen** | wie die Flussspannung in zehn Sekunden sinkt | in Grad nur mit dem Wert aus dem Datenblatt der LED |
| **Optokoppler** | Stromübertragung (CTR) und Ausgangsstrom über dem LED-Strom | bis etwa 10 mA |
| **Transistorpaare** | das ähnlichste Paar aus allen gemessenen Transistoren nach hFE und UBE | bis 50 Stück, gemerkt bis zum Programmende |

**Finger** heißt: aus der ersten Berührung geschätzt. Den Finger selbst kann das Gerät nicht messen. Beim Relais ist das oberste Signal dagegen echt, denn dort schaltet das Gerät die Spule.

**Entprellen** heißt hier: Ein neuer Zustand gilt erst, wenn er 1, 2, 5, 10 oder 20 ms lang unverändert ist.

## Warum das Relais die Platine nicht beschädigt

Beim Abschalten will der Strom in der Spule weiterfließen. Ohne Ausweg entstünde eine hohe Spannung.

1. An jedem Kontakt sitzt eine Schutzdiode BAT54SDW gegen +5 V und eine gegen Masse, nachgesehen im [Schaltplan](../probe/README.md).
2. Das Gerät trennt immer zuerst Minus. Der Strom fließt dann über die Diode nach +5 V und durch den Plus-Schalter zurück in die Spule, bis er abgeklungen ist.
3. Die Diode verträgt laut [Datenblatt](../DATENBLAETTER.md) 200 mA dauernd. Bei 5 V und mindestens 50 Ω sind es höchstens 100 mA.
4. An Kontakt 1 bis 4 sitzt ein Trennschalter dazwischen. Dort schaltet das Gerät keine Spule, das prüft auch die Firmware.

Der Strom klingt über die Diode langsamer ab als ohne sie. Das Relais fällt deshalb etwas später ab als im Datenblatt.

**Beim ersten echten Relais** mit dem Oszilloskop nachmessen: Am Minus-Kontakt darf die Spannung beim Abschalten höchstens auf rund 6 V steigen.
