"""Prüft die ganze Hauptplatine: KiCad-Regeln und jeden der 32 Kontakte in der Netzliste.

Aufruf: python pruefen.py   (vorher verbinden.py, braucht KiCad 11)"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

E = Path(__file__).resolve().parent / 'elektronik'
K = shutil.which('kicad-cli') or str(Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/KiCad/11.0/bin/kicad-cli.exe')
T = tempfile.mkdtemp()
for was in (['erc', '--severity-all', '--format', 'json', '-o', T + '/erc.json'], ['export', 'netlist', '--format', 'kicadsexpr', '-o', T + '/probe.net']):
    subprocess.run([K, 'sch', *was, str(E / 'probe.kicad_sch')], check=True, capture_output=True, timeout=60)
d=json.load(open(T+'/erc.json',encoding='utf-8'));c=collections.Counter((v['severity'],v['type']) for s in d['sheets'] for v in s['violations']);print('ERC',dict(c))
for s in d['sheets']:
    for v in s['violations']:
        if v['severity']=='error' or v['type']=='isolated_pin_label': print('  ',v['severity'],[i['description'][:60] for i in v['items']])
t=open(T+'/probe.net',encoding='utf-8').read();net={};mem=collections.defaultdict(set)
for blk in re.split(r'\n\s*\(net\s',t.split('(nets',1)[1])[1:]:
    n=re.search(r'\(name "([^"]*)"',blk)[1]
    kurz=n if n.startswith('unconnected') else n.rsplit('/',1)[-1]
    if kurz in mem: sys.exit(f'Netzname {kurz} auf zwei Blättern')      # Namen ohne Blatt müssen eindeutig sein
    n=kurz
    for r,p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',blk): net[r,p]=n;mem[n].add((r,p))
val=dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]+)"',t))
# Zwei in einem Gehäuse: für die Prüfung in zwei einzelne Teile zerlegt, "a" und "b"
DOPPELT={'BAT54SDW':('BAT54S',{'1':'1','2':'2','6':'3'},{'4':'1','5':'2','3':'3'}),'2N7002DW':('AO3400A',{'2':'1','1':'2','6':'3'},{'5':'1','4':'2','3':'3'})}
for r,v in list(val.items()):
    if v in DOPPELT:
        einzeln,*karten=DOPPELT[v]; del val[r]
        for x,karte in zip('ab',karten):
            val[r+x]=einzeln
            for p,q in karte.items(): n=net.pop((r,p)); mem[n].remove((r,p)); net[r+x,q]=n; mem[n].add((r+x,q))
N=lambda r,p:net.get((r,str(p)))
PLUS={3,4,5,7,9,10,17,18,19,21,22,24,25,26,28,30};MINUS={2,3,6,7,8,9,10,16,20,21,22,23,26,27,28,29,30,32}
f=[];pl={};mi={};mx=collections.defaultdict(set)
qbit={15:0,1:1,2:2,3:3,4:4,5:5,6:6,7:7};G={}
for i,u in enumerate(KETTE:=('U5','U6','U7','U8','U25','U30','U31','U37')):
    for p,b in qbit.items(): G[N(u,p)]=i*8+b
    if [N(u,x) for x in (10,16,8,13,11,12)]!=['+5V','+5V','GND','SR_OE','SCK_5V','LATCH_5V']: f.append((u,'Grundbeschaltung'))
    if N(u,14)!=('MOSI_5V' if i==0 else N(KETTE[i-1],9)): f.append((u,'Kette'))
pull={}
for r,v in val.items():
    if v=='10k' and r.startswith('R'):
        for a,b in ([p for k in range(1,5) for p in ((k,9-k),(9-k,k))] if r.startswith('RN') else ((1,2),(2,1))):
            if N(r,b) in('+5V','GND') and N(r,a): pull[N(r,a)]=N(r,b)
for k in range(1,33):
    n=f'K{k}'; m=mem[n]
    if N('J8',k)!=(f'S{k}' if k<5 else n): f.append((k,'Sockel'))
    if len([1 for r,p in m if val[r]=='BAT54S' and p=='3' and N(r,1)=='GND' and N(r,2)=='+5V'])!=1: f.append((k,'Schutz'))
    for r,p in m:
        if val[r]=='74HC4067PW':
            ch=9-int(p) if int(p)<10 else 31-int(p); mx[k].add((N(r,1),N(r,15)[-1],ch))
        if val[r]=='AO3400A':
            g=N(r,1)
            if (p,N(r,2),pull.get(g))!=('3','GND','GND'): f.append((k,r,'Minus'))
            mi[k]=G[g]
        if val[r]=='AO3401A':
            g=N(r,1);o=[q for q,x in mem[N(r,2)] if q!=r]
            if p!='3' or len(o)!=1 or N(o[0],1)!=g or N(o[0],2)!=N(r,2) or N(o[0],3)!='DUT_V' or pull.get(g)!='+5V': f.append((k,r,'Plus'))
            pl[k]=G[g]
    if mx[k]!={(f'MESS_{B}','1' if k<17 else '2',(k-1)%16) for B in 'ABCD'}: f.append((k,'Messweg',mx[k]))
if set(pl)!=PLUS or set(mi)!=MINUS: f.append('Kontaktliste')
if len(set(pl.values())|set(mi.values()))!=34: f.append('Bits doppelt')
en=[N(f'U{9+i}',15) for i in range(8)]
if any(pull.get(e)!='+5V' for e in en) or any(pull.get(f'{B}_S{i}')!='GND' for B in 'ABCD' for i in range(4)): f.append('Messschalter Start')
# Messteil: jede Messstelle am Auswahlschalter, Messbereiche, Prüfsignal, Strommessung
WAHL=['MESS_B','MESS_A','MESS_C','MESS_D','HV_MESS','HV_STROM','DUT_V','+3V3','GND','KRAFT','DAC_B','T1','T2','T3','T4','TEMP']
for x,soll in enumerate(WAHL):
    if N('U24',9-x if x<8 else 31-x)!=soll: f.append(('Messstelle',x))
if [G.get(f'SEL{i}') for i in range(4)]!=[32,33,34,35] or [N('U24',p) for p in (10,11,14,13)]!=[f'SEL{i}' for i in range(4)]: f.append('Auswahl')
for i,(q,r,w) in enumerate((('Q52','R38','100'),('Q53','R39','3.3k'),('Q54','R40','100k'))):
    g=N(q,1)
    if G.get(g)!=36+i or pull.get(g)!='GND' or N(q,2)!='GND' or N(q,3)!=N(r,2) or N(r,1)!='MESS_B' or val[r]!=w: f.append(('Messbereich',w))
for soll,ist in ((('MESS_C','MESS_D','WAHL','DAC_A'),(N('U22',3),N('U22',5),N('U23',3),N('U23',5))),(('KRAFT','MESS_A'),(N('R36',1),N('R36',2))),(('DAC_B','MESS_D'),(N('R37',1),N('R37',2))),
                 (('DUT_ROH','DUT_V'),(N('U27',8),N('U27',7))),(('DUT_ROH','DUT_V'),(N('R41',1),N('R41',2))),((N('J2',26),N('J2',17)),(N('U21',17),N('U21',13))),(('MESS_A','MESS_B'),(N('J9',1),N('J13',1)))):
    if soll!=ist: f.append(('Messteil',soll,ist))
for a,b in (('U22','U22'),('U23','U23')):
    if N(a,1)!=N(a,2) or N(a,6)!=N(a,7): f.append((a,'Spannungsfolger'))
# Hohe Spannung: Wandler, Strombegrenzung, Strommessung, Entladung
def gleich(was,*paare):
    for (r,p),soll in paare:
        if N(r,p)!=soll: f.append((was,r,p,N(r,p),soll))
gleich('Hochspannung',(('U28',1),'+5V'),(('U28',3),'HV_EN'),(('U28',6),'HV_5V'),(('U3',6),'HV_5V'),(('U3',5),'HV_PWM'),(('JP1',1),'HV'),(('JP1',2),'HV_L'),(('R51',1),'HV_L'),(('R51',2),'HV_E'),(('Q56',3),'HV_E'),
       (('Q56',1),'HV_B'),(('Q56',2),'HV_I'),(('Q57',1),'HV_E'),(('Q57',2),'HV_L'),(('Q57',3),'HV_B'),(('Q58',1),'HV_ZU'),(('Q58',3),'HV_B'),(('R54',1),'HV_I'),(('R54',2),'HVB'),(('U36',3),'HV_I'),(('U36',4),'HVB'),
       (('U36',1),'HV_STROM'),(('Q59',1),'HV_LEER'),(('Q59',3),'HV_R'),(('R56',1),'HV'),(('R56',2),'HV_R'),(('Q60',1),'HV_EN'),(('Q60',3),'HV_LEER'))
if pull.get('HV_LEER')!='+5V' or any(pull.get(n)!='GND' for n in ('HV_EN','HV_ZU','HV_TEIL','HV1','HV2','HV3','HV4','GM30','GM32')) or any(pull.get(f'TRENN{k}')!='+5V' for k in range(1,5)): f.append('Hochspannung Start')
def art(netz,wert,pin): return {r for r,p in mem[netz] if val[r]==wert and p==str(pin)}
for k in range(1,5):
    s,x=f'S{k}',f'K{k}'
    trenn=art(s,'AO3422',3)&art(x,'AO3422',2)&art(f'TG{k}','AO3422',1)
    sperrt={N(q,1) for q in art(f'TG{k}','AO3400A',3) if N(q,2)=='GND'}
    schalter=art('HVB','MMBT5401',2)&art(f'HB{k}','MMBT5401',1)&art(f'HC{k}','MMBT5401',3)
    treiber=art(f'HV{k}','MMBT5551',1)&art(f'HB{k}','MMBT5551',3)
    diode=art(f'HC{k}','1N4148W',2)&art(s,'1N4148W',1); schutz=art(s,'1N4148W',2)&art('SCHUTZ','1N4148W',1)
    if [len(y) for y in (trenn,schalter,treiber,diode,schutz)]!=[1]*5 or sperrt!={f'TRENN{k}',f'HV{k}'}: f.append((k,'Kontakt bis 36 V',trenn,sperrt,schalter,treiber,diode,schutz))
    erlaubt={'J8':0,**{r:0 for r in trenn|diode|schutz}}
    fremd={(r,val[r]) for r,_ in mem[s] if r not in erlaubt and val[r] not in ('1M','1N4148W')}
    if fremd: f.append((k,'nicht für 36 V',fremd))
    if G.get(f'HV{k}')!=39+k or G.get(f'TRENN{k}')!=43+k: f.append((k,'Bits'))
for k in range(1,4):
    q=art(f'SC{k}','MMBT5551',3)&art('DAC_B','MMBT5551',1)
    if len(q)!=1 or not art(f'S{k}','1N4148W',1)&{r for r,p in mem[f'SC{k}'] if p=='2'}|(art(f'SC{k}','1N4148W',1)&art(f'S{k}','1N4148W',2)) or G.get(f'SENKE{k}')!=47+k: f.append((k,'Senke'))
# Digitale Kontakte
DIG=[1,2,4,5,6,8,11,12,15,27,29,31]
for p,k in zip((21,22,23,24,25,26,27,28,1,2,3,4),DIG):
    d=N('U33',p); r=[(r,q) for r,q in mem[d] if val[r]=='470']
    if len(r)!=1 or N(r[0][0],9-int(r[0][1]))!=f'K{k}': f.append((k,'digital'))
gleich('Digital',(('U33',9),'DIG_V'),(('U32',14),'DIG_V'),(('U32',2),'SCK'),(('U32',3),N('U33',12)),(('U32',5),'MOSI'),(('U32',6),N('U33',13)),(('U32',9),'CS_IO'),(('U32',8),N('U33',11)),(('U32',12),'IO_RESET'),(('U32',11),N('U33',18)),
       (('U34',9),'+3V3'),(('U34',11),'CS_IO'),(('U34',14),'MISO'),(('U35',1),N('U34',18)),(('U35',4),N('U34',25)),(('Q89a',1),N('U35',1)),(('Q89b',1),N('Q89a',3)),(('Q89b',3),'IO_RESET'))
adr=[tuple(N(u,p)=='GND' for p in (15,16,17)) for u in ('U17','U18','U33','U34')]
if len(set(adr))!=4: f.append(('Adressen doppelt',adr))
# Rückkopplung, schnelle Leitungen, Selbsttest
gleich('Zusatz',(('U38',1),'MESS_C'),(('U38',4),'MESS_C'),(('U38',8),'MESS_D'),(('U38',11),'MESS_C'),(('R99',1),N('U38',2)),(('R99',2),'MESS_D'),(('R100',1),N('U38',3)),(('R100',2),'MESS_D'),(('R104',1),N('U38',9)),(('R104',2),'SCHNELL_1'),
       (('R105',1),N('U38',10)),(('R105',2),'SCHNELL_2'),(('J2',18),'SCHNELL_1'),(('J2',19),'SCHNELL_2'),(('R106',1),'MESS_A'),(('U39',2),'TEMP'),(('U4',9),'ADC_CLK'),(('U4',11),'PUMPE'),(('C42',1),'PUMPE'),(('D36',1),'+5V'),(('D36',2),'VG'))
SOLL=dict(RG10=51,RG100=52,RG1000=53,REF=54,GM30=55,GM32=39,RF1=56,RF2=57,SF1=58,SF2=59,HV_ZU=60,HV_TEIL=61,DIG_3V3=62)
for n,b in SOLL.items():
    if G.get(n)!=b: f.append(('Bit',n,G.get(n),b))
einzeln=[n for n,m in mem.items() if len(m)==1 and not n.startswith('unconnected')]
if einzeln: f.append(('nur ein Anschluss',einzeln))
print(len(re.findall(r'\(comp\s',t)),'Bauteile,',f'Fehler: {f}' if f else 'alle 32 Kontakte, Messteil, hohe Spannung und Zusätze richtig')
shutil.rmtree(T)
sys.exit(bool(f) or any(k[0]=='error' for k in c))
