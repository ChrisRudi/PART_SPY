# Bitte um Durchsicht: der Teil bis 36 V

**An:** eine Person mit Erfahrung in Leistungselektronik oder Messtechnik. Zeitbedarf geschätzt ein bis zwei Stunden.

**Worum es geht:** PART_SPY ist ein offener Bauteiltester für den Unterricht. Für Z-Dioden, Transistoren, Diacs und Spannungsregler erzeugt er aus 5 V vom USB eine einstellbare Spannung bis rund 36 V mit höchstens etwa 20 mA. Schülerinnen und Schüler stecken Bauteile in einen offenen Sockel.

**Stand 30.12.2026:** Die Platine ist gezeichnet, aber noch nicht bestellt. **Alles hier ist gerechnet oder aus Datenblättern, nichts ist gemessen.** Vor der Bestellung soll jemand anderer darüberschauen.

## So funktioniert es

```
USB 5 V → U28 schaltet und begrenzt → U3 Aufwärtswandler → JP1 Lötbrücke → Q56/Q57 höchstens 20 mA
        → R54/U36 Strommessung → Q64, Q70, Q76, Q82 je ein Schalter → Diode → Kontakt 1, 2, 3 oder 4
Kontakt 1 bis 4 → Q61, Q67, Q73, Q79 Trennschalter → Messteil mit 5 V
```

| Teil | Aufgabe | Werte |
|---|---|---|
| `U28` TPS2553 | schaltet dem Wandler die 5 V ganz ab | begrenzt auf rund 0,27 A |
| `U3` TPS61170 | Aufwärtswandler, ein PWM-Signal stellt die Spannung ein | `R3` 56 kΩ, `R4` 2 kΩ: 35,6 V, mit Toleranzen höchstens 37,1 V |
| `Q56` BCP53, `Q57` MMBT5401, `R51` 33 Ω | begrenzen den Strom, ohne Software | 0,65 V an 33 Ω sind rund 20 mA |
| `U36` INA168, `R54` 10 Ω, `R55` 100 kΩ | misst den Strom | 4 V bei 20 mA |
| `Q64`, `Q70`, `Q76`, `Q82` MMBT5401 | schalten auf Kontakt 1, 2, 3 oder 4 | halten 150 V aus |
| `Q61`, `Q67`, `Q73`, `Q79` AO3422 | trennen das 5-V-Messteil ab | halten 55 V aus |
| `Q59` AO3422, `R56` 1 kΩ | entladen den Ausgang nach dem Abschalten | rund 17 ms bis unter 1 V |
| `D46` SMAJ40A | Schutz vor Überspannung an den Kontakten | leitet ab 44,4 bis 49,1 V |

Schaltpläne: [Wandler](elektronik/wandler30.kicad_sch) ([Bild](../bilder/probe-wandler30.png)), [Strombegrenzung](elektronik/hochspannung.kicad_sch) ([Bild](../bilder/probe-hochspannung.png)), [Kontakte](elektronik/kontakte.kicad_sch) ([Bild](../bilder/probe-kontakte.png)). Platine: [probe.kicad_pcb](elektronik/probe.kicad_pcb), KiCad 11. Links zu den Datenblättern: [DATENBLAETTER.md](../DATENBLAETTER.md).

## Was schützt

**In der Schaltung, ohne Software:**
- Strom höchstens rund 20 mA, Spannung laut Rechnung höchstens 37,1 V.
- Beim Einschalten halten Widerstände alles aus: Wandler, Freigabe und die vier Schalter. Die Trennschalter sind offen.
- Meldet sich das Programm nicht mehr, setzt ein Wächterbaustein die Portbausteine zurück, und der Wandler geht aus.

**In der Software** ([grenzen.h](../firmware/partspy/grenzen.h), [platine.h](../firmware/partspy/platine.h)):
- Nur nach einem Druck auf die Taste am Gerät und nie zusammen mit der normalen Versorgung.
- Der Kontakt mit der hohen Spannung muss vom Messteil getrennt sein.
- Die Spannung steigt in Schritten. Schluss ist bei der eingestellten Grenze, nie über 20 mA oder 0,5 W.
- Danach entlädt das Gerät das Bauteil. Bleibt es geladen, verbindet es nichts mehr und bittet, das Teil herauszunehmen.

## Diese Stellen sind schon aufgefallen

Beim Schreiben dieser Seite gefunden. **Noch nichts davon ist geändert.** Bitte zuerst ansehen:

