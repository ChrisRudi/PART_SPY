// Reiter, die eine simulierte Prüfung vom Server holen und Urteil, Bild und Tabelle zeigen
const sicher = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
const post = (url, data) => ask(url, {method: 'POST', body: JSON.stringify(data)});
// felder: [Schlüssel, Beschriftung, () => Auswahl, Vorgabe]; url(m); danach(r, m) -> HTML; binde(r, m) -> Knöpfe verbinden
function holen(key, felder, url, danach = () => '', binde = () => {}) {
  return async function run() {
    const m = merk[key] ||= Object.fromEntries(felder.map(([id, , list, first]) => [id, first ?? Object.keys(list())[0]]));
    const here = tab, part = sub, mine = ++asked, a = await ask(url(m)), r = await a.json();
    if (tab !== here || sub !== part || mine !== asked || !a.ok) return;
    $('inhalt').innerHTML = `<div class="zeile">${felder.map(([id, name, list]) => `<label>${name}<select id="p_${id}">${options(list(), String(m[id]))}</select></label>`).join('')}</div>${verdict(r.signal, r.title)}${r.image ? `<img class="foto" src="${r.image}" alt="Gezeichnetes Testbild">` : ''}${r.chart ? frequenzgang(r.chart) : ''}${table(r.rows)}${danach(r, m)}`;
    for (const [id] of felder) $('p_' + id).onchange = e => { m[id] = e.target.value; run().then(() => $('p_' + id)?.focus()); };
    binde(r, m, run);
  };
}
function frequenzgang({points, gain}) {                 // Verstärkung über Frequenz, beide Achsen logarithmisch
  const x = f => 60 + (Math.log10(f) - 1) / 4 * 620, top = gain * 2, y = a => 20 + Math.min(1, Math.log10(top / Math.max(a, top / 1000)) / 3) * 210;
  const path = points.map(([f, a], i) => `${i ? 'L' : 'M'}${x(f).toFixed(1)} ${y(a).toFixed(1)}`).join('');
  return `<svg class="gang" viewBox="0 0 700 270" role="img" aria-label="Verstärkung über der Frequenz von 10 Hz bis 100 kHz">${[10, 100, 1e3, 1e4, 1e5].map(f => `<path d="M${x(f)} 20V230" stroke="var(--raster)"/><text x="${x(f)}" y="250" text-anchor="${f === 1e5 ? 'end' : 'middle'}">${wert(f, 'Hz')}</text>`).join('')}${[gain, gain / 10, gain / 100].map(a => `<path d="M60 ${y(a)}H680" stroke="var(--raster)"/><text x="54" y="${y(a) + 5}" text-anchor="end">${a.toLocaleString('de')}</text>`).join('')}<path d="${path}" fill="none" stroke="var(--kupfer)" stroke-width="4"/></svg>`;
}

// ---- Module ----
const MODUL = {
  sensor: holen('m_sensor', [['s', 'Im Sockel (simuliert)', () => info.modules.sensors]], m => `/modul/sensor/${m.s}`, () => '<p class="leise">Ohne eigene Kennung bleibt der Typ eine Vermutung: Mehrere Bausteine verwenden dieselbe Adresse.</p>'),
  esp: holen('m_esp', [['s', 'Im Sockel (simuliert)', () => info.modules.esps], ['darf', 'Testfirmware', () => ({0: 'nicht aufspielen', 1: 'aufspielen, vorher sichern'})]], m => `/modul/esp/${m.s}/${m.darf}`, () => '<p class="leise">Die Pins 6 bis 11 gehören zum Speicher, 0, 1 und 3 zum Start und zur Verbindung. Sie werden nicht geprüft.</p>'),
  pico: holen('m_pico', [['a', 'Aufgabe', () => info.modules.tasks], ['pin', 'Pin', () => Object.fromEntries([...Array(23).keys(), 26, 27, 28].map(n => [n, 'GP' + n])), '15'], ['s', 'Programm (simuliert)', () => info.modules.picos]], m => `/modul/pico/${m.a}/${m.pin}/${m.s}`),
  opv: holen('m_opv', [['typ', 'Typ', () => info.modules.opamps], ['v', 'Verstärkung', () => info.modules.gains, '100'], ['s', 'Zustand (simuliert)', () => info.modules.opamp_states]], m => `/modul/opv/${m.typ}/${m.v}/${m.s}`, () => '<p class="leise">Die Vergleichswerte sind typisch und gerundet.</p>'),
};

