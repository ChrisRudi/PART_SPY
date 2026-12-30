// Menü für den, der bedient: Karten, Reiter, Untermenüs. Alle anderen sehen nur die Kennlinie.
// Reiter: [Schlüssel, Name, Angaben]. Angaben: kurve = zeigt die Messung, plan = noch nicht fertig (Text dazu), malen = eigener Inhalt
const WERKZEUGE = [
  ['pruefen', 'Prüfen', 'Bauteil einlegen, Taste drücken, Ergebnis ablesen', '<path d="M2 12h5l3-8 4 16 3-8h5"/>', [
    ['automatisch', 'Automatisch', {malen: automatisch}],
    ['widerstand', 'Widerstand', {kurve: 1}], ['kondensator', 'Kondensator', {kurve: 1}],
    ['spule', 'Spule', {kurve: 1}],
    ['diode', 'Diode / LED', {kurve: 1}],
    ['transistor', 'Transistor', {kurve: 1, unter: [['quadranten', 'Vier Quadranten'], ['kennlinien', 'Ausgangskennlinien'], ['pins', 'Pins']], eigen: {pins: transistorPins}}],
    ['mosfet', 'MOSFET', {malen: teil}], ['verwandt', 'JFET / Darlington', {malen: teil}], ['thyristor', 'Thyristor / Triac', {malen: teil}], ['hoch', 'Bis 36 V', {malen: teil}],
    ['regler', 'Spannungsregler', {malen: teil}], ['optokoppler', 'Optokoppler', {malen: teil}], ['weitere', 'Weitere', {malen: teil}],
    ['logikchip', 'Logikchip', {malen: logikchip}],
    ['durchgang', 'Durchgang', {kurve: 1}],
    ['info', 'Info', {text: '<p>„Automatisch“ erkennt die Art allein aus der Messung. Mit den anderen Reitern wählst du die Art selbst.</p><p><b>Sicherung und Ferritperle:</b> Reiter „Durchgang“. <b>Quarz:</b> nicht prüfbar, dafür müsste das Gerät ihn schwingen lassen.</p><p><b>Bis 36 V</b> misst das Gerät nur an Kontakt 1 bis 4, mit höchstens 20 mA.</p><p>Die Bauteile sind derzeit <b>simuliert</b>, mit typischen Werten. Echte Bauteile weichen davon ab.</p>'}]]],
  DECODER,
  ['usb', 'USB-Tester', 'USB-C-Kabel und Netzteile Ader für Ader prüfen', '<path d="M12 21V4m-3 3 3-4 3 4M12 17l-5-3v-3m5 3 5-3V8"/><circle cx="12" cy="21" r="1"/>', [
    ['kabel', 'Kabel', {malen: () => usb('kabel')}], ['netzteil', 'Netzteil', {malen: () => usb('netzteil')}], ['buchsen', 'Buchsen', {malen: buchsen}],
    ['info', 'Info', {text: '<p><b>Kabel:</b> beide Enden in die SMD-Platte stecken. <b>Netzteil:</b> in die rechte Buchse (USB 1). Vorher den gelben Deckel abnehmen und kein Bauteil auf der Platte liegen lassen.</p><p>Das Gerät fordert höchstens 20 V an.</p><p><b>Nicht prüfbar:</b> die schnellen Adern für 10 oder 40 Gbit/s und ein Netzteil unter Last.</p><p>Kabel und Netzteile sind derzeit <b>simuliert</b>.</p>'}]]],
  ['module', 'Module', 'Sensoren, ESP, Pico und Operationsverstärker', '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4"/>', [
    ['sensor', 'Sensor (I²C)', {malen: MODUL.sensor}],
    ['esp', 'ESP', {malen: MODUL.esp}],
    ['pico', 'Pico', {malen: MODUL.pico}],
    ['opv', 'Operations­verstärker', {malen: MODUL.opv}],
    ['info', 'Info', {text: '<p>Module brauchen einen eigenen Kopf oder stecken direkt im Hebelsockel. Firmware wird nur nach Rückfrage überschrieben.</p>'}]]],
  ['kamera', 'Kamera', 'Aufdruck lesen, Kopf erkennen, Licht einstellen', '<path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="4"/>', [
    ['livebild', 'Livebild', {malen: livebild}],
    ['aufdruck', 'Aufdruck', {malen: aufdruck}],
    ['kopf', 'Kopf', {malen: kopfcode}],
    ['licht', 'Licht', {unter: [['auto', 'Automatisch'], ['ring', 'Ring'], ['seite', 'Seite']], eigen: {auto: lichtAuto, ring: () => lichtHand(0, 8, 'Felder des Rings'), seite: () => lichtHand(8, 4, 'LEDs an den Säulen')}}],
    ['info', 'Info', {text: '<p>Die Kamera zeigt nur den Sockel. Das Bild allein schaltet nie eine Spannung ein, die Messung muss dazu passen.</p>'}]]],
  ['unterricht', 'Unterricht', 'Alle sehen am Handy mit', '<path d="M3 4h18v12H3zM12 16v4m-4 1h8"/>', [
    ['live', 'Live-Ansicht', {kurve: 1, handy: 1}], ['vergleichen', 'Vergleichen', {kurve: 1, unter: [['zwei', 'Zwei Teile'], ['gutmuster', 'Gutmuster']], eigen: {gutmuster}}],
    ['blackbox', 'Blackbox', {malen: blackbox, kurve: 1, handy: 1}],
    ['info', 'Info', {text: '<p>Mit diesem QR-Code sehen Handys nur zu und können nichts verstellen. Bedienen darf nur, wer den Code vom Gerät hat: Taste lang drücken. Es gibt keine Anmeldung und keine Namen.</p>'}]]],
  ['verlauf', 'Verlauf', 'Was seit dem Öffnen gemessen wurde', '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l4 2"/>', [
    ['messungen', 'Messungen', {malen: messungen}], ['protokoll', 'Protokoll', {malen: protokoll}],
    ['info', 'Info', {text: '<p>Die Liste steht nur auf dieser Seite. Beim Neuladen ist sie leer.</p>'}]]],
  ['geraet', 'Gerät', 'Taste, Belegung, KI-Zugang und WLAN', '<circle cx="12" cy="12" r="3"/><path d="M12 2v4m0 12v4M2 12h4m12 0h4M5 5l3 3m8 8 3 3M19 5l-3 3m-8 8-3 3"/>', [
    ['taste', 'Display und Taste', {malen: geraetetaste}], ['ki', 'KI (MCP)', {malen: kiZugang}],
    ['belegung', 'Belegung', {malen: belegung, unter: [['sockel', 'Hebelsockel'], ['smd', 'SMD-Kopf']]}],
    ['selbsttest', 'Selbsttest', {malen: selbsttest}], ['wlan', 'WLAN', {malen: wlan}],
    ['info', 'Info', {text: '<p>PART_SPY ist offen: <a href="https://github.com/ChrisRudi/PART_SPY">Schaltplan, Gehäuse und Software auf GitHub</a>. Das Gerät ist noch nicht gebaut.</p><p>Der Browser merkt sich auf diesem Rechner nur Sprache, Hell oder Dunkel und deine Sterne.</p>'}]]]];

