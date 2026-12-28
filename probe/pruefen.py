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
    for r,p in re.findall(r'\(node\s*\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',blk): net[r,p]=n;mem[n].add((r,p))
val=dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]+)"',t))
N=lambda r,p:net.get((r,str(p)))
PLUS={3,4,5,7,9,10,17,18,19,21,22,24,25,26,28,30};MINUS={2,3,6,7,8,9,10,16,20,21,22,23,26,27,28,29}
f=[];pl={};mi={};mx=collections.defaultdict(set)
qbit={15:0,1:1,2:2,3:3,4:4,5:5,6:6,7:7};G={}
for i,u in enumerate(('U5','U6','U7','U8','U25')):
    for p,b in qbit.items(): G[N(u,p)]=i*8+b
    if [N(u,x) for x in (10,16,8,13,11,12)]!=['+5V','+5V','GND','SR_OE','SCK_5V','LATCH_5V']: f.append((u,'Grundbeschaltung'))
    if N(u,14)!=('MOSI_5V' if i==0 else N(('U5','U6','U7','U8')[i-1],9)): f.append((u,'Kette'))
pull={}
for r,v in val.items():
    if v=='10k' and r.startswith('RN'):
        for k in range(1,5):
            for a,b in ((k,9-k),(9-k,k)):
                if N(r,b) in('+5V','GND') and N(r,a): pull[N(r,a)]=N(r,b)
for k in range(1,33):
    n=N('J8',k); m=mem[n]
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
if len(set(pl.values())|set(mi.values()))!=32: f.append('Bits doppelt')
en=[N(f'U{9+i}',15) for i in range(8)]
if any(pull.get(e)!='+5V' for e in en) or any(pull.get(f'{B}_S{i}')!='GND' for B in 'ABCD' for i in range(4)): f.append('Messschalter Start')
# Messteil: jede Messstelle am Auswahlschalter, Messbereiche, Prüfsignal, Strommessung
WAHL=['MESS_B','MESS_A','MESS_C','MESS_D','HV_MESS','HV_STROM','DUT_V','+3V3','GND','KRAFT','DAC_B']+['GND']*5
for x,soll in enumerate(WAHL):
    if N('U24',9-x if x<8 else 31-x)!=soll: f.append(('Messstelle',x))
if [G.get(f'SEL{i}') for i in range(4)]!=[32,33,34,35] or [N('U24',p) for p in (10,11,14,13)]!=[f'SEL{i}' for i in range(4)]: f.append('Auswahl')
for i,(q,r,w) in enumerate((('Q52','R38','100'),('Q53','R39','3.3k'),('Q54','R40','100k'))):
    g=N(q,1)
    if G.get(g)!=36+i or pull.get(g)!='GND' or N(q,2)!='GND' or N(q,3)!=N(r,2) or N(r,1)!='MESS_B' or val[r]!=w: f.append(('Messbereich',w))
for soll,ist in ((('MESS_C','MESS_D','WAHL','DAC_A'),(N('U22',3),N('U22',5),N('U23',3),N('U23',5))),(('KRAFT','MESS_A'),(N('R36',1),N('R36',2))),(('DAC_B','MESS_D'),(N('R37',1),N('R37',2))),
                 (('DUT_ROH','DUT_V'),(N('U27',8),N('U27',7))),(('DUT_ROH','DUT_V'),(N('R41',1),N('R41',2))),((N('J2',26),N('J2',17)),(N('U21',17),N('U21',13))),(('MESS_A','BU_C','BU_D','MESS_B'),tuple(N(j,1) for j in ('J9','J11','J12','J13')))):
    if soll!=ist: f.append(('Messteil',soll,ist))
for a,b in (('U22','U22'),('U23','U23')):
    if N(a,1)!=N(a,2) or N(a,6)!=N(a,7): f.append((a,'Spannungsfolger'))
# 30-V-Buchse: Wandler nur über den Strombegrenzer versorgt, Stromsenke mit Verstärker und Transistor
for soll,ist in ((('+5V','HV_EN','HV_5V'),(N('U28',1),N('U28',3),N('U28',6))),(('HV_5V','HV_PWM'),(N('U3',6),N('U3',5))),(('HV','HV_MINUS'),(N('J10',1),N('J14',1))),
                 (('HV_GATE','HV_STROM','HV_MINUS'),(N('Q55',1),N('Q55',2),N('Q55',3))),(('HV_SOLL','HV_STROM','HV_GATE'),(N('U29',3),N('U29',2),N('U29',1))),
                 (('HV_EN','HV_SOLL','HV_SOLL','GND'),(N('R48',1),N('R48',2),N('R49',1),N('R49',2))),(('HV','HV_MESS','HV_MESS','GND'),(N('R46',1),N('R46',2),N('R47',1),N('R47',2))),(('HV_STROM','GND'),(N('R50',1),N('R50',2)))):
    if soll!=ist: f.append(('30 V',soll,ist))
if any(r in ('J8','J9','J11','J12','J13') for n in ('HV','HV_MINUS','HV_5V') for r,_ in mem[n]): f.append('30 V an falscher Buchse')
if any(n.startswith('HV') and any(r=='J8' for r,_ in m) for n,m in mem.items()): f.append('30 V am Sockel')
print(len(val),'Bauteile,',f'Fehler: {f}' if f else 'alle 32 Kontakte, Messteil und 30-V-Buchse richtig')
shutil.rmtree(T)
sys.exit(bool(f) or any(k[0]=='error' for k in c))
