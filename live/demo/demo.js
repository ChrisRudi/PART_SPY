// Demo: Anfragen gehen nicht an einen Server, sondern an arbeiter.js. Der Rest der Oberfläche ist unverändert
{
  try { localStorage.getItem('sprache') || localStorage.setItem('sprache', 'en'); localStorage.getItem('ansicht') || localStorage.setItem('ansicht', 'geraet'); localStorage.getItem('nachbau') || localStorage.setItem('nachbau', 'Transistor NPN an 5, 6, 7'); } catch {}
  const arbeiter = new Worker('arbeiter.js'), wartet = new Map(), echtesFetch = window.fetch.bind(window);
  let nummer = 0, stand = null, hoerer = null, geraet = '{}';
  const hinweis = text => { document.getElementById('demohinweis').textContent = text; };
  arbeiter.onmessage = ({data: d}) => {
    if (d.geraet) geraet = d.geraet;
    else if (d.stand) { stand = d.stand; hoerer?.onmessage?.({data: stand}); }
    else if (d.bereit) hinweis('Alle Werte sind berechnet, hier wird nichts gemessen.');
    else if (d.kaputt) hinweis('Die Demo ließ sich nicht starten. Bitte die Seite neu laden.');
    else { wartet.get(d.id)?.(new Response(d.inhalt, {status: d.status, headers: {'Content-Type': d.art}})); wartet.delete(d.id); }
  };
  arbeiter.onerror = () => hinweis('Die Demo ließ sich nicht starten. Bitte die Seite neu laden.');
  window.fetch = (url, o = {}) => {
    if (typeof url !== 'string' || !url.startsWith('/')) return echtesFetch(url, o);
    if (/^\/(englisch|belegung|schrift)\.json$/.test(url)) return echtesFetch(url.slice(1));
    if (url === '/geraet') return Promise.resolve(new Response(geraet));      // auch während das Programm rechnet
    return new Promise(fertig => { wartet.set(++nummer, fertig); arbeiter.postMessage({id: nummer, method: o.method || 'GET', path: url, body: o.body || ''}); });
  };
  window.EventSource = class { constructor() { hoerer = this; if (stand) setTimeout(() => this.onmessage?.({data: stand})); } close() {} };
}