const ZEICHEN = {ok: '✓', teil: '!', defekt: '✗', normal: '–'}, WORT = {ok: 'in Ordnung', teil: 'eingeschränkt', defekt: 'defekt', normal: 'normal'};
let info = null, tool = null, tab = null, sub = null, ready = false, wanted = false, pins = null;
const log = [], usbPick = {}, el = (name, attrs = {}, html = '') => Object.assign(document.createElement(name), attrs, {innerHTML: html});
const store = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };
const go = (...way) => { location.hash = '/' + way.filter(Boolean).join('/'); };
const partsOf = key => Object.keys(info.parts).filter(k => info.kinds[k] === key);
const options = (list, pick) => Object.entries(list).map(([k, v]) => `<option value="${k}"${k === pick ? ' selected' : ''}>${v}</option>`).join('');
const verdict = (signal, text) => `<p class="urteil ${signal}"><i aria-hidden="true">${ZEICHEN[signal]}</i>${text}</p>`;
let stars = (store('sterne') || '').split(',').filter(Boolean);

function home() {
  $('karten').replaceChildren(...[...WERKZEUGE].sort((a, b) => stars.includes(b[0]) - stars.includes(a[0])).map(([key, name, text, icon, tabs]) => {
    const card = el('div', {className: 'karte'}), done = tabs.filter(t => t[0] !== 'info' && !waiting(t[2])).length, all = tabs.length - 1;
    const open = el('button', {className: 'auf', onclick: () => go(key)}, `<svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg><b>${name}</b><span>${text}</span><small>${done ? `${done} von ${all} Funktionen` : 'geplant'} · Taste ${WERKZEUGE.findIndex(w => w[0] === key) + 1}</small>`);
    const star = el('button', {className: 'zeichen stern', onclick: () => { stars = stars.includes(key) ? stars.filter(s => s !== key) : [...stars, key]; store('sterne', stars.join()); home(); }}, stars.includes(key) ? '★' : '☆');
    star.setAttribute('aria-label', name + ' als Favorit'); star.setAttribute('aria-pressed', stars.includes(key));
    card.append(open, star); return card;
  }));
}
async function enter(code = (location.hash.match(/^#\/code\/(\d{6})$/) || [])[1]) {   // vom QR-Code oder eingetippt
  if (!code) return;
  history.replaceState(null, '', '/');
  const r = await ask('/anmelden', {method: 'POST', body: code});
  if (r.ok) { try { sessionStorage.setItem('zugang', (await r.json()).token); return location.reload(); } catch { return $('falsch').textContent = 'Dieser Browser speichert nichts, Bedienen geht hier nicht.'; } }
  $('falsch').textContent = 'Der Code stimmt nicht oder ist abgelaufen. Taste am Gerät noch einmal lang drücken.';
}
const waiting = o => !!o.plan || !!o.unter && o.unter.every(u => u[2]);
const soon = text => `<p><span class="schild">geplant</span></p><p>${text}</p>`;

function route() {
  if (!info?.teacher) return enter();
  if (ansicht === 'geraet') { if (location.hash.length > 2) waehleAnsicht('pc', false); return; }
  const [a, b, c] = location.hash.replace(/^#\/?/, '').split('/');
  tool = WERKZEUGE.find(w => w[0] === a); tab = tool && (tool[4].find(t => t[0] === b) || tool[4][0]);
  $('start').hidden = !!tool; $('werkzeug').hidden = !tool; $('zurueck').hidden = !tool; $('titel').textContent = tool ? tool[1] : 'PART_SPY'; document.title = tool ? tool[1] + ' | PART_SPY' : 'PART_SPY';
  if (!tool) { $('messung').hidden = true; return home(); }
  const o = tab[2]; ready = wanted = false;
  $('reiter').replaceChildren(...tool[4].map(([key, name, x]) => {
    const t = el('button', {className: waiting(x) ? 'geplant' : '', onclick: () => { go(tool[0], key); }}, name + (waiting(x) ? '<small>geplant</small>' : ''));
    t.setAttribute('role', 'tab'); t.setAttribute('aria-selected', key === tab[0]); return t;
  }));
  // Untermenü: eigene Punkte oder die simulierten Teile dieser Art
  const own = o.unter, list = own || (info.more[tab[0]] && tool[0] === 'pruefen' ? Object.entries(info.more[tab[0]]) : 0) || (o.kurve && !o.handy ? partsOf(tab[0]).map(k => [k, info.parts[k]]) : []);
  sub = list.find(u => u[0] === c) || (own ? list[0] : list.find(u => u[0] === now?.part)) || list[0];
  $('wahl').replaceChildren(...list.map(([key, name, plan]) => {
    const t = el('button', {className: plan ? 'geplant' : '', onclick: () => go(tool[0], tab[0], key)}, name + (plan ? '<small>geplant</small>' : ''));
    t.setAttribute('aria-pressed', key === sub[0]); return t;
  }));
  const plan = o.plan || own && sub[2], draws = o.eigen?.[sub?.[0]];      // eigen: Untermenü mit eigenem Inhalt statt Kurve
  $('inhalt').innerHTML = plan ? soon(plan) : o.text || '';
  onlyOutput = tab[0] === 'transistor' && sub?.[0] === 'kennlinien';
  measure(!!o.kurve && !plan && !draws);
  if (now) nachMessung(now);
  if (draws) return draws();
  if (o.kurve && !plan) {
    const mine = partsOf(tab[0]), want = own ? (mine.length && !mine.includes(now?.part) ? mine[0] : null) : list.length ? sub[0] : null;
    if (want && want !== now?.part) send(undefined, want);
  }
  if (!plan && o.malen) o.malen();
  if (tool[0] === 'unterricht' && tab[0] === 'blackbox') $('bauteil').hidden = $('bereich').hidden = $('merken').hidden = true;
}
function measure(on) {                                  // Messfläche passend zum Reiter
  $('messung').hidden = !on;
  if (!on) return;
  const free = tool[0] === 'unterricht', kind = tab[0] === 'transistor', o = tab[2], alone = info.address.includes('127.0.0.1');
  $('bauteil').hidden = !free && !kind; $('merken').hidden = tab[0] === 'automatisch' || tab[0] === 'durchgang';
  for (const x of $('part').options) x.hidden = x.disabled = kind && info.kinds[x.value] !== 'transistor';
  $('code').hidden = !o.handy || alone; $('allein').hidden = !o.handy || !alone;
  if (now) show(now);
}

function automatisch() {
  const pick = now?.part;
  $('inhalt').innerHTML = `<label>Im Sockel liegt (simuliert)<select id="sockel">${allesWaehlbar(pick)}</select></label><button id="pruefen">Prüfen</button><div id="ergebnis" role="status"><p class="leise">Bauteil einlegen, dann die blaue Taste drücken.</p></div>`;
  $('sockel').onchange = () => { ready = wanted = false; $('ergebnis').innerHTML = '<p class="leise">Neues Bauteil. Blaue Taste drücken.</p>'; measure(false); };
  $('pruefen').onclick = () => { if (gruppeVon($('sockel').value)) return teilAutomatisch($('sockel').value); wanted = true; send(undefined, $('sockel').value, '1k' in Object.fromEntries(info.ranges.map(r => [r, 1])) ? '1k' : info.ranges[0]); };
}
// Bauteile mit eigenem Ablauf, siehe bauteile.py
const gruppeVon = k => Object.keys(info.more).find(g => k in info.more[g]);
const allesWaehlbar = pick => options(info.parts, pick) + Object.entries(info.more).map(([g, l]) => `<optgroup label="${info.groups[g]}">${options(l, pick)}</optgroup>`).join('');
const holeTeil = async (key, state = 'gut') => (await ask(`/teil/${key}/${state}`)).json();
const teilHtml = r => `${verdict(r.signal, r.title)}${table(r.rows)}${r.charts.map(diagramm).join('')}${socket(Object.fromEntries(Object.entries(r.pins).map(([k, n]) => [k, ['var(--blau)', n]])))}`;
const zustand = {};
function merkeTeil(key, r) {
  if (log[0]?.way?.at(-1) === key && log[0].result.title === r.title) return;
  log.unshift({time: new Date().toLocaleTimeString('de', {hour: '2-digit', minute: '2-digit', second: '2-digit'}), way: ['pruefen', r.group, key], result: {title: r.title, fields: r.rows.map(([a, , c]) => [a, c])}}); log.length = Math.min(log.length, 50);
}
async function teil() {
  const here = tab, key = sub[0], mine = ++asked, r = await holeTeil(key, zustand[key]);
  if (tab !== here || mine !== asked) return;
  merkeTeil(key, r);
  $('inhalt').innerHTML = `<label>Zustand (simuliert)<select id="zustand">${options({gut: 'In Ordnung', defekt: 'Defekt'}, zustand[key])}</select></label>${teilHtml(r)}`;
  $('zustand').onchange = e => { zustand[key] = e.target.value; teil().then(() => $('zustand')?.focus()); };
}
async function teilAutomatisch(key) {
  const here = tab, mine = ++asked, r = await holeTeil(key);
  if (tab !== here || mine !== asked) return;
  merkeTeil(key, r); ready = wanted = false; measure(false);
  $('ergebnis').innerHTML = teilHtml(r); $('pruefen').classList.add('klein');
}
function diagramm(c) {                                  // Linien mit Beschriftung am Ende, auch mit negativen Werten
  const W = 720, H = 320, l = 62, rr = 74, o = 14, u = 44, alle = c.lines.flatMap(x => x.points), xs = alle.map(p => p[0]), ys = alle.map(p => p[1]);
  const achse = v => { const lo = Math.min(0, ...v), hi = Math.max(0, ...v), roh = (hi - lo || 1) / 5, p = 10 ** Math.floor(Math.log10(roh)), s = [1, 2, 5, 10].map(f => f * p).find(f => f >= roh * .999); return {a: Math.floor(lo / s + 1e-6) * s, b: Math.ceil(hi / s - 1e-6) * s, s}; };
  const ax = achse(xs), ay = achse(ys), X = v => l + (v - ax.a) / (ax.b - ax.a) * (W - l - rr), Y = v => H - u - (v - ay.a) / (ay.b - ay.a) * (H - o - u);
  const stufen = q => Array.from({length: Math.round((q.b - q.a) / q.s) + 1}, (_, k) => +(q.a + k * q.s).toPrecision(6)), z = v => v.toLocaleString('de', {maximumFractionDigits: 3}).replace('-', '−');
  let vorher = 1e9;
  const namen = [...c.lines].sort((a, b) => a.points.at(-1)[1] - b.points.at(-1)[1]).map(x => { const y = vorher = Math.min(Y(x.points.at(-1)[1]) + 4, vorher - 15); return x.name && `<text x="${X(x.points.at(-1)[0]) + 6}" y="${y}">${x.name}</text>`; }).join('');
  return `<figure class="diagramm"><figcaption>${c.title}</figcaption><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${c.title}">${stufen(ax).map(v => `<path class="${v ? 'netz' : 'null'}" d="M${X(v)} ${o}V${H - u}"/><text class="mitte" x="${X(v)}" y="${H - u + 18}">${z(v)}</text>`).join('')}${stufen(ay).map(v => `<path class="${v ? 'netz' : 'null'}" d="M${l} ${Y(v)}H${W - rr}"/><text class="ende" x="${l - 8}" y="${Y(v) + 4}">${z(v)}</text>`).join('')}${c.lines.map(x => `<polyline points="${x.points.map(p => X(p[0]).toFixed(1) + ',' + Y(p[1]).toFixed(1)).join(' ')}"/>`).join('')}${namen}<text class="mitte" x="${(l + W - rr) / 2}" y="${H - 6}">${c.x[0]} in ${c.x[1]}</text><text class="mitte" transform="translate(14 ${(H - u + o) / 2}) rotate(-90)">${c.y[0]} in ${c.y[1]}</text></svg></figure>`;
}
function vorschlag(state) {                             // die KI möchte etwas; auslösen kann nur die Taste
  const w = state.wish, box = $('vorschlag'), d = $('display'); box.hidden = !w;
  if (w) { box.innerHTML = `<span><b>Die KI schlägt vor:</b> ${w.tool === 'messen' ? 'Bauteil messen, Vorwiderstand ' + w.vorwiderstand + 'Ω' : w.typ + ' prüfen'}. Zum Starten die Taste am Gerät drücken.</span> <button class="knopf" id="hin">Zur Taste</button> <button class="knopf" id="weg">Ablehnen</button>`; $('hin').onclick = () => info.geraet ? waehleAnsicht('geraet') : go('geraet', 'taste'); $('weg').onclick = () => post('/wunsch', {}); }
  if (d && !wanted && d.dataset.zeigt !== 'qr' && (w || state.note || ['wunsch', 'notiz'].includes(d.dataset.zeigt))) anzeige(w ? 'wunsch' : state.note ? 'notiz' : 'bereit');
}
function afterShow(state) {                             // aus kennlinie.js, nach jeder neuen Messung
  if (!info) return;
  nachMessung(state);
  raten(state.quiz);
  if (!info.teacher) return;
  vorschlag(state);
  if (tab?.[0] === 'blackbox' && $('inhalt').dataset.nr !== String(state.nr)) { $('inhalt').dataset.nr = state.nr; blackbox(); }
  if (state.quiz?.open) return;
  const last = log.find(m => m.part);
  if (!last || last.nr !== state.nr) {
    if (last && last.part === state.part && last.range === state.range && (state.part !== 'gemessen' || last.time === state.time || last.result?.title === state.result?.title)) last.nr = state.nr;
    else log.unshift({nr: state.nr, part: state.part, range: state.range, time: new Date().toLocaleTimeString('de', {hour: '2-digit', minute: '2-digit', second: '2-digit'}), result: state.result});
    log.length = Math.min(log.length, 50);
  }
  if (tab?.[0] === 'taste' && wanted) { wanted = false; return anzeige('ergebnis', state.result); }
  if (tab?.[0] !== 'automatisch') return;
  $('name').textContent = state.result ? state.result.title : state.name;
  if (!wanted) return;
  const r = state.result, open = ['offen', 'unklar'].includes(r?.kind);
  $('ergebnis').innerHTML = verdict(open ? 'teil' : 'ok', !r ? 'Gemessen' : r.kind === 'offen' ? 'Kein Bauteil gefunden' : r.kind === 'unklar' ? 'Nicht erkannt' : 'Erkannt: ' + r.title);
  $('pruefen').classList.add('klein');
  wanted = false; if (!ready) { ready = true; measure(true); }
}

const table = rows => `<table><tbody>${rows.map(([name, mark, text]) => `<tr><td class="${mark}" aria-label="${WORT[mark]}">${ZEICHEN[mark]}</td><th scope="row">${name}</th><td>${text}</td></tr>`).join('')}</tbody></table>`;
const chip = {typ: null, probe: 'gut', platz: null};
let asked = 0;                                            // nur die Antwort auf die letzte Anfrage zählt
async function logikchip() {
  chip.typ ||= Object.keys(info.chips)[0]; chip.platz ??= info.places[chip.typ][0];
  const here = tab, mine = ++asked, r = await (await ask(`/logik/${chip.typ}/${chip.probe}/${chip.platz}`)).json();
  if (tab !== here || mine !== asked) return;
  const places = Object.fromEntries([...Array(10).keys()].map(p => [p, `Pin 1 in Kontakt ${p + 1}`]));
  const marks = Object.fromEntries(Object.entries(r.pins).map(([k, p]) => [k, [r.bad.includes(+k) ? 'var(--rot)' : r.power.includes(+k) ? 'var(--gruen)' : 'var(--blau)', +k === r.power[0] ? 'Plus' : +k === r.power[1] ? 'Minus' : 'Pin ' + p]]));
  $('inhalt').innerHTML = `<div class="zeile"><label>Typ<select id="typ">${options(info.chips, chip.typ)}</select></label><label>Zustand (simuliert)<select id="probe">${options(info.samples, chip.probe)}</select></label><label>Steckplatz<select id="platz">${options(places, String(chip.platz))}</select></label></div>${verdict(r.signal, r.title)}${socket(marks)}${table(r.rows)}`;
  for (const id of ['typ', 'probe', 'platz']) $(id).onchange = e => { chip[id] = id === 'platz' ? +e.target.value : e.target.value; if (id === 'typ') chip.platz = null; logikchip().then(() => $(id)?.focus()); };
}

const kopf = {nummer: '1', bild: 'gut'};
async function kopfcode() {
  const here = tab, mine = ++asked, r = await (await ask(`/kopf/${kopf.nummer}/${kopf.bild}`)).json();
  if (tab !== here || mine !== asked) return;
  $('inhalt').innerHTML = `<div class="zeile"><label>Aufgesteckt (gezeichnet)<select id="nummer">${options(info.heads, kopf.nummer)}</select></label><label>Bild<select id="bild">${options(info.pictures, kopf.bild)}</select></label></div>${verdict(r.signal, r.title)}<img class="foto" src="${r.image}" alt="Gezeichnetes Testbild vom Deckel mit dem Code links und rechts">${table(r.rows)}<p class="leise">Links und rechts steht derselbe Code: oben ein Balken, darunter vier Felder für die Nummer und ein Prüffeld. Es sind Testbilder, noch keine Kamerafotos.</p>${kopfWahl()}`;
  kopfBinden();
  for (const id of ['nummer', 'bild']) $(id).onchange = e => { kopf[id] = e.target.value; kopfcode().then(() => $(id)?.focus()); };
}

const bein = {art: 'npn', lage: 'BCE', zustand: 'gut'};
async function transistorPins() {
  const here = tab, mine = ++asked, letters = [...info.legs[bein.art][1]];
  if ([...bein.lage].sort().join() !== [...letters].sort().join()) bein.lage = letters.join('');
  const r = await (await ask(`/beine/${bein.art}/${bein.lage}/${bein.zustand}`)).json();
  if (tab !== here || mine !== asked) return;
  const all = letters.flatMap(a => letters.filter(b => b !== a).map(b => a + b + letters.find(c => c !== a && c !== b)));
  $('inhalt').innerHTML = `<div class="zeile"><label>Im Sockel (simuliert)<select id="art">${options(Object.fromEntries(Object.entries(info.legs).map(([k, v]) => [k, v[0]])), bein.art)}</select></label><label>Reihenfolge an Kontakt 1, 2, 3<select id="lage">${options(Object.fromEntries(all.map(x => [x, [...x].join(' ')])), bein.lage)}</select></label><label>Zustand<select id="zustand">${options({gut: 'In Ordnung', defekt: 'Defekt'}, bein.zustand)}</select></label></div>${verdict(r.signal, r.title)}${socket(Object.fromEntries(Object.entries(r.pins).map(([k, n]) => [k, ['var(--blau)', n]])))}${table(r.rows)}<p class="leise">Das Gerät probiert alle Reihenfolgen durch. Du kannst das Teil also beliebig einstecken.</p>`;
  for (const id of ['art', 'lage', 'zustand']) $(id).onchange = e => { bein[id] = e.target.value; transistorPins().then(() => $(id)?.focus()); };
}

async function usb(kind) {
  const list = kind === 'kabel' ? info.cables : info.supplies, pick = usbPick[kind] ||= Object.keys(list)[0], here = tab;
  const mine = ++asked, r = await (await ask(`/usb/${kind}/${pick}`)).json();
  if (tab !== here || mine !== asked) return;                             // inzwischen weitergeblättert
  $('inhalt').innerHTML = `<label>${kind === 'kabel' ? 'In beiden Buchsen steckt' : 'In der rechten Buchse steckt'} (simuliert)<select id="usbwahl">${options(list, pick)}</select></label>${verdict(r.signal, r.title)}${table(r.rows)}`;
  $('usbwahl').onchange = e => { usbPick[kind] = e.target.value; usb(kind).then(() => $('usbwahl')?.focus()); };
}

function socket(marks, note = '') {                     // 32-poliger Sockel von oben, Kontakt 1 links unten; marks: Kontakt -> [Farbe, Text]
  const pin = k => { const low = k <= 16, x = 30 + (low ? k - 1 : 32 - k) * 44, y = low ? 116 : 44, m = marks[k]; return `<rect x="${x - 17}" y="${y - 13}" width="34" height="26" rx="5" fill="${m ? m[0] : 'var(--feld)'}" stroke="var(--linie)"/><text x="${x}" y="${y + 4}"${m ? ' style="fill:var(--aufblau)"' : ''}>${k}</text><text x="${x}" y="${low ? 146 : 22}">${m ? m[1] : ''}</text>`; };
  return `<svg class="sockel" viewBox="0 0 720 160" role="img" aria-label="Sockel mit 32 Kontakten. ${Object.entries(marks).map(([k, m]) => `Kontakt ${k}: ${m[1]}`).join(', ')}"><rect x="4" y="28" width="712" height="104" rx="10" fill="none" stroke="var(--linie)"/>${Array.from({length: 32}, (_, i) => pin(i + 1)).join('')}</svg>${note}`;
}
const loadPins = async () => pins ||= await (await fetch('/belegung.json')).json();
// Das Gerät hat nur eine Taste: kurz = prüfen, lang = QR-Code und Adresse. Alles andere geht am Handy oder PC
const LANG = 1000;                                      // ms
let codeTimer = null;
async function anzeige(what, r) {
  if (!$('display')) return;
  let code = null; clearTimeout(codeTimer);
  if (what === 'qr') {
    code = await (await ask('/code', {method: 'POST'})).json();
    if (tab?.[0] !== 'taste') return closeCode();
    codeTimer = setTimeout(() => anzeige('bereit'), code.seconds * 1000);
  } else if ($('display').dataset.zeigt === 'qr') closeCode();
  const d = $('display');
  d.dataset.zeigt = what;
  const open = ['offen', 'unklar'].includes(r?.kind), mark = r?.signal || (open ? 'teil' : 'ok');
  d.innerHTML = what === 'bereit' ? '<b>Bauteil einlegen</b><span>Taste drücken</span><small>lang drücken: Handy oder PC verbinden</small>'
    : what === 'wunsch' ? `<b>KI: ${now.wish.tool === 'messen' ? 'messen?' : now.wish.typ + ' prüfen?'}</b><span>Taste drücken startet</span>`
    : what === 'notiz' ? `<small>Text von der KI</small><span>${sicher(now.note)}</span>`
    : what === 'misst' ? '<b>Messe …</b>'
    : what === 'qr' ? `<img src="data:image/svg+xml,${encodeURIComponent(code.svg)}" alt="QR-Code zum Bedienen"><span><b>Handy:</b> scannen<br><b>PC:</b> eintippen<br>${info.address.replace(/^http:\/\/|\/$/g, '').replace(':', ':<wbr>')}<br><b>Code:</b><br><b class="ziffern">${code.code}</b></span>`
    : `<b class="${mark}">${ZEICHEN[mark]} ${r.kind === 'offen' ? 'Kein Bauteil gefunden' : r.kind === 'unklar' ? 'Nicht erkannt' : r.title}</b>${(r.fields || []).slice(0, 3).map(f => `<span>${f.join(': ')}</span>`).join('')}`;
}
const closeCode = () => { clearTimeout(codeTimer); ask('/code', {method: 'POST', body: 'zu'}); };
function geraetetaste() {
  if (info.geraet) { $('inhalt').innerHTML = '<p>Oben rechts auf „Gerät“ umschalten. Dort steht genau das, was das Display am Gerät zeigt.</p><button class="knopf" id="zumgeraet">Gerät zeigen</button>'; $('zumgeraet').onclick = () => waehleAnsicht('geraet'); return; }
  if (!info.here) { $('inhalt').innerHTML = '<p>Du bedienst gerade aus der Ferne. Display und Taste sind am Gerät selbst.</p>'; return; }
  const alone = info.address.includes('127.0.0.1');
  $('inhalt').innerHTML = `<label>Im Sockel liegt (simuliert)<select id="sockel">${allesWaehlbar(now?.part)}</select></label><div class="geraet"><div id="display" role="status"></div><button id="taste" aria-label="Taste am Gerät: kurz drücken prüft, lang drücken zeigt den QR-Code"></button></div>
<table><tbody><tr><th scope="row">Kurz drücken</th><td>prüft das Bauteil. Beim QR-Code: zurück</td></tr><tr><th scope="row">Lang drücken (1 Sekunde)</th><td>zeigt QR-Code, Adresse und Code. Wer ihn hat, bedient. Er gilt einmal und zwei Minuten</td></tr></tbody></table>${alone ? '<p class="leise">Diese Adresse gilt nur auf diesem Rechner. Für Handys unter „WLAN“ freigeben.</p>' : ''}`;
  anzeige(now?.wish ? 'wunsch' : 'bereit');
  $('sockel').onchange = () => { wanted = false; anzeige('bereit'); };
  const b = $('taste'); let timer = null;
  const down = () => { if (timer) return; b.classList.add('unten'); timer = setTimeout(() => { timer = 'lang'; wanted = false; anzeige('qr'); }, LANG); };
  const up = act => {
    const was = timer; timer = null; b.classList.remove('unten');
    if (!was || was === 'lang') return;
    clearTimeout(was);
    if (!act) return;
    if ($('display').dataset.zeigt === 'qr') return anzeige('bereit');
    if (now?.wish) { wanted = now.wish.tool === 'messen'; if (wanted) anzeige('misst'); return void post('/taste', {part: $('sockel').value}); }
    if (gruppeVon($('sockel').value)) { const key = $('sockel').value; anzeige('misst'); return void holeTeil(key).then(r => { merkeTeil(key, r); anzeige('ergebnis', {...r, fields: r.rows.map(([a, , c]) => [a, c])}); }); }
    wanted = true; anzeige('misst'); send(undefined, $('sockel').value, info.ranges.includes('1k') ? '1k' : info.ranges[0]);
  };
  b.onpointerdown = e => { if (e.button === 0) { b.setPointerCapture(e.pointerId); down(); } }; b.onpointerup = () => up(true); b.onpointercancel = b.onblur = () => up(false);
  b.oncontextmenu = e => e.preventDefault();            // langes Tippen am Handy
  b.onkeydown = e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) down(); } }; b.onkeyup = e => { if (e.key === ' ' || e.key === 'Enter') up(true); };
}
function kiZugang() {
  if (!info.here) { $('inhalt').innerHTML = '<p>Der Zugang für die KI geht nur an dem Rechner, auf dem PART_SPY läuft.</p>'; return; }
  const url = `http://localhost:${location.port || 80}/mcp`, line = `claude mcp add --transport http part-spy ${url}`;
  const rows = [...Object.entries(info.mcp).map(([k, t]) => [`<code>${k}</code>`, 'ok', t]), ...Object.entries(info.mcp_planned).map(([k, t]) => [`<code>${k}</code>`, 'normal', `<span class="schild">geplant</span> ${t}`])];
  $('inhalt').innerHTML = `<p>Über MCP liest ein KI-Assistent wie Claude deine Messungen mit, erklärt sie und schlägt die nächste vor.</p><h2>Verbinden</h2><p>In Claude Code einmal im Terminal eingeben:</p><p class="befehl"><code>${line}</code><button class="knopf" id="kopieren">Kopieren</button></p><p>Andere Programme: MCP-Server vom Typ HTTP mit der Adresse <code>${url}</code></p>
<h2>Was die KI kann</h2>${table(rows)}<h2>Grenzen</h2><ul><li>Die KI darf lesen, Messungen vorschlagen und kurze Texte anzeigen. Starten kann nur die Taste am Gerät.</li><li>Der Zugang geht nur von diesem Rechner aus, auch wenn das WLAN freigegeben ist.</li><li>Fragst du die KI, gehen die Messwerte an ihren Anbieter. Namen von Schülern kennt PART_SPY nicht.</li></ul>`;
  $('kopieren').onclick = async e => { try { await navigator.clipboard.writeText(line); e.target.textContent = 'Kopiert'; } catch { e.target.textContent = 'Bitte von Hand markieren'; } };
}

