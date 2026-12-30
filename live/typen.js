// Häufige Halbleiter: Name|Gruppe|Art|Gehäuse|Beine von links, Schrift nach vorne|Grenzen und Merkmale|so prüfen (Reiter/Untermenü)
// Übliche Werte zur Orientierung, je Hersteller verschieden. Es gilt das Datenblatt
const GRUPPEN = ['Dioden', 'Transistoren', 'MOSFETs', 'Thyristoren', 'Regler', 'ICs'], NORM = 'je nach Hersteller, nachmessen';
const TYPEN = `1N4148|Dioden|Signaldiode|DO-35|Ring = Kathode|100 V, 200 mA, schnell|diode
BAS16|Dioden|Signaldiode, SMD|SOT-23||wie 1N4148|diode
BAV99|Dioden|zwei Signaldioden in Reihe, SMD|SOT-23||je Diode wie 1N4148|diode
UF4007|Dioden|Gleichrichterdiode, schnell|DO-41|Ring = Kathode|1000 V, 1 A|hoch/sperr
1N5817|Dioden|Schottky-Diode|DO-41|Ring = Kathode|20 V, 1 A|diode/schottky
1N5818|Dioden|Schottky-Diode|DO-41|Ring = Kathode|30 V, 1 A|diode/schottky
1N5819|Dioden|Schottky-Diode|DO-41|Ring = Kathode|40 V, 1 A|diode/schottky
1N5822|Dioden|Schottky-Diode|DO-201|Ring = Kathode|40 V, 3 A|diode/schottky
SS14|Dioden|Schottky-Diode, SMD|SMA|Strich = Kathode|40 V, 1 A|diode/schottky
SS34|Dioden|Schottky-Diode, SMD|SMA bis SMC|Strich = Kathode|40 V, 3 A|diode/schottky
BAT54|Dioden|Schottky-Diode, SMD|SOT-23||30 V, 200 mA|diode/schottky
DB3|Dioden|Diac|DO-35|keine Richtung|kippt bei rund 32 V|hoch/diac
2N3904|Transistoren|NPN, Kleinsignal|TO-92|Emitter, Basis, Kollektor|40 V, 200 mA|transistor
2N3906|Transistoren|PNP, Kleinsignal|TO-92|Emitter, Basis, Kollektor|40 V, 200 mA|transistor
PN2222A|Transistoren|NPN, Schalter|TO-92|Emitter, Basis, Kollektor|40 V, 600 mA|transistor
2N2907A|Transistoren|PNP, Schalter|TO-92 oder TO-18|${NORM}|60 V, 600 mA|transistor
BC547|Transistoren|NPN, Kleinsignal|TO-92|Kollektor, Basis, Emitter|45 V, 100 mA|transistor
BC557|Transistoren|PNP, Kleinsignal|TO-92|Kollektor, Basis, Emitter|45 V, 100 mA|transistor
BC337|Transistoren|NPN, Schalter|TO-92|Kollektor, Basis, Emitter|45 V, 800 mA|transistor
BC327|Transistoren|PNP, Schalter|TO-92|Kollektor, Basis, Emitter|45 V, 800 mA|transistor
S8050|Transistoren|NPN, Schalter|TO-92|${NORM}|25 V, 500 mA|transistor
S8550|Transistoren|PNP, Schalter|TO-92|${NORM}|25 V, 500 mA|transistor
BD139|Transistoren|NPN, Leistung|TO-126|Emitter, Kollektor, Basis|80 V, 1,5 A|transistor
BD140|Transistoren|PNP, Leistung|TO-126|Emitter, Kollektor, Basis|80 V, 1,5 A|transistor
TIP31C|Transistoren|NPN, Leistung|TO-220|Basis, Kollektor, Emitter|100 V, 3 A|transistor
TIP32C|Transistoren|PNP, Leistung|TO-220|Basis, Kollektor, Emitter|100 V, 3 A|transistor
TIP120|Transistoren|NPN, Darlington|TO-220|Basis, Kollektor, Emitter|60 V, 5 A|verwandt/darlington
BF245|Transistoren|JFET N-Kanal|TO-92|${NORM}|30 V, leitet ohne Ansteuerung|verwandt/jfet
2N7000|MOSFETs|N-Kanal, klein|TO-92|Source, Gate, Drain|60 V, 200 mA|mosfet/n_klein
2N7002|MOSFETs|N-Kanal, klein, SMD|SOT-23||60 V, rund 115 mA|mosfet/n_klein
BS170|MOSFETs|N-Kanal, klein|TO-92|Drain, Gate, Source|60 V, 500 mA|mosfet/n_klein
AO3400|MOSFETs|N-Kanal, Logikpegel, SMD|SOT-23||30 V, 5,8 A|mosfet/n_logik
AO3401|MOSFETs|P-Kanal, Logikpegel, SMD|SOT-23||30 V, 4 A|mosfet/p_kanal
IRLZ44N|MOSFETs|N-Kanal, Logikpegel|TO-220|Gate, Drain, Source|55 V, 47 A, für 5 V am Gate|mosfet/n_logik
FQP30N06L|MOSFETs|N-Kanal, Logikpegel|TO-220|Gate, Drain, Source|60 V, 32 A, für 5 V am Gate|mosfet/n_logik
IRFZ44N|MOSFETs|N-Kanal, Leistung|TO-220|Gate, Drain, Source|55 V, 49 A, braucht rund 10 V am Gate|mosfet/n_normal
IRF520|MOSFETs|N-Kanal, Leistung|TO-220|Gate, Drain, Source|100 V, 9 A, braucht rund 10 V am Gate|mosfet/n_normal
IRF530|MOSFETs|N-Kanal, Leistung|TO-220|Gate, Drain, Source|100 V, 14 A, braucht rund 10 V am Gate|mosfet/n_normal
IRF540N|MOSFETs|N-Kanal, Leistung|TO-220|Gate, Drain, Source|100 V, 33 A, braucht rund 10 V am Gate|mosfet/n_normal
IRF3205|MOSFETs|N-Kanal, Leistung|TO-220|Gate, Drain, Source|55 V, 110 A, braucht rund 10 V am Gate|mosfet/n_normal
IRF9540N|MOSFETs|P-Kanal, Leistung|TO-220|Gate, Drain, Source|100 V, 23 A, braucht rund −10 V am Gate|mosfet/p_kanal
BT169|Thyristoren|Thyristor, sehr empfindlich|TO-92|Kathode, Gate, Anode|0,8 A|thyristor/thyristor
BT151|Thyristoren|Thyristor|TO-220|Kathode, Anode, Gate|12 A|thyristor/thyristor
TIC106|Thyristoren|Thyristor, empfindlich|TO-220|Kathode, Anode, Gate|5 A|thyristor/thyristor
BT136|Thyristoren|Triac|TO-220|MT1, MT2, Gate|4 A. Typen mit E am Ende sind empfindlicher|thyristor/triac
BT137|Thyristoren|Triac|TO-220|MT1, MT2, Gate|8 A|thyristor/triac_gross
BTA16|Thyristoren|Triac, Kühlfahne isoliert|TO-220|MT1, MT2, Gate|16 A|thyristor/triac_gross
78L05|Regler|5 V, klein|TO-92|Ausgang, Masse, Eingang|100 mA|regler/regler_5
LM317|Regler|einstellbar ab 1,25 V|TO-220|Einstellen, Ausgang, Eingang|1,5 A, braucht zwei Widerstände|
LM1117|Regler|geringer Spannungsabstand|SOT-223 oder TO-220|Masse oder Einstellen, Ausgang, Eingang|800 mA, Eingang höchstens 15 V|regler/regler_33
AMS1117|Regler|geringer Spannungsabstand|SOT-223|Masse oder Einstellen, Ausgang, Eingang|bis 1 A, Eingang höchstens 15 V|regler/regler_33
NE555|ICs|Zeitgeber|DIP-8||Plus an 8, Masse an 1|
LM358|ICs|Operationsverstärker, zweifach|DIP-8||Plus an 8, Minus an 4|
LM324|ICs|Operationsverstärker, vierfach|DIP-14||Plus an 4, Minus an 11|
TL072|ICs|Operationsverstärker, zweifach, JFET-Eingang|DIP-8||Plus an 8, Minus an 4|
NE5532|ICs|Operationsverstärker, zweifach, rauscharm|DIP-8||Plus an 8, Minus an 4|
LM393|ICs|Komparator, zweifach|DIP-8||Plus an 8, Minus an 4, Ausgang braucht einen Widerstand nach Plus|
LM386|ICs|Verstärker für Lautsprecher|DIP-8||Plus an 6, Masse an 4|
PC817|ICs|Optokoppler|DIP-4||LED an 1 und 2, Transistor an 3 und 4|optokoppler/koppler
ULN2003|ICs|sieben Schalttransistoren|DIP-16||Masse an 8, gemeinsame Dioden an 9|
L293D|ICs|Motortreiber|DIP-16||Logik-Plus an 16, Motor-Plus an 8, Masse an 4, 5, 12, 13|
ATMEGA328P|ICs|Mikrocontroller|DIP-28||Plus an 7 und 20, Masse an 8 und 22|
ATTINY85|ICs|Mikrocontroller|DIP-8||Plus an 8, Masse an 4|
74HC595|ICs|Schieberegister, 8 Bit|DIP-16||Plus an 16, Masse an 8|`.split('\n').map(z => z.split('|'));
[50, 100, 200, 400, 600, 800, 1000].forEach((u, i) => TYPEN.push([`1N${4001 + i}`, 'Dioden', 'Gleichrichterdiode', 'DO-41', 'Ring = Kathode', `${u} V, 1 A`, 'hoch/sperr']));
[50, 100, 200, 300, 400, 500, 600, 800, 1000].forEach((u, i) => TYPEN.push([`1N${5400 + i}`, 'Dioden', 'Gleichrichterdiode', 'DO-201', 'Ring = Kathode', `${u} V, 3 A`, 'hoch/sperr']));
'3,3 3,6 3,9 4,3 4,7 5,1 5,6 6,2 6,8 7,5 8,2 9,1 10 11 12 13 15 16 18 20 22 24 27 30 33 36'.split(' ').forEach((u, i) => TYPEN.push([`1N${4728 + i}`, 'Dioden', `Z-Diode ${u} V`, 'DO-41', 'Ring = Kathode', '1 W', parseFloat(u) < 3.5 ? 'diode/zener' : 'hoch/zener_12']));
for (const u of [5, 6, 8, 9, 10, 12, 15, 18, 24]) TYPEN.push(['78' + String(u).padStart(2, 0), 'Regler', `${u} V`, 'TO-220', 'Eingang, Masse, Ausgang', '1 A oder mehr, Eingang mindestens 2 V höher', u === 5 ? 'regler/regler_5' : 'regler/regler_12']);
for (const u of [5, 12]) TYPEN.push(['79' + String(u).padStart(2, 0), 'Regler', `−${u} V`, 'TO-220', 'Masse, Eingang, Ausgang', '1 A oder mehr. PART_SPY hat keine negative Spannung und kann ihn nicht prüfen', '']);
Object.entries({'00': 'vier NAND', '04': 'sechs Inverter', '08': 'vier UND', '32': 'vier ODER', '86': 'vier XOR'}).forEach(([n, a]) => TYPEN.push([`74HC${n}`, 'ICs', a, 'DIP-14', '', 'Plus an 14, Masse an 7. Gleiche Belegung bei 74LS, 74HCT', 'logikchip']));

