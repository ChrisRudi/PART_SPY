// Werkzeug „Messen“: nur da, wenn das Programm mit --geraet (echte Platine) oder --nachbau läuft. Alles andere bleibt Simulation
const MESSEN = ['messen', 'Messen', 'Bauteil im Sockel mit dem Gerät messen', '<path d="M4 18a8 8 0 1 1 16 0M12 18l4-7"/><circle cx="12" cy="18" r="1.4"/>', [
  ['auto', 'Automatisch', {malen: () => messenSeite('auto', '<p>Bauteil einlegen und messen, oder die Taste am Gerät kurz drücken.</p>', () => ({}))}],
  ['zwei', 'Zwei Kontakte', {malen: () => messenSeite('zwei', `<div class="zeile">${kontaktWahl('a', 'Bein 1', 1)}${kontaktWahl('b', 'Bein 2', 2)}<label>Frequenz<select id="mfrequenz"><option value="">automatisch</option>${[20, 50, 100, 200, 500, 1000, 2000].map(f => `<option value="${f}">${f} Hz</option>`).join('')}<option value="alle">alle vergleichen</option></select></label><label>Messbereich<select id="mbereich"><option value="">automatisch</option><option value="1">100 Ω</option><option value="2">3,3 kΩ</option><option value="3">100 kΩ</option></select></label></div><p class="leise">Auch für kleine Kondensatoren unter 10 nF, die „Automatisch“ nicht findet.</p>`,
    () => ({a: +$('ka').value, b: +$('kb').value, bereich: +$('mbereich').value || null, frequenz: $('mfrequenz').value === 'alle' ? 'alle' : +$('mfrequenz').value || null}))}],
  ['logik', 'Logikchip', {malen: messenLogik}],
  ['hoch', 'Bis 36 V', {unter: [['diode', 'Z-Diode, Diac'], ['regler', 'Spannungsregler']], eigen: {
    diode: () => messenSeite('hoch', `${WARNUNG}<div class="zeile">${kontaktWahl('a', 'Bein 1', 1, info.geraet.hoch)}${kontaktWahl('b', 'Bein 2', 2)}</div>`, () => ({a: +$('ka').value, b: +$('kb').value})),
    regler: () => messenSeite('regler', `${WARNUNG}<div class="zeile">${kontaktWahl('a', 'Eingang', 1, info.geraet.hoch)}${kontaktWahl('b', 'Masse', 2, [2, 3])}${kontaktWahl('c', 'Ausgang', 3, info.geraet.hoch)}</div>`, () => ({a: +$('ka').value, b: +$('kb').value, c: +$('kc').value}))}}],
  ['versuche', 'Versuche', {unter: [['laden', 'Kondensator laden'], ['taster', 'Taster prellt'], ['relais', 'Relais'], ['warm', 'LED erwärmen'], ['koppler', 'Optokoppler'], ['paar', 'Transistorpaare']], eigen: {
    laden: () => messenSeite('laden', `<p>Lädt den Kondensator über einen Widerstand und entlädt ihn wieder. Geht mit etwa 22 nF bis 3000 µF. Beim Elko Plus an „Plus“.</p><div class="zeile">${kontaktWahl('a', 'Plus', 3)}${kontaktWahl('b', 'Minus', 5)}</div>`, zweiBeine),
    taster: () => messenSeite('taster', `<p>Nach „Messen“ den Taster innerhalb von 15 Sekunden drücken. Das Bild zeigt Finger, Kontakt und das entprellte Signal übereinander.</p><div class="zeile">${kontaktWahl('a', 'Bein 1', 5)}${kontaktWahl('b', 'Bein 2', 9)}<label>Wartezeit beim Entprellen<select id="mruhe">${options({1: '1 ms', 2: '2 ms', 5: '5 ms', 10: '10 ms', 20: '20 ms'}, '5')}</select></label></div>`, () => ({...zweiBeine(), ruhe: +$('mruhe').value})),
    relais: () => messenSeite('relais', '<p>Nur das Relais einlegen. Spule und Kontakte findet das Gerät selbst, dann schaltet es über 20-mal.</p><p class="leise">Für 5-V-Relais mit einer Spule ab 50 Ω. Die Spule muss an einem Kontakt mit Plus und einem mit Minus liegen, zum Beispiel 7 und 8.</p>', () => ({})),
    warm: () => messenSeite('warm', `<p>Lässt zehn Sekunden Strom durch die LED fließen. Je wärmer sie wird, desto kleiner ist ihre Flussspannung.</p><div class="zeile">${kontaktWahl('a', 'Bein 1', 7)}${kontaktWahl('b', 'Bein 2', 11)}<label>mV je Grad laut Datenblatt<input id="msteigung" type="number" min="0.1" max="10" step="0.1" placeholder="leer lassen, wenn unbekannt"></label></div>`, () => ({...zweiBeine(), steigung: +$('msteigung').value || null})),
    koppler: () => messenSeite('koppler', '<p>Misst, wie viel Strom am Ausgang ankommt, je nach Strom durch die LED.</p>', () => ({})),
    paar: () => { messenSeite('paar', '<p>Transistoren der gleichen Art nacheinander einlegen und messen. Das Programm merkt sie sich und nennt die zwei ähnlichsten.</p><label class="zeile"><input id="mneu" type="checkbox"> Liste leeren und neu anfangen</label>', () => { const neu = $('mneu').checked; $('mneu').checked = false; return {neu}; }); }}}],
  ['verbunden', 'Verbindungen', {malen: () => messenSeite('verbunden', '<p>Zeigt, welche Kontakte direkt verbunden sind. Gut für Kabel, Brücken und den Kontakttest der Deckel.</p>', () => ({}))}],
  ['nullen', 'Leitungen', {malen: () => messenSeite('nullen', `<p>Zwei Kontakte mit einem kurzen Draht verbinden und messen. Dieser Widerstand wird an diesen zwei Kontakten künftig abgezogen.</p><div class="zeile">${kontaktWahl('a', 'Kontakt', 1)}${kontaktWahl('b', 'Kontakt', 2)}</div>`, () => ({a: +$('ka').value, b: +$('kb').value}))}],
  ['selbsttest', 'Selbsttest', {malen: () => messenSeite('selbsttest', '<p>Sockel ganz leer machen. Der Test prüft Nullpunkt, Referenz, alle 32 Kontakte und alle Schalter. Danach gleicht er Messbereiche, Phase und den leeren Sockel ab.</p>', () => ({}))}],
  ['kamera', 'Kamera', {malen: messenKamera}],
  ['info', 'Info', {text: '<p><b>Version 0.1</b> misst Widerstand, Kondensator, Spule, Dioden, LED, Z-Diode, Transistor, MOSFET, JFET, empfindliche Thyristoren, Gleichrichter, Potentiometer, Spannungsregler und Logikchips.</p><p><b>Noch nicht mit dem Gerät:</b> USB-Tester, Module, Triac. Den Aufdruck liest noch kein Programm selbst, nur eine KI oder ein Mensch vom Bild. Die Werkzeuge dafür zeigen weiter die Simulation.</p><p><b>Vor dem ersten Bauteil:</b> Selbsttest mit leerem Sockel.</p>'}]]];