// ---- Kamera ----
function livebild() {
  const stop = () => { clearInterval(livebild.uhr); livebild.uhr = null; };
  stop();
  const ruhe = () => { $('inhalt').innerHTML = '<div class="dunkel"><p>Livebild ist aus</p></div><p><button class="knopf" id="an">Livebild starten</button></p><p class="leise">Zeigt nur den Sockel, 30 Sekunden lang. Am Gerät startet es mit der Taste. Das Bild ist noch gezeichnet: Es zeigt den Kopf aus dem Reiter „Kopf“.</p>'; $('an').onclick = start; };
  const here = tab;
  async function start() {
    let rest = 30;
    $('inhalt').innerHTML = '<p class="defekt" role="status"><b>● Kamera an</b> <span id="rest"></span></p><img class="foto" id="lb" alt="Livebild vom Sockel"><p><button class="knopf" id="aus_">Beenden</button></p>';
    $('aus_').onclick = () => { stop(); ruhe(); };
    const bild = async () => {
      if (tab !== here || !$('lb')) return stop();
      if (rest-- <= 0) { stop(); return ruhe(); }
      $('rest').textContent = `noch ${rest + 1} s`;
      const b = await (await ask('/livebild')).blob(), alt = $('lb')?.src;
      if (!$('lb')) return;
      $('lb').src = URL.createObjectURL(b); if (alt?.startsWith('blob:')) URL.revokeObjectURL(alt);
    };
    livebild.uhr = setInterval(bild, 1000); bild();
  }
  ruhe();
}
function aufdruck() {
  const m = merk.aufdruck ||= {t: 'SN74HC00N'};
  $('inhalt').innerHTML = `<label>Was steht am Bauteil?<input id="gelesen" value="${sicher(m.t)}" maxlength="80" autocomplete="off"></label><div id="aus" role="status"></div><p class="leise">Ablesen kannst du selbst oder eine KI vom Foto. Die Schrift ist nur ein Vorschlag: Ob es stimmt, zeigt die Prüfung.</p>`;
  const neu = async () => {
    const mine = ++asked; if (!m.t.trim()) { $('aus').innerHTML = ''; return; }
    const r = await (await ask('/aufdruck/' + encodeURIComponent(m.t))).json(); if (mine !== asked || !$('gelesen')) return;
    $('aus').innerHTML = verdict(r.signal, r.title) + table(r.rows) + `<p class="zeile">${r.rows.filter(z => r.types.includes(z[0]) || r.typ === z[0]).slice(0, 1).map(z => datenblatt(z[0])).join('')} ${info.geraet ? '<button class="knopf" id="zeigen">Am Gerät anzeigen</button>' : ''} ${r.types.map(t => `<button class="knopf" data-typ="${t}">${t} prüfen</button>`).join(' ')}</p>`;
    if ($('zeigen')) $('zeigen').onclick = () => post('/gelesen', {text: m.t});
    for (const b of $('aus').querySelectorAll('[data-typ]')) b.onclick = () => { chip.typ = b.dataset.typ; chip.platz = null; go('pruefen', 'logikchip'); };
  };
  $('gelesen').oninput = e => { m.t = e.target.value; neu(); }; neu();
}
const flaeche = ['f', 'Oberfläche (gezeichnet)', () => info.surfaces];
const lichtAuto = holen('licht', [flaeche], m => `/licht/${m.f}/auto`);
function lichtHand(from, count, name) {                 // einzelne Felder oder LEDs schalten
  const key = 'licht_' + from, namen = count === 8 ? ['rechts', 'rechts oben', 'oben', 'links oben', 'links', 'links unten', 'unten', 'rechts unten'] : ['hinten rechts', 'hinten links', 'vorne links', 'vorne rechts'];
  merk[key] ||= {f: 'graviert', an: count === 8 ? 255 : 1};
  holen(key, [flaeche], m => `/licht/${m.f}/${m.an << from}`, (r, m) => `<div class="pillen" role="group" aria-label="${name}">${namen.map((n, i) => `<button data-i="${i}" aria-pressed="${!!(m.an >> i & 1)}">${n}</button>`).join('')}</div>`,
    (r, m, run) => { for (const b of $('inhalt').querySelectorAll('[data-i]')) b.onclick = () => { m.an ^= 1 << b.dataset.i; run(); }; })();
}
const kopfWahl = () => `<label>Von Hand wählen, wenn der Code nicht lesbar ist<select id="kopfhand">${options({'': 'nicht gewählt', ...info.all_heads}, String(now?.head ?? ''))}</select></label>`;
const kopfBinden = () => { $('kopfhand').onchange = e => post('/head', {head: e.target.value === '' ? null : +e.target.value}); };

