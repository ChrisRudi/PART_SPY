'use strict';
const $ = id => document.getElementById(id), zahl = (n, k = 1) => n.toFixed(k).replace('.', ',');
let info, live = false, busy = false, best = 0;

const node = (tag, text, cls) => { const n = document.createElement(tag); if (text != null) n.textContent = text; if (cls) n.className = cls; return n; };
function melde(text) { $('meldung').textContent = text || ''; $('meldung').hidden = !text; }

async function hole(path, body) {
  const r = await fetch(path, body === undefined ? {} : {method: 'POST', body: body instanceof Uint8Array ? body : JSON.stringify(body)})
    .catch(() => { throw Error('Das Programm am PC läuft nicht mehr.'); });
  if (!r.ok) throw Error((await r.json()).error);
  return r.headers.get('Content-Type').startsWith('image') ? r.blob() : r.json();
}

/** Foto als Bild; mit name wird es am PC gespeichert */
async function foto(light, size, name) {
  const url = URL.createObjectURL(await hole('/foto', {light, size, white: +$('hell').value, name})), img = new Image();
  img.src = url;
  await img.decode().catch(() => { throw Error('Das Bild lässt sich nicht anzeigen.'); });
  return img;
}

/** Graustufen aus einem Bild. zeichne(ctx) legt fest, welcher Ausschnitt wie groß */
function grau(w, h, zeichne) {
  const c = node('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d', {willReadFrequently: true});
  x.fillStyle = '#808080'; x.fillRect(0, 0, w, h); x.imageSmoothingQuality = 'high'; zeichne(x);
  const d = x.getImageData(0, 0, w, h).data, g = new Uint8Array(w * h);
  for (let i = 0; i < g.length; i++) g[i] = (299 * d[4 * i] + 587 * d[4 * i + 1] + 114 * d[4 * i + 2]) / 1000;
  return g;
}

/** Kontrast an Kanten im mittleren Drittel, ohne Verkleinern. Nur bei gleichem Licht und gleicher Bildgröße vergleichbar */
function schaerfe(img) {
  const w = Math.floor(img.naturalWidth / 3), h = Math.floor(img.naturalHeight / 3), g = grau(w, h, x => x.drawImage(img, -w, -h));
  let sum = 0;
  for (let y = 0; y < h - 2; y++) for (let x = 0; x < w - 2; x++) { const v = g[y * w + x]; sum += (g[y * w + x + 2] - v) ** 2 + (g[(y + 2) * w + x] - v) ** 2; }
  return Math.sqrt(sum / (2 * w * h));
}

/** Ausschnitt um die Bildmitte im Maßstab, den kopf.py erwartet */
function ausschnitt(img, mm) {
  const [w, h] = info.size, b = info.scale * mm, k = b * img.naturalHeight / img.naturalWidth;
  return grau(w, h, x => x.drawImage(img, (w - b) / 2, (h - k) / 2, b, k));
}

/** Immer nur eine Sache: Livebild anhalten, Knöpfe sperren, Fehler oben anzeigen */
async function arbeite(was) {
  if (busy) return;
  live = false; busy = true; melde();
  document.querySelectorAll('button').forEach(b => b.disabled = true);
  try { await was(); } catch (e) { melde(e.message); }
  document.querySelectorAll('button').forEach(b => b.disabled = false);
  busy = false;
}

async function livebild() {
  if (live) { live = false; return; }
  live = true; best = 0; melde(); $('an').textContent = 'Livebild anhalten';
  while (live) {
    try {
      const img = await foto($('licht').value, $('groesse').value);
      if (!live) { URL.revokeObjectURL(img.src); break; }
      URL.revokeObjectURL($('live').src); $('live').src = img.src; $('live').hidden = false;
      const s = schaerfe(img); best = Math.max(best, s);
      $('wert').textContent = 'Schärfe ' + zahl(s); $('hoch').textContent = 'Höchster Wert ' + zahl(best);
    } catch (e) { live = false; melde(e.message); }
    await new Promise(r => setTimeout(r, 50));
  }
  $('an').textContent = 'Livebild starten';
}

async function serie() {
  const name = $('name').value.trim();
  if (!name) throw Error('Bitte zuerst eintragen, welcher IC unter der Kamera liegt.');
  $('bilder').querySelectorAll('img').forEach(i => URL.revokeObjectURL(i.src));
  $('bilder').replaceChildren(); $('urteil').hidden = true; $('oben').checked = $('seite').checked = false;
  let n = 0;
  try {
    for (const light in info.tries) {
      $('lauf').textContent = `Foto ${++n} von 10: ${light}`;
      const img = await foto(light, 'gross', name), f = node('figure');
      img.alt = light; img.tabIndex = 0;
      const auf = () => { $('gross').firstChild.src = img.src; $('gross').showModal(); };
      img.onclick = auf; img.onkeydown = e => { if (e.key === 'Enter') auf(); };
      f.append(img, node('figcaption', `${light}, Schärfe ${zahl(schaerfe(img))}`)); $('bilder').append(f);
    }
  } finally { $('lauf').textContent = ''; }
  $('urteil').dataset.name = name; $('urteil').hidden = false;
}

