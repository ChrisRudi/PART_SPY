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
const balken = (q, markieren = true) => { const most = Math.max(1, ...Object.values(q.tally)); return `<dl class="stimmen">${Object.entries(q.choices).filter(([k]) => q.tally[k] || k === q.answer).map(([k, n]) => `<dt class="${markieren && k === q.answer ? 'ok' : ''}">${markieren && k === q.answer ? '✓ ' : ''}${n}</dt><dd><i style="width:${(q.tally[k] || 0) / most * 100}%"></i><b>${q.tally[k] || 0}</b></dd>`).join('')}</dl>`; };
const aufgabe = q => q.angaben.length ? `<div class="aufgabe">${schaltung(q)}<ul>${q.angaben.map(a => `<li><b>${a}</b></li>`).join('')}</ul></div>` : '';
const schaltung = q => {                                // Schaltbild nach DIN EN 60617: Widerstand offen, Spule gefüllt, Kondensator als zwei Platten
  const art = q.angaben[0][0], teil = (x, y, n) => (art === 'C' ? `<path d="M${x} ${y}h21m8 0h21M${x + 21} ${y - 12}v24m8-24v24"/>` : `<rect x="${x}" y="${y - 10}" width="50" height="20"${art === 'L' ? ' fill="currentColor"' : ''}/>`) + `<text x="${x + 25}" y="${y - 16}">${art + n}</text>`;
  const bild = {reihe: `<path d="M5 45h30m50 0h30m50 0h30"/>${teil(35, 45, 1)}${teil(115, 45, 2)}`, parallel: `<path d="M75 35H35v50h40m50 0h40V35h-40M5 60h30m130 0h30"/>${teil(75, 35, 1)}${teil(75, 85, 2)}`}[q.sorte === 'teiler' || q.sorte === 'leistung' && q.angaben.length === 2 ? 'reihe' : q.sorte];
  return bild ? `<svg class="schaltung" viewBox="0 0 200 105" role="img" aria-label="Schaltbild" translate="no">${bild}</svg>` : '';
};
const teamtafel = q => { const alle = Object.entries(q.stand).sort((a, b) => b[1] - a[1]); return alle.length ? `<h2>Teams</h2><dl class="stimmen">${alle.map(([t, n]) => `<dt>${q.teams[t]}</dt><dd><i class="team ${t}" style="width:${n / Math.max(1, alle[0][1]) * 100}%"></i><b>${n}</b></dd>`).join('')}</dl><p class="leise">Es zählt der Durchschnitt im Team.</p>` : ''; };
// Eine Spielfläche pro Runde. Details wechseln im selben Bereich.
function gatterbild(q) {
  const [regel, a, b, c] = q.angaben, einzel = !b, fertig = q.phase === 'geloest';
  const pegel = (name, i) => fertig ? name+'='+q.answer[i] : name;
  const gatter = x => `<rect x="${x}" y="20" width="82" height="60" rx="6" fill="var(--feld)" stroke="currentColor"/><text x="${x+41}" y="56">${regel}</text>`;
  return `<div class="kombi"><svg viewBox="0 0 420 125" role="img" aria-label="${regel} mit ${q.angaben.slice(1).join(', ')}. X führt von Gatter 1 zu Gatter 2. Y ist der Ausgang.">
    <g fill="currentColor" text-anchor="middle" font-size="18" font-weight="600">
    ${gatter(73)}${gatter(253)}
    <text x="29" y="${einzel ? 56 : 42}">${a}</text>
    ${einzel ? '' : `<text x="29" y="71">${b}</text><text x="158" y="113">${c}</text>`}
    <text x="202" y="27">${pegel('X',0)}</text><text x="390" y="56">${pegel('Y',1)}</text></g>
    <path d="${einzel ? 'M56 50H73 M155 50H253' : 'M56 36H73 M56 65H73 M155 50H196V36H253 M185 107H225V65H253'} M335 50H363" fill="none" stroke="var(--blau)" stroke-width="3"/>
    </svg><small>${info.geraet?.nachbau ? 'Gatter simuliert' : 'Gatter einzeln geprüft'} · Verbindung berechnet</small></div>`;
}
const wege = q => {                                      // Welches Bein leitet zu welchem, als Tabelle
  const an = q.angaben.slice(1).map(s => s.slice(0, 5)), b = [1, 2, 3];
  return `<p>${sicher(q.angaben[0])}</p><table class="wege"><thead><tr><th>von → zu</th>${b.map(n => `<th scope="col">Bein ${n}</th>`).join('')}</tr></thead><tbody>${b.map(x => `<tr><th scope="row">Bein ${x}</th>${b.map(y => x === y ? '<td>–</td>' : an.includes(x + ' → ' + y) ? '<td class="ok"><b>leitet</b></td>' : '<td>sperrt</td>').join('')}</tr>`).join('')}</tbody></table>`;
};
const basisdaten = q => q.sorte === 'matrix' ? wege(q) : q.sorte === 'logik' ? gatterbild(q) : q.sorte === 'art' ? q.angaben.map(s => `<p>${sicher(s)}</p>`).join('') || `${q.beine} Anschlüsse` : aufgabe(q);
const spielkopf = q => `<div class="spielkopf"><b>${q.runde ? "Runde " + q.runde : "Challenge"} · ${info.geraet?.nachbau ? 'Simulation' : 'Gerät'}</b><span>${q.count} / ${q.dabei} Antworten</span></div>`;
function karten(q, teile, key) {
  const tabs = Object.keys(teile);
  const stamp = [q.session, q.runde, q.phase, key, tabs.length].join('/');
  return `<div class="wechsel" data-stamp="${stamp}">${tabs.length > 1 ? `<div class="wahlspiel">${tabs.map(k => `<button type="button">${k}</button>`).join('')}</div>` : ''}${Object.values(teile).map(html => `<div class="spielkarte" hidden>${html}</div>`).join('')}</div>`;
}
const offen = new Map();
function zeichneSpiel(box) {
  for (const div of box.querySelectorAll('.wechsel')) {
    const key = div.dataset.stamp, buttons = div.querySelectorAll('.wahlspiel button');
    function zeige(index) {
      if (offen.size > 12) offen.clear();
      offen.set(key, index);
      div.querySelectorAll('.spielkarte').forEach((el, i) => el.hidden = index !== i);
      buttons.forEach((b, i) => b.setAttribute('aria-pressed', i === index));
      ladeFoto(div);
    }
    buttons.forEach((b, i) => b.onclick = () => zeige(i));
    zeige(offen.get(key) ?? (key.includes('/hilfe/') ? Math.max(0, buttons.length - 1) : 0));
  }
}
function rueckmeldung(q, ich) {
  const antwort = ich.runde === q.runde && ich.choice;
  if (!antwort) return '<b>Keine Antwort</b>';
  if (antwort === q.answer) return `<b class="ok">✓ Richtig${ich.points == null ? '' : ' · +'+ich.points}</b>`;
  return `<h2 class="defekt" role="status">Falsche Antwort</h2><p>Richtige Antwort: <strong>${sicher(q.choices[q.answer])}</strong></p><p>Deine Antwort: ${sicher(q.choices[antwort])}</p>`;
}
function aufloesung(q, m, ich = null) {
  const falsch = ich && ich.runde === q.runde && ich.choice && ich.choice !== q.answer;
  const titel = falsch ? '' : `<h2>Richtige Antwort: ${sicher(q.choices[q.answer])}</h2>`;
  const grund = q.rechnung || q.angaben.join(' ') || q.merkmale[0] || q.punkte?.title || '';
  const teile = {Lösung: `${titel}${q.sorte === 'logik' ? gatterbild(q) : q.sorte === 'matrix' ? wege(q) : ''}<p>${sicher(grund)}</p>`};
  if (q.punkte) teile.Kurve = diagramm(q.punkte);
  if (q.foto) teile.Foto = sockelfoto(q);
  if (m?.rows?.length) teile.Werte = `<div class="werteSpiel">${m.rows.slice(0, 6).map(([k,,v]) => `<p><b>${sicher(k)}</b> ${sicher(v)}</p>`).join('')}</div>`;
  if (ich) teile.Klasse = balken(q, false);
  else return `<h2>${sicher(q.frage)}</h2>` + karten(q, teile, 'resultat') +
    `<section><h3>Antworten der Klasse</h3>${balken(q)}</section>`;
  return karten(q, teile, 'resultat') + `<div class="ergebnisTeams">${Object.entries(q.stand).sort((a,b) => b[1]-a[1]).map(([t,n]) => `<b class="team ${t}">${q.teams[t]} ${n}</b>`).join('')}</div>`;
}
function mannschaften(q) {
  return Object.entries(q.teams).map(([t,name]) => {
    const g = q.gruppen?.[t], namen = g?.gaeste.join(', ');
    const status = !g ? '' : g.dabei ? (q.phase === 'bereit' ? g.dabei+' dabei' : g.fertig+'/'+g.dabei+' fertig') : 'frei';
    return `<div class="gruppe ${t}"><b class="team ${t}">${name}</b><strong>${q.stand[t] ?? 0}</strong>
      ${namen ? `<span>${sicher(namen)}</span>` : ''}<small>${status}</small></div>`;
  }).join('') + (!q.gruppen ? '<small>Teamdetails nach Serverneustart</small>' : '');
}
async function beamerStatus(box, m) {
  const link = box.querySelector('.beamerlink');
  if (!link) return;
  try {
    m.beamerCheck ||= ask('/beamer').then(r => r.status);
    if (await m.beamerCheck === 404) {
      link.removeAttribute('href');
      link.textContent = 'Beamer fehlt. Bitte den PART_SPY-Server neu starten.';
    }
  } catch { delete m.beamerCheck; }
}
async function lehrerloesung(box, q, m) {
  const feld = box.querySelector('.lehrerloesung');
  if (!feld) return;
  const zeige = async () => {
    m.verborgen = !feld.open;
    const ziel = feld.querySelector('strong');
    ziel.textContent = '';
    if (!feld.open) return;
    try {
      const r = await ask('/spiel/loesung');
      if (r.status === 404) {
        ziel.textContent = 'Alte Serverversion. Bitte den PART_SPY-Server neu starten.';
        return;
      }
      const data = await r.json();
      if (feld.open && data.session === q.session && data.runde === q.runde) {
        ziel.textContent = data.antwort;
        return;
      }
    } catch {}
    if (feld.open) ziel.textContent = 'Lösung nicht verfügbar';
  };
  let offen = feld.open;
  feld.ontoggle = () => {
    if (offen === feld.open) return;
    offen = feld.open;
    zeige();
  };
  if (feld.open) await zeige();
}
function challenge() {
  const q = now?.spiel, n = info.geraet?.nachbau, m = merk.challenge ||= {modus: 'basis', fehler: ''}, box = $('inhalt');
  if (!info.geraet) { box.innerHTML = '<p>Dafür braucht es das Gerät.</p>'; return; }
  if (info.quizleiter === false) {
    box.innerHTML = `<h2>Spielleitung anmelden</h2>
      <p>Taste am Gerät 10 Sekunden halten. Am Stand-PC den Link unter dem QR-Code im Browser öffnen oder hier die sechs Ziffern eingeben. Am Handy den QR-Code privat scannen.</p>
      <form id="quizlogin"><label>Lehrer-Code <input inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required></label>
      <button class="knopf">Anmelden</button></form>
      <a href="/beamer" target="_blank" rel="noopener">Beamer öffnen ↗</a>`;
    $('quizlogin').onsubmit = e => { e.preventDefault(); quizLogin(e.target.querySelector('input').value); };
    return;
  }
  const qr = info.address.includes('127.0.0.1') ? '<p>Für Handys unter Gerät → WLAN freigeben.</p>' : `<div class="mitmachen"><b>QR-Code für die Klasse</b><img src="/klasse.svg" alt="QR-Code zum Mitspielen">${info.address}?handy</div>`;
  let body;
  if (!q) {
    body = `<h2>Challenge</h2><label>Aufgaben<select id="modus">${options(info.modes, m.modus)}</select></label>
      <p>Bauteil verdeckt einlegen. Die Klasse sieht die Messdaten und entscheidet im Team. Kein Zeitbonus.</p>
      <button class="knopf haupt" data-tu="start">Challenge starten</button>`;
  } else {
    const frage = q.phase === 'offen', fehlt = q.dabei - q.count;
    body = '<div class="spielbrett"><aside><h2>Teams · Punkte</h2><div class="gruppen">'+mannschaften(q)+'</div></aside><div class="spielmitte">' + spielkopf(q) + `<b>${frage ? 'Frage offen' : q.phase === 'bereit' ? 'Bereit' : 'Runde aufgelöst'}</b>` + (frage ? `<h2>${q.frage}</h2>${basisdaten(q)}<ul class="optionen">${Object.values(q.choices).map(x => `<li>${sicher(x)}</li>`).join('')}</ul>${info.teacher ? `<details class="lehrerloesung" ${m.verborgen ? '' : 'open'}><summary>Lösung für die Lehrkraft</summary><strong></strong></details>` : ''}<p role="status"><b>${!q.dabei ? 'Warte auf den ersten Mitspieler.' : fehlt ? nochOffen(q) : 'Alle haben geantwortet, du kannst auflösen.'}</b></p>` :
      q.phase === 'bereit' ? `<h2>${q.modus === 'kombi' ? 'Logik-IC mit 14 Pins einlegen' : 'Verdeckt einlegen'}</h2><p>${info.modes[q.modus]} · ${q.dabei} dabei</p>` : aufloesung(q, now.messung)) + '</div><aside><h2>Spielleitung</h2>' +
      `<div class="wahlspiel"><button class="knopf haupt" data-tu="weiter"${n && q.phase === 'geloest' ? ' data-zufall="1"' : ''}>${frage ? (m.sicher === q.session + '/' + q.runde && fehlt ? 'Trotzdem auflösen' : 'Auflösen') : q.phase === 'bereit' ? 'Messen und fragen' : 'Nächste Runde'}</button>
      ${n && !frage ? (q.phase === 'bereit' ? '<button class="knopf" data-tu="weiter" data-zufall="1">Zufallsbauteil</button>' : '<button class="knopf" data-tu="weiter">Gleiches Bauteil</button>') : ''}
      <button class="knopf" data-tu="ende">Challenge beenden</button></div>${q.phase === 'bereit' ? qr + '<a href="?handy" target="_blank" rel="noopener">Handyansicht</a>' : ''}</aside></div>`;
  }
  box.innerHTML = `<div class="spielfeld leitung">${m.fehler ? `<p role="alert">${sicher(m.fehler)}</p>` : ''}${body}
    ${info.teacher ? '<a class="beamerlink" href="/beamer" target="_blank" rel="noopener">Beamer öffnen ↗</a>' : ''}
    ${!q ? '<a href="?handy" target="_blank" rel="noopener">Handyansicht öffnen</a>' : ''}</div>`;
  zeichneSpiel(box);
  if (info.teacher) beamerStatus(box, m);
  if (info.teacher && q?.phase === 'offen') lehrerloesung(box, q, m);
  if ($('modus')) $('modus').onchange = e => { m.modus = e.target.value; };
  for (const b of $('inhalt').querySelectorAll('[data-tu]')) b.onclick = async () => {
    const jetzt = now?.spiel, marke = jetzt?.session + '/' + jetzt?.runde;
    if (b.dataset.tu === 'weiter' && jetzt?.phase === 'offen' && jetzt.dabei > jetzt.count && m.sicher !== marke) { m.sicher = marke; return challenge(); }      // fehlen Antworten, erst beim zweiten Mal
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
    const mein = [now?.spiel?.session, now?.spiel?.runde].join(); if (fotos.runde !== mein) { if (fotos.url) URL.revokeObjectURL(fotos.url); fotos.runde = mein; fotos.url = null; }
    if (!fotos.url) { const r = await ask('/raetselbild/' + (spieler.id || '')); if (!r.ok) return; fotos.url = URL.createObjectURL(await r.blob()); }
    b.src = fotos.url;
  }
}
const nochOffen = q => q.dabei - q.count === 1 ? `Noch 1 von ${q.dabei} überlegt` : `Noch ${q.dabei - q.count} von ${q.dabei} überlegen`;
const spieler = {id: null, ich: {}, team: null, sendet: false, fehler: null, weg: false};
// Einen bereits angemeldeten Gast in einem eigenen Tab beobachten.
const gast = location.search === '?handy' && location.hash.match(/^#gast=((chatgpt|claude)-[a-z0-9-]{4,30})$/i);
if (gast) {
  spieler.id = gast[1];
  document.title = gast[2].toLowerCase() === 'chatgpt' ? 'ChatGPT · PART_SPY' : 'Claude · PART_SPY';
}
async function spielzug(was = {}) {                     // schickt eine Eingabe, zurück kommt nur der eigene Stand
  if (!gast) {
    try { spieler.id = sessionStorage.getItem('stimme') || crypto.getRandomValues(new Uint32Array(3)).join('-'); sessionStorage.setItem('stimme', spieler.id); } catch { spieler.id ||= 'x' + Math.random().toString(36).slice(2).padEnd(10, '0'); }
  }
  if (!now?.spiel || spieler.sendet) return;
  const {session, runde, phase} = now.spiel, eingabe = Object.keys(was).length > 0;
  const gleich = () => now.spiel?.session === session && now.spiel.runde === runde && now.spiel.phase === phase;
  if (eingabe) { spieler.sendet = true; spieler.fehler = null; mitspielen(now); }
  let r = null, ich = null;
  try {
    r = await Promise.race([post('/spielen', {id: spieler.id, session, runde, ...was}), new Promise((_, nein) => setTimeout(nein, 8000))]);
    if (r.ok) ich = await r.json();
  } catch { r = null; }
  if (eingabe) spieler.sendet = false;
  if (!now.spiel) return;
  if (ich && gleich()) spieler.ich = ich;
  else if (r?.status === 409 || !gleich()) { spieler.schritt = null; }      // Runde vorbei: Die Eingabe zählt nicht, den eigenen Stand neu holen
  else if (eingabe) spieler.fehler = {was, session, runde, phase};
  else if (!r) setTimeout(() => { if (gleich()) spielzug(); }, 3000);
  mitspielen(now);
}
// Der wichtigste Satz am Handy: Wer ist dran, und ist meine Antwort da? [Art, Satz, Zusatz]
function lage(q, ich, dran) {
  const f = spieler.fehler, da = dran && ich.choice;
  if (spieler.weg) return ['teil', 'Verbindung unterbrochen', da ? 'Deine letzte Antwort ist gespeichert. Es geht gleich weiter.' : 'Neuer Versuch läuft.'];
  if (spieler.sendet) return ['normal', 'Wird gesendet …', ''];
  if (f && f.session === q.session && f.runde === q.runde && f.phase === q.phase) return ['defekt', 'Nicht gespeichert', da && f.was.choice ? 'Es gilt noch: ' + q.choices[ich.choice] : 'Bitte noch einmal senden.'];
  if (q.phase === 'bereit') return ['normal', 'Die Lehrkraft ist dran', 'Sie legt ein Bauteil ein. Die Frage kommt von selbst.'];
  if (q.phase === 'geloest') return ['normal', `Runde ${q.runde} ist gelöst`, 'Die Lehrkraft startet die nächste.'];
  if (!da) return ['teil', 'Du bist dran', 'Noch keine Antwort gespeichert.'];
  return ['ok', 'Gespeichert', q.dabei > q.count ? nochOffen(q) : 'Alle sind fertig. Die Lehrkraft löst auf.'];
}
function mitspielen(state) {                            // Ansicht für die Klasse
  const q = state?.spiel, box = $('raetsel'); box.hidden = !q || !!info?.teacher; for (const id of ['messung', 'werkzeug', 'anmelden']) $(id).classList.toggle('fort', !box.hidden); if (box.hidden) {
    spieler.schritt = null;
    if (!q && spieler.ende && !info?.teacher) {
      box.hidden = false;
      for (const id of ['messung','werkzeug','anmelden']) $(id).classList.add('fort');
      box.innerHTML = `<div class="spielfeld">${verdict('ok', 'Challenge beendet')}${teamtafel(spieler.ende)}<button class="knopf">Zur Live-Ansicht</button></div>`;
      box.querySelector('button').onclick = () => { spieler.ende = null; mitspielen(now); };
    }
    return;
  }
  spieler.ende = spieler.ich.team ? q : null;
  const ich = spieler.ich, schritt = [q.session, q.runde, q.phase, gast && state.nr].join();
  if (spieler.schritt !== schritt) { spieler.schritt = schritt; spielzug(); }
  const dran = ich.runde === q.runde, tipps = dran ? ich.hints || [] : [];
  const preis = q.kosten[tipps.length], bis = q.voll - q.kosten.slice(0,tipps.length).reduce((a,b) => a+b,0);
  let body;
  if (!ich.team) {
    body = `<h1>Wähle dein Team</h1><div class="pillen antworten teamwahl">${Object.entries(q.teams).map(([t,n]) => `<button class="team ${t}" data-was='{"team":"${t}"}'>${n}</button>`).join('')}</div>`;
  } else if (q.phase === 'bereit') {
    body = '';
  } else if (q.phase === 'offen') {
    const teile = {Daten: basisdaten(q)};
    tipps.forEach((h,i) => teile['Tipp '+(i+1)] = typeof h === 'string' ? sicher(h) : h.foto ? sockelfoto(q) : diagramm(h));
    body = `<h1>${q.frage}</h1>${karten(q,teile,'hilfe')}
      <div class="pillen antworten">${Object.entries(q.choices).map(([k,n]) => `<button data-was='${JSON.stringify({choice:k})}' aria-pressed="${dran && k === ich.choice}">${n}</button>`).join('')}</div>
      <div class="spielkopf">${preis ? `<button class="knopf" data-was='{"hint":${tipps.length + 1}}'>Tipp −${preis}</button>` : ''}<b>${bis} Punkte möglich</b></div>
      ${dran && ich.choice ? '<small>Du kannst deine Antwort noch ändern.</small>' : ''}`;
  } else {
    body = rueckmeldung(q, ich) + aufloesung(q, state.messung, ich);
  }
  const [art, satz, dazu] = ich.team ? lage(q, ich, dran) : [];
  box.innerHTML = `<div class="spielfeld">${ich.team ? `<div class="lage ${art}" role="status"><b>${satz}</b> <span>${dazu}</span>${art === 'defekt' ? '<button class="knopf" id="nochmal">Noch einmal senden</button>' : ''}</div>` : ''}<div class="spielkopf"><b>${q.runde ? 'Runde ' + q.runde : 'Challenge'} · ${info.geraet?.nachbau ? 'Simulation' : 'Gerät'}</b>${ich.team ? `<b class="team ${ich.team}">Team ${q.teams[ich.team]}</b>` : `<span>${q.dabei} dabei</span>`}</div>${body}</div>`;
  if ($('nochmal')) $('nochmal').onclick = () => spielzug(spieler.fehler.was);
  zeichneSpiel(box);
  if (gast) {
    box.querySelector('.spielfeld').insertAdjacentHTML('afterbegin', '<h2>' + (gast[2].toLowerCase() === 'chatgpt' ? 'ChatGPT' : 'Claude') + ' · Spieleransicht</h2>');
    for (const b of box.querySelectorAll('[data-was]')) b.disabled = true;
  } else {
    for (const b of box.querySelectorAll('[data-was]')) { b.disabled = spieler.sendet; b.onclick = () => spielzug(JSON.parse(b.dataset.was)); }
  }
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
