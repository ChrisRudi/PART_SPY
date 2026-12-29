"""Schreibt ../../bilder/gehaeuse-signal.png: das Gerät mit grünem, gelbem und rotem Signal, aus der 3D-Ansicht.
Aufruf: py -3.12 signalbild.py        braucht index.html (bauen.py), Chrome und das Paket pillow
"""
import http.server, io, subprocess, sys, tempfile, threading
from PIL import Image
from film import BILDER, CHROME, HIER

ALT_FARBE = "farbe='#2dff7a'"; ALT_SCHIRM = "if(s==='ok'){"
SCHIRM = '''if(s==='ok'&&window.signal){ const g=window.signal; schrift(g.zeichen,160,112,92,g.farbe,'center',700); schrift('74HC00',160,166,34,F.text,'center',700); schrift(g.text,160,198,19,g.farbe,'center',600); }
 else if(s==='ok'){'''
SKRIPT = '''<script type="module">
const B=620,H=560, SIGNALE=[{farbe:'#2dff7a',zeichen:'✓',text:'erkannt und in Ordnung'},{farbe:'#ffc928',zeichen:'!',text:'Gatter 3 fehlerhaft: Pin 8'},{farbe:'#ff3b30',zeichen:'✗',text:'defekt'}];
try {
 while(!window.fertig) await new Promise(r=>setTimeout(r,100));
 await document.fonts.ready; const gl=filmstart(B,H), c=document.createElement('canvas'); c.width=3*B; c.height=H; const x=c.getContext('2d');
 SIGNALE.forEach((s,i)=>{ window.signal=s; filmbild(14.5,0); filmbild(16.97,0); filmbild(16.97,0); x.drawImage(gl,i*B,0); });
 await fetch('/bild',{method:'POST',body:await new Promise(r=>c.toBlob(r,'image/png'))});
} catch(e) { await fetch('/fehler',{method:'POST',body:String(e.stack||e)}); }
</script>'''


def main():
    seite = (HIER/'index.html').read_text(encoding='utf-8')
    for alt, neu in ((ALT_FARBE, "farbe=window.signal?window.signal.farbe:'#2dff7a'"), (ALT_SCHIRM, SCHIRM)):
        if seite.count(alt) != 1: sys.exit(f'index.html hat sich geändert, nicht gefunden: {alt}')
        seite = seite.replace(alt, neu)
    seite = seite.replace('</body>', SKRIPT+'</body>').encode(); ende = threading.Event(); post = []
    class Antwort(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(seite if self.path == '/' else b'')
        def do_POST(self): post.append((self.path, self.rfile.read(int(self.headers['Content-Length'])))); self.send_response(200); self.end_headers(); ende.set()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Antwort); threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        chrome = subprocess.Popen([CHROME, '--headless=new', f'--user-data-dir={profil}', '--no-first-run', '--window-size=1280,800', f'http://127.0.0.1:{server.server_port}/'],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ende.wait(50); chrome.terminate(); chrome.wait()
    server.shutdown()
    if not post or post[0][0] != '/bild': sys.exit(f'Abgebrochen: {post[0][1].decode() if post else "Zeit abgelaufen"}')
    ziel = BILDER/'gehaeuse-signal.png'; Image.open(io.BytesIO(post[0][1])).convert('RGB').save(ziel, optimize=True); print(ziel.name, ziel.stat().st_size//1000, 'kB')


if __name__ == '__main__': main()