// ---- Unterricht ----
let guteStueck = [0, 0, 0];
function gutmuster() {
  const teile = () => Object.fromEntries(Object.entries(info.parts).filter(([k]) => info.kinds[k] !== 'transistor' && !['offen', 'kurz'].includes(k)));
  holen('muster', [['a', 'Muster', teile, 'widerstand'], ['b', 'Jetzt im Sockel (simuliert)', teile, 'widerstand'], ['s', 'Dieses Stück', () => info.spread]], m => `/muster/${m.a}/${m.b}/${m.s}/1k`,
    () => `<p><button class="knopf" id="zaehl">Zählen und nächstes Stück</button> <button class="knopf" id="null">Neu beginnen</button></p><dl><dt>Gut</dt><dd>${guteStueck[0]}</dd><dt>Unklar</dt><dd>${guteStueck[1]}</dd><dt>Schlecht</dt><dd>${guteStueck[2]}</dd></dl><p class="leise">Der Vergleich zeigt Abweichungen. Er beweist nicht, dass ein Bauteil echt ist.</p>`,
    (r, m, run) => { $('zaehl').onclick = () => { guteStueck[['ok', 'teil', 'defekt'].indexOf(r.signal)]++; run().then(() => $('zaehl')?.focus()); }; $('null').onclick = () => { guteStueck = [0, 0, 0]; run(); }; $('p_a').addEventListener('change', () => { guteStueck = [0, 0, 0]; }); })();
}
const balken = q => { const most = Math.max(1, ...Object.values(q.tally)); return `<dl class="stimmen">${Object.entries(q.choices).filter(([k]) => q.tally[k] || k === q.answer).map(([k, n]) => `<dt class="${k === q.answer ? 'ok' : ''}">${k === q.answer ? '✓ ' : ''}${n}</dt><dd><i style="width:${(q.tally[k] || 0) / most * 100}%"></i><b>${q.tally[k] || 0}</b></dd>`).join('')}</dl>`; };
function blackbox() {                                   // Ansicht für den, der bedient
  const q = now?.quiz, m = merk.blackbox ||= {t: 'diode'};
  const teile = Object.fromEntries(Object.entries(info.parts).filter(([k]) => info.kinds[k] !== 'transistor'));
  $('inhalt').innerHTML = q?.open ? `<p class="urteil normal"><i aria-hidden="true">?</i><span>${q.count} ${q.count === 1 ? 'Stimme' : 'Stimmen'}</span></p><p>Die Klasse sieht nur die Kurve und tippt am Handy.</p><button class="knopf" id="loesen">Auflösen</button>`
    : `${q ? verdict('ok', 'Es war: ' + q.choices[q.answer]) + balken(q) : ''}<label>Im Sockel (simuliert, sieht die Klasse nicht)<select id="geheim">${options(teile, m.t)}</select></label><p><button class="knopf" id="raten">Raten lassen</button></p>${info.address.includes('127.0.0.1') ? '<p class="leise">Handys können noch nicht mitmachen. Unter „Gerät → WLAN“ freigeben.</p>' : ''}`;
  if (q?.open) $('loesen').onclick = () => post('/quiz', {solve: true}); else { $('geheim').onchange = e => { m.t = e.target.value; }; $('raten').onclick = () => post('/quiz', {part: m.t}); }
}
function raten(q) {                                     // Ansicht für die Klasse
  const box = $('raetsel'); box.hidden = !q || !!info?.teacher; if (box.hidden) return;
  let me = null; try { me = sessionStorage.getItem('stimme') || crypto.getRandomValues(new Uint32Array(3)).join('-'); sessionStorage.setItem('stimme', me); } catch { me = raten.id ||= 'x' + Math.random().toString(36).slice(2).padEnd(10, '0'); }
  if (!q.open) { const mein = raten.wahl; raten.wahl = null; box.innerHTML = `<div class="innen">${verdict(mein && mein !== q.answer ? 'teil' : 'ok', 'Es war: ' + q.choices[q.answer])}${mein ? `<p>Du hast „${q.choices[mein]}“ getippt.</p>` : ''}${balken(q)}</div>`; raten.offen = false; return; }
  if (!raten.offen) { raten.wahl = null; raten.offen = true; }
  box.innerHTML = `<div class="innen"><h1>Was ist das?</h1><div class="pillen">${Object.entries(q.choices).map(([k, n]) => `<button data-k="${k}" aria-pressed="${k === raten.wahl}">${n}</button>`).join('')}</div><p class="leise">${q.count} ${q.count === 1 ? 'Stimme' : 'Stimmen'}. Du kannst deine Wahl ändern.</p></div>`;
  for (const b of box.querySelectorAll('button')) b.onclick = async () => { const r = await post('/vote', {id: me, choice: b.dataset.k}); if (r.ok) { raten.wahl = b.dataset.k; if (now?.quiz) raten(now.quiz); } };
}

