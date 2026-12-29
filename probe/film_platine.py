"""Schreibt das Video der Hauptplatine: ../bilder/platine.mp4, dazu platine.jpg und platine.webp.
Aufruf: py -3.12 film_platine.py              braucht KiCad 11, Chrome, ffmpeg und die Pakete trimesh, numpy. Dauert einige Minuten.
        py -3.12 film_platine.py seite.html   schreibt nur die Seite, zum Ansehen im Browser
Teile, Lage, Lagen und Gruppen kommen aus den KiCad-Dateien: Jedes Schaltplanblatt ist eine Funktionsgruppe.
"""
import base64, json, math, re, sys, tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent; WURZEL = HIER.parent
sys.dont_write_bytecode = True; sys.path[:0] = [str(HIER), str(WURZEL/'gehaeuse/zusammenbau')]
import numpy as np, trimesh
import bauen, film, platzieren as pl

# Blätter, Farbe, Überschrift, Zeile darunter, Beschriftung einzelner Teile
GRUPPEN = [
    (['strom'], '#ffb020', 'Strom über USB-C', '5 Volt kommen hinten herein, daraus werden 3,3 Volt', {'J1': 'USB-C', 'U2': '3,3 Volt', 'U1': 'Schutz'}),
    (['anschluss'], '#4aa8ff', 'Anschlüsse', 'Der ESP32 mit der Kamera sitzt oben im Kamerakopf', {'J2': 'Kamerakopf', 'J3': 'Display', 'J4': 'Seitenlicht', 'J5': 'Seitenlicht', 'SW1': 'Drähte zur Taste'}),
    (['sockel'], '#35d07f', 'Sockel für das Bauteil', '32 Kontakte, jeder gegen Überspannung geschützt', {'J8': 'Hebelsockel'}),
    (['messweg'], '#b48cff', 'Messleitungen', 'Vier Leitungen erreichen jeden der 32 Kontakte', {'U9': 'Umschalter', 'U17': 'Steuerung'}),
    (['schalter-plus'], '#ff6b5e', 'Plus schalten', '16 Kontakte können 3,3 oder 5 Volt bekommen', {'U5': 'Schieberegister'}),
    (['schalter-minus'], '#5fd4e6', 'Minus schalten', '16 Kontakte können Masse bekommen', {'U7': 'Schieberegister'}),
    (['pruefling'], '#ffd84a', 'Versorgung für das Bauteil', 'Zuerst wenig Strom, für Module bis rund 0,5 Ampere', {'U19': 'Strombegrenzer', 'U20': 'Strombegrenzer'}),
    (['messteil'], '#ff8ad1', 'Messteil', 'Macht aus Spannung und Strom genaue Messwerte', {'U21': '24-Bit-Wandler', 'U26': 'Prüfsignal', 'U27': 'Strommessung'}),
    (['wandler30', 'hochspannung'], '#ff9147', 'Bis rund 36 Volt', 'Für Kennlinien, auf etwa 20 Milliampere begrenzt', {'U3': 'Aufwärtswandler', 'U36': 'Strommessung'}),
    (['kontakte'], '#9be04a', 'Kontakte 1 bis 4', 'Nur hier liegt die hohe Spannung an, Trennschalter schützen den Rest', {'U30': 'Schieberegister'}),
    (['digital'], '#7f9bff', 'Digitale Kontakte', 'Zwölf Kontakte schnell lesen und setzen, dazu der Summer', {'U33': 'zwölf Kontakte', 'U35': 'Wächter', 'J17': 'Drähte zum Summer'}),
    (['zusatz'], '#e0c08a', 'Zusätze', 'Für Verstärker, Pico und ESP, Selbsttest und Temperatur', {'U38': 'Analogschalter', 'U39': 'Temperatur'}),
]
LAGEN = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu', 'F.Mask', 'F.Silkscreen']
# KiCad hat für diese Stecker kein 3D-Modell: ähnliches Modell oder Kasten mit den Maßen des Herstellers
ERSATZ = ('USB_C_Receptacle_HRO_TYPE-C-31-M-12.step', 'USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step')
KASTEN = (9.2, 5.25, 1.9)


