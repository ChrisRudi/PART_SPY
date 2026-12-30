// Englisch: Die Seiten und der Server schreiben Deutsch, hier wird das Fertige übersetzt. Wörter stehen in englisch.json
// Im Schlüssel steht # für jede Zahl und § für jedes Kürzel mit Ziffern, etwa 74HC00. Findet sich ein ganzer Satz nicht, werden seine Teile einzeln gesucht
let ENGLISCH = null, sprache = 'de';
const FEHLT = new Set(), MERKE = new WeakMap(), ATTRIBUTE = ['aria-label', 'alt', 'title', 'placeholder'];
const ZAHL = /(?:(?<![\p{L}\d])|(?<=\bGP|\bGPIO))\d+(?:[.,]\d+)*(?![A-Za-z\d])/gu, TRENNER = [' | ', '. ', '; ', ' · ', ': ', ', ', ' / ', ' + ', ' = ', ' oder ', ' und ', ' bei ', ' bis '];
const KURZ = /[\p{L}\d]*\d[\p{L}\d]*/gu;
const EINHEIT = /^(V|mV|µV|kV|A|mA|µA|nA|W|mW|µW|π|k|M|Ω|kΩ|MΩ|mΩ|F|pF|nF|µF|mF|H|nH|µH|mH|mm|ns|Hz|kHz|MHz|s|ms|µs|°C|C|K|x|e|g|b|c|d|a|f|Pin|Pico|Code|LED|LEDs|Typ)$/;
const zahlEn = z => /^\d{1,3}(\.\d{3}){1,2}(,\d+)?$/.test(z) || /^\d+,\d+$/.test(z) ? z.replace(/[.,]/g, c => c === '.' ? ',' : '.') : z;
const neutral = t => (t.match(/[\p{L}\d]+/gu) || []).every(w => EINHEIT.test(w) || /\d/.test(w) || !/\p{Ll}/u.test(w));
function suche(t) {
  const zahlen = t.match(ZAHL) || [], ohne = t.replace(ZAHL, '#'), kurz = ohne.match(KURZ) || [];
  for (const key of [ohne, ohne.replace(KURZ, '§')]) if (Object.hasOwn(ENGLISCH, key)) { let i = 0, k = 0; return ENGLISCH[key].replace(/#|§/g, z => z === '#' ? zahlEn(zahlen[i++]) : kurz[k++]); }
  for (const s of TRENNER) {
    if (!t.includes(s)) continue;
    const teile = t.split(s).map(suche);
    if (teile.every(x => x !== null)) return teile.join({' oder ': ' or ', ' und ': ' and ', ' bei ': ' at ', ' bis ': ' to '}[s] || s);
  }
  if (neutral(t)) return t.replace(ZAHL, zahlEn);
  return null;
}
function T(text) {
  if (!ENGLISCH || sprache === 'de') return text;
  const [, vor, kern, nach] = /^(\s*)([^]*?)(\s*)$/.exec(String(text)), t = kern.replace(/\u00ad/g, '').replace(/\s+/g, ' ');
  if (!t) return text;
  const en = suche(t);
  if (en === null) { FEHLT.add(t.replace(ZAHL, '#')); return text; }
  return vor + en + nach;
}
function uebersetze(wurzel) {
  const stelle = (o, name, jetzt, setze) => {
    const alt = MERKE.get(o) || {}, m = alt[name], de = m && jetzt === m.en ? m.de : jetzt, soll = T(de);
    alt[name] = {de, en: soll}; MERKE.set(o, alt);
    if (soll !== jetzt) setze(soll);
  };
  const knoten = n => {
    if (n.nodeType === 3) { if (!n.parentElement?.closest('script,style,code,[translate=no]')) stelle(n, 'text', n.data, v => { n.data = v; }); return; }
    if (n.nodeType !== 1 && n.nodeType !== 9) return;
    if (n.nodeType === 1 && n.getAttribute('translate') !== 'no') for (const a of ATTRIBUTE) if (n.hasAttribute(a)) stelle(n, a, n.getAttribute(a), v => n.setAttribute(a, v));
    for (const k of n.childNodes) knoten(k);
  };
  knoten(wurzel);
}
async function sprich(neu) {
  if (neu === 'en') ENGLISCH ||= await (await fetch('/englisch.json')).json();
  sprache = neu; document.documentElement.lang = neu;
  document.getElementById('sprache').textContent = neu === 'de' ? 'EN' : 'DE';
  uebersetze(document);
  if (typeof draw === 'function') draw();
}
{
  const c = CanvasRenderingContext2D.prototype;
  for (const f of ['fillText', 'strokeText']) { const alt = c[f]; c[f] = function (t, ...rest) { return alt.call(this, T(String(t)), ...rest); }; }
  new MutationObserver(list => { if (sprache !== 'de') for (const m of list) m.type === 'childList' ? m.addedNodes.forEach(uebersetze) : m.type === 'characterData' ? uebersetze(m.target) : uebersetze(m.target); })
    .observe(document.documentElement, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRIBUTE});
  let wahl = null; try { wahl = localStorage.getItem('sprache'); } catch {}
  wahl ||= navigator.language.startsWith('de') ? 'de' : 'en';
  document.getElementById('sprache').onclick = () => { const neu = sprache === 'de' ? 'en' : 'de'; try { localStorage.setItem('sprache', neu); } catch {} sprich(neu); };
  if (wahl === 'en') sprich('en');
}
