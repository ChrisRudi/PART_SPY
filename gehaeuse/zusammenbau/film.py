"""Schreibt das Erklärvideo: ../../bilder/erklaervideo.mp4, das Vorschaubild erklaervideo.jpg und erklaervideo.webp.
Aufruf: python film.py        braucht docs/zusammenbau/index.html (bauen.py), Chrome und ffmpeg im Pfad. Dauert einige Minuten.
Das erste Bild ist gleich dem letzten: das Ergebnis am Display.
GitHub spielt MP4-Dateien aus dem Repo nicht ab. Die README zeigt deshalb die kleine, animierte WebP-Fassung.
"""
import http.server, json, shutil, subprocess, sys, tempfile, threading
from pathlib import Path

HIER = Path(__file__).resolve().parent; BILDER = HIER.parents[1]/'bilder'; SEITE = HIER.parents[1]/'docs/zusammenbau/index.html'
CHROME = shutil.which('chrome') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
B, H, FPS = 1920, 1080, 30
TITEL = ['PART_SPY', 'Welches Bauteil ist das, und funktioniert es?']
# Schritt: Sekunden, Überschrift, Zeile darunter. Oder mehrere Texte nacheinander, jeder mit dem Anteil, bis zu dem er steht
SCHRITTE = [
    [2.8, 'Hauptplatine einlegen', 'Sie sitzt auf vier Zapfen'], [2.6, 'Buchsen einsetzen', 'Für Prüfspitzen: links Rot, rechts Schwarz'],
    [2.6, 'Display einrasten', 'Zwei Haken, zwei Federn'], [2.6, 'Taste und Summer einrasten', 'Die einzige Taste am Gerät'],
    [2.8, 'Gehäuse schließen', 'Acht Federn aus Kunststoff rasten ein'], [2.6, 'Sockel aufstecken', 'Hier kommt später das Bauteil hinein'],
    [2.6, 'Kamerasäule einstecken', 'Das Kabel läuft innen'], [2.4, 'Kamerakopf aufschieben', 'Er rastet am Zapfen ein'],
    [2.8, 'Licht und Kamera', 'Acht Lichtfelder rund um die Linse'], [2.8, 'Seitenlichter', 'Vorn einhaken, hinten eindrücken'],
    [2.8, 'Ablage anschrauben', 'Die einzige Schraubenart: M3 × 6'], [2.8, 'SMD-Köpfe', 'Halten mit Magneten'],
    [4, 'Bauteil einlegen', 'Zum Beispiel ein Logikchip'], [4, 'Taste drücken', 'Der Rest läuft allein'],
    [9, 'Das Licht stellt sich selbst ein', 'Aus zehn Einstellungen gewinnt die schärfste'], [5, 'Foto', 'Die Kamera liest den Aufdruck'],
    [9, 'Messen', 'Jedes Gatter wird geprüft. Grün heißt: in Ordnung'], [6.5, 'Das Ergebnis', 'Typ, Belegung, Gatter und die wichtigsten Daten'],
    [2.6, 'Unterbau einrasten', 'Vier Haken, keine Schraube'], [5.5, 'Die versteckte Schublade', 'Rechts drücken, links kommt sie heraus'],
    [5.5, 'Und zur anderen Seite', 'Platz für Pico-Kopf, ESP-Kopf und Kabel'], [11, [[.22, 'Bauteil einlegen', 'Schrift nach oben'], [.45, 'Beinchen nach unten biegen', 'Die Mulde gibt die Länge vor'],
          [.66, 'Abschneiden', 'Am Boden der Mulde'], [1, 'Daneben einstecken', 'Immer gleich weit zur Kamera, die Schrift ist lesbar']]],
    [7, 'Widerstand mit Farbringen', 'Die Kamera liest, das Gerät misst nach'], [9, 'Transistor in vier Quadranten bis 30 V', 'Einfach oben einspannen, das Gerät schaltet die Spannung zu'],
    [7.5, 'SPICE-Modell aus dem echten Teil', 'Zum Simulieren in KiCad und LTspice'], [8.5, 'Frequenzgang', 'Operationsverstärker mit Verstärkung 1 bis 1000'],
    [8, 'Röntgenblick', 'Die Gatter schweben über dem echten Chip'], [10, 'Pico programmieren', 'Laden und nachmessen, ob der Pin das Richtige tut'],
    [6.5, 'Und noch mehr', 'Alles offen: Schaltplan, Gehäuse und Software']]
