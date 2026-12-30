// Das Gerät ohne Hardware: Die echten Messprogramme laufen in MicroPython, die echte gepackte Seite kommt über das Netz.
// Nachgemacht sind nur die Platine (live/nachbau.py) und der Webserver aus partspy/netz.h, mit denselben Adressen und Antworten.
// Aufruf durch test_geraet.py: node test_geraet.mjs MICROPYTHON.mjs ORDNER PORT
import {createServer} from 'node:http';
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const [, , wo, ordner, port] = process.argv;
const {loadMicroPython} = await import(pathToFileURL(wo));
const mp = await loadMicroPython({heapsize: 6e6, linebuffer: true});
const texte = {}, auftraege = new Map(), zahl = {stand: 0, neu: 0};
const n = {art: 'aus', grund: '', name: '', adresse: '', code: '', eigen: 'PART_SPY 1A2B', kennwort: ''};
let nr = 0, id = 0, schluessel = null, gemerkt = '', falsch = 0;
const geh = (art, mehr = {}) => Object.assign(n, {art, grund: '', kennwort: '', adresse: '', code: ''}, mehr);
const da = name => geh('da', {name, adresse: `http://localhost:${port}/`});
globalThis.partspy_js = {
  net(was) {
    if (was === 'auftrag') { for (const [k, a] of auftraege) if (!a.nimmt) { a.nimmt = true; return JSON.stringify({id: k, was: a.was, an: a.an}); } return ''; }
    if (was === 'code') Object.assign(n, {code: String(Math.floor(Math.random() * 1e6)).padStart(6, '0')}), falsch = 0;
    if (was === 'zu') { n.code = ''; if (n.art === 'einrichten') gemerkt ? da(gemerkt) : geh('aus', {name: ''}); }
    if (was === 'einrichten') geh('einrichten', {kennwort: '12345678'});
    if (was === 'vergessen') gemerkt = '', geh('aus', {name: ''});
    return JSON.stringify(n);
  },
  publish(name, text) {
    if (name === 'fertig') { const [, k, code, rest] = /^(\d+) (\d+) ([^]*)$/.exec(text); Object.assign(auftraege.get(+k), {code: +code, text: rest}); } else texte[name] = {text, nr: ++nr};
  },
  ticks: () => Math.round(performance.now())
};
for (const [name, text] of Object.entries(JSON.parse(readFileSync(ordner + '/programm.json', 'utf8')))) mp.FS.writeFile('/' + name, text);
const python = s => { try { return mp.runPython(s); } catch (e) { console.log(String(e.message)); process.exit(1); } };
python("import sys; sys.path.insert(0, '/'); import allein, partspy; allein.start()");
const alleWege = () => ({anzeige: texte.geraet ? JSON.parse(texte.geraet.text) : null, netz: n, zahl, stand: (texte.stand?.text || '').length});

createServer(async (q, r) => {
  let body = ''; for await (const x of q) body += x;
  const [pfad, frage = ''] = q.url.split('?'), gib = (code, text = '', art = 'application/json; charset=utf-8', mehr = {}) => { r.writeHead(code, {'Content-Type': art, 'Cache-Control': 'no-store', Connection: 'close', ...mehr}); r.end(text); };
  const er = schluessel && q.headers['x-zugang'] === schluessel, einrichten = n.art === 'einrichten' || n.art === 'verbinde';
  if (pfad.startsWith('/pruefer/')) {                   // nur für den Test: Taste, Bauteil, WLAN
    const was = pfad.slice(9);
    if (was === 'taste') python(`partspy.board.press(${JSON.stringify(body)})`);
    if (was === 'teil') python(`partspy.lege(${JSON.stringify(body)})`);
    if (was === 'schlechtesNetz') { geh('verbinde', {name: body}); setTimeout(() => geh('einrichten', {kennwort: '12345678', grund: 'Kennwort falsch?'}), 600); }
    return gib(200, JSON.stringify(alleWege()));
  }
  if (pfad === '/netz') return gib(200, JSON.stringify({art: n.art, grund: n.grund, adresse: n.adresse, sucht: false, netze: [{name: 'Werkstatt', art: 'kennwort'}, {name: 'Gäste "frei"', art: 'offen'}, {name: 'Schule', art: 'benutzer'}]}));
  if (q.method === 'POST') {
    if (einrichten) {
      if (pfad === '/verbinden') { const [name, wort, person] = body.split('\n'); geh('verbinde', {name}); if (name === 'Schule' && (person !== 'geraet' || wort !== 'kurz')) setTimeout(() => geh('einrichten', {kennwort: '12345678', grund: 'Zugangsdaten falsch?'}), 600); else setTimeout(() => { gemerkt = name; da(name); }, 3000); }
      return gib(200, '{}');
    }
    if (pfad === '/anmelden') {
      if (!n.code || body !== n.code) { if (++falsch >= 5) n.code = ''; return gib(403, '{}'); }
      n.code = ''; schluessel = crypto.randomUUID(); return gib(200, JSON.stringify({token: schluessel}));
    }
    if (!pfad.startsWith('/auftrag/')) return gib(404, '{}');
    if (!er) return gib(403, '{}');
    auftraege.set(++id, {was: pfad.slice(9), an: body}); return gib(202, JSON.stringify({id}));
  }
  if (einrichten) return gib(200, readFileSync(ordner + '/einrichten.gz'), 'text/html; charset=utf-8', {'Content-Encoding': 'gzip'});
  if (pfad === '/') return gib(200, readFileSync(ordner + '/haupt.gz'), 'text/html; charset=utf-8', {'Content-Encoding': 'gzip'});
  if (pfad === '/stand') {
    zahl.stand++; const s = texte.stand, marke = 'test-' + s.nr, mehr = {'X-Takt': '400', 'X-Stand': marke};
    if (frage === marke) return gib(204, '', 'application/json', mehr);
    zahl.neu++; return gib(200, s.text, undefined, mehr);
  }
  if (pfad === '/info') return gib(200, `{"teacher":${!!er},"here":false,"wlan":"geraet","address":${JSON.stringify(n.adresse)},"netz":${JSON.stringify(n.name)},` + texte.info.text.slice(1));
  if (pfad === '/qr.svg') return texte['qr.svg']?.text ? gib(200, texte['qr.svg'].text, 'image/svg+xml') : gib(404, '{}');
  if (!/^\/(geraet$|bild$|auftrag\/)/.test(pfad)) return gib(404, '{}');
  if (!er) return gib(403, '{}');
  if (pfad === '/geraet') return gib(200, texte.geraet.text);
  if (pfad === '/bild') return gib(200, '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240"><path fill="#888" d="M0 0h320v240H0z"/></svg>', 'image/svg+xml');
  const a = auftraege.get(+pfad.slice(9));
  return !a ? gib(404, '{}') : a.code ? gib(a.code, a.text) : gib(202, '{}');
}).listen(+port, '127.0.0.1', () => console.log('bereit'));
let neu = true;
setInterval(() => { python(`allein.schritt(${neu ? 'True' : 'False'})`); neu = false; }, 40);
