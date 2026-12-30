// node --test test_decoder.js
const test = require('node:test'), eq = require('node:assert').deepStrictEqual, near = (a, b) => require('node:assert')(Math.abs(a - b) <= Math.abs(b) * 1e-9, `${a} statt ${b}`);
const code = ['typen', 'decoder'].map(f => require('node:fs').readFileSync(`${__dirname}/${f}.js`, 'utf8')).join('\n');
const d = new Function(code + ';return {TYPEN, GRUPPEN, typSuche, wert, eingabe, ringeWert, wertRinge, smdWert, kondensatorWert, kondensatorCode, spuleWert, halbleiterArt, varistorArt, sicherungArt, ntc, ntcGrad, naechster, E24, E96, DECODER, TRIMM}')();

test('Eingaben und Anzeige', () => {
  for (const [t, v] of [['4k7', 4700], ['4,7k', 4700], ['100n', 1e-7], ['470', 470], ['2R2', 2.2], ['1M', 1e6], ['10 kΩ', 1e4]]) near(d.eingabe(t), v);
  for (const t of ['', 'abc', '4k7k', '1..2']) eq(d.eingabe(t), NaN);
  eq([d.wert(4700, 'Ω'), d.wert(1e-7, 'F'), d.wert(0, 'Ω'), d.wert(999999.9, 'Ω')], ['4,7 kΩ', '100 nF', '0 Ω', '1 MΩ']);
});
test('Widerstandsringe hin und zurück', () => {
  eq(d.ringeWert(['gelb', 'violett', 'rot', 'gold']), {wert: 4700, tol: 5, tk: undefined});
  eq(d.ringeWert(['rot', 'rot', 'schwarz']).tol, 20);
  eq(d.ringeWert(['braun', 'schwarz', 'schwarz', 'rot', 'braun', 'rot']), {wert: 10000, tol: 1, tk: 50});
  for (const [n, list, t] of [[4, d.E24, 'gold'], [5, d.E96, 'braun']]) for (const e of list) for (let k = n - 6; k <= 6; k++) { const v = e / 100 * 10 ** (k + 1), r = d.wertRinge(v, n); near(d.ringeWert([...r.farben, t]).wert, v); }
  eq(d.wertRinge(0, 4), null);
});
test('SMD-Widerstand', () => {
  for (const [t, v] of [['472', 4700], ['4702', 47000], ['4R7', 4.7], ['R005', .005], ['0', 0], ['000', 0], ['01C', 10000], ['68X', 49.9], ['96F', 976e5 / 10]]) near(d.smdWert(t).wert, t === '96F' ? 976 * 1e5 : v);
  for (const t of ['', 'R', '97A', '00A', '12', 'XYZ']) eq(d.smdWert(t), null);
});
test('E96 wie in der Norm', () => eq([d.E96[0], d.E96[17], d.E96[67], d.E96[95], d.E96.length], [100, 150, 499, 976, 96]));
test('Kondensator', () => {
  for (const [t, v] of [['104K', 1e-7], ['4n7', 4.7e-9], ['22', 22e-12], ['4R7', 4.7e-12], ['229', 2.2e-12], ['0.1', 1e-7], ['.047K', 4.7e-8], ['2A103J', 1e-8], ['1u', 1e-6], ['u47', 4.7e-7], ['5p6', 5.6e-12]]) near(d.kondensatorWert(t).wert, v);
  eq([d.kondensatorWert('2A103J').volt, d.kondensatorWert('104K').tol, d.kondensatorWert('xx')], [100, 'K', null]);
  eq(['100n', '4n7', '22p', '10u', '4p7'].map(t => d.kondensatorCode(d.eingabe(t))), ['104', '472', '220', '106', '4R7']);
});
test('Spule', () => { for (const [t, v] of [['101K', 1e-4], ['4R7', 4.7e-6], ['10N', 1e-8], ['R47', 4.7e-7]]) near(d.spuleWert(t).wert, v); eq(d.spuleWert('N'), null); });
test('Halbleiter', () => {
  const art = t => Object.fromEntries(d.halbleiterArt(t) || []);
  eq(art('BC547B').Stromverstärkung, 'etwa 200 bis 450'); eq(art('1N4148').Art, 'Diode'); eq(art('2SC1815').Art, 'NPN, für hohe Frequenz');
  eq([art('BZX55C5V1')['Z-Spannung'], art('BZX55C5V1').Toleranz, art('BZX84-C12')['Z-Spannung'], art('BZV55-B3V3')['Z-Spannung']], ['5,1 V', '±5 %', '12 V', '3,3 V']);
  eq(d.halbleiterArt('???'), null);
});
test('Varistor, Sicherung, Thermistor', () => {
  eq(d.varistorArt('14D471K').slice(0, 2), [['Scheibe', '14 mm'], ['Varistorspannung bei 1 mA', '470 V']]);
  eq(d.varistorArt('S14K275')[1][1], '275 V (Effektivwert)'); eq(d.varistorArt('471')[0][1], '470 V');
  eq(d.sicherungArt('T3,15AL250V').map(r => r[1]), ['3,15 A', 'träge', 'niedrig, Körper aus Glas', 'bis 250 V']); eq(d.sicherungArt('F500mA').slice(0, 2).map(r => r[1]), ['500 mA', 'flink']); eq(d.sicherungArt('abc'), null);
  near(d.ntc(1e4, 3950, 25), 1e4); near(d.ntcGrad(1e4, 3950, d.ntc(1e4, 3950, 60)), 60);
});
test('14 Reiter', () => eq(d.DECODER[4].length, 14));
test('Protokoll: Zellen führen in Excel nichts aus', () => {
  const p = require('node:fs').readFileSync(__dirname + '/pruefungen.js', 'utf8'), bau = new Function('T', 'sprache', p.match(/^const csv = .*$/m)[0] + ';return csv'), csv = bau(t => t, 'de');
  eq(csv([['=1+1', 'a"b', '-5 V', '1,00 kΩ']]), `"'=1+1";"a""b";"'-5 V";"1,00 kΩ"`);
  eq(bau(() => '=1', 'en')([['a', 'b']]), `"'=1","'=1"`);
});

test('Typenliste', () => {
  const erster = (t, g) => d.typSuche(t, g)[0]?.[0];
  for (const [t, n] of [['irlz44n', 'IRLZ44N'], ['L7805CV', '7805'], ['LM7812', '7812'], ['BC547B', 'BC547'], ['74LS00', '74HC00'], ['sn74hc08n', '74HC08'], ['1N4735A', '1N4735'], ['1N4007', '1N4007'], ['BT136-600E', 'BT136'], ['LM358N', 'LM358']]) eq(erster(t), n);
  eq(erster('BC547', 'MOSFETs'), undefined);
  eq(new Set(d.TYPEN.map(z => z[0])).size, d.TYPEN.length);
  for (const z of d.TYPEN) { eq(z.length, 7, z[0]); eq(d.GRUPPEN.includes(z[1]), true, z[0]); }
  for (const g of d.GRUPPEN) eq(d.typSuche('', g).length > 5, true, g);
  eq(d.TYPEN.find(z => z[0] === '1N4733')[2], 'Z-Diode 5,1 V'); eq(d.TYPEN.find(z => z[0] === '1N4742')[2], 'Z-Diode 12 V');
});