const knapp = t => t.toUpperCase().replace(/[^A-Z0-9]/g, '');
function typSuche(text, gruppe = 'Alle') {               // genaue Treffer zuerst, dann Anfang, dann irgendwo
  const t = knapp(text).replace(/^(SN|MC|CD)(?=7[48])|^(L|LM|UA|MC)(?=7[89]\d\d)/, '').replace(/^74(LS|HCT|AC|ACT|F|S)?(?=\d\d$)/, '74HC');
  const rang = n => n === t ? 0 : t.length > 3 && t.startsWith(n) ? 1 : n.startsWith(t) ? 2 : t.length > 1 && n.includes(t) ? 3 : 9;
  return TYPEN.map(z => [rang(z[0]), z]).filter(([r, z]) => (r < 9 || !t) && (gruppe === 'Alle' || z[1] === gruppe)).sort((a, b) => a[0] - b[0] || a[1][0].localeCompare(b[1][0], 'de', {numeric: true})).map(x => x[1]);
}

// Datenblatt: direkt beim Hersteller, wo die Adresse geprüft ist, sonst eine Suche. Es geht nur der Typ hinaus, erst beim Anklicken
const TI = {4069: 'cd4069ub', ULN2003: 'uln2003a', ...Object.fromEntries('NE555 LM358 LM324 LM393 TL072 NE5532'.split(' ').map(t => [t, t.toLowerCase()])), ...Object.fromEntries([4001, 4002, 4011, 4012, 4070, 4071, 4081].map(t => [t, `cd${t}b`])),
  ...Object.fromEntries('74HC00 74HC02 74HC04 74HC14 74HC86 74HC74 74HC138 74HC595 74LS08 74LS10 74LS20 74LS27 74LS32'.split(' ').map(t => [t, 'sn' + t.toLowerCase()]))};
const datenblatt = typ => `<a class="knopf" target="_blank" rel="noopener noreferrer" href="${TI[typ] ? 'https://www.ti.com/lit/gpn/' + TI[typ] : 'https://www.datasheetarchive.com/?q=' + encodeURIComponent(typ)}">${TI[typ] ? 'Datenblatt (PDF)' : 'Datenblatt suchen'}</a>`;
