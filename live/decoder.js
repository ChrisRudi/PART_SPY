// Bauteil-Decoder: Aufdruck oder Farben -> Wert. Rechnet nur hier im Browser. Reiter wie in der Workbench Toolbox, eigener Code
const FARBE = {schwarz: '#111', braun: '#7a4419', rot: '#c8201d', orange: '#ef7d00', gelb: '#f5d000', gruen: '#1f8a3b', blau: '#1f58c7', violett: '#7d3aa8', grau: '#8b8f94', weiss: '#fff', gold: '#c9a227', silber: '#c3c7cb', rosa: '#f29ab8'};
const FNAME = {gruen: 'Grün', weiss: 'Weiß'}, farbname = f => FNAME[f] || f[0].toUpperCase() + f.slice(1);
const ZIFFER = Object.fromEntries(['schwarz', 'braun', 'rot', 'orange', 'gelb', 'gruen', 'blau', 'violett', 'grau', 'weiss'].map((f, i) => [f, i]));
const MULT = {...Object.fromEntries(Object.entries(ZIFFER).map(([f, i]) => [f, 10 ** i])), gold: .1, silber: .01};
const TOL = {braun: 1, rot: 2, gruen: .5, blau: .25, violett: .1, orange: .05, gelb: .02, grau: .01, gold: 5, silber: 10};
const TKR = {schwarz: 250, braun: 100, rot: 50, orange: 15, gelb: 25, gruen: 20, blau: 10, violett: 5, grau: 1};
const TOLB = {B: '±0,1 %', C: '±0,25 %', D: '±0,5 %', F: '±1 %', G: '±2 %', J: '±5 %', K: '±10 %', M: '±20 %', Z: '−20 % bis +80 %'}, TOLZ = {B: .1, C: .25, D: .5, F: 1, G: 2, J: 5, K: 10, M: 20};
const E24 = [100, 110, 120, 130, 150, 160, 180, 200, 220, 240, 270, 300, 330, 360, 390, 430, 470, 510, 560, 620, 680, 750, 820, 910];
const E96 = [...Array(96).keys()].map(i => Math.round(100 * 10 ** (i / 96)));

function wert(v, unit) {                                // 4700, 'Ω' -> '4,7 kΩ'
  if (!v) return '0 ' + unit;
  v = Number(v.toPrecision(4));
  const k = Math.max(-4, Math.min(3, Math.floor(Math.log10(Math.abs(v)) / 3 + 1e-9)));
  return Number((v / 1000 ** k).toPrecision(4)).toLocaleString('de', {maximumFractionDigits: 4}) + ' ' + ['p', 'n', 'µ', 'm', '', 'k', 'M', 'G'][k + 4] + unit;
}
const zahl = text => { const t = String(text).trim().replace(',', '.'); return /^\d*\.?\d+(e-?\d+)?$/i.test(t) ? +t : NaN; };
function eingabe(text) {                                // '4k7', '4,7k', '100n', '4700' -> Zahl
  const t = String(text).trim().replace(/[ΩFH]|ohm/gi, '').replace(/\s/g, ''), S = {p: 1e-12, n: 1e-9, u: 1e-6, µ: 1e-6, μ: 1e-6, m: 1e-3, R: 1, r: 1, k: 1e3, K: 1e3, M: 1e6, G: 1e9};
  const m = t.match(/^(\d+)([pnuµμmRrkKMG])(\d+)$/);
  if (m) return +(m[1] + '.' + m[3]) * S[m[2]];
  const n = t.match(/^([\d.,]+)([pnuµμmRrkKMG]?)$/);
  return n ? zahl(n[1]) * (n[2] ? S[n[2]] : 1) : NaN;
}
const spanne = (v, p, unit) => [`${wert(v * (1 - p / 100), unit)} bis ${wert(v * (1 + p / 100), unit)}`];
const naechster = (v, list) => { const p = 10 ** Math.floor(Math.log10(v) + 1e-9), all = [...list, list[0] * 10].map(e => e / 100 * p); return all.reduce((a, b) => Math.abs(b - v) < Math.abs(a - v) ? b : a); };