const WARNUNG = '<p><b>Hohe Spannung.</b> Nach „Messen“ 30 Sekunden Zeit, um die Taste am Gerät zu drücken. Dabei nichts im Sockel berühren.</p>';
const kontaktWahl = (id, name, pick, list = Array.from({length: 32}, (_, k) => k + 1)) => `<label>${name}<select id="k${id}">${options(Object.fromEntries(list.map(k => [k, 'Kontakt ' + k])), String(pick))}</select></label>`;
const zweiBeine = () => ({a: +$('ka').value, b: +$('kb').value});
const chipEcht = {typ: null, platz: null};
let misst = false, messFehler = '', letzterLauf = null;      // letzterLauf: Nummer der zuletzt gesehenen Messung
const eigene = () => !!info?.geraet && tool === MESSEN;

function messenSeite(art, felder, angaben) {
  const n = info.geraet.nachbau;
  $('inhalt').innerHTML = `${n ? `<div class="zeile"><label>Im Sockel liegt (nachgerechnet)<select id="nachbau">${options(Object.fromEntries(n.map(x => [x, x])), store('nachbau') || n[0])}</select></label><button class="knopf" id="ntaste">Taste am Gerät</button></div>` : ''}${felder}<button id="pruefen" class="klein">Messen</button><div id="ergebnis" role="status"></div>`;
  if (n) {
    const legen = () => { store('nachbau', $('nachbau').value); return ask('/einlegen', {method: 'POST', body: JSON.stringify({teil: $('nachbau').value})}); };
    $('nachbau').onchange = legen; legen();
    $('ntaste').onclick = () => ask('/nachbautaste', {method: 'POST', body: '{}'});
  }
  $('pruefen').onclick = async () => {
    misst = true; messFehler = ''; messenZeigen();
    try {
      const r = await ask('/messen', {method: 'POST', body: JSON.stringify({art, ...angaben()})});
      if (!r.ok) messFehler = (await r.json()).fehler || 'Das hat nicht geklappt';
    } catch { messFehler = 'Das Programm antwortet nicht'; }
    misst = false; messenZeigen();
  };
  messenZeigen();
}
function messenZeigen() {                               // letztes Ergebnis, auch wenn es von der Taste am Gerät kommt
  const box = $('ergebnis'), m = now?.messung;
  if (!box || !eigene() || tab[0] === 'kamera') return;
  $('pruefen').disabled = misst;
  const passt = m && (tab[0] === 'auto' || m.art === {zwei: 'zwei', logik: 'logik', hoch: sub?.[0] === 'regler' ? 'regler' : 'hoch', verbunden: 'verbunden', nullen: 'nullen', versuche: sub?.[0], selbsttest: 'selbsttest'}[tab[0]]);
  box.innerHTML = misst ? `<p>${tab[0] === 'hoch' ? 'Jetzt die Taste am Gerät drücken …' : 'Messe …'}</p>` : messFehler ? `${verdict('defekt', 'Nicht gemessen')}<p>${sicher(messFehler)}</p>` : passt ? echtHtml(m) + '<p><button class="knopf" id="pdf">Als PDF speichern</button></p>' : '<p class="leise">Noch nichts gemessen.</p>';
  if ($('pdf')) $('pdf').onclick = () => alsPdf(m);
  $('messung').hidden = !(passt && m.kurve && !misst && !messFehler);
  if (!$('messung').hidden) { $('felder').innerHTML = '';    // die Tabelle steht schon oben
    $('bauteil').hidden = $('bereich').hidden = $('code').hidden = $('allein').hidden = true; $('merken').hidden = false; draw(); }
}
function alsPdf(m) {                                    // ein Blatt zum aktuellen Bauteil. Das PDF macht der Browser, gespeichert wird sonst nichts
  const jetzt = new Date(), vorher = document.title, zeit = jetzt.toLocaleString('de', {dateStyle: 'medium', timeStyle: 'short'}), farbe = beinFarben(m);
  $('papier').innerHTML = `<h1>PART_SPY</h1><p>${zeit}</p>${info.geraet.nachbau ? '<p><b>Nachgerechnet, kein echtes Bauteil</b></p>' : ''}${ergebnis(m)}${(m.charts || []).map(diagramm).join('')}${Object.keys(farbe).length ? socket(farbe) : ''}`;
  uebersetze($('papier'));
  document.title = `PART_SPY ${T(m.title)} ${jetzt.toLocaleDateString('sv')}`;      // so schlägt der Browser den Dateinamen vor
  addEventListener('afterprint', () => { document.title = vorher; }, {once: true});
  print();
}
const beinFarben = m => Object.fromEntries(Object.entries(m.pins || {}).map(([k, n]) => [k, [(m.bad || []).includes(+k) ? 'var(--rot)' : 'var(--blau)', typeof n === 'number' ? 'Pin ' + n : n]]));
const echtHtml = m => {
  const farbe = beinFarben(m);
  return `${ergebnis(m)}${m.kurve ? '' : (m.charts || []).map(diagramm).join('')}${Object.keys(farbe).length ? socket(farbe) : ''}`;
};
function messenLogik() {
  chipEcht.typ ||= '74HC00';
  if (!info.places[chipEcht.typ].includes(chipEcht.platz)) chipEcht.platz = info.places[chipEcht.typ][0];
  const plaetze = Object.fromEntries(info.places[chipEcht.typ].map(p => [p, `Pin 1 in Kontakt ${p + 1}`]));
  messenSeite('logik', `<div class="zeile"><label>Typ<select id="mtyp">${options(info.chips, chipEcht.typ)}</select></label><label>Steckplatz<select id="mplatz">${options(plaetze, String(chipEcht.platz))}</select></label></div>`, () => ({typ: chipEcht.typ, platz: chipEcht.platz}));
  $('mtyp').onchange = e => { chipEcht.typ = e.target.value; messenLogik(); $('mtyp').focus(); };
  $('mplatz').onchange = e => { chipEcht.platz = +e.target.value; };
}
function messenKamera() {
  $('inhalt').innerHTML = `<div class="zeile"><label>Licht<select id="mlicht"><option value="255">Ring</option><option value="3840">Seite, alle vier</option><option value="4095">alles</option>${[0, 1, 2, 3].map(k => `<option value="${1 << 8 + k}">Seite, LED ${k + 1}</option>`).join('')}<option value="0">aus</option></select></label><label>Helligkeit<input id="mhell" type="range" min="0" max="160" value="80"></label><label>Bild<select id="mgross"><option value="klein">klein, schnell</option><option value="gross">groß</option></select></label></div><button id="pruefen" class="klein">Foto</button><div id="ergebnis" role="status"></div>`;
  $('messung').hidden = true;
  $('pruefen').onclick = async () => {
    const here = tab; $('pruefen').disabled = true; $('ergebnis').innerHTML = '<p>Foto …</p>';
    let html;
    try {
      const r = await ask(`/echtbild/${$('mgross').value}/${$('mlicht').value}/${$('mhell').value}`);
      html = r.ok ? `<img class="foto" alt="Foto vom Sockel" src="${URL.createObjectURL(await r.blob())}">` : `${verdict('defekt', 'Kein Foto')}<p>${sicher((await r.json()).fehler || '')}</p>`;
    } catch { html = verdict('defekt', 'Das Programm antwortet nicht'); }
    if (tab !== here) return;
    $('ergebnis').innerHTML = html; $('pruefen').disabled = false;
  };
}
function folgeTaste(m) {                                // Taste am Gerät gedrückt: Der PC zeigt dieses Ergebnis, egal welche Seite offen ist
  const neu = letzterLauf !== null && m?.taste && m.lauf !== letzterLauf;
  letzterLauf = m?.lauf || 0;
  if (!neu || !info?.teacher || !info.geraet) return;
  messFehler = '';
  if (ansicht !== 'geraet' && !(tool === MESSEN && tab[0] === m.art)) go('messen', m.art);
}
function nachMessung(state) {                           // nach jeder Nachricht vom Programm
  folgeTaste(state.messung);
  const m = state.messung, echt = eigene() || (!info?.teacher || !$('messung').hidden) && state.part === 'gemessen';
  const marke = document.querySelector('.marke');
  marke.textContent = !echt && !info?.allein ? 'Simulation' : info?.geraet?.nachbau || state.simulated && state.part === 'gemessen' ? 'Nachbau' : 'Gerät'; marke.classList.toggle('echt', marke.textContent === 'Gerät');
  if (eigene()) return messenZeigen();
  if (info && !info.teacher) {                          // Zuschauer: Ergebnisse ohne Kurve als Tabelle
    const ohne = m && !m.kurve;
    $('werkzeug').hidden = !ohne; $('messung').hidden = !!ohne;
    if (ohne) $('inhalt').innerHTML = echtHtml(m);
  }
}
