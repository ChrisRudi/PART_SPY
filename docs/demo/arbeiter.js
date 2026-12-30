// Demo: Das Python-Programm läuft hier im Hintergrund, mit Pyodide im Browser
const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.29.0/full/';
let py = null, warten = null;                           // warten: Messung mit hoher Spannung, bis die Taste kommt
const offen = [];

const schicke = (id, status, art, inhalt) => postMessage({id, status, art, inhalt});
function rechne({id, method, path, body}) {
  const r = py.answer(method, path, body), [status, art, inhalt] = r.toJs(); r.destroy();
  schicke(id, status, art, inhalt);
}
function neues() { const s = py.news(); if (s) postMessage({stand: s}); }
function nimm(m) {
  try {
    if (m.path === '/messen' && warten) return schicke(m.id, 409, 'application/json', py.BUSY);
    if (m.path === '/messen' && py.needs_button(m.body)) { warten = {...m, bis: Date.now() + py.WAIT * 1000}; py.announce(m.body); return; }
    rechne(m);
    if (m.path === '/nachbautaste' && warten && !m.body.includes('lang')) { const w = warten; warten = null; py.waited(); rechne(w); }
    neues();
  } catch (e) { console.error(e); schicke(m.id, 500, 'application/json', '{}'); }
}
onmessage = e => { if (py) nimm(e.data); else offen.push(e.data); };

(async () => {
  try {
    importScripts(PYODIDE + 'pyodide.js');
    const hole = async name => { const r = await fetch(name); if (!r.ok) throw Error(name); return r.text(); };
    const [pyodide, programm, worte, belegung] = await Promise.all([loadPyodide({indexURL: PYODIDE}), hole('programm.json'), hole('englisch.json'), hole('belegung.json')]);
    for (const ordner of ['/part_spy', '/part_spy/live', '/part_spy/versuch', '/part_spy/koepfe', '/part_spy/koepfe/smd']) pyodide.FS.mkdir(ordner);
    for (const [name, text] of Object.entries({...JSON.parse(programm), 'live/englisch.json': worte, 'koepfe/smd/belegung.json': belegung})) pyodide.FS.writeFile('/part_spy/' + name, text);
    pyodide.runPython("import sys; sys.path.insert(0, '/part_spy/live')");
    py = pyodide.pyimport('antwort');
    py.watch(s => postMessage({geraet: s}));
    postMessage({bereit: true});
    offen.splice(0).forEach(nimm); neues();
    setInterval(() => {
      if (warten && Date.now() > warten.bis) { schicke(warten.id, 409, 'application/json', py.LATE); warten = null; py.waited(); neues(); }
      if (!warten) { py.tick(); neues(); }
    }, 250);
  } catch (e) { console.error(e); postMessage({kaputt: String(e.message || e)}); }
})();