// ---- reine Rechnung: Text -> Ergebnis oder null ----
function ringeWert(farben) {                            // 3 bis 6 Ringe
  const n = farben.length, d = n >= 5 ? 3 : 2, z = farben.slice(0, d).map(f => ZIFFER[f]), m = MULT[farben[d]];
  const tol = n === 3 ? 20 : TOL[farben[d + 1]], tk = n === 6 ? TKR[farben[5]] : undefined;
  if (z.includes(undefined) || m === undefined || tol === undefined || n === 6 && tk === undefined) return null;
  return {wert: +z.join('') * m, tol, tk};
}
function wertRinge(v, n) {                              // Wert -> Farben der Ziffern und des Multiplikators
  const d = n >= 5 ? 3 : 2; if (!(v > 0)) return null;
  let k = Math.floor(Math.log10(v) + 1e-9) - d + 1, z = Math.round(v / 10 ** k);
  if (z === 10 ** d) { z /= 10; k++; }
  const mult = Object.keys(MULT).find(f => Math.abs(Math.log10(MULT[f]) - k) < 1e-6);
  return mult && {farben: [...String(z)].map(c => Object.keys(ZIFFER)[+c]).concat(mult), wert: z * 10 ** k};
}
function smdWert(text) {
  const t = text.trim().toUpperCase(); let m;
  if (/^0+$/.test(t)) return {wert: 0, art: 'Brücke, 0 Ω'};
  if ((m = t.match(/^(\d*)R(\d*)$/)) && (m[1] || m[2])) return {wert: +(m[1] || 0) + (m[2] ? +('.' + m[2]) : 0), art: 'R steht für das Komma'};
  if ((m = t.match(/^(\d{2})([YRZXSABHCDEF])$/)) && +m[1] >= 1 && +m[1] <= 96) return {wert: E96[m[1] - 1] * {Z: .001, Y: .01, R: .01, X: .1, S: .1, A: 1, B: 10, H: 10, C: 100, D: 1e3, E: 1e4, F: 1e5}[m[2]], art: 'EIA-96', tol: 1};
  if (m = t.match(/^(\d{2})(\d)$/)) return {wert: m[1] * 10 ** m[2], art: '3 Ziffern: zwei Ziffern, dann Zahl der Nullen', tol: 5};
  if (m = t.match(/^(\d{3})(\d)$/)) return {wert: m[1] * 10 ** m[2], art: '4 Ziffern: drei Ziffern, dann Zahl der Nullen', tol: 1};
  return null;
}
function kondensatorWert(text) {                        // in Farad
  const t = text.trim().replace(',', '.'); let m;
  const spannung = {'0G': 4, '0J': 6.3, '1A': 10, '1C': 16, '1E': 25, '1V': 35, '1H': 50, '1J': 63, '1K': 80, '2A': 100, '2D': 200, '2E': 250, '2G': 400, '2W': 450, '2J': 630, '3A': 1000, '3D': 2000};
  if (m = t.toUpperCase().match(/^(\d[A-Z])?(\d{2})(\d)([BCDFGJKMZ])?(\d[A-Z])?$/)) {
    const pf = m[2] * (m[3] === '8' ? .01 : m[3] === '9' ? .1 : 10 ** m[3]), u = m[1] || m[5];
    if (u && !spannung[u]) return null;
    return {wert: pf * 1e-12, tol: m[4], volt: spannung[u], klein: pf < 10};
  }
  if (m = t.match(/^(\d*)([pnuµμRr])(\d*)([BCDFGJKMZ])?$/)) { if (!m[1] && !m[3]) return null; const v = +((m[1] || 0) + '.' + (m[3] || 0)); return {wert: v * {p: 1e-12, R: 1e-12, r: 1e-12, n: 1e-9}[m[2]] || v * 1e-6, tol: m[4], klein: 'pRr'.includes(m[2]) && v < 10}; }
  if (m = t.match(/^(\d+)([BCDFGJKMZ])?$/)) return {wert: m[1] * 1e-12, tol: m[2], klein: +m[1] < 10};
  if (m = t.match(/^(\d*\.\d+)([BCDFGJKMZ])?$/)) return {wert: m[1] * 1e-6, tol: m[2]};
  return null;
}
const DIEL = {X: '−55', Y: '−30', Z: '+10'}, DIELO = {4: '65', 5: '85', 6: '105', 7: '125', 8: '150', 9: '200'}, DIELC = {A: '±1', B: '±1,5', C: '±2,2', D: '±3,3', E: '±4,7', F: '±7,5', P: '±10', R: '±15', S: '±22', T: '+22/−33', U: '+22/−56', V: '+22/−82'};
function kondensatorCode(f) {                           // Farad -> dreistelliger Code
  const pf = f * 1e12; if (!(pf >= .1 && pf < 1e11)) return null;
  if (pf < 9.95) return pf.toFixed(1).replace('.', 'R');
  let k = Math.floor(Math.log10(pf) + 1e-9) - 1, z = Math.round(pf / 10 ** k); if (z === 100) { z = 10; k++; }
  return k > 7 ? null : `${z}${k}`;
}
function spuleWert(text) {                              // in Henry
  const t = text.trim().toUpperCase().replace(',', '.'); let m;
  if (m = t.match(/^(\d*)N(\d*)([FGJKM])?$/)) return m[1] || m[2] ? {wert: +((m[1] || 0) + '.' + (m[2] || 0)) * 1e-9, tol: m[3]} : null;
  if (m = t.match(/^(\d*)R(\d*)([FGJKM])?$/)) return m[1] || m[2] ? {wert: +((m[1] || 0) + '.' + (m[2] || 0)) * 1e-6, tol: m[3]} : null;
  if (m = t.match(/^(\d{2})(\d)([FGJKM])?$/)) return {wert: m[1] * 10 ** m[2] * 1e-6, tol: m[3]};
  return null;
}
function halbleiterArt(text) {
  const t = text.trim().toUpperCase().replace(/\s/g, ''); let m;
  const smd = {'1A': 'MMBT3904, NPN', '1AM': 'MMBT3904, NPN', '2A': 'MMBT3906, PNP', '1P': 'MMBT2222A, NPN', '2F': 'MMBT2907A, PNP', '1E': 'BC847A, NPN', '1F': 'BC847B, NPN', '1G': 'BC847C, NPN', '3E': 'BC857A, PNP', '3F': 'BC857B, PNP', '3G': 'BC857C, PNP', 'A7': 'BAV99, zwei Dioden in Reihe', 'A6': 'BAS16, Diode', '702': '2N7002, N-Kanal-MOSFET', '7002': '2N7002, N-Kanal-MOSFET'};
  if (smd[t]) return [['SMD-Kurzcode', smd[t]], ['Vorsicht', 'Kurzcodes sind mehrfach vergeben, nachmessen']];
  if (m = t.match(/^2S([ABCDJK])\d+/)) return [['Norm', 'Japan (JIS)'], ['Art', {A: 'PNP, für hohe Frequenz', B: 'PNP, für niedrige Frequenz', C: 'NPN, für hohe Frequenz', D: 'NPN, für niedrige Frequenz', J: 'P-Kanal-FET', K: 'N-Kanal-FET'}[m[1]]], ['Aufdruck', 'Das „2S“ fehlt oft: C1815 heißt 2SC1815']];
  if (m = t.match(/^([1-4])N\d+/)) return [['Norm', 'USA (JEDEC)'], ['Art', ['', 'Diode', 'Transistor, FET oder Thyristor', 'Bauteil mit vier Anschlüssen', 'Optokoppler'][m[1]]], ['Nummer', 'sagt nichts über die Eigenschaften, dafür braucht es das Datenblatt']];
  if (m = t.match(/^BZ[A-Z]\d*[A-Z]?\d*[-\/]?([A-E])(\d+)(?:V(\d))?/)) return [['Norm', 'Europa (Pro Electron)'], ['Art', 'Z-Diode'], ['Z-Spannung', (m[2] + (m[3] ? ',' + m[3] : '')) + ' V'], ['Toleranz', {A: '±1 %', B: '±2 %', C: '±5 %', D: '±10 %', E: '±20 %'}[m[1]]]];
  if (m = t.match(/^([ABCR])([A-Z])[A-Z]?\d+/)) {
    const art = {A: 'Diode, Signal oder Schalter', B: 'Kapazitätsdiode', C: 'Transistor, Kleinsignal', D: 'Transistor, Leistung', F: 'Transistor, hohe Frequenz', H: 'Hallsensor', L: 'Transistor, hohe Frequenz und Leistung', N: 'Optokoppler', P: 'Lichtempfänger', Q: 'Lichtsender, LED', R: 'Thyristor oder Triac, klein', S: 'Schalttransistor, klein', T: 'Thyristor oder Triac, Leistung', U: 'Schalttransistor, Leistung', Y: 'Gleichrichterdiode', Z: 'Z-Diode'}[m[2]];
    return art ? [['Norm', 'Europa (Pro Electron)'], ['Material', {A: 'Germanium', B: 'Silizium', C: 'Galliumarsenid und ähnliche', R: 'Verbindungshalbleiter'}[m[1]]], ['Art', art], ...(/^BC\d{3}[ABC]$/.test(t) ? [['Stromverstärkung', {A: 'etwa 110 bis 220', B: 'etwa 200 bis 450', C: 'etwa 420 bis 800'}[t.at(-1)]]] : [])] : null;
  }
  return null;
}
function varistorArt(text) {
  const t = text.trim().toUpperCase().replace(/[\s-]/g, ''); let m;
  if (m = t.match(/^S(\d{2})([JKLM])(\d{2,4})/)) return [['Scheibe', +m[1] + ' mm'], ['Höchste Wechselspannung', m[3] + ' V (Effektivwert)'], ['Toleranz', TOLB[m[2]] || '±15 %']];
  if (m = t.match(/^(\d{1,2})?D?(\d{2})(\d)([JKLM])?$/)) { const u = m[2] * 10 ** m[3]; return [...(m[1] ? [['Scheibe', +m[1] + ' mm']] : []), ['Varistorspannung bei 1 mA', u + ' V'], ['Toleranz', m[4] ? TOLB[m[4]] || '±15 %' : 'nicht angegeben'], ['Wechselspannung dauernd', 'etwa ' + Math.round(u * .64 / 5) * 5 + ' V, genau im Datenblatt']]; }
  return null;
}
const ntc = (r25, beta, grad) => r25 * Math.exp(beta * (1 / (grad + 273.15) - 1 / 298.15)), ntcGrad = (r25, beta, r) => 1 / (1 / 298.15 + Math.log(r / r25) / beta) - 273.15;
function sicherungArt(text) {
  const m = text.trim().toUpperCase().replace(',', '.').replace(/\s+/g, '').match(/^(FF|F|M|TT|T)?(\d*\.?\d+)(M?A)?([HLE])?(\d+)?V?$/); if (!m) return null;
  const flink = {FF: 'superflink', F: 'flink', M: 'mittelträge', T: 'träge', TT: 'superträge'};
  return [['Nennstrom', wert(m[2] * (m[3] === 'MA' ? 1e-3 : 1), 'A')], ['Verhalten', flink[m[1]] || 'nicht angegeben'], ...(m[4] ? [['Schaltvermögen', {H: 'hoch, Körper aus Keramik', L: 'niedrig, Körper aus Glas', E: 'erhöht'}[m[4]]]] : []), ...(m[5] ? [['Spannung', 'bis ' + m[5] + ' V']] : [])];
}
const KFZ = [['schwarz', 1], ['grau', 2], ['violett', 3], ['rosa', 4], ['hellbraun', 5], ['braun', 7.5], ['rot', 10], ['blau', 15], ['gelb', 20], ['klar', 25], ['grün', 30], ['blaugrün', 35], ['orange', 40]];