SKRIPT = '''<script type="module">
const B=%d,H=%d,FPS=%d,TITEL=%s,S=%s;
while(!window.fertig) await new Promise(r=>setTimeout(r,100));
await document.fonts.ready; const gl=filmstart(B,H), c=document.createElement('canvas'); c.width=B; c.height=H; const x=c.getContext('2d'); let nr=0;
function malen(titel,zeile,klein,a,hinweis){ x.globalAlpha=1; x.drawImage(gl,0,0,B,H); x.globalAlpha=a; const g=x.createLinearGradient(0,H-190,0,H); g.addColorStop(0,'rgba(12,19,24,0)'); g.addColorStop(.4,'rgba(12,19,24,.82)'); g.addColorStop(1,'rgba(12,19,24,.94)'); x.fillStyle=g; x.fillRect(0,H-190,B,190);
 x.textAlign='left'; x.fillStyle='#fff'; x.font='650 50px "Segoe UI",sans-serif'; x.fillText(titel,80,H-76); x.fillStyle='#d3dce2'; x.font='400 32px "Segoe UI",sans-serif'; x.fillText(zeile,80,H-30);
 x.textAlign='right'; x.fillStyle='#aebbc4'; x.font='400 26px "Segoe UI",sans-serif'; x.fillText(klein,B-80,H-76); if(hinweis) x.fillText(hinweis,B-80,H-32); x.globalAlpha=1; }
async function ab(){ const b=await new Promise(r=>c.toBlob(r,'image/jpeg',.95)); for(let v=0;;v++) try { await fetch('/bild/'+nr,{method:'POST',body:b}); break; } catch(e) { if(v>5) throw e; await new Promise(r=>setTimeout(r,200)); } nr++; }
const HINWEIS='Animation, die Prüfsoftware entsteht noch', ENDE=S.length, BILD=18;      // Schritt 18 ist das Titelbild
try {
 filmbild(BILD,1,60); filmbild(BILD,0,60); malen(TITEL[0],TITEL[1],'github.com/ChrisRudi/PART_SPY',1,HINWEIS); const erstes=x.getImageData(0,0,B,H); for(let i=0;i<FPS*2.2;i++) await ab();
 filmbild(.001,1); filmbild(.001,0); let hoch=60;      // so viele Punkte höher sitzt das Bild, damit der Text das Display frei lässt
 for(let s=0;s<ENDE;s++){ const n=Math.round(S[s][0]*FPS); for(let i=1;i<=n;i++){ hoch+=((s===26?95:s>12&&s<17||s>21?150:60)-hoch)*.08; filmbild(Math.min(ENDE,s+Math.max(.001,i/n)),1/FPS,hoch); const [titel,zeile]=Array.isArray(S[s][1])?S[s][1].find(q=>i/n<=q[0]).slice(1):S[s].slice(1); malen(titel,zeile,s<12?`Zusammenbau ${s+1} von 12`:s<18?'Prüfung':s<22?'Versteckt und praktisch':'Geplante Funktion',Math.min(1,i/8,(n-i+1)/6),s<12||s>17&&s<22?'':s>21?'Animation mit simulierten Werten':HINWEIS); await ab(); } }
 x.putImageData(erstes,0,0); for(let i=0;i<FPS*2.5;i++) await ab();
 await fetch('/fertig',{method:'POST',body:'ok'});
} catch(e) { await fetch('/fertig',{method:'POST',body:String(e.stack||e)}); }
</script>''' % (B, H, FPS, json.dumps(TITEL), json.dumps(SCHRITTE))


def webp(film):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(film), '-vf', 'fps=10,scale=880:-2:flags=lanczos', '-c:v', 'libwebp_anim',
                    '-quality', '55', '-compression_level', '4', '-loop', '0', '-an', str(film.with_suffix('.webp'))], check=True)


def drehen(seite, ziel):
    """Öffnet die Seite unsichtbar in Chrome, nimmt ihre Bilder entgegen und schreibt MP4, JPG und WebP."""
    ende = threading.Event(); meldung = []; erstes = []; anzahl = [0]
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(ziel)], stdin=subprocess.PIPE)
    class Antwort(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def senden(self, daten=b'', art='text/plain'):
            self.send_response(200); self.send_header('Content-Type', art); self.send_header('Content-Length', str(len(daten))); self.end_headers(); self.wfile.write(daten)
        def do_GET(self): self.senden(seite if self.path == '/' else b'', 'text/html; charset=utf-8')
        def do_POST(self):
            d = self.rfile.read(int(self.headers['Content-Length']))
            if self.path == '/fertig': meldung.append(d.decode()); ende.set()
            elif int(self.path.split('/')[-1]) == anzahl[0]:      # ein nachgeliefertes Bild zählt nur einmal
                if not erstes: erstes.append(d)
                ff.stdin.write(d); anzahl[0] += 1
                if anzahl[0] % 300 == 0: print(anzahl[0], 'Bilder', flush=True)
            self.senden()

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Antwort); threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        chrome = subprocess.Popen([CHROME, '--headless=new', f'--user-data-dir={profil}', '--no-first-run', '--window-size=1280,800', f'http://127.0.0.1:{server.server_port}/'],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ok = ende.wait(2400); chrome.terminate(); chrome.wait()
    ff.stdin.close(); ff.wait(); server.shutdown()
    if not ok or meldung != ['ok']: sys.exit(f'Abgebrochen: {meldung or "Zeit abgelaufen"}')
    ziel.with_suffix('.jpg').write_bytes(erstes[0]); webp(ziel)
    print(ziel.name, anzahl[0], 'Bilder', round(anzahl[0]/FPS, 1), 's', round(ziel.stat().st_size/1e6, 1), 'MB')


def lesen():
    """Die Seite, fest auf Deutsch"""
    return SEITE.read_text(encoding='utf-8').replace('<html lang="en">', '<html lang="de" data-sprache="de">', 1)


def main():
    seite = lesen().replace('</body>', SKRIPT+'</body>').encode()
    drehen(seite, BILDER/'erklaervideo.mp4')


if __name__ == '__main__': main()