const FAEHIG = {   // aus dem Schaltplan, siehe VERSORGUNG.md und UMFANG.md
  plus: ['Plus', [3, 4, 5, 7, 9, 10, 17, 18, 19, 21, 22, 24, 25, 26, 28, 30]], minus: ['Minus', [2, 3, 6, 7, 8, 9, 10, 16, 20, 21, 22, 23, 26, 27, 28, 29, 30, 32]],
  digital: ['Digital', [1, 2, 4, 5, 6, 8, 11, 12, 15, 27, 29, 31]], hoch: ['Bis 36 V', [1, 2, 3, 4]]};
async function belegung() {
  const here = tab, which = sub[0];
  if (which === 'sockel') {
    $('inhalt').innerHTML = `<label>Kontakte, die das können<select id="was">${options(Object.fromEntries(Object.entries(FAEHIG).map(([k, v]) => [k, v[0]])), 'plus')}</select></label><div id="bild"></div><p class="leise">Messen geht an allen 32 Kontakten. Blick von oben, Kontakt 1 links unten.</p>`;
    const paint = () => { const [name, list] = FAEHIG[$('was').value]; $('bild').innerHTML = socket(Object.fromEntries(list.map(k => [k, ['var(--blau)', name === 'Bis 36 V' ? '36 V' : name]]))); };
    $('was').onchange = paint; return paint();
  }
  const all = (await loadPins()).sockelpin;
  if (tab !== here || sub[0] !== which) return;
  $('inhalt').innerHTML = `<label>Bauform<select id="form">${options(Object.fromEntries(Object.keys(all).map(k => [k, k])), 'SOIC')}</select></label><div id="bild"></div><p class="leise">Unter jedem Kontakt steht der Pin des Bauteils.</p>`;
  const paint = () => { $('bild').innerHTML = socket(Object.fromEntries(Object.entries(all[$('form').value]).map(([p, k]) => [k, ['var(--blau)', 'Pin ' + p]]))); };
  $('form').onchange = paint; paint();
}
async function buchsen() {
  const here = tab, u = (await loadPins()).usb;
  if (tab !== here) return;
  const nice = {DP: 'D+', DM: 'D−', VBUS: 'Plus', GND: 'Masse'}, side = (list, colour) => Object.fromEntries(Object.entries(list).map(([n, k]) => [k, [colour, nice[n] || n]]));
  $('inhalt').innerHTML = `<p>So liegen die Adern der zwei Buchsen am Sockel:</p>${socket({...side(u.links, 'var(--kupfer)'), ...side(u.rechts, 'var(--blau)')})}<p><b class="ok" style="color:var(--blau)">■</b> rechte Buchse (USB 1) &nbsp; <b style="color:var(--kupfer)">■</b> linke Buchse (USB 2)</p>`;
}
function messungen() {
  $('inhalt').innerHTML = log.length ? `<table><tbody>${log.map(m => `<tr><td>${m.time}</td><th scope="row">${m.result?.title ?? info.parts[m.part]}</th><td>${(m.result?.fields || []).map(f => f.join(': ')).join('<br>')}</td><td>${m.way ? `<a class="knopf" href="#/${m.way.join('/')}">Zeigen</a>` : `<button class="knopf" data-part="${m.part}" data-range="${m.range}">Zeigen</button>`}</td></tr>`).join('')}</tbody></table>` : '<p class="leise">Noch nichts gemessen.</p>';
  for (const b of $('inhalt').querySelectorAll('button')) b.onclick = async () => { await send(undefined, b.dataset.part, b.dataset.range); go('unterricht', 'live'); };
}