| Nr. | Stelle | Problem | Möglicher Ausweg |
|---|---|---|---|
| 1 | Kondensator `C6`, 4,7 µF, 50 V | Das Datenblatt des TPS61170 rät zum 1,5-Fachen der Spannung (Seite 19). Bei 37,1 V wären das 56 V. Die Wahl stammt noch aus einer früheren Auslegung bis 29,7 V | Typ mit 100 V. Passt er auf den Platz, und reicht seine Kapazität? |
| 2 | Diode `D1` B5819W, 40 V | Laut Datenblatt soll sie mehr als die 40 V des Schalttransistors aushalten (Seite 18). Sie hält genau 40 V aus | Schottky-Diode mit 60 V in gleicher Bauform |
| 3 | Rückkopplung `R3`, `R4` | Bricht `R3` oder hat `R4` einen Kurzschluss, regelt der Wandler nicht mehr. Im Datenblatt haben wir keinen eigenen Schutz vor zu hoher Ausgangsspannung gefunden. An `HV` selbst sitzt keine Schutzdiode, `D46` liegt erst hinter den Kontakten | Z-Diode oder Schutzdiode an `HV` |
| 4 | Schutzdiode `D46` SMAJ40A | Bei einem starken Stoß lässt sie bis 64,5 V zu, die Trennschalter AO3422 halten nur 55 V aus | Reicht das bei elektrostatischer Entladung am Sockel? |
| 5 | Abstände im Kupfer | Zwischen Leitungen mit 36 V und anderen sind es an der engsten Stelle 0,13 mm, gemessen mit KiCad 11. Für 31 bis 50 V nennen Tabellen nach IPC-2221 0,1 mm innen, 0,13 mm außen unter Lack und 0,6 mm außen ohne Lack. Neben dem blanken Sockelpad von Kontakt 1 sind es 0,21 mm | Dort mehr Abstand? Die Norm selbst liegt uns nicht vor |

## Bitte prüfen

1. **Wandler:** Stimmt die Rechnung mit 37,1 V? Schwingt er im ganzen Bereich nicht, auch ohne Last und mit einem Kondensator im Sockel?
2. **Strombegrenzung:** Regelt `Q56`/`Q57` bei einem plötzlichen Kurzschluss schnell genug? Bei Dauerkurzschluss nimmt `Q56` rund 0,7 W auf, gerechnet wird er etwa 60 °C wärmer. Reicht dafür das Kupfer?
3. **Kontakte:** Kann bei einem einzelnen Fehler die hohe Spannung in das 5-V-Messteil gelangen? Was passiert, wenn ein Trennschalter defekt ist?
4. **Abschalten:** Ist nach dem Ausstecken, bei einem Absturz und nach dem Entladen wirklich alles spannungslos? `C45` an der Schutzschiene hat keinen eigenen Entladewiderstand.
5. **Berühren:** Ist der offene Sockel mit höchstens 37,1 V und 20 mA für den Unterricht in Ordnung? Welche Regeln der Schule gelten?
6. **Platine:** Sind die Wege des Wandlers mit hohem Strom kurz genug (`L1`, `D1`, `C6`, `U3`)?

## Der erste Versuch

1. `JP1` bleibt offen, also liegt keine hohe Spannung an den Kontakten. Der Wandler selbst kann trotzdem laufen.
2. Zuerst alles andere in Betrieb nehmen, siehe [Inbetriebnahme](../firmware/README.md#inbetriebnahme-der-reihe-nach).
3. An Seite 1 von `JP1` (Netz `HV`) die Spannung messen: Stimmt sie, bleibt sie immer unter 38 V?
4. Ausstecken, prüfen, ob dort 0 V sind, dann `JP1` schließen.
5. Leerer Sockel: Spannung an `TP1` und Kontakt 1 messen, danach die Entladung mit dem Oszilloskop.
6. Kurzschluss über ein Amperemeter: Bleibt der Strom bei rund 20 mA? Wie warm wird `Q56`?
7. Erst dann ein Bauteil: eine Z-Diode mit 12 V.

## Rückmeldung

Am besten als [Issue auf GitHub](https://github.com/ChrisRudi/PART_SPY/issues), mit der Nummer oder dem Bauteil. Auch ein „in Ordnung“ zu einzelnen Punkten hilft. Bis dahin bleibt `JP1` offen.

Werte zu Punkt 5: [EMA](https://www.ema-eda.com/ema-resources/blog/pcb-clearance-and-creepage-distance-table/), [AllPCB](https://www.allpcb.com/ar-SA/allelectrohub/the-ultimate-guide-to-calculating-clearance-between-traces-on-your-pcb).
