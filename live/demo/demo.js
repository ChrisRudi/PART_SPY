// Demo: Anfragen gehen nicht an einen Server, sondern an arbeiter.js. Der Rest der Oberfläche ist unverändert
{
  try { localStorage.getItem('sprache') || localStorage.setItem('sprache', 'en'); localStorage.getItem('ansicht') || localStorage.setItem('ansicht', 'geraet'); localStorage.getItem('nachbau') || localStorage.setItem('nachbau', 'Transistor NPN an 5, 6, 7'); } catch {}
  // Handyansicht und Beamer sind Gäste: Sie rechnen nicht selbst, sondern fragen das Fenster mit der Challenge. Das geht nur im selben Browser
  const gast = location.search === '?handy' || !!document.getElementById('plaetze'), ich = Math.random().toString(36).slice(2), funk = new BroadcastChannel('part_spy-demo');
  const arbeiter = gast ? {postMessage: m => funk.postMessage({...m, von: ich, wirt})} : new Worker('arbeiter.js'), wartet = new Map(), echtesFetch = window.fetch.bind(window);
  let wirt = null;                                        // zu diesem Fenster gehört der Gast
  let nummer = 0, stand = null, hoerer = null, geraet = '{}';
  const hinweis = text => { const e = document.getElementById('demohinweis') || document.getElementById('warte'); if (e) e.textContent = text; };
  const empfang = d => {
    if (d.geraet) geraet = d.geraet;
    else if (d.stand) { stand = d.stand; hoerer?.onmessage?.({data: stand}); }
    else if (d.bereit) hinweis('Alle Werte sind berechnet, hier wird nichts gemessen.');
    else if (d.kaputt) hinweis('Die Demo ließ sich nicht starten. Bitte die Seite neu laden.');
    else { wartet.get(d.id)?.(new Response(d.inhalt, {status: d.status, headers: {'Content-Type': d.art}})); wartet.delete(d.id); }
  };
  if (gast) {
    const ruf = () => funk.postMessage({hallo: ich});
    funk.onmessage = ({data: d}) => { if ((d.an === ich || d.alle && wirt) && (!wirt || d.wirt === wirt)) { if (d.stand) wirt ||= d.wirt; if (d.stand && !stand) hinweis('Dieses Fenster gehört zur Challenge im anderen Fenster.'); empfang(d); } };
    hinweis('Zuerst die Demo in einem anderen Fenster dieses Browsers öffnen und die Challenge starten.');
    ruf(); const immer = setInterval(() => stand ? clearInterval(immer) : ruf(), 1500);
  } else {
    arbeiter.onmessage = ({data: d}) => {
      if (typeof d.id === 'string') { const [an, id] = d.id.split(':'); return funk.postMessage({...d, an, id: +id, wirt: ich}); }      // Antwort für einen Gast
      if (d.stand || d.geraet) funk.postMessage({...d, alle: true, wirt: ich});
      empfang(d);
    };
    funk.onmessage = ({data: d}) => {
      if (d.hallo) { if (stand && JSON.parse(stand).spiel) funk.postMessage({an: d.hallo, stand, wirt: ich}); }
      else if (d.von && (!d.wirt || d.wirt === ich)) arbeiter.postMessage({id: d.von + ':' + d.id, method: d.method, path: d.path, body: d.body});
    };
  }
  arbeiter.onerror = () => hinweis('Die Demo ließ sich nicht starten. Bitte die Seite neu laden.');
  window.fetch = (url, o = {}) => {
    if (typeof url !== 'string' || !url.startsWith('/')) return echtesFetch(url, o);
    if (/^\/(englisch|belegung|schrift)\.json$/.test(url)) return echtesFetch(url.slice(1));
    if (url === '/beamer') return echtesFetch('beamer.html');
    if (url === '/geraet') return Promise.resolve(new Response(geraet));      // auch während das Programm rechnet
    return new Promise(fertig => { wartet.set(++nummer, fertig); arbeiter.postMessage({id: nummer, method: o.method || 'GET', path: url, body: o.body || ''}); });
  };
  window.EventSource = class { constructor() { hoerer = this; if (stand) setTimeout(() => this.onmessage?.({data: stand})); } close() {} };
}