// ---- Verlauf ----
function protokoll() {
  const m = merk.protokoll ||= {artikel: '', wer: ''}, rows = log.map(l => [l.time, m.artikel, l.result?.title ?? info.parts[l.part], (l.result?.fields || []).map(f => f.join(': ')).join('; '), l.range ? ohm(l.range) : '', l.echt ? 'Gerät' : 'Simulation']);
  $('inhalt').innerHTML = `<div class="zeile"><label>Artikel oder Auftrag<input id="artikel" value="${sicher(m.artikel)}" maxlength="60" autocomplete="off"></label><label>Bemerkung<input id="wer" value="${sicher(m.wer)}" maxlength="120" autocomplete="off"></label></div><p>${log.length} ${log.length === 1 ? 'Messung' : 'Messungen'} seit dem Öffnen</p><p><button class="knopf" id="csv">Als Tabelle speichern (CSV)</button> <button class="knopf" id="druck">Drucken oder als PDF</button></p><p class="leise">Die Datei bleibt auf diesem Rechner. Ein Foto kommt dazu, sobald es eine Kamera gibt.</p>`;
  $('artikel').onchange = e => { m.artikel = e.target.value; protokoll(); }; $('wer').onchange = e => { m.wer = e.target.value; };
  const tag = new Date().toLocaleDateString('de', {day: '2-digit', month: '2-digit', year: 'numeric'});
  $('csv').onclick = () => {
    const a = el('a', {href: URL.createObjectURL(new Blob(['\ufeff' + csv([['Datum', 'Zeit', 'Artikel', 'Erkannt', 'Werte', 'Vorwiderstand', 'Quelle', 'Bemerkung'], ...rows.map(r => [tag, ...r, m.wer])])], {type: 'text/csv'})), download: 'part_spy_protokoll.csv'});
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  $('druck').onclick = () => { $('papier').innerHTML = `<h1>Prüfprotokoll</h1><p>${tag}${m.artikel ? ', ' + sicher(m.artikel) : ''}</p><p>${sicher(m.wer)}</p>${log.every(l => l.echt) ? '' : '<p><b>Simulierte Werte</b></p>'}<table><thead><tr><th>Zeit</th><th>Erkannt</th><th>Werte</th><th>Vorwiderstand</th></tr></thead><tbody>${rows.map(r => `<tr><td>${r[0]}</td><td>${r[2]}</td><td>${r[3]}</td><td>${r[4]}</td></tr>`).join('')}</tbody></table>`; uebersetze($('papier')); print(); };
}
// Zellen, die mit = + - @ beginnen, würde Excel als Formel ausführen
const csv = rows => rows.map(r => r.map(c => { const t = T(String(c)); return '"' + (/^[=+\-@\t\r]/.test(t) ? "'" : '') + t.replace(/"/g, '""') + '"'; }).join(sprache === 'en' ? ',' : ';')).join('\r\n');

// ---- Gerät ----
const selbsttest = holen('selbst', [['s', 'Gerät (simuliert)', () => info.selftests]], m => `/selbsttest/${m.s}`);
const zusehen = () => `<div class="qr"><img src="/qr.svg?${Date.now()}" alt="QR-Code zum Zusehen"><p>${info.address}</p></div>`;
async function wlan() {
  const here = tab; info = await (await ask('/info')).json(); if (tab !== here) return;
  if (info.allein) return wlanGeraet();
  const an = info.wlan !== 'aus';
  $('inhalt').innerHTML = `${verdict(an ? 'ok' : 'normal', an ? 'Handys können zusehen' : 'Nur dieser Rechner')}${an ? zusehen() : ''}<p>${!info.here ? 'Umschalten geht nur an dem Rechner, auf dem PART_SPY läuft.' : info.wlan === 'immer' ? 'Mit <code>--wlan</code> gestartet, deshalb dauernd freigegeben.' : `<button class="knopf" id="frei">${an ? 'Wieder sperren' : 'Für Handys im WLAN freigeben'}</button>`}</p>${info.here ? '<p><button class="knopf" id="abmelden">Alle Bediengeräte abmelden</button></p>' : ''}<p id="netz" class="teil" role="alert"></p><p class="leise">Freigegeben wird nur im selben Netz. Windows fragt beim ersten Mal nach der Firewall. Ohne PC geht das Gerät selbst ins WLAN: Taste lang drücken.</p>`;
  if ($('abmelden')) $('abmelden').onclick = async () => { if ((await post('/abmelden', {})).ok) $('netz').textContent = 'Abgemeldet. Bedienen geht nur noch mit einem neuen Code vom Gerät.'; };
  if ($('frei')) $('frei').onclick = async () => { $('frei').disabled = true; const r = await post('/wlan', {on: !an}); if (r.ok) { await wlan(); $('wo').textContent = info.address; } else { $('netz').textContent = 'Kein Netz gefunden. Ist der Rechner im WLAN?'; $('frei').disabled = false; } };
}
function wlanGeraet() {
  $('inhalt').innerHTML = `${verdict('ok', 'Handys können zusehen')}${zusehen()}<p>Das Gerät ist im WLAN <b translate="no">${sicher(info.netz)}</b>.</p><p><button class="knopf" id="anderes">Anderes WLAN</button> <button class="knopf" id="ohne">WLAN ausschalten</button></p><p id="netz" role="alert"></p><p class="leise">Danach ist diese Seite nicht mehr erreichbar. Am Display steht, wie es weitergeht.</p>`;
  const los = on => async () => { $('anderes').disabled = $('ohne').disabled = true; $('netz').textContent = 'Schau auf das Display am Gerät.'; try { await post('/wlan', {on}); } catch { /* die Verbindung ist dann schon weg */ } };
  $('anderes').onclick = los(true); $('ohne').onclick = los(false);
}