const root = document.documentElement;
root.dataset.design = store('design') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dunkel' : 'hell');
$('design').onclick = () => { root.dataset.design = root.dataset.design === 'dunkel' ? 'hell' : 'dunkel'; if (info?.teacher) store('design', root.dataset.design); draw(); };
$('voll').onclick = () => document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.();
$('zurueck').onclick = () => go();
$('anmelden').onsubmit = e => { e.preventDefault(); enter($('ziffern').value); };
addEventListener('hashchange', () => { if ($('display')?.dataset.zeigt === 'qr') closeCode(); route(); scrollTo(0, 0); });
addEventListener('keydown', e => {
  if (!info?.teacher || ansicht === 'geraet' || e.ctrlKey || e.altKey || e.metaKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  if (e.key === 'Escape' && !document.fullscreenElement) go();
  const w = !tool && WERKZEUGE[+e.key - 1]; if (w) go(w[0]);
});
(async () => {
  info = await (await ask('/info')).json();
  if (info.geraet) WERKZEUGE.unshift(MESSEN);
  $('lehrer').hidden = !info.teacher; $('wo').textContent = info.address;
  for (const [k, v] of Object.entries(info.parts)) $('part').add(new Option(v, k));
  for (const r of info.ranges) $('range').add(new Option(r + 'Ω', r));
  $('part').onchange = $('range').onchange = () => send();
  if (!info.teacher) $('messung').hidden = $('anmelden').hidden = false;
  let first = true;
  const live = new EventSource('/live');
  addEventListener('hashchange', () => { $('inhalt').dataset.nr = ''; });
  live.onmessage = e => { $('stand').textContent = 'live'; show(JSON.parse(e.data)); if (first) { first = false; ansichtStart() || route(); } };
  live.onerror = () => { $('stand').textContent = 'Verbindung weg, neuer Versuch …'; };
})();