def daten():
    blatt = {}
    for i, (blaetter, *_) in enumerate(GRUPPEN):
        for b in blaetter:
            for e in re.split(r'\n\t\(symbol\s', (HIER/f'elektronik/{b}.kicad_sch').read_text(encoding='utf-8'))[1:]:
                r = re.search(r'"Reference" "([^"#]+)"', e)
                if r and '(lib_id' in e: blatt[r[1]] = i
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp); bauen.hauptplatine(tmp/'haupt.kicad_pcb'); text = (tmp/'haupt.kicad_pcb').read_text(encoding='utf-8')
        (tmp/'teile.kicad_pcb').write_text(text.replace(*ERSATZ), encoding='utf-8')
        svg = lambda l: bauen.lauf([str(bauen.KICAD), 'pcb', 'export', 'svg', '--layers', l, '--mode-single', '--page-size-mode', '2', '--exclude-drawing-sheet', '--black-and-white', '-o', str(tmp/f'{l}.svg'), str(tmp/'haupt.kicad_pcb')])
        bauen.lauf([str(bauen.KICAD), 'pcb', 'export', 'glb', '--force', '--subst-models', '--no-dnp', '--no-board-body', '--user-origin', '140x110mm', '-o', str(tmp/'teile.glb'), str(tmp/'teile.kicad_pcb')])
        for l in LAGEN: svg(l)
        szene = trimesh.load(tmp/'teile.glb'); eltern = szene.graph.transforms.parents; je = {}
        for knoten in szene.graph.nodes_geometry:
            ref = knoten
            while re.sub(r'_\d+$', '', ref) not in blatt and ref in eltern: ref = eltern[ref]
            ref = re.sub(r'_\d+$', '', ref)      # zweites Modell desselben Teils: J8_1
            if ref not in blatt: raise SystemExit(f'Teil ohne Gruppe: {knoten}')
            m, name = szene.graph[knoten]; g = szene.geometry[name]; c = getattr(g.visual.material, 'baseColorFactor', None)
            c = '#%02x%02x%02x' % tuple(int(x) for x in (c if c is not None else (150, 150, 150))[:3])
            p = trimesh.transform_points(g.vertices, m)*1000; f = g.faces[:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else g.faces
            je.setdefault(ref, {}).setdefault(c, []).append((np.c_[p[:, 0], -p[:, 2], p[:, 1]], f))
        bilder = {}
        for l in LAGEN:      # Ausschnitt genau so groß wie die Platine
            s = (tmp/f'{l}.svg').read_text(encoding='utf-8')
            bilder[l] = base64.b64encode(re.sub(r'width="[^"]*" height="[^"]*" viewBox="[^"]*"', 'width="4980" height="4000" viewBox="60 60 124.5 100"', s, count=1).encode()).decode()
    teile = []
    for e in text.split('\n\t(footprint ')[1:]:
        ref = re.search(r'"Reference" "([^"]+)"', e)[1]; x, y, w = (float(q) for q in re.search(r'\(translate (\S+) (\S+)\)\s+\(rotate (\S+)\)', e).groups())
        ort = [x-140, 110-y]; netze = []
        if ref not in blatt: continue
        if ref not in je and '200528' in e[:120]:
            k = trimesh.creation.box(KASTEN); k.apply_translation([0, -1.1, 1.6+KASTEN[2]/2]); k.apply_transform(trimesh.transformations.rotation_matrix(math.radians(w), [0, 0, 1])); k.apply_translation([*ort, 0])
            je[ref] = {'#d9cfb4': [(k.vertices, k.faces)]}
        for c, st in je.get(ref, {}).items():
            n = np.cumsum([0]+[len(p) for p, _ in st[:-1]]); netze.append(dict(farbe=c, **bauen.packen(np.vstack([p for p, _ in st]), np.vstack([f+k for (_, f), k in zip(st, n)]))))
        if netze:
            alle = np.vstack([p for st in je[ref].values() for p, _ in st]); a, b = alle.min(0), alle.max(0)
        else:                # nur Lötflächen: Lage aus den Flächen
            q = [(float(u), float(v)) for u, v in re.findall(r'\(pad "[^"]*" \S+ \S+\s+\(at (\S+) ([^\s)]+)', e)] or [(0, 0)]
            r = math.radians(w); q = np.array([(ort[0]+u*math.cos(r)+v*math.sin(r), ort[1]+u*math.sin(r)-v*math.cos(r)) for u, v in q]); a, b = [*q.min(0)-1, 1.6], [*q.max(0)+1, 1.7]
        teile.append(dict(ref=ref, g=blatt[ref], netze=netze, kasten=[round(float(v), 2) for v in (*a, *b)]))
    fehlt = set(blatt)-{t['ref'] for t in teile}
    if fehlt: raise SystemExit(f'Nicht auf der Platine: {sorted(fehlt)}')
    ohne = [t['ref'] for t in teile if not t['netze']]; print(len(teile), 'Teile, ohne 3D-Modell:', *ohne)
    weg = sum(math.dist((float(a), float(b)), (float(c), float(d))) for a, b, c, d in re.findall(r'\(segment\s+\(start (\S+) (\S+)\)\s+\(end (\S+) (\S+)\)', text))
    return dict(teile=teile, bilder=bilder, umriss=[[round(float(x), 3), round(float(y), 3)] for x, y in pl.umrisse(pl.flaechen()[0])[0]],
                gruppen=[dict(farbe=f, titel=t, zeile=z, marken=m) for _, f, t, z, m in GRUPPEN],
                zahlen=dict(teile=len(teile), meter=round(weg/1000), vias=text.count('\n\t(via'), netze=len(set(re.findall(r'\(net "([^"]+)"\)', text)))))


SEITE = r'''<!doctype html><html lang="de"><meta charset="utf-8"><title>PART_SPY Hauptplatine</title>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.167.1/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.167.1/examples/jsm/"}}</script>
<style>body{margin:0;background:#0c1318;display:grid;place-items:center;height:100vh}canvas{max-width:100vw;max-height:100vh}</style><body><script type="module">
import * as THREE from 'three'; import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const D=/*DATEN*/, FILM=/*FILM*/, B=1920, H=1080, FPS=30, Z=D.zahlen, G=D.gruppen, N=G.length;
const auf=async(b64,Art)=>{ const b=Uint8Array.from(atob(b64),c=>c.charCodeAt(0)); return new Art(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); };
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); r.setPixelRatio(1); r.setSize(B,H,false); r.toneMapping=THREE.NeutralToneMapping;
const s=new THREE.Scene(); s.background=new THREE.Color('#10191f'); s.environment=new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(),.04).texture; s.environmentIntensity=.6;
const sonne=new THREE.DirectionalLight('#fff',1.8); sonne.position.set(-90,-70,220); s.add(sonne);
const kam=new THREE.PerspectiveCamera(30,B/H,5,2000); kam.up.set(0,0,1); kam.setViewOffset(B,H,0,75,B,H);      // Platz für den Text unten
const M=[-17.75,0];                                    // Mitte der Platine
const weich=x=>{ x=Math.min(1,Math.max(0,x)); return x*x*(3-2*x); }, misch=(a,b,t)=>a+(b-a)*t;

// Lagen: schwarz ist Kupfer, weiß sind Bohrungen
async function lies(l){ const i=new Image(); i.src='data:image/svg+xml;base64,'+D.bilder[l]; await i.decode(); const c=document.createElement('canvas'); c.width=4096; c.height=3290; const x=c.getContext('2d',{willReadFrequently:true}); x.drawImage(i,0,0,4096,3290); return x.getImageData(0,0,4096,3290); }
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
function textur(d){ const c=document.createElement('canvas'); c.width=d.width; c.height=d.height; c.getContext('2d').putImageData(d,0,0); const t=new THREE.CanvasTexture(c); t.colorSpace=THREE.SRGBColorSpace; t.anisotropy=16; return t; }
const L={}; for(const l of Object.keys(D.bilder)) L[l]=await lies(l);
const form=new THREE.Shape(D.umriss.map(p=>new THREE.Vector2(...p)));
function flach(t,mehr={}){ const g=new THREE.ShapeGeometry(form), p=g.attributes.position, u=g.attributes.uv; for(let i=0;i<p.count;i++) u.setXY(i,(p.getX(i)+80)/124.5,(p.getY(i)+50)/100); return new THREE.Mesh(g,new THREE.MeshStandardMaterial({map:t,roughness:.55,side:THREE.DoubleSide,transparent:true,...mehr})); }
// Ansicht von oben: Lack, Bahnen darunter, Lötflächen in Gold, Aufdruck
{ const f=L['F.Cu'], m=L['F.Mask'].data, w=L['F.Silkscreen'].data, o=new ImageData(f.width,f.height), q=o.data, a=f.data, grund=hex('#12412f'), bahn=hex('#1f6a4a'), gold=hex('#d8b45a'), weiss=hex('#e9efe9'), loch=hex('#0a0f0d');
  for(let i=0;i<q.length;i+=4){ const cu=a[i+3]/255, hell=a[i]/255*cu, fr=m[i+3]/255, si=w[i+3]/255*(1-fr); for(let k=0;k<3;k++){ let v=misch(grund[k],bahn[k],cu); v=misch(v,gold[k],cu*fr); v=misch(v,weiss[k],si); q[i+k]=misch(v,loch[k],hell); } q[i+3]=255; }
  L.oben=textur(o); }
const LAGE=[['F.Cu','#e8935a','Oben: Teile und Signale'],['In1.Cu','#7f8f99','Innen: Masse'],['In2.Cu','#e0564a','Innen: 5 Volt und Signale'],['B.Cu','#4aa3e8','Unten: Signale']];
for(const [l,f] of LAGE){ const d=L[l], q=d.data, c=hex(f); for(let i=0;i<q.length;i+=4){ const loch=q[i]/255*q[i+3]/255, cu=q[i+3]/255*(1-loch); q[i]=misch(24,c[0],cu); q[i+1]=misch(38,c[1],cu); q[i+2]=misch(44,c[2],cu); q[i+3]=misch(70,255,cu); } }
const kern=new THREE.Mesh(new THREE.ExtrudeGeometry(form,{depth:1.56,bevelEnabled:false}),new THREE.MeshStandardMaterial({color:'#1a4a37',roughness:.7,transparent:true})); s.add(kern);
const deckel=flach(L.oben); deckel.position.z=1.6; s.add(deckel);
const lagen=LAGE.map(([l],i)=>{ const m=flach(textur(L[l]),{emissive:'#ffffff',emissiveIntensity:.35,depthWrite:false}); m.material.emissiveMap=m.material.map; m.renderOrder=4-i; m.visible=false; s.add(m); return m; });

const T=[]; for(const t of D.teile){ const g=new THREE.Group(), st=[]; for(const n of t.netze){ const b=new THREE.BufferGeometry(), p=await auf(n.p,Int16Array), f=await auf(n.f,n.weit?Uint32Array:Uint16Array); b.setAttribute('position',new THREE.BufferAttribute(Float32Array.from(p,v=>v/100),3)); b.setIndex(new THREE.BufferAttribute(f,1));
   const metall=/^#(d[0-9a-f]|c[0-9a-f]|e[0-9a-f])/.test(n.farbe), m=new THREE.MeshStandardMaterial({color:n.farbe,flatShading:true,roughness:metall?.4:.6,metalness:metall?.5:0,side:THREE.DoubleSide}); m.userData.f=new THREE.Color(n.farbe); st.push(m); g.add(new THREE.Mesh(b,m)); }
  const [x0,y0,z0,x1,y1,z1]=t.kasten, h=new THREE.Mesh(new THREE.PlaneGeometry(x1-x0+1.1,y1-y0+1.1),new THREE.MeshBasicMaterial({color:G[t.g].farbe,transparent:true,opacity:0,depthWrite:false,toneMapped:false})); h.position.set((x0+x1)/2,(y0+y1)/2,1.66); s.add(h,g);
  T.push({...t,g3:g,st,h,m:[(x0+x1)/2,(y0+y1)/2,z1]}); }
// Aufsetzen: Gruppe für Gruppe, in der Gruppe von links nach rechts
const reihe=[...T].sort((a,b)=>a.g-b.g||a.m[0]-b.m[0]); reihe.forEach((t,i)=>t.nr=i/reihe.length);
const mitte=G.map((_,i)=>{ const q=T.filter(t=>t.g===i); let k=[1e9,1e9,-1e9,-1e9]; q.forEach(t=>{ k=[Math.min(k[0],t.kasten[0]),Math.min(k[1],t.kasten[1]),Math.max(k[2],t.kasten[3]),Math.max(k[3],t.kasten[4])]; }); return {x:(k[0]+k[2])/2,y:(k[1]+k[3])/2,w:Math.max(k[2]-k[0],(k[3]-k[1])*1.5),n:q.length}; });

// Ablauf in Sekunden
const T0=3, BAU=9, LAG=10, JE=4.4, BUNT=6, SCHLUSS=3.5, A1=T0, A2=A1+BAU, A3=A2+LAG, A4=A3+JE*N, A5=A4+BUNT, ENDE=A5+SCHLUSS;
const grau=new THREE.Color('#39444b'), c0=new THREE.Color(), c=document.createElement('canvas'); c.width=B; c.height=H; const x=c.getContext('2d');
const F=(g,w=400)=>`${w} ${g}px "Segoe UI",sans-serif`;
function text(t,X,Y,g,w,f,a='left'){ x.font=F(g,w); x.textAlign=a; x.fillStyle=f; x.fillText(t,X,Y); }
function punkt(p){ const v=new THREE.Vector3(...p).project(kam); return [(v.x+1)*B/2,(1-v.y)*H/2]; }
function unten(titel,zeile,klein,a,farbe){ x.globalAlpha=a; const g=x.createLinearGradient(0,H-210,0,H); g.addColorStop(0,'rgba(8,13,17,0)'); g.addColorStop(.45,'rgba(8,13,17,.86)'); g.addColorStop(1,'rgba(8,13,17,.96)'); x.fillStyle=g; x.fillRect(0,H-210,B,210); let X=80; if(farbe){ x.fillStyle=farbe; x.fillRect(80,H-122,10,96); X=112; }
 text(titel,X,H-76,50,650,'#fff'); text(zeile,X,H-32,32,400,'#d3dce2'); text(klein,B-80,H-76,28,400,'#aebbc4','right'); x.globalAlpha=1; }
function marken(liste,a,farbe){ const q=liste.map(([p,t])=>({p:punkt(p),t})).sort((u,v)=>u.p[1]-v.p[1]); x.font=F(28,600); const belegt=[];
 for(const m of q){ const b=x.measureText(m.t).width+36, h=50; let X=Math.min(B-b-30,Math.max(30,m.p[0]-b/2)), Y=Math.max(30,m.p[1]-125); for(let v=0;v<40&&belegt.some(k=>X<k[0]+k[2]+12&&X+b+12>k[0]&&Y<k[1]+h+10&&Y+h+10>k[1]);v++) Y=v<1?Y:Y>90?Y-12:Y, X=Y>90?X:X+14; belegt.push([X,Y,b]);
  x.globalAlpha=a; x.strokeStyle=farbe; x.lineWidth=3; x.beginPath(); x.moveTo(Math.min(X+b-20,Math.max(X+20,m.p[0])),Y+h); x.lineTo(...m.p); x.stroke(); x.fillStyle=farbe; x.beginPath(); x.arc(...m.p,6,0,7); x.fill();
  x.fillStyle='rgba(8,13,17,.92)'; x.beginPath(); x.roundRect(X,Y,b,h,10); x.fill(); x.stroke(); text(m.t,X+18,Y+35,28,600,'#fff'); } x.globalAlpha=1; }
let K=null;
function blickauf(t){      // Drehung, Höhe, Abstand, Ziel
 const w=t=>-90+22*Math.sin(t*.16); let b={w:w(t),h:47,d:255,x:M[0],y:-7,z:0};
 if(t>=A2&&t<A3){ const e=weich((t-A2)/1.6)*(1-weich((t-A3+1.4)/1.4)); b.h=misch(47,24,e); b.d=misch(255,325,e); b.z=misch(0,22,e); b.w=misch(b.w,-62,e); }
 if(t>=A3&&t<A4){ const i=Math.min(N-1,Math.floor((t-A3)/JE)), f=(t-A3)/JE-i, ziel=k=>k<0||k>=N?{x:M[0],y:-7,d:255}:{x:misch(M[0],mitte[k].x,.6),y:misch(-3,mitte[k].y,.6)-5,d:Math.max(170,Math.min(250,110+mitte[k].w*1.4))}, u=ziel(i-1), v=ziel(i), e=weich(f/.28); b.x=misch(u.x,v.x,e); b.y=misch(u.y,v.y,e); b.d=misch(u.d,v.d,e); b.h=52; if(i===0) b.h=misch(47,52,e); }
 if(t>=A4){ const e=weich((t-A4)/1.4); const k=mitte[N-1]; b.x=misch(misch(M[0],k.x,.6),M[0],e); b.y=misch(misch(-3,k.y,.6)-5,-7,e); b.d=misch(Math.max(170,Math.min(250,110+k.w*1.4)),255,e); b.h=misch(52,62,e*(1-weich((t-A5)/1.2))); if(t>A5) b.h=misch(62,47,weich((t-A5)/1.2)); }
 const a=b.w*Math.PI/180, h=b.h*Math.PI/180; kam.position.set(b.x+Math.cos(a)*Math.cos(h)*b.d,b.y+Math.sin(a)*Math.cos(h)*b.d,b.z+Math.sin(h)*b.d); kam.lookAt(b.x,b.y-6,b.z); kam.updateMatrixWorld(); }
window.zeichne=t=>{
 const bau=t>=A1&&t<A2, lg=t>=A2&&t<A3, gr=t>=A3&&t<A4, i=gr?Math.min(N-1,Math.floor((t-A3)/JE)):-1, f=gr?(t-A3)/JE-i:0;
 const ausein=lg?weich((t-A2-.3)/1.8)*(1-weich((t-A3+1.7)/1.5)):0, bunt=t>=A4?weich((t-A4)/1)*(1-weich((t-A5)/.8)):0;
 kern.visible=deckel.visible=ausein<.02; lagen.forEach((m,k)=>{ m.visible=ausein>=.02; m.position.z=misch(1.6-k*.5,45-k*18,ausein); });
 for(const p of T){ let z=0, sicht=true, glanz=0, dunkel=0;
  if(bau){ const e=(t-A1-.4-p.nr*(BAU-2.6))/.7; sicht=e>0; z=45*(1-weich(e))**2; }
  if(lg){ z=ausein*62; }
  if(gr){ const an=weich(f/.12)*(1-weich((f-.9)/.1)); dunkel=i===0?weich(f/.12):1; if(i===N-1) dunkel=Math.max(1-weich((f-.9)/.1),.0); if(p.g===i){ glanz=an; dunkel=dunkel*(1-an); z=5*an; } }
  p.g3.visible=sicht&&!(lg&&ausein>.02&&ausein<0); p.g3.position.z=z; const v=Math.max(glanz,bunt); p.h.visible=v>.01&&!lg; p.h.material.opacity=v*.85;
  for(const m of p.st){ m.color.copy(m.userData.f).lerp(grau,dunkel*.85); if(bunt>0) m.color.lerp(c0.set(G[p.g].farbe),bunt*.75); m.emissive.set(G[p.g].farbe); m.emissiveIntensity=glanz*.4+bunt*.1; } }
 deckel.material.color.setScalar(gr?misch(1,.5,i===0?weich(f/.12):i===N-1?1-weich((f-.9)/.1):1):1);
 blickauf(t); r.render(s,kam); x.globalAlpha=1; x.drawImage(r.domElement,0,0);
 const blende=(a,b)=>weich((t-a)/.4)*(1-weich((t-b+.35)/.35));
 if(t<A1||t>=A5) unten('Die Hauptplatine',`${Z.teile} Bauteile auf 125 × 100 mm, ${N} Funktionsgruppen`,'github.com/ChrisRudi/PART_SPY',t<A1?1-weich((t-A1+.35)/.35):weich((t-A5)/.4));
 if(bau) unten('Alle Bauteile',`${T.filter(p=>p.g3.visible).length} von ${Z.teile}`,'Berechnet aus den KiCad-Dateien',blende(A1,A2));
 if(lg){ unten('Vier Lagen Kupfer',`${Z.meter} Meter Leiterbahnen, ${Z.vias.toLocaleString('de')} Durchkontaktierungen, ${Z.netze} Verbindungen`,'Abstand vergrößert',blende(A2,A3));
  const a=weich((ausein-.85)/.15); if(a>0) LAGE.forEach(([,f,n],k)=>{ const p=punkt([44.4,-50,lagen[k].position.z]); x.globalAlpha=a; x.font=F(28,600); const b=x.measureText(n).width; x.fillStyle='rgba(8,13,17,.9)'; const X=Math.min(p[0]+34,B-b-60); x.beginPath(); x.roundRect(X,p[1]-26,b+36,50,10); x.fill(); x.strokeStyle=f; x.lineWidth=3; x.stroke(); text(n,X+18,p[1]+9,28,600,'#fff'); x.globalAlpha=1; }); }
 if(gr){ const g=G[i], a=blende(A3+i*JE,A3+(i+1)*JE); marken(Object.entries(g.marken).map(([k,n])=>{ const p=T.find(p=>p.ref===k); return [[p.m[0],p.m[1],p.m[2]+5],n]; }),a*weich((f-.2)/.1),g.farbe); unten(g.titel,g.zeile,`${i+1} von ${N} · ${mitte[i].n} Bauteile`,a,g.farbe); }
 if(t>=A4&&t<A5){ const a=blende(A4,A5); unten('Alle Funktionsgruppen','Jede Farbe ist eine Gruppe','',a); x.globalAlpha=a; G.forEach((g,k)=>{ const X=k<6?50:B-400, Y=150+(k%6)*66; x.fillStyle='rgba(8,13,17,.85)'; x.beginPath(); x.roundRect(X,Y,350,54,10); x.fill(); x.fillStyle=g.farbe; x.beginPath(); x.roundRect(X+14,Y+14,26,26,6); x.fill(); text(g.titel,X+54,Y+36,24,600,'#fff'); }); x.globalAlpha=1; }
};
await document.fonts.ready; window.ENDE=ENDE; window.fertig=true;
if(FILM){ try { let nr=0; for(let k=0;k<ENDE*FPS;k++){ zeichne(k/FPS); const b=await new Promise(q=>c.toBlob(q,'image/jpeg',.95)); for(let v=0;;v++) try { await fetch('/bild/'+nr,{method:'POST',body:b}); break; } catch(e){ if(v>5) throw e; await new Promise(q=>setTimeout(q,200)); } nr++; } await fetch('/fertig',{method:'POST',body:'ok'}); } catch(e){ await fetch('/fertig',{method:'POST',body:String(e.stack||e)}); } }
else { document.body.append(c); const t0=performance.now(); window.halt=null; const lauf=()=>{ zeichne(window.halt??(performance.now()-t0)/1000%ENDE); requestAnimationFrame(lauf); }; lauf(); }
</script></body></html>'''


def main():
    d = json.dumps(daten(), ensure_ascii=False)
    seite = lambda f: SEITE.replace('/*DATEN*/', d).replace('/*FILM*/', f)
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(seite('false'), encoding='utf-8')
    else: film.drehen(seite('true').encode(), WURZEL/'bilder/platine.mp4')


if __name__ == '__main__': main()