// Murata TZ03, Farbe des Gehäuses: Höchstwerte sind Mindestwerte (+50 %, bei 50 bis 120 pF +100 %)
const TRIMM = {schwarz: [[1.25, 2.3], [10, 120]], blau: [[1.8, 5], [2, 7], [2.7, 10]], weiss: [[2.1, 10], [3, 11]], rosa: [[4.2, 20]], rot: [[4.2, 20]], gruen: [[5.2, 30]], gelb: [[6.8, 45]], braun: [[9.8, 60]], orange: [[6, 50]], schwarz_marke: [[9, 90]]};

// ---- Oberfläche ----
const felderHtml = rows => `<dl>${rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl>`, merk = {};
const nein = 'Diesen Aufdruck kenne ich nicht.';
function passt(v, tol, kind, unit) {                    // Vergleich mit der letzten Messung, wenn sie zur Art passt
  const r = now?.result; if (!r?.value || r.kind !== kind || !v) return '';
  const ok = Math.abs(r.value - v) <= v * ((tol || 20) + 3) / 100;
  return `<p class="${ok ? 'ok' : 'teil'}"><b>${ok ? '✓' : '!'}</b> Letzte Messung ${wert(r.value, unit)}: ${ok ? 'passt zum Aufdruck' : 'passt nicht zum Aufdruck'}</p>`;
}
function maske(key, felder, rechne, extra = '') {       // Eingabefelder, darunter das Ergebnis
  const m = merk[key] ||= Object.fromEntries(felder.map(f => [f[0], f[2]]));
  $('inhalt').innerHTML = `<div class="zeile">${felder.map(([id, name, , wahl]) => `<label>${name}${wahl ? `<select id="f_${id}">${options(wahl, m[id])}</select>` : `<input id="f_${id}" value="${String(m[id]).replace(/[&"<]/g, '')}" autocomplete="off" maxlength="24">`}</label>`).join('')}</div><div id="aus" role="status"></div>${extra}`;
  const neu = () => { const r = rechne(m); $('aus').innerHTML = typeof r === 'string' ? `<p class="leise">${r}</p>` : r.html; };
  for (const [id] of felder) $('f_' + id).oninput = e => { m[id] = e.target.value; neu(); };
  neu();
}
const farbwahl = list => Object.fromEntries(list.map(f => [f, farbname(f)]));
function widerstandBild(farben) {
  const x = farben.length < 5 ? [92, 122, 152, 205] : [84, 108, 132, 156, 192, 214];
  return `<svg class="ringe" viewBox="0 0 300 90" role="img" aria-label="Widerstand mit den Ringen: ${farben.map(farbname).join(', ')}"><path d="M0 45h300" stroke="#9aa3ad" stroke-width="6"/><rect x="60" y="15" width="180" height="60" rx="20" fill="#e6cfa3" stroke="#a88f60"/>${farben.map((f, i) => `<rect x="${x[i]}" y="15" width="13" height="60" fill="${FARBE[f]}" stroke="#0004"/>`).join('')}</svg>`;
}
const DEC = {
  ringe() {
    if (sub[0] === 'wert') return maske('ringe_wert', [['v', 'Wert, zum Beispiel 4k7', '4k7'], ['n', 'Ringe', '4', {4: '4 Ringe', 5: '5 Ringe'}]], ({v, n}) => {
      const w = eingabe(v), r = wertRinge(w, +n); if (!r) return 'Bitte einen Wert zwischen 0,1 Ω und 99 GΩ eingeben.';
      const farben = [...r.farben, n === '4' ? 'gold' : 'braun'], e = naechster(w, n === '4' ? E24 : E96);
      return {html: widerstandBild(farben) + felderHtml([['Ringe', farben.map(farbname).join(', ')], ['Zeigt', `${wert(r.wert, 'Ω')} ±${n === '4' ? 5 : 1} %`], ['Nächster Normwert', `${wert(e, 'Ω')} (${n === '4' ? 'E24' : 'E96'})`]])};
    });
    const n = +sub[0], d = n >= 5 ? 3 : 2, z = farbwahl(Object.keys(ZIFFER)), std = [['braun', 'schwarz', 'rot'], ['braun', 'schwarz', 'rot', 'gold'], ['braun', 'schwarz', 'schwarz', 'braun', 'braun'], ['braun', 'schwarz', 'schwarz', 'braun', 'braun', 'rot']][n - 3];
    const f = [...Array(d).keys()].map(i => ['r' + i, `${i + 1}. Ziffer`, std[i], z]).concat([['r' + d, 'Multiplikator', std[d], farbwahl(Object.keys(MULT))]], n > 3 ? [['r' + (d + 1), 'Toleranz', std[d + 1], farbwahl(Object.keys(TOL))]] : [], n > 5 ? [['r5', 'Temperatur', std[5], farbwahl(Object.keys(TKR))]] : []);
    maske('ringe' + n, f, m => {
      const farben = f.map(([id]) => m[id]), r = ringeWert(farben);
      return {html: widerstandBild(farben) + felderHtml([['Widerstand', `${wert(r.wert, 'Ω')} ±${String(r.tol).replace('.', ',')} %`], ['Bereich', spanne(r.wert, r.tol, 'Ω')], ...(r.tk ? [['Temperatur', r.tk + ' ppm je Kelvin']] : [])]) + passt(r.wert, r.tol, 'widerstand', 'Ω')};
    });
  },
  smd: () => maske('smd', [['v', 'Aufdruck, zum Beispiel 472, 4702, 4R7 oder 01C', '472']], ({v}) => { const r = smdWert(v); return r ? {html: felderHtml([['Widerstand', wert(r.wert, 'Ω')], ['Schreibweise', r.art], ...(r.tol ? [['Toleranz meist', `±${r.tol} %`]] : [])]) + passt(r.wert, r.tol, 'widerstand', 'Ω')} : nein; }),
  poti: () => maske('poti', [['v', 'Aufdruck, zum Beispiel B10K oder 103', 'B10K'], ['s', 'Buchstabe nach', 'asien', {asien: 'Asien, heute üblich', europa: 'Europa, alt'}]], ({v, s}) => {
    const m = v.trim().toUpperCase().match(/^([ABCDW])?(\d+(?:[.,]\d+)?(?:[KMR]\d*)?)([ABCDW])?$/); if (!m) return nein;
    const w = /^\d{3}$/.test(m[2]) ? smdWert(m[2]).wert : eingabe(m[2]), b = m[1] || m[3], kurve = {asien: {A: 'logarithmisch (Lautstärke)', B: 'linear', C: 'umgekehrt logarithmisch', W: 'S-Kurve'}, europa: {A: 'linear', B: 'logarithmisch', C: 'umgekehrt logarithmisch'}}[s];
    return {html: felderHtml([['Gesamtwiderstand', wert(w, 'Ω')], ['Kurve', b ? kurve[b] || 'unbekannt' : 'nicht angegeben, bei Trimmern meist linear']]) + '<p class="leise">Nachmessen: Die zwei äußeren Pins zeigen immer den Gesamtwiderstand. In Mittelstellung zeigt der Schleifer bei „linear“ etwa die Hälfte.</p>'};
  }),
  netzwerk: () => maske('netz', [['v', 'Wert im Aufdruck, zum Beispiel 103', '103'], ['p', 'Pins', '9', Object.fromEntries([4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16].map(n => [n, n]))], ['a', 'Schaltung', 'stern', {stern: 'gemeinsamer Pin', einzeln: 'einzelne Widerstände'}]], ({v, p, a}) => {
    const r = smdWert(v); if (!r) return nein; if (a === 'einzeln' && p % 2) return 'Einzelne Widerstände brauchen eine gerade Zahl von Pins.';
    return {html: felderHtml([['Je Widerstand', wert(r.wert, 'Ω')], ['Anzahl', a === 'stern' ? p - 1 : p / 2], ['Anschluss', a === 'stern' ? `Pin 1 (Punkt) ist gemeinsam, je ein Widerstand zu Pin 2 bis ${p}` : `je ein Widerstand zwischen ${[...Array(p / 2).keys()].map(i => `${2 * i + 1}–${2 * i + 2}`).join(', ')}`], ['Zwischen zwei anderen Pins', a === 'stern' ? wert(2 * r.wert, 'Ω') : 'keine Verbindung']]) + '<p class="leise">Gilt für einreihige Netzwerke (SIP). Häufig, aber nicht einheitlich: A im Aufdruck steht für gemeinsam, B für einzeln.</p>'};
  }),
  kondensator() {
    if (sub[0] === 'wert') return maske('kond_wert', [['v', 'Wert, zum Beispiel 100n', '100n']], ({v}) => { const f = eingabe(v), c = kondensatorCode(f); return c ? {html: felderHtml([['Aufdruck', c], ['Das sind', wert(f, 'F')]])} : 'Bitte einen Wert zwischen 0,1 pF und 990 µF eingeben, mit p, n oder u.'; });
    maske('kond', [['v', 'Aufdruck, zum Beispiel 104K, 4n7 oder 2A103J', '104K'], ['d', 'Keramik, falls angegeben', 'X7R']], ({v, d}) => {
      const r = kondensatorWert(v); if (!r) return nein;
      const pf = {B: '±0,1 pF', C: '±0,25 pF', D: '±0,5 pF', F: '±1 pF', G: '±2 pF'}, k = d.trim().toUpperCase(), x = k.match(/^([XYZ])([4-9])([A-FPR-V])$/);
      return {html: felderHtml([['Kapazität', wert(r.wert, 'F')], ...(r.tol ? [['Toleranz', r.klein && pf[r.tol] || TOLB[r.tol]]] : []), ...(r.volt ? [['Spannung', 'bis ' + r.volt.toLocaleString('de') + ' V']] : []), ...(x ? [['Keramik ' + k, `${DIEL[x[1]]} bis +${DIELO[x[2]]} °C, dabei ${DIELC[x[3]]} %`]] : /^(C0G|COG|NP0|NPO)$/.test(k) ? [['Keramik ' + k, 'sehr stabil, 0 ±30 ppm je Kelvin']] : [])]) + passt(r.wert, TOLZ[r.tol], 'kondensator', 'F')};
    });
  },
  trimmkondensator: () => maske('trimm', [['f', 'Farbe des Gehäuses', 'gruen', Object.fromEntries(Object.keys(TRIMM).map(f => [f, f === 'schwarz_marke' ? 'Schwarz mit Markierung' : farbname(f)]))]], ({f}) => ({html: felderHtml(TRIMM[f].map(([a, b], i) => [TRIMM[f].length > 1 ? `Möglich ${i + 1}` : 'Bereich', `${a.toLocaleString('de')} bis ${b.toLocaleString('de')} pF`])) + '<p class="leise">Farben der Baureihe <a href="https://www.haje.nl/pub/pdf/electronica/trimmer/murata_tz03.pdf">Murata TZ03</a>. Andere Hersteller verwenden andere Farben.</p>'})),
  spule() {
    const zeige = (h, tol) => ({html: felderHtml([['Induktivität', wert(h, 'H')], ...(tol ? [['Toleranz', `±${tol} %`]] : [])]) + passt(h, tol, 'spule', 'H')});
    if (sub[0] === 'code') return maske('spule', [['v', 'Aufdruck, zum Beispiel 101K, 4R7 oder 10N', '101K']], ({v}) => { const r = spuleWert(v); return r ? zeige(r.wert, TOLZ[r.tol]) : nein; });
    const z = farbwahl(Object.keys(ZIFFER));
    if (sub[0] === 'ringe') return maske('spule_r', [['a', '1. Ziffer', 'braun', z], ['b', '2. Ziffer', 'schwarz', z], ['m', 'Multiplikator', 'braun', farbwahl(['schwarz', 'braun', 'rot', 'orange', 'gelb', 'gold', 'silber'])], ['t', 'Toleranz', 'silber', {silber: 'Silber', gold: 'Gold', schwarz: 'Schwarz'}]], ({a, b, m, t}) => { const r = zeige((ZIFFER[a] * 10 + ZIFFER[b]) * MULT[m] * 1e-6, {silber: 10, gold: 5, schwarz: 20}[t]); return {html: widerstandBild([a, b, m, t]) + r.html}; }, '<p class="leise">Sieht aus wie ein Widerstand, ist aber meist dicker und oft grün. Der Wert steht in µH. Durchgang messen: Eine Spule hat nur wenige Ohm.</p>');
    maske('spule_p', [['a', '1. Punkt', 'gelb', z], ['b', '2. Punkt', 'violett', z], ['m', '3. Punkt', 'schwarz', farbwahl(['schwarz', 'braun', 'rot', 'orange', 'gelb'])]], ({a, b, m}) => zeige((ZIFFER[a] * 10 + ZIFFER[b]) * MULT[m] * 1e-9), '<p class="leise">Zwei Ziffern und die Zahl der Nullen, in nH, zum Beispiel bei <a href="https://www.coilcraft.com/colrcode.cfm">Coilcraft</a>. Bei Werten unter 10 nH und bei Spulen mit nur einem Punkt hat jede Baureihe eine eigene Tabelle.</p>');
  },
  ferrit: () => maske('ferrit', [['v', 'Code oder Typ, zum Beispiel 601 oder BLM18AG601SN1', 'BLM18AG601SN1']], ({v}) => {
    const t = v.trim().toUpperCase(), b = t.match(/^BLM(03|15|18|21|31|41)[A-Z]{2}(\d{2})(\d)/), k = b || t.match(/^()(\d{2})(\d)$/); if (!k) return nein;
    return {html: felderHtml([['Impedanz bei 100 MHz', wert(k[2] * 10 ** k[3], 'Ω')], ...(b ? [['Baugröße', {'03': '0201', 15: '0402', 18: '0603', 21: '0805', 31: '1206', 41: '1806'}[b[1]]]] : [])]) + '<p class="leise">Bei Gleichstrom hat eine Ferritperle fast 0 Ω. PART_SPY zeigt dann „Durchgang“, die Impedanz bei 100 MHz kann es nicht messen.</p>'};
  }),
  halbleiter: () => {
    const m = merk.halb ||= {v: '', g: 'Alle', typ: null};
    $('inhalt').innerHTML = `<label>Typ oder SMD-Code, zum Beispiel BC547B, IRLZ44N, 7805 oder A7<input id="f_v" value="${m.v.replace(/[&"<]/g, '')}" autocomplete="off" maxlength="24"></label><div class="pillen" role="group" aria-label="Gruppe" id="gruppen">${['Alle', ...GRUPPEN].map(g => `<button data-g="${g}">${g}</button>`).join('')}</div><div id="liste" class="liste"></div><div id="aus" role="status"></div>`;
    const neu = () => {
      const alle = typSuche(m.v, m.g), r = m.v.trim() && halbleiterArt(m.v), z = alle.find(t => t[0] === m.typ) || (m.v.trim() ? alle[0] : null);
      for (const b of $('gruppen').children) b.setAttribute('aria-pressed', b.dataset.g === m.g);
      $('liste').innerHTML = alle.map(t => `<button data-t="${t[0]}" aria-pressed="${t === z}"><b>${t[0]}</b> ${t[2]}</button>`).join('');
      for (const b of $('liste').children) b.onclick = () => { m.typ = b.dataset.t; neu(); };
      const [a, u] = z?.[6] ? z[6].split('/') : [];
      const zeigt = ++asked;
      if (z) ask('/zeichen/' + encodeURIComponent(z[1] === 'Regler' ? 'Regler ' + z[2] : z[2])).then(a => a.json()).then(r => { if (zeigt === asked && $('zeichen')) $('zeichen').innerHTML = schaltbild(r); });
      $('aus').innerHTML = (z ? `<h2>${z[0]}: ${z[2]}</h2><div id="zeichen"></div>` + felderHtml([['Gruppe', z[1]], ['Gehäuse', z[3]], ...(z[4] ? [[z[4].includes('=') ? 'Markierung' : 'Beine von links, Schrift nach vorne', z[4]]] : []), ['Grenzen und Merkmale', z[5]]]) + `<p>${datenblatt(z[0])}${a ? ` <a class="knopf" href="#/pruefen/${a}${u ? '/' + u : ''}">So prüft PART_SPY dieses Teil</a>` : ''}</p>` : '')
        + (r ? '<h2>Was der Name verrät</h2>' + felderHtml(r) : !z && m.v.trim() ? `<p class="leise">${nein}</p>` : '') + '<p class="leise">Übliche Werte, es gilt das Datenblatt.</p>';
    };
    $('f_v').oninput = e => { m.v = e.target.value; m.typ = null; neu(); };
    for (const b of $('gruppen').children) b.onclick = () => { m.g = b.dataset.g; m.typ = null; neu(); };
    neu();
  },
  quarz: () => maske('quarz', [['v', 'Aufdruck in MHz, zum Beispiel 16.000', '16.000'], ['c', 'Lastkapazität laut Datenblatt in pF', '18'], ['s', 'Leiterbahn und Pins, geschätzt in pF', '4']], ({v, c, s}) => {
    const f = zahl(v), l = zahl(c), p = zahl(s); if (!(f > 0) || !(l > 0) || !(p >= 0)) return 'Bitte Zahlen eingeben.';
    const k = 2 * (l - p), hz = f === 32.768 ? 32768 : f * 1e6; if (k <= 0) return 'Die Lastkapazität muss größer sein als die geschätzte Kapazität der Leiterbahn.';
    return {html: felderHtml([['Frequenz', wert(hz, 'Hz').replace(/(\d) Hz/, '$1 Hz')], ['Periode', wert(1 / hz, 's')], ['Zwei Kondensatoren, je', wert(k * 1e-12, 'F')], ['Nächster Normwert', wert(naechster(k, E24) * 1e-12, 'F')]]) + '<p class="leise">32.768 steht für 32,768 kHz (Uhrenquarz). Drei Anschlüsse: meist ein Keramikresonator mit eingebauten Kondensatoren.</p>'};
  }),
  varistor: () => maske('vari', [['v', 'Aufdruck, zum Beispiel 14D471K oder S14K275', '14D471K']], ({v}) => { const r = varistorArt(v); return r ? {html: felderHtml(r) + '<p class="leise">PART_SPY misst nur bis 36 V. Ein Varistor für Netzspannung sieht dort wie „kein Durchgang“ aus. Das heißt nur, dass er keinen Kurzschluss hat.</p>'} : nein; }),
  thermistor: () => maske('ntc', [['r', 'Widerstand bei 25 °C, zum Beispiel 10k oder 103', '10k'], ['b', 'B-Wert in Kelvin', '3950'], ['t', 'Temperatur in °C', '37'], ['m', 'oder gemessener Widerstand', '10k']], ({r, b, t, m}) => {
    const a = /^\d{3}$/.test(r.trim()) ? smdWert(r).wert : eingabe(r), be = zahl(b), neg = t.trim().replace(/^[-−]/, ''), g = zahl(neg) * (neg === t.trim() ? 1 : -1), w = eingabe(m);
    if (!(a > 0) || !(be > 0) || !(g > -273)) return 'Bitte Widerstand, B-Wert und Temperatur eingeben.';
    return {html: felderHtml([[`Bei ${g.toLocaleString('de')} °C`, wert(Number(ntc(a, be, g).toPrecision(3)), 'Ω')], ...(w > 0 ? [[`Bei ${wert(w, 'Ω')}`, ntcGrad(a, be, w).toLocaleString('de', {maximumFractionDigits: 1}) + ' °C']] : [])]) + '<p class="leise">Gilt für Heißleiter (NTC). Einfach prüfen: messen, mit den Fingern wärmen, noch einmal messen. Der Widerstand muss sinken.</p>'};
  }),
  sicherung: () => maske('sich', [['v', 'Aufdruck, zum Beispiel T3,15AL250V', 'T3,15AL250V']], ({v}) => { const r = sicherungArt(v); return r ? {html: felderHtml(r)} : nein; }, `<h2>Flachsicherungen im Auto</h2><div class="pillen">${KFZ.map(([f, a]) => `<span class="schild">${f}: ${a.toLocaleString('de')} A</span>`).join('')}</div>`),
};
const DECODER = ['decoder', 'Bauteil-Decoder', 'Aufdrucke und Farben lesen, mit der Messung vergleichen', '<path d="M2 12h4m12 0h4M6 7h12v10H6zM9 7v10m3-10v10m3-10v10"/>', [
  ['widerstandsringe', 'Widerstandsringe', {malen: DEC.ringe, unter: [['3', '3 Ringe'], ['4', '4 Ringe'], ['5', '5 Ringe'], ['6', '6 Ringe'], ['wert', 'Wert → Ringe']]}],
  ['smd', 'SMD-Widerstand', {malen: DEC.smd}], ['poti', 'Poti / Trimmer', {malen: DEC.poti}], ['netzwerk', 'Wid.-Netzwerk', {malen: DEC.netzwerk}],
  ['kondensatorcode', 'Kondensator', {malen: DEC.kondensator, unter: [['code', 'Code → Wert'], ['wert', 'Wert → Code']]}], ['trimmkondensator', 'Trimmkondensator', {malen: DEC.trimmkondensator}],
  ['spulencode', 'Spule', {malen: DEC.spule, unter: [['code', 'Zifferncode'], ['ringe', 'Farbringe'], ['punkte', 'Farbpunkte']]}], ['ferrit', 'Ferritperle', {malen: DEC.ferrit}], ['halbleiter', 'Halbleiter', {malen: DEC.halbleiter}],
  ['quarz', 'Quarz / Resonator', {malen: DEC.quarz}], ['varistor', 'Varistor', {malen: DEC.varistor}], ['thermistor', 'Thermistor', {malen: DEC.thermistor}], ['sicherung', 'Sicherung', {malen: DEC.sicherung}],
  ['info', 'Info', {text: '<p>Der Aufdruck sagt, was es sein <b>soll</b>. Die Messung sagt, was es <b>ist</b>. Bei Widerstand, Kondensator und Spule vergleicht der Decoder mit der letzten Messung.</p><p>Aufdrucke sind nicht überall gleich. Im Zweifel gilt das Datenblatt.</p>'}]]];
