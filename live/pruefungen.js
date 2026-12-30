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
// ---- Challenge, siehe spiel.py ----
const balken = q => { const most = Math.max(1, ...Object.values(q.tally)); return `<dl class="stimmen">${Object.entries(q.choices).filter(([k]) => q.tally[k] || k === q.answer).map(([k, n]) => `<dt class="${k === q.answer ? 'ok' : ''}">${k === q.answer ? '✓ ' : ''}${n}</dt><dd><i style="width:${(q.tally[k] || 0) / most * 100}%"></i><b>${q.tally[k] || 0}</b></dd>`).join('')}</dl>`; };
const aufgabe = q => q.angaben.length ? `<div class="aufgabe">${schaltung(q)}<ul>${q.angaben.map(a => `<li><b>${a}</b></li>`).join('')}</ul></div>` : '';
const schaltung = q => {                                // Schaltbild nach DIN EN 60617: Widerstand offen, Spule gefüllt, Kondensator als zwei Platten
  const art = q.angaben[0][0], teil = (x, y, n) => (art === 'C' ? `<path d="M${x} ${y}h21m8 0h21M${x + 21} ${y - 12}v24m8-24v24"/>` : `<rect x="${x}" y="${y - 10}" width="50" height="20"${art === 'L' ? ' fill="currentColor"' : ''}/>`) + `<text x="${x + 25}" y="${y - 16}">${art + n}</text>`;
  const bild = {reihe: `<path d="M5 45h30m50 0h30m50 0h30"/>${teil(35, 45, 1)}${teil(115, 45, 2)}`, parallel: `<path d="M75 35H35v50h40m50 0h40V35h-40M5 60h30m130 0h30"/>${teil(75, 35, 1)}${teil(75, 85, 2)}`}[q.sorte === 'teiler' || q.sorte === 'leistung' && q.angaben.length === 2 ? 'reihe' : q.sorte];
  return bild ? `<svg class="schaltung" viewBox="0 0 200 105" role="img" aria-label="Schaltbild" translate="no">${bild}</svg>` : '';
};
const teamtafel = q => { const alle = Object.entries(q.stand).sort((a, b) => b[1] - a[1]); return alle.length ? `<h2>Teams</h2><dl class="stimmen">${alle.map(([t, n]) => `<dt>${q.teams[t]}</dt><dd><i class="team ${t}" style="width:${n / Math.max(1, alle[0][1]) * 100}%"></i><b>${n}</b></dd>`).join('')}</dl><p class="leise">Es zählt der Durchschnitt im Team.</p>` : ''; };
const aufloesung = (q, m) => `${verdict('ok', (q.sorte === 'art' ? 'Es war: ' : 'Richtig ist: ') + q.choices[q.answer])}${q.unsicher ? '<p>Z-Diode zählt auch als richtig: Die Sperrspannung wurde nicht gemessen.</p>' : ''}${q.sorte !== 'art' ? `<h2>So rechnet man</h2>${aufgabe(q)}<ul>${q.merkmale.map(h => `<li>${h}</li>`).join('')}</ul><p><b>${q.rechnung}</b></p>` : `<h2>Daran erkennt man es</h2><ul><li>Es hat ${q.beine} Beine.</li>${q.merkmale.map(h => `<li>${h}</li>`).join('')}</ul>${q.punkte ? diagramm(q.punkte) : ''}`}${q.foto ? sockelfoto(q) : ''}<h2>Antworten</h2>${balken(q)}${!m ? '' : q.sorte === 'art' ? echtHtml({...m, kurve: false}) : `<details><summary>Messung ansehen</summary>${echtHtml({...m, kurve: false})}</details>`}${teamtafel(q)}`;
function challenge() {                                  // Ansicht für den, der bedient
  const q = now?.spiel, n = info.geraet?.nachbau, m = merk.challenge ||= {modus: 'erste', fehler: ''};
  if (!info.geraet) { $('inhalt').innerHTML = '<p>Dafür braucht es das Gerät.</p>'; return; }
  const messen = `<p><button class="knopf haupt" data-tu="weiter">${q?.phase === 'geloest' ? 'Neue Frage, gleiche Bauteile' : 'Messen und fragen'}</button>${n ? ' <button class="knopf haupt" data-tu="weiter" data-zufall="1">Zufallsbauteil einlegen und fragen</button>' : ''}</p>`, ende = '<button class="knopf" data-tu="ende">Challenge beenden</button>';
  $('inhalt').innerHTML = (m.fehler ? `<p role="alert">${sicher(m.fehler)}</p>` : '') + (!q ? `<p>Du steckst ein Bauteil ins Gerät, ohne dass es jemand sieht. Das Gerät misst es und verrät nichts. Die Klasse holt sich am Handy Hinweise und rät, was es ist. Dann löst du auf.</p><label>Frage<select id="modus">${options(info.modes, m.modus)}</select></label><p><button class="knopf haupt" data-tu="start">Challenge starten</button></p>`
    : q.phase === 'offen' ? `<p class="urteil normal"><i aria-hidden="true">?</i><span>${q.dabei && q.count === q.dabei ? 'Alle haben geantwortet, du kannst auflösen' : `${q.count} von ${q.dabei} haben geantwortet`}</span></p><p>${q.frage}</p>${aufgabe(q)}<p><button class="knopf haupt" data-tu="weiter">Auflösen</button> ${ende}</p>${teamtafel(q)}`
    : `${q.phase === 'geloest' ? aufloesung(q, now.messung) + '<h2>Nächste Runde</h2>' : ''}<p>Bauteile verdeckt einlegen, dann messen. Die Taste am Gerät geht auch. Ein Set reicht für viele Fragen.</p>${messen}<p>${q.dabei} ${q.dabei === 1 ? 'spielt' : 'spielen'} mit</p>${ende}`)
    + (location.pathname !== '/' ? '' : info.address.includes('127.0.0.1') ? '<p class="leise">Handys können noch nicht mitmachen. Unter „Gerät → WLAN“ freigeben.</p>' : `<div class="mitmachen"><img src="${$('code').firstElementChild.src}" alt="QR-Code zum Mitspielen"><p>${info.address}</p></div>`)
    + (location.pathname === '/' ? '<p><a href="?handy" target="_blank" rel="noopener">Handyansicht zum Mitspielen öffnen</a></p>' : '');
  ladeFoto($('inhalt'));
  if ($('modus')) $('modus').onchange = e => { m.modus = e.target.value; };
  for (const b of $('inhalt').querySelectorAll('[data-tu]')) b.onclick = async () => {
    for (const x of $('inhalt').querySelectorAll('[data-tu]')) x.disabled = true;
    b.textContent = b.dataset.tu === 'weiter' && q?.phase !== 'offen' ? 'Messe …' : b.textContent;
    const r = await post('/spiel', {tu: b.dataset.tu, modus: m.modus, zufall: !!b.dataset.zufall});
    m.fehler = r.ok ? '' : (await r.json()).fehler || 'Das hat nicht geklappt'; if (tab?.[0] === 'challenge') challenge();
  };
}
const sockelfoto = q => `<img class="foto" data-bild="${q.runde}" alt="Das Bauteil im Sockel"><p class="leise">${info?.geraet?.nachbau ? 'Gezeichnet. Mit dem echten Gerät steht hier das Kamerabild.' : ''}</p>`;
const fotos = {};
async function ladeFoto(box) {                          // über fetch, damit es auch in der Demo geht
  for (const b of box.querySelectorAll('[data-bild]')) {
    const mein = `${now?.spiel?.runde}`; if (fotos.runde !== mein) { fotos.runde = mein; fotos.url = null; }
    if (!fotos.url) { const r = await ask('/raetselbild/' + (spieler.id || '')); if (!r.ok) return; fotos.url = URL.createObjectURL(await r.blob()); }
    b.src = fotos.url;
  }
}
const spieler = {id: null, ich: {}, team: null};
async function spielzug(was = {}) {                     // schickt eine Eingabe, zurück kommt nur der eigene Stand
  try { spieler.id = sessionStorage.getItem('stimme') || crypto.getRandomValues(new Uint32Array(3)).join('-'); sessionStorage.setItem('stimme', spieler.id); } catch { spieler.id ||= 'x' + Math.random().toString(36).slice(2).padEnd(10, '0'); }
  const r = await post('/spielen', {id: spieler.id, ...was});
  if (r.ok) { spieler.ich = await r.json(); mitspielen(now); }
}
function mitspielen(state) {                            // Ansicht für die Klasse
  const q = state?.spiel, box = $('raetsel'); box.hidden = !q || !!info?.teacher; for (const id of ['messung', 'werkzeug', 'anmelden']) $(id).classList.toggle('fort', !box.hidden); if (box.hidden) {
    spieler.schritt = null;
    if (!q && spieler.ende && !info?.teacher) { box.hidden = false; box.innerHTML = `<div class="innen">${verdict('ok', 'Challenge beendet')}${teamtafel(spieler.ende)}<p>Danke fürs Mitspielen.</p></div>`; }
    return;
  }
  spieler.ende = spieler.ich.team ? q : null;
  const ich = spieler.ich, schritt = [q.runde, q.phase, q.dabei > 0].join();
  if (spieler.schritt !== schritt) { spieler.schritt = schritt; spielzug(); }      // neue Runde, Auflösung oder neues Spiel: eigenen Stand holen
  const dran = ich.runde === q.runde, preis = q.kosten[(ich.hints || []).length], bis = q.voll - q.kosten.slice(0, (ich.hints || []).length).reduce((a, b) => a + b, 0);
  box.innerHTML = `<div class="innen">${!ich.team ? `<h1>Challenge</h1><p>Wähle dein Team. Namen braucht es keine.</p><div class="pillen">${Object.entries(q.teams).map(([t, n]) => `<button class="team ${t}" data-was='{"team":"${t}"}'>${n}</button>`).join('')}</div>`
    : `<p class="leise"><b class="team ${ich.team}">${q.teams[ich.team]}</b></p>` + (q.phase === 'bereit' ? '<h1>Gleich geht es los</h1><p>Das Gerät misst ein verdecktes Bauteil.</p>'
    : q.phase === 'offen' ? `<h1>${q.frage}</h1>${q.sorte !== 'art' ? '<p>Das Gerät hat gemessen. Rechne und tippe auf deine Antwort. Jeder Hinweis kostet Punkte.</p>' + aufgabe(q) : '<p>Im Gerät steckt ein verstecktes Bauteil. Finde heraus, welches es ist: Hol dir Hinweise, dann tippe auf deine Antwort. Je weniger Hinweise, desto mehr Punkte.</p>' + `<p class="hinweis">Es hat ${q.beine} Beine.</p>`}${dran ? ich.hints.filter((h, i) => !h.lines || !ich.hints.slice(i + 1).some(x => x.lines)).map(h => typeof h === 'string' ? `<p class="hinweis">${h}</p>` : h.foto ? sockelfoto(q) : diagramm(h)).join('') : ''}<div class="pillen">${Object.entries(q.choices).map(([k, n]) => `<button data-was='${JSON.stringify({choice: k})}' aria-pressed="${dran && k === ich.choice}">${n}</button>`).join('')}</div>${preis ? `<p><button class="knopf" data-was='{"hint":true}'>Hinweis holen, kostet ${preis} Punkte</button></p>` : ''}${dran && ich.choice ? `${verdict('ok', 'Antwort gespeichert')}<p>Du bist fertig. Warte, bis aufgelöst wird. Bis dahin kannst du deine Wahl noch ändern.</p>` : '<p><b>Du hast noch nicht geantwortet.</b></p>'}<p>Richtig bringt dir jetzt ${bis} Punkte.</p><p class="leise">${q.count} von ${q.dabei} haben geantwortet</p>`
    : `${dran && ich.choice ? verdict(ich.points ? 'ok' : 'teil', ich.points ? `Richtig, ${ich.points} Punkte` : 'Diesmal nicht') : verdict('teil', 'Du hast nicht geantwortet')}${aufloesung(q, state.messung)}<p><b>Runde ${q.runde} ist fertig. Gleich kommt die nächste Frage.</b></p>`)}</div>`;
  ladeFoto(box);
  for (const b of box.querySelectorAll('[data-was]')) b.onclick = () => spielzug(JSON.parse(b.dataset.was));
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
