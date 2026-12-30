// Die Oberfläche kommt vom Gerät selbst: Statt einer Dauerverbindung je Handy fragt jedes kurz nach. So reichen die 16 Verbindungen des Prozessors für viele.
// Der Rest der Oberfläche ist unverändert aus live/
{
  const echt = window.fetch.bind(window), daten = JSON.parse(document.getElementById('daten').textContent), schlaf = ms => new Promise(r => setTimeout(r, ms));
  const hole = async (url, o = {}) => { const c = new AbortController(), t = setTimeout(() => c.abort(), 15000); try { return await echt(url, {...o, signal: c.signal}); } finally { clearTimeout(t); } };
  const auftrag = async (was, o) => {                   // abgeben, dann nachfragen, bis das Gerät fertig ist
    const r = await hole('/auftrag/' + was, {...o, method: 'POST'});
    if (r.status !== 202) return r;
    const {id} = await r.json();
    for (let fehlt = 0; ; await schlaf(300)) {
      try { const a = await hole('/auftrag/' + id, {headers: o.headers}); if (a.status !== 202) return a; fehlt = 0; } catch (e) { if (++fehlt > 9) throw e; }
    }
  };
  window.fetch = async (url, o = {}) => {
    if (typeof url !== 'string' || !url.startsWith('/')) return echt(url, o);
    const [, art, rest = ''] = /^\/([^/]*)\/?(.*)$/.exec(url);
    if (daten[art]) return new Response(JSON.stringify(daten[art]));
    if (['messen', 'set', 'sprache', 'wlan'].includes(art)) return auftrag(art, o);
    if (art === 'zeichen') return auftrag(art, {...o, body: decodeURIComponent(rest)});
    if (art === 'echtbild') { const r = await auftrag('foto', {...o, body: rest}); return r.ok ? hole('/bild', o) : r; }
    return hole(url, o);
  };
  window.EventSource = class {
    constructor() { this.frage(); }
    async frage() {
      for (let marke = '', weg = false; ;) {
        let takt = 1000;                                // wie oft, sagt das Gerät: je mehr Handys, desto seltener
        try {
          const r = await hole('/stand?' + marke);
          takt = +r.headers.get('X-Takt') || takt;
          if (r.status === 200) { const text = await r.text(); marke = r.headers.get('X-Stand'); weg = false; this.onmessage?.({data: text}); }
        } catch { marke = ''; if (weg) this.onerror?.(); weg = true; takt = 2000; }
        await schlaf(takt * (.8 + .4 * Math.random()));
        if (document.hidden) await new Promise(r => document.addEventListener('visibilitychange', r, {once: true}));
      }
    }
  };
}
