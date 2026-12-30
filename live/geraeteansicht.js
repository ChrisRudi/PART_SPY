// Geräteansicht: was am Gerät zu sehen ist. Zeichnet genau die Befehle, die das Display bekommt, mit derselben Schrift wie firmware/partspy/anzeige.h
const PALETTE = [[16, 20, 28], [255, 255, 255], [20, 140, 70], [230, 170, 0], [200, 40, 40], [40, 90, 170], [130, 140, 155], [44, 52, 68], [255, 140, 60], [90, 200, 230]];
const [GRUND, WEISS, GRUEN, GELB, ROT, BLAU] = PALETTE, ZEILEN = 8, SPALTEN = 26, BREIT = 320, HOCH = 240, BUCHSTABE_B = 12, BUCHSTABE_H = 24;
let schrift = null;

class Display {
  constructor(canvas) { this.c = canvas.getContext('2d'); this.bild = this.c.createImageData(BREIT, HOCH); this.leer(); }
  leer() { this.flaeche(0, 0, BREIT, HOCH, GRUND); }
  punkt(x, y, f) { if (x < 0 || y < 0 || x >= BREIT || y >= HOCH) return; const i = 4 * (y * BREIT + x), d = this.bild.data; d[i] = f[0]; d[i + 1] = f[1]; d[i + 2] = f[2]; d[i + 3] = 255; }
  flaeche(x, y, b, h, f) { for (let j = 0; j < h; j++) for (let i = 0; i < b; i++) this.punkt(x + i, y + j, f); }
  text(x, y, t, vorn, hinten, spalten) {                // füllt den Rest der Zeile mit dem Hintergrund
    const s = [...t];
    for (let k = 0; k < spalten; k++) {
      let n = k < s.length ? schrift.zeichen.indexOf(s[k]) : 0; if (n < 0) n = schrift.zeichen.indexOf('?');
      for (let j = 0; j < BUCHSTABE_H; j++) { const reihe = parseInt(schrift.reihen[n].substr(j * 3, 3), 16); for (let i = 0; i < BUCHSTABE_B; i++) this.punkt(x + k * BUCHSTABE_B + i, y + j, reihe >> 11 - i & 1 ? vorn : hinten); }
    }
  }
  strecke(x, y, x2, y2, f) {
    const dx = Math.abs(x2 - x), dy = Math.abs(y2 - y), sx = x < x2 ? 1 : -1, sy = y < y2 ? 1 : -1, flach = dx >= dy, lang = flach ? dx : dy, kurz = flach ? dy : dx;
    let rest = lang >> 1;
    for (let i = 0; i <= lang; i++) {
      this.punkt(x, y, f); flach ? this.punkt(x, y + 1, f) : this.punkt(x + 1, y, f);
      flach ? x += sx : y += sy; rest -= kurz;
      if (rest < 0) { rest += lang; flach ? y += sy : x += sx; }
    }
  }
  anzeige(p) {
    const [signal, titel = '', ...zeilen] = p.split('|'), balken = {ok: GRUEN, teil: GELB, defekt: ROT}[signal] || BLAU, vorn = signal === 'teil' ? [0, 0, 0] : WEISS;
    this.leer(); this.flaeche(0, 0, BREIT, 36, balken);
    this.text(4, 6, {ok: '✓', teil: '!', defekt: '✗'}[signal] || '→', vorn, balken, 1);
    this.text(28, 6, titel, vorn, balken, 24);
    for (let i = 0; i < ZEILEN; i++) this.text(4, 42 + i * BUCHSTABE_H, zeilen[i] || '', WEISS, GRUND, SPALTEN);
  }
  qr(p) {
    const [, zahl, hex, unten = ''] = /^(\d+) (\S+) ?(.*)$/.exec(p), n = +zahl, f = Math.floor(200 / (n + 4)), rand = Math.floor((200 - n * f) / 2);
    this.leer(); this.flaeche(60, 4, 200, 200, WEISS);
    for (let k = 0; k < n * n; k++) if (parseInt(hex[k >> 2], 16) >> 3 - k % 4 & 1) this.flaeche(60 + rand + k % n * f, 4 + rand + Math.floor(k / n) * f, f, f, [0, 0, 0]);
    this.text(4, 210, unten, WEISS, GRUND, SPALTEN);
  }
  liste(p) {
    for (const teil of p.split('|')) {
      const [art, f, ...z] = teil.split(' '), farbe = PALETTE[f], n = z.map(Number);
      if (art === 'F') this.flaeche(...n.slice(0, 4), farbe);
      if (art === 'L') for (let i = 2; i < n.length; i += 2) this.strecke(n[i - 2], n[i - 1], n[i], n[i + 1], farbe);
      if (art === 'T') { const t = z.slice(3).join(' '); this.text(n[1], n[2], t, farbe, PALETTE[n[0]], [...t].length); }
    }
  }
  zeige(befehle) {
    for (const b of befehle) { const at = b.indexOf(' '), rest = b.slice(at + 1); ({anzeige: () => this.anzeige(rest), qr: () => this.qr(rest), bild: () => this.liste(rest)})[b.slice(0, at)]?.(); }
    this.c.putImageData(this.bild, 0, 0);
  }
}
const worte = befehle => befehle.flatMap(b => b.startsWith('anzeige ') ? b.slice(8).split('|').slice(1).filter(Boolean) : b.startsWith('bild ') ? b.slice(5).split('|').filter(t => /^T \d 0 /.test(t)).map(t => t.split(' ').slice(5).join(' ')) : b.startsWith('qr ') ? ['QR-Code', b.split(' ').slice(3).join(' ')] : []).join('. ');   // für Vorleseprogramme

