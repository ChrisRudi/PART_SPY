// Zeichnet die Kennlinie und das Transistorfeld. Gemeinsam für Lehrerrechner und Handys
const ohm = r => /Ω$/.test(r) ? r : r + 'Ω';
const $ = id => document.getElementById(id), css = n => getComputedStyle(document.documentElement).getPropertyValue(n);
let now = null, kept = null, onlyOutput = false;       // onlyOutput: beim Transistor nur das Ausgangsfeld

function round(top) {                                   // glatte Achsenlänge
  const p = 10 ** Math.floor(Math.log10(top));
  return [1, 2, 4, 5, 10].map(f => f * p).find(v => v >= top * 0.999);
}
// Transistor: rechts UCE, links IB, oben IC, unten UBE. Alle vier Felder teilen sich die Achsen
const UCE = 4, IB = 30, UBE = .8, de = (v, n) => v.toLocaleString('de', {minimumFractionDigits: n, maximumFractionDigits: n});
let point = null, drag = false, sent = 0;
function at(curve, u) {                                 // Zwischenwert auf einer Kurve, null hinter ihrem Ende
  const p = curve.points, k = p.findIndex(q => q[0] >= u - 1e-9);
  if (k < 0) return null;
  if (!k) return p[0];
  const f = (u - p[k - 1][0]) / (p[k][0] - p[k - 1][0]);
  return p[k].map((v, j) => p[k - 1][j] + f * (v - p[k - 1][j]));
}
const curveOf = (s, ib) => s.field.find(c => c.ib === ib), endOf = c => c.points[c.points.length - 1][0];
function working() {
  const c = curveOf(now, point[0]), u = Math.min(point[1], endOf(c));
  return [c, at(c, u)];
}
function frame() {
  const c = $('kurve'), w = c.clientWidth, h = c.clientHeight, left = onlyOutput ? 62 : w * .42, top = onlyOutput ? h - 28 : h * .58;
  const most = Math.max(...[now, kept].filter(Boolean).flatMap(s => s.field.flatMap(q => q.points.map(p => p[1])))), im = [.4, .8, 1.2, 2, 4, 8, 12, 20, 40].find(v => v >= most) || round(most);
  return {c, w, h, left, top, im, u: v => left + v / UCE * (w - left - 34), b: v => left - v / IB * (left - 14), i: v => top - v / im * (top - 30), e: v => top + v / UBE * (h - top - 26)};
}
function drawField() {
  const f = frame(), {c, w, h, left, top, im, u, b, i, e} = f, d = devicePixelRatio || 1, g = c.getContext('2d'), small = w < 560;
  c.width = w * d; c.height = h * d; g.scale(d, d); g.lineJoin = 'round';
  const line = (pts, colour, width, dash = []) => { g.strokeStyle = colour; g.lineWidth = width; g.setLineDash(dash); g.beginPath(); pts.forEach((p, k) => k ? g.lineTo(...p) : g.moveTo(...p)); g.stroke(); g.setLineDash([]); };
  const text = (t, x, y, a = 'center', font = small ? '12px system-ui' : '14px system-ui', colour = css('--tinte')) => { g.font = font; g.textAlign = a; g.lineWidth = 4; g.strokeStyle = css('--papier'); g.strokeText(t, x, y); g.fillStyle = colour; g.fillText(t, x, y); };
  for (let k = 1; k <= 4; k++) { line([[u(k), 0], [u(k), h]], css('--raster'), 1); line([[0, i(k * im / 4)], [w, i(k * im / 4)]], css('--raster'), 1); if (!onlyOutput) line([[0, e(k * .2)], [w, e(k * .2)]], css('--raster'), 1); }
  if (!onlyOutput) for (const k of [10, 20, 30]) line([[b(k), 0], [b(k), h]], css('--raster'), 1);
  line([[0, top], [w, top]], css('--tinte'), 1.2); line([[left, 0], [left, h]], css('--tinte'), 1.2);
  const [cur, p] = working(), other = css('--neben'), kupfer = css('--kupfer');
  const transfer = s => s.field.map(q => [q.ib, at(q, p[0])]).filter(q => q[1]);       // alle Basisströme beim UCE des Arbeitspunkts
  const set = (s, q, colour, width, dash) => { line(q.points.map(r => [u(r[0]), i(r[1])]), colour, width, dash); if (!onlyOutput) line(q.points.map(r => [u(r[0]), e(r[2])]), colour, width, dash); };
  const links = (s, colour, width, dash) => { if (onlyOutput) return; const t = transfer(s); line([[left, top], ...t.map(([k, r]) => [b(k), i(r[1])])], colour, width, dash); line(t.map(([k, r]) => [b(k), e(r[2])]), colour, width, dash); };
  for (const k of now.shown) if (k !== cur.ib) set(now, curveOf(now, k), other, 1.6);
  if (kept) { set(kept, curveOf(kept, cur.ib), css('--gemerkt'), 2, [7, 6]); links(kept, css('--gemerkt'), 2, [7, 6]); }
  set(now, cur, kupfer, 3.5); links(now, kupfer, 3.5);
  const spots = onlyOutput ? [[u(p[0]), i(p[1])]] : [[u(p[0]), i(p[1])], [b(cur.ib), i(p[1])], [b(cur.ib), e(p[2])], [u(p[0]), e(p[2])]];
  line([...spots, spots[0]], css('--gruen'), 1.5, [3, 4]);
  for (const [x, y] of spots) { g.beginPath(); g.arc(x, y, 6, 0, 7); g.fillStyle = css('--gruen'); g.fill(); g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); }
  for (const k of now.shown) { const q = curveOf(now, k).points.at(-1); text(k + ' µA', u(q[0]) + 6, i(q[1]) + 4, 'left', undefined, k === cur.ib ? kupfer : css('--tinte')); }
  for (let k = 1; k <= 4; k++) { text(k + (k === 4 ? ' V' : ''), u(k), top + 17); if (k % 2 === 0 || !small) text((k * im / 4).toLocaleString('de') + (k === 4 ? ' mA' : ''), left - 6, i(k * im / 4) + 5, 'right'); }
  if (!onlyOutput) for (const k of [10, 20, 30]) text(k + (k === 30 ? ' µA' : ''), Math.max(b(k), 26), top + 17);
  if (!onlyOutput) for (const k of [.4, .8]) text(de(k, 1) + ' V', left + 6, e(k) + (k > .5 ? 15 : 5), 'left');
  const bold = (small ? '600 12px' : '600 15px') + ' system-ui';
  if (onlyOutput) text('Ausgang: IC über UCE', w - 8, 18, 'right', bold);
  else { text(small ? 'Verstärkung' : 'Stromverstärkung: IC über IB', 8, 18, 'left', bold); text(small ? 'Ausgang' : 'Ausgang: IC über UCE', w - 8, 18, 'right', bold);
  text(small ? 'Eingang' : 'Eingang: UBE über IB', 8, h - 8, 'left', bold); text(small ? 'Rückwirkung' : 'Rückwirkung: UBE über UCE', w - 8, h - 8, 'right', bold); }
  $('werte').innerHTML = [['IB', de(cur.ib, 0) + ' µA'], ['UCE', de(p[0], 2) + ' V'], ['IC', de(p[1], 2) + ' mA'], ['UBE', de(p[2] * 1000, 0) + ' mV'], ['Verstärkung IC : IB', de(p[1] * 1000 / cur.ib, 0)]].map(([a, v]) => `<span>${a} <b>${v}</b></span>`).join('');
}
function move(ib, uce, last) {                          // Arbeitspunkt verschieben; vom Lehrerrechner aus für alle
  point = [ib, Math.min(endOf(curveOf(now, ib)), Math.max(0, uce))];
  draw();
  if (!$('lehrer').hidden && (last || Date.now() - sent > 120)) { sent = Date.now(); send(point); }
}
function touch(ev, last) {
  const f = frame(), r = f.c.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top, near = (list, d) => list.reduce((a, k) => d(k) < d(a) ? k : a);
  if (x < f.left && !onlyOutput) return move(near(now.shown, k => Math.abs(f.b(k) - x)), point[1], last);
  const uce = Math.max(0, (x - f.left) / (f.u(1) - f.left));
  move(y > f.top ? point[0] : near(now.shown, k => { const q = curveOf(now, k), p = at(q, Math.min(uce, endOf(q))); return Math.hypot(f.u(p[0]) - x, f.i(p[1]) - y); }), uce, last);
}
$('kurve').onpointerdown = ev => { if (!now?.field) return; drag = true; ev.target.setPointerCapture(ev.pointerId); touch(ev); };
$('kurve').onpointermove = ev => { if (drag && now?.field) touch(ev); };
$('kurve').onpointerup = ev => { if (drag && now?.field) touch(ev, true); drag = false; };
$('kurve').onpointercancel = () => { drag = false; };
$('kurve').onkeydown = ev => {
  if (!now?.field) return;
  const k = now.shown.indexOf(point[0]), u = working()[1][0], step = {ArrowLeft: [0, -.1], ArrowRight: [0, .1], ArrowUp: [1, 0], ArrowDown: [-1, 0]}[ev.key];
  if (!step) return;
  ev.preventDefault(); move(now.shown[Math.min(now.shown.length - 1, Math.max(0, k + step[0]))], u + step[1], true);
};
function draw() {
  if (!now) return;
  if (now.field) return drawField();
  const c = $('kurve'), d = devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight, g = c.getContext('2d');
  c.width = w * d; c.height = h * d; g.scale(d, d);
  const all = now.points.concat(kept ? kept.points : []);
  const vm = 4, im = round(Math.max(0.01, ...all.map(p => Math.abs(p[1]))));
  const x = v => w / 2 + v / vm * (w / 2 - 14), y = i => h / 2 - i / im * (h / 2 - 22);
  g.font = '14px system-ui'; g.lineWidth = 1;
  for (let k = -4; k <= 4; k++) {
    g.strokeStyle = k ? css('--raster') : css('--tinte');
    g.beginPath(); g.moveTo(x(k), 0); g.lineTo(x(k), h); g.moveTo(0, y(k * im / 4)); g.lineTo(w, y(k * im / 4)); g.stroke();
    g.fillStyle = css('--tinte');
    if (k && k % 2 === 0) {
      g.textAlign = 'center'; g.fillText(k + ' V', Math.min(w - 16, Math.max(16, x(k))), h / 2 + 18);
      g.textAlign = 'right'; g.fillText((k * im / 4).toLocaleString('de') + ' mA', w / 2 - 6, y(k * im / 4) + (k > 0 ? 14 : -5));
    }
  }
  const line = (points, colour, width, dash) => {
    g.strokeStyle = colour; g.lineWidth = width; g.setLineDash(dash); g.lineJoin = 'round';
    g.beginPath(); points.forEach((p, i) => i ? g.lineTo(x(p[0]), y(p[1])) : g.moveTo(x(p[0]), y(p[1]))); g.stroke(); g.setLineDash([]);
  };
  if (kept) line(kept.points, css('--gemerkt'), 2, [7, 6]);
  line(now.points, css('--kupfer'), 4, []);
}
function show(state) {
  if (kept && !kept.field !== !state.field) { kept = null; $('merken').textContent = 'Kurve zum Vergleich merken'; }
  now = state;
  const field = !!state.field, c = $('kurve');
  if (field && !drag) point = state.point;
  $('werte').hidden = !field; $('bereich').hidden = field || state.part === 'gemessen'; c.style.touchAction = field ? 'none' : ''; c.style.cursor = field ? 'crosshair' : '';
  if (field) c.tabIndex = 0; else c.removeAttribute('tabindex');
  c.setAttribute('aria-label', field ? 'Kennlinienfeld mit vier Quadranten. Pfeiltasten verschieben den Arbeitspunkt' : 'Kennlinie: Strom über Spannung');
  const wert = ['widerstand', 'kondensator', 'spule'].includes(state.result?.kind) && state.part === 'gemessen' ? ' ' + state.result.fields[0][1].split(' bei ')[0] : '';
  $('name').textContent = state.name + wert;
  $('mehr').textContent = field ? (!state.simulated ? 'Gemessen' : state.part === 'gemessen' ? 'Nachbau' : 'Simulation') + '. Tippen oder ziehen verschiebt den Arbeitspunkt' + (state.field[0].sign < 0 ? '. Beträge, beim PNP sind alle Werte negativ' : '') + (kept ? `. Gestrichelt: ${kept.name}` : '') : state.part === 'gemessen' ? (state.simulated ? 'Nachbau' : 'Gemessen') : `Simulation, im Gerät liegt ein Vorwiderstand von ${ohm(state.range)} davor` + (kept ? `. Gestrichelt: ${kept.name}` : '');
  const r = state.result;
  $('felder').innerHTML = r ? `${schaltbild(r)}<div><h2>${r.title}</h2>${table(r.fields.map(([a, v]) => [a, 'normal', v]))}</div>` : '';
  $('part').value = state.part; if ([...$('range').options].some(o => o.value === state.range)) $('range').value = state.range;      // ein gemessenes Teil hat keinen Vorwiderstand aus der Liste
  draw();
  if (window.afterShow) afterShow(state);
}
$('merken').onclick = () => {
  kept = kept ? null : now;
  $('merken').textContent = kept ? 'Vergleich löschen' : 'Kurve zum Vergleich merken';
  show(now);
};
const send = async (point, part = $('part').value, range = $('range').value) => {
  const r = await ask('/set', {method: 'POST', body: JSON.stringify({part, range, point})});
  if (!r.ok) $('stand').textContent = 'Das hat nicht geklappt';
};
new ResizeObserver(draw).observe($('kurve'));