async function lesen() {
  const mm = +$('breite').value, number = +$('deckel').value, seen = {}, rows = $('gelesen');
  if (!(mm >= 50 && mm <= 300)) throw Error('Bildbreite bitte zwischen 50 und 300 mm.');
  rows.replaceChildren(); let n = 0;
  try {
    for (const light in info.tries) {
      $('lauf2').textContent = `${++n} von 10: ${light}`;
      const img = await foto(light, 'gross', 'Deckel ' + number), r = await hole('/kopf', ausschnitt(img, mm));
      URL.revokeObjectURL(img.src);
      seen[light] = r.state === 'ok' ? r.number : 0;
      const [cls, mark, text] = !seen[light] ? ['teil', '–', r.state === 'kein' ? 'kein Code gesehen' : 'unlesbar'] : seen[light] === number ? ['ok', '✓', 'richtig: ' + number] : ['defekt', '✗', 'verwechselt mit ' + seen[light]];
      const tr = node('tr'); tr.append(node('td', mark, cls), node('td', light), node('td', text, cls)); rows.append(tr);
    }
  } finally { $('lauf2').textContent = ''; }
  zeige(await hole('/deckel', {number, seen}));
}

function zeige(list) {
  const box = $('ergebnis'); box.replaceChildren();
  if (!list.length) box.append(node('p', 'Noch nichts gemerkt.', 'leise'));
  for (const c of list) {
    box.append(node('h2', c.title));
    for (const [cls, title, text] of c.rows) { const p = node('div', null, 'urteil ' + cls); p.append(node('i', {ok: '✓', defekt: '✗'}[cls] || '–'), node('span', title)); box.append(p, node('p', text, 'leise')); }
  }
}

// ---- Kontakttest ----
let kontakt = false;                                 // läuft, sobald die leere Platine gemessen ist

async function schritt(was) {
  const r = await hole('/kontakt', {do: was, place: $('platz').value, legs: +$('beine').value}), p = node('div', null, 'urteil ' + r.signal);
  p.append(node('i', {ok: '✓', defekt: '✗'}[r.signal] || '–'), node('span', r.text)); $('kurteil').replaceChildren(p);
  if (r.results) zeige(r.results);
  if (was === 'leer') kontakt = true;
}

/** Schaut laufend nach, ob das Bauteil herausgenommen wurde. Ruht, solange etwas anderes läuft */
async function wache() {
  if (kontakt && !busy && !live && !document.hidden) {
    try {
      const s = await hole('/kontakt', {do: 'stand'});
      $('kstand').textContent = !s.ready ? 'Bitte herausnehmen.' : s.empty ? 'Leer. Bauteil einlegen, Deckel auf, prüfen.' : 'Bauteil liegt. Prüfen.';
    } catch (e) { kontakt = false; $('kstand').textContent = 'Angehalten. Bitte die Platine neu leer messen.'; melde(e.message); }
  }
  setTimeout(wache, 400);
}

const beine = () => { $('beine').value = info.places[$('platz').value]; };
$('platz').onchange = () => { beine(); $('kurteil').replaceChildren(); };
for (const was of ['leer', 'lernen', 'pruefen', 'streichen']) $(was).onclick = () => arbeite(() => schritt(was));
$('liegt').onchange = () => arbeite(() => hole('/nachbau', {place: $('liegt').checked ? $('platz').value : null}));
document.addEventListener('keydown', e => {          // Leertaste, außer man bedient gerade etwas anderes
  if (e.key === ' ' && kontakt && !e.repeat && !e.target.closest('input,select,button,img,dialog')) { e.preventDefault(); $('pruefen').click(); }
});

$('an').onclick = livebild;
$('licht').onchange = $('hell').onchange = $('groesse').onchange = () => { best = 0; };
$('fokus').onclick = () => arbeite(async () => { await hole('/fokus', {}); $('hoch').textContent = 'Autofokus: scharf gestellt'; });
$('serie').onclick = () => arbeite(serie);
$('lesen').onclick = () => arbeite(lesen);
$('merken').onclick = () => arbeite(async () => { zeige(await hole('/aufdruck', {name: $('urteil').dataset.name, top: $('oben').checked, side: $('seite').checked})); $('urteil').hidden = true; $('name').value = ''; $('name').focus(); });
$('gross').onclick = () => $('gross').close();

(async () => {
  try {
    info = await hole('/info');
    $('probe').hidden = !info.trial; $('breite').value = info.width;
    $('licht').append(...Object.keys(info.tries).map(t => new Option(t, t)), new Option('aus', ''));
    $('deckel').append(...Object.entries(info.heads).map(([n, t]) => new Option(`${n}: ${t}`, n)));
    $('platz').append(...Object.keys(info.places).map(p => new Option(p, p))); beine(); $('nachbau').hidden = !info.trial; wache();
    $('stand').textContent = info.camera ? 'Kamera ' + info.camera : 'kein Board';
    melde(info.problem && info.problem + ' Danach die Seite neu laden.');
    zeige(await hole('/ergebnis'));
  } catch (e) { melde(e.message); }
})();