// ---- Umschalter „Gerät | PC“ ----
let ansicht = 'pc', geraetTakt = null, geraetNr = -1;
const TASTE_LANG = 1000;                                // ms, wie in platine.h
function waehleAnsicht(neu, merken = true) {
  ansicht = info?.geraet && info.teacher ? neu : 'pc';
  if (merken) store('ansicht', neu);
  document.body.classList.toggle('nurgeraet', ansicht === 'geraet');
  for (const b of $('ansicht').children) b.setAttribute('aria-pressed', b.dataset.ansicht === ansicht);
  clearInterval(geraetTakt); $('geraetseite').hidden = ansicht !== 'geraet';
  if (ansicht === 'geraet') geraetSeite(); else route();
}
function ansichtStart() {
  if (!info.geraet || !info.teacher) return false;
  $('ansicht').hidden = false;
  for (const b of $('ansicht').children) b.onclick = () => waehleAnsicht(b.dataset.ansicht);
  const spricht = () => ask('/sprache', {method: 'POST', body: JSON.stringify({englisch: sprache === 'en'})});      // das Display folgt der Oberfläche
  new MutationObserver(spricht).observe(document.documentElement, {attributes: true, attributeFilter: ['lang']}); spricht();
  waehleAnsicht(location.hash.length > 2 ? 'pc' : store('ansicht') || 'pc', false);
  return true;
}
async function geraetSeite() {
  const n = info.geraet.nachbau, felder = Array.from({length: 8}, (_, i) => { const w = a => a * Math.PI / 4 - Math.PI / 8, p = a => `${(60 + 46 * Math.cos(w(a))).toFixed(1)} ${(60 + 46 * Math.sin(w(a))).toFixed(1)}`; return `<path data-led="${i}" d="M${p(i + .06)}A46 46 0 0 1 ${p(i + .94)}"/>`; }).join('');
  $('geraetseite').innerHTML = `<h1>Bauteil einlegen, Taste drücken, Ergebnis ablesen</h1>
${n ? `<label class="einlegen">Im Sockel liegt (nachgerechnet)<select id="gteil">${options(Object.fromEntries(n.map(x => [x, x])), store('nachbau') || n[0])}</select></label>` : ''}
<div class="gehaeuse"><svg id="ring" viewBox="0 0 120 120" role="img" aria-label="Signallicht am Kamerakopf"><circle cx="60" cy="60" r="57"/>${felder}<circle class="linse" cx="60" cy="60" r="15"/></svg>
<canvas id="gdisplay" width="320" height="240" role="img" translate="no"></canvas>
<button id="gtaste" aria-label="Taste am Gerät: kurz drücken misst, lang drücken zeigt den QR-Code"${n ? '' : ' disabled'}></button></div>
<p id="gsatz" role="status"></p>
<p class="leise">${n ? 'Kurz drücken misst. Eine Sekunde drücken zeigt den QR-Code fürs Handy.' : 'Hier siehst du das Display des echten Geräts. Gedrückt wird die Taste am Gerät.'} Kurven zum Einstellen, Decoder und Unterricht gibt es unter „PC“.</p>`;
  schrift ||= await (await fetch('/schrift.json')).json();
  if (!$('gdisplay')) return;
  const d = new Display($('gdisplay')); geraetNr = -1;
  const legen = () => { store('nachbau', $('gteil').value); return ask('/einlegen', {method: 'POST', body: JSON.stringify({teil: $('gteil').value})}); };
  if (n) { $('gteil').onchange = legen; legen(); tasteAm($('gtaste'), lang => ask('/nachbautaste', {method: 'POST', body: JSON.stringify({lang})})); }
  let fragt = false;
  const frage = async () => {
    if (fragt || !$('gdisplay')) return;
    fragt = true;
    try {
      const v = await (await ask('/geraet')).json();
      if (v.nr !== undefined && v.nr !== geraetNr && $('gdisplay')) {
        geraetNr = v.nr; d.zeige(v.zeigt); $('gdisplay').setAttribute('aria-label', 'Display: ' + worte(v.zeigt));
        const [maske, weiss, farbe] = v.licht, rgb = [0, 2, 4].map(i => parseInt(farbe.substr(i, 2), 16)), hell = Math.max(...rgb), an = weiss ? '#fff' : hell ? `rgb(${rgb.map(x => Math.round(x * 255 / hell))})` : '';
        for (const p of $('ring').querySelectorAll('[data-led]')) p.style.stroke = maske >> p.dataset.led & 1 ? an : '';
        $('gsatz').textContent = v.wartet ? 'Das Gerät wartet auf die Taste.' : '';
      }
    } catch { /* der nächste Versuch kommt gleich */ }
    fragt = false;
  };
  clearInterval(geraetTakt); geraetTakt = setInterval(frage, 250); frage();
}
function tasteAm(b, los) {                              // los(lang): wie am Gerät zählt kurz beim Loslassen, lang nach einer Sekunde
  let timer = null;
  const runter = () => { if (timer) return; b.classList.add('unten'); timer = setTimeout(() => { timer = 'lang'; los(true); }, TASTE_LANG); };
  const hoch = gilt => { const war = timer; timer = null; b.classList.remove('unten'); if (!war || war === 'lang') return; clearTimeout(war); if (gilt) los(false); };
  b.onpointerdown = e => { if (e.button === 0) { b.setPointerCapture(e.pointerId); runter(); } }; b.onpointerup = () => hoch(true); b.onpointercancel = b.onblur = () => hoch(false);
  b.oncontextmenu = e => e.preventDefault();
  b.onkeydown = e => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); if (!e.repeat) runter(); } }; b.onkeyup = e => { if (e.key === ' ' || e.key === 'Enter') hoch(true); };
}
